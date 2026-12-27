# SPDX-License-Identifier: Apache-2.0
"""Read-only, relocatable Parquet queries with explicit unknown screening results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import pyarrow.parquet as pq

from excipio.compiler import SCHEMA_VERSION, TABLE_SCHEMAS, file_sha256
from excipio.exceptions import BundleValidationError, ExcipioError
from excipio.models import AllergenProfile, DrugProduct, ScreeningHit, ScreeningResult
from excipio.ndc import normalize_ndc
from excipio.ontology import AllergenOntology


class ExcipioEngine:
    """Use as a context manager; each engine belongs to one calling thread."""

    def __init__(self, path: Path, ontology: AllergenOntology, manifest: dict[str, Any]):
        self.path = path
        self.ontology = ontology
        self.manifest = manifest
        self.connection = duckdb.connect(str(path / "catalog.duckdb"), read_only=True)

    @classmethod
    def load(
        cls,
        path: str | Path,
        *,
        ontology: str | Path | None = None,
        verify_integrity: bool = False,
    ) -> ExcipioEngine:
        """Validate schemas/metadata; optionally hash every bundle artifact.

        Parquet is queried lazily through DuckDB; Arrow footer reads use memory maps.
        Parquet compression precludes zero-copy mapping of decompressed Arrow arrays.
        """
        path = Path(path).resolve()
        try:
            manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
            if manifest["schema_version"] != SCHEMA_VERSION:
                raise BundleValidationError("Unsupported bundle schema version")
            required = {f"{name}.parquet" for name in TABLE_SCHEMAS} | {"catalog.duckdb"}
            if set(manifest["files"]) != required:
                raise BundleValidationError("Bundle file inventory is incomplete")
            for name, schema in TABLE_SCHEMAS.items():
                file = path / f"{name}.parquet"
                actual = pq.read_schema(file, memory_map=True)
                if not actual.equals(schema, check_metadata=False):
                    raise BundleValidationError(f"Unexpected schema: {name}")
                for key in (
                    "schema_version",
                    "parsed_xml_count",
                    "build_timestamp",
                    "dailymed_release_date",
                ):
                    if (actual.metadata or {}).get(key.encode()) != str(manifest[key]).encode():
                        raise BundleValidationError(f"Inconsistent bundle metadata: {name}/{key}")
            if verify_integrity:
                for name in sorted(required):
                    if file_sha256(path / name) != manifest["files"][name]:
                        raise BundleValidationError(f"Checksum mismatch: {name}")
            return cls(path, AllergenOntology.load(ontology), manifest)
        except (OSError, ValueError, KeyError, TypeError, duckdb.Error) as exc:
            raise BundleValidationError(f"Cannot load bundle: {exc}") from exc

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> ExcipioEngine:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def products(self) -> list[DrugProduct]:
        """Return every product; prefer NDC queries for large bundles."""
        rows = self.connection.execute(
            "SELECT payload FROM read_parquet(?) ORDER BY product_id",
            [str(self.path / "products.parquet")],
        ).fetchall()
        return [DrugProduct.model_validate_json(row[0]) for row in rows]

    def inspect_ndc(self, ndc: str) -> list[DrugProduct]:
        return self._lookup([normalize_ndc(ndc)])[normalize_ndc(ndc)]

    def _lookup(self, ndcs: list[str]) -> dict[str, list[DrugProduct]]:
        grouped: dict[str, list[DrugProduct]] = {ndc: [] for ndc in ndcs}
        if not ndcs:
            return grouped
        rows = self.connection.execute(
            "SELECT n.ndc, p.payload FROM read_parquet(?) n "
            "JOIN read_parquet(?) p USING (product_id) WHERE n.ndc IN "
            f"({','.join('?' for _ in grouped)}) ORDER BY n.ndc,p.product_id",
            [str(self.path / "ndc_links.parquet"), str(self.path / "products.parquet"), *grouped],
        ).fetchall()
        for ndc, payload in rows:
            grouped[ndc].append(DrugProduct.model_validate_json(payload))
        return grouped

    def _profile(
        self, allergens: list[str] | AllergenProfile, include_cross_reactors: bool
    ) -> AllergenProfile:
        profile = (
            allergens
            if isinstance(allergens, AllergenProfile)
            else AllergenProfile(allergens=allergens, include_cross_reactors=include_cross_reactors)
        )
        if not profile.allergens:
            raise ExcipioError("At least one allergen is required")
        for name in profile.allergens:
            self.ontology.resolve(name)
        return profile

    def _screen(
        self, ndc: str, products: list[DrugProduct], profile: AllergenProfile
    ) -> ScreeningResult:
        hits: list[ScreeningHit] = []
        issues = set()
        if not products:
            issues.add("NDC not found in this bundle")
        if len(products) > 1:
            issues.add("NDC maps to multiple SPL products; all were screened")
        for name in profile.allergens:
            entry = self.ontology.resolve(name)
            if not entry.uniis:
                issues.add(f"Incomplete UNII/component mapping for {entry.name}")
        for product in products:
            issues.update(product.issues)
            for ingredient in product.ingredients:
                if ingredient.role == "inactive":
                    hits.extend(
                        self.ontology.matches(
                            ingredient, profile.allergens, profile.include_cross_reactors
                        )
                    )
        unique = {hit.model_dump_json(): hit for hit in hits}
        return ScreeningResult(
            ndc=ndc,
            ontology_version=self.ontology.panel.version,
            status="FLAGGED" if hits else "UNKNOWN" if issues else "SAFE",
            product_ids=[p.product_id for p in products],
            hits=[unique[k] for k in sorted(unique)],
            issues=sorted(issues),
        )

    def screen_ndc(
        self,
        ndc_code: str,
        allergens: list[str] | AllergenProfile,
        include_cross_reactors: bool = True,
    ) -> ScreeningResult:
        return self.screen_medication_list([ndc_code], allergens, include_cross_reactors)[0]

    def screen_medication_list(
        self,
        ndc_list: list[str],
        allergens: list[str] | AllergenProfile,
        include_cross_reactors: bool = True,
    ) -> list[ScreeningResult]:
        """One product lookup per batch; preserve input order and duplicates."""
        profile = self._profile(allergens, include_cross_reactors)
        ndcs = [normalize_ndc(ndc) for ndc in ndc_list]
        products = self._lookup(ndcs)
        return [self._screen(ndc, products[ndc], profile) for ndc in ndcs]
