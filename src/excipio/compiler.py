# SPDX-License-Identifier: Apache-2.0
"""Bounded-row streaming SPL ingestion and transactional Parquet bundle builds."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sqlite3
import tempfile
import zipfile
from collections.abc import Iterator
from datetime import date, datetime, timezone
from pathlib import Path
from typing import IO, Any, BinaryIO, Protocol

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from lxml import etree

from excipio.exceptions import BundleValidationError, InvalidNDCError, SPLParseError
from excipio.models import DrugProduct, IngredientEntry
from excipio.ndc import normalize_ndc

NS = {"s": "urn:hl7-org:v3"}
S = "{urn:hl7-org:v3}"
UNII_SYSTEM = "2.16.840.1.113883.4.9"
NDC_SYSTEM = "2.16.840.1.113883.6.69"
SCHEMA_VERSION = "1"
TABLE_SCHEMAS = {
    "products": pa.schema([("product_id", pa.string()), ("payload", pa.string())]),
    "ndc_links": pa.schema([("ndc", pa.string()), ("product_id", pa.string())]),
    "ingredients": pa.schema(
        [
            ("product_id", pa.string()),
            ("unii", pa.string()),
            ("name", pa.string()),
            ("role", pa.string()),
            ("payload", pa.string()),
        ]
    ),
}


def _text(node: etree._Element, path: str) -> str:
    found = node.find(path, NS)
    return "" if found is None else " ".join("".join(str(t) for t in found.itertext()).split())


def _attr(node: etree._Element, path: str, attr: str) -> str:
    found = node.find(path, NS)
    return "" if found is None else found.get(attr, "")


def _product(node: etree._Element, header: dict[str, str]) -> DrugProduct:
    inner = node.find("s:manufacturedProduct", NS)
    assert inner is not None
    code = _attr(inner, "s:code", "code")
    if not header.get("set_id") or not code:
        raise SPLParseError("SPL setId and manufactured product code are required")
    ingredients = []
    issues = []
    for item in inner.findall("s:ingredient", NS):
        class_code = item.get("classCode", "")
        if class_code not in {"ACTIB", "ACTIM", "ACTIR", "IACT"}:
            issues.append(f"Unsupported ingredient class: {class_code}")
            continue
        substance = item.find("s:ingredientSubstance", NS)
        if substance is None:
            issues.append("Ingredient substance missing")
            continue
        raw_unii = _attr(substance, "s:code", "code").upper()
        system = _attr(substance, "s:code", "codeSystem")
        unii = (
            raw_unii if system == UNII_SYSTEM and re.fullmatch(r"[A-Z0-9]{10}", raw_unii) else None
        )
        if unii is None:
            issues.append(f"Missing or invalid UNII: {_text(substance, 's:name')}")
        ingredients.append(
            IngredientEntry(
                name=_text(substance, "s:name"),
                unii=unii,
                role="inactive" if class_code == "IACT" else "active",
                class_code=class_code,
                numerator_value=_attr(item, "s:quantity/s:numerator", "value") or None,
                numerator_unit=_attr(item, "s:quantity/s:numerator", "unit") or None,
                denominator_value=_attr(item, "s:quantity/s:denominator", "value") or None,
                denominator_unit=_attr(item, "s:quantity/s:denominator", "unit") or None,
            )
        )
    if not any(i.role == "inactive" for i in ingredients):
        issues.append("No inactive ingredients disclosed in structured product data")
    ndcs = set()
    for package in inner.findall(".//s:containerPackagedProduct/s:code", NS):
        if package.get("codeSystem") != NDC_SYSTEM:
            continue
        try:
            ndcs.add(normalize_ndc(package.get("code", "")))
        except InvalidNDCError:
            issues.append(f"Unresolved package NDC: {package.get('code', '')}")
    if not ndcs:
        issues.append("No unambiguous package NDCs disclosed")
    version = header.get("version", "1")
    if not version.isdigit():
        raise SPLParseError("SPL versionNumber must be an integer")
    return DrugProduct(
        product_id=f"{header['set_id']}:{code}",
        set_id=header["set_id"],
        effective_time=header.get("effective_time", ""),
        version=int(version),
        product_code=code,
        name=_text(inner, "s:name"),
        generic_name=_text(inner, "s:asEntityWithGeneric/s:genericMedicine/s:name"),
        dosage_form=_attr(inner, "s:formCode", "displayName"),
        routes=sorted(
            {
                r.get("displayName", r.get("code", ""))
                for r in node.findall("s:consumedIn/s:substanceAdministration/s:routeCode", NS)
            }
        ),
        marketing_status=_attr(node, "s:subjectOf/s:marketingAct/s:statusCode", "code"),
        ndcs=sorted(ndcs),
        ingredients=ingredients,
        issues=sorted(set(issues)),
    )


class BinaryReader(Protocol):
    """The read-only interface used by lxml, including Windows temporary wrappers."""

    def read(self, size: int = -1, /) -> bytes: ...


def parse_spl(stream: BinaryReader) -> Iterator[DrugProduct]:
    """Parse one namespace-aware SPL, retaining at most one product subtree.

    DTDs and entities are rejected. Narrative sections are cleared incrementally.
    A product subtree (including its ingredients and packages) is the memory bound.
    """
    header: dict[str, str] = {}
    context = None
    try:
        context = etree.iterparse(
            stream,
            events=("end",),
            resolve_entities=False,
            load_dtd=False,
            no_network=True,
            huge_tree=False,
        )
        for _, node in context:
            parent = node.getparent()
            if node.getroottree().docinfo.doctype:
                raise SPLParseError("DTD declarations are not allowed")
            if parent is not None and parent.tag == S + "document":
                for tag, key, attr in (
                    ("setId", "set_id", "root"),
                    ("effectiveTime", "effective_time", "value"),
                    ("versionNumber", "version", "value"),
                ):
                    if node.tag == S + tag:
                        header[key] = node.get(attr, "")
            if (
                node.tag == S + "manufacturedProduct"
                and node.find("s:manufacturedProduct", NS) is not None
            ):
                yield _product(node, header)
            elif any(a.tag == S + "manufacturedProduct" for a in node.iterancestors()):
                continue
            node.clear()
            if parent is not None:
                while node.getprevious() is not None:
                    del parent[0]
    except (etree.XMLSyntaxError, OSError, ValueError) as exc:
        raise SPLParseError(f"Cannot parse SPL: {exc}") from exc


def iter_sources(source: Path) -> Iterator[tuple[str, IO[bytes]]]:
    """Yield XML files or ZIP members without extracting untrusted paths."""
    paths = sorted(source.rglob("*")) if source.is_dir() else [source]
    for path in paths:
        if path.is_file() and path.suffix.lower() == ".xml":
            with path.open("rb") as handle:
                yield str(path.relative_to(source) if source.is_dir() else path.name), handle
        elif path.is_file() and path.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(path) as archive:
                    for member in sorted(archive.infolist(), key=lambda x: x.filename):
                        if member.filename.lower().endswith(".xml") and not member.is_dir():
                            if member.file_size > 256 * 1024 * 1024:
                                raise SPLParseError("ZIP XML member exceeds 256 MiB limit")
                            with archive.open(member) as handle:
                                yield f"{path.name}!{member.filename}", handle
            except zipfile.BadZipFile as exc:
                raise SPLParseError(f"Invalid ZIP archive: {path.name}") from exc


def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return (
            hashlib.file_digest(handle, "sha256").hexdigest()
            if hasattr(hashlib, "file_digest")
            else _hash_stream(handle)
        )


def _hash_stream(handle: BinaryIO) -> str:
    digest = hashlib.sha256()
    for block in iter(lambda: handle.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def compile_bundle(
    source: str | Path,
    output: str | Path,
    *,
    dailymed_release_date: str,
    force: bool = False,
) -> dict[str, Any]:
    """Compile local XML/ZIP sources with disk-backed deduplication and provenance.

    Latest (version, effectiveTime) wins per setId; conflicting equal versions fail.
    `force` only replaces recognized excipio bundles, never arbitrary directories.
    """
    date.fromisoformat(dailymed_release_date)
    source, output = Path(source).resolve(), Path(output).resolve()
    if not source.exists():
        raise SPLParseError(f"Source does not exist: {source}")
    owned_files = {f"{name}.parquet" for name in TABLE_SCHEMAS} | {
        "manifest.json",
        "catalog.duckdb",
    }
    if output.exists() and (
        not force or not output.is_dir() or {p.name for p in output.iterdir()} != owned_files
    ):
        raise BundleValidationError(
            "Output exists; --force only replaces an excipio bundle without extra files"
        )
    if output == source or output in source.parents or source in output.parents:
        raise BundleValidationError("Source and output must not contain one another")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".excipio-", dir=output.parent))
    db = sqlite3.connect(stage / "staging.sqlite")
    try:
        db.execute("CREATE TABLE labels (set_id TEXT PRIMARY KEY, version INT, effective TEXT)")
        db.execute("CREATE TABLE products (id TEXT PRIMARY KEY, set_id TEXT, payload TEXT)")
        sources = []
        for name, handle in iter_sources(source):
            # A spooled file bounds memory while hashing even non-seekable ZIP streams.
            with tempfile.TemporaryFile() as spool:
                digest = hashlib.sha256()
                while chunk := handle.read(1024 * 1024):
                    digest.update(chunk)
                    spool.write(chunk)
                spool.seek(0)
                count = 0
                for product in parse_spl(spool):
                    count += 1
                    old = db.execute(
                        "SELECT version,effective FROM labels WHERE set_id=?", [product.set_id]
                    ).fetchone()
                    rank = (product.version, product.effective_time)
                    if old and rank < tuple(old):
                        continue
                    if old and rank > tuple(old):
                        db.execute("DELETE FROM products WHERE set_id=?", [product.set_id])
                    db.execute(
                        "INSERT OR REPLACE INTO labels VALUES (?,?,?)", [product.set_id, *rank]
                    )
                    payload = product.model_dump_json()
                    previous = db.execute(
                        "SELECT payload FROM products WHERE id=?", [product.product_id]
                    ).fetchone()
                    if previous and previous[0] != payload:
                        raise SPLParseError(
                            f"Conflicting same-version product: {product.product_id}"
                        )
                    db.execute(
                        "INSERT OR REPLACE INTO products VALUES (?,?,?)",
                        [product.product_id, product.set_id, payload],
                    )
                sources.append({"source": name, "sha256": digest.hexdigest(), "products": count})
        if not sources or db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            raise SPLParseError("No structured drug products found in XML sources")
        metadata = {
            "schema_version": SCHEMA_VERSION,
            "dailymed_release_date": dailymed_release_date,
            "parsed_xml_count": str(len(sources)),
            "build_timestamp": datetime.now(timezone.utc).isoformat(),
        }
        writers = {
            name: pq.ParquetWriter(
                stage / f"{name}.parquet",
                schema.with_metadata({k.encode(): v.encode() for k, v in metadata.items()}),
                compression="zstd",
            )
            for name, schema in TABLE_SCHEMAS.items()
        }
        rows: dict[str, list[dict[str, Any]]] = {name: [] for name in writers}
        counts = dict.fromkeys(writers, 0)

        def flush() -> None:
            for name, batch in rows.items():
                if batch:
                    writers[name].write_table(
                        pa.Table.from_pylist(batch, schema=TABLE_SCHEMAS[name])
                    )
                    counts[name] += len(batch)
                    batch.clear()

        try:
            for pid, payload in db.execute("SELECT id,payload FROM products ORDER BY id"):
                product = DrugProduct.model_validate_json(payload)
                rows["products"].append({"product_id": pid, "payload": payload})
                rows["ndc_links"].extend({"ndc": ndc, "product_id": pid} for ndc in product.ndcs)
                seen = set()
                for item in product.ingredients:
                    if item.model_dump_json() in seen:
                        continue
                    seen.add(item.model_dump_json())
                    rows["ingredients"].append(
                        {
                            "product_id": pid,
                            "unii": item.unii,
                            "name": item.name,
                            "role": item.role,
                            "payload": item.model_dump_json(),
                        }
                    )
                if len(rows["ingredients"]) >= 1024 or len(rows["products"]) >= 128:
                    flush()
            flush()
        finally:
            for writer in writers.values():
                writer.close()
        db.close()
        (stage / "staging.sqlite").unlink()
        # Empty catalog permits an actual read-only DuckDB connection at query time.
        duckdb.connect(str(stage / "catalog.duckdb")).close()
        manifest: dict[str, Any] = {
            **metadata,
            "counts": counts,
            "sources": sources,
            "files": {p.name: file_sha256(p) for p in sorted(stage.iterdir())},
        }
        (stage / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        if output.exists():
            backup = stage.with_name(stage.name + "-previous")
            output.rename(backup)
            try:
                stage.rename(output)
            except OSError:
                backup.rename(output)
                raise
            shutil.rmtree(backup)
        else:
            stage.rename(output)
        return manifest
    finally:
        db.close()
        if stage.exists():
            shutil.rmtree(stage)
