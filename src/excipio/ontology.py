# SPDX-License-Identifier: Apache-2.0
"""Versioned allergen lookup; conservative group flags, not clinical predictions."""

import re
from importlib.resources import files
from pathlib import Path

import yaml
from pydantic import Field, ValidationError

from excipio.exceptions import BundleValidationError, UnknownAllergenError
from excipio.models import IngredientEntry, Model, ScreeningHit


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


class Allergen(Model):
    id: str
    name: str
    uniis: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    group: str
    source: str


class Panel(Model):
    schema_version: str
    version: str
    description: str
    allergens: list[Allergen]
    expansion_groups: list[str]


class AllergenOntology:
    """Resolve explicit names/UNIIs and expand only configured avoidance groups."""

    def __init__(self, panel: Panel):
        if panel.schema_version != "1":
            raise BundleValidationError("Unsupported ontology schema")
        self.panel = panel
        self.names: dict[str, Allergen] = {}
        self.uniis: dict[str, Allergen] = {}
        for item in panel.allergens:
            for name in [item.id, item.name, *item.synonyms]:
                key = normalize_name(name)
                if key in self.names and self.names[key].id != item.id:
                    raise BundleValidationError(f"Conflicting ontology synonym: {name}")
                self.names[key] = item
            for unii in item.uniis:
                if not re.fullmatch(r"[A-Z0-9]{10}", unii) or unii in self.uniis:
                    raise BundleValidationError(f"Invalid or duplicate ontology UNII: {unii}")
                self.uniis[unii] = item

    @classmethod
    def load(cls, path: str | Path | None = None) -> "AllergenOntology":
        text = (
            Path(path).read_text(encoding="utf-8")
            if path is not None
            else files("excipio.resources")
            .joinpath("nacdg_core_allergens.yaml")
            .read_text(encoding="utf-8")
        )
        try:
            return cls(Panel.model_validate(yaml.safe_load(text)))
        except (yaml.YAMLError, ValidationError) as exc:
            raise BundleValidationError(f"Invalid allergen panel: {exc}") from exc

    def resolve(self, name: str) -> Allergen:
        item = self.uniis.get(name.strip().upper()) or self.names.get(normalize_name(name))
        if item is None:
            raise UnknownAllergenError(f"Unknown allergen: {name!r}; supply a curated panel")
        return item

    def matches(
        self, ingredient: IngredientEntry, allergens: list[str], include_cross_reactors: bool = True
    ) -> list[ScreeningHit]:
        """Use UNII first; names only when no UNII was disclosed."""
        requests = [self.resolve(name) for name in allergens]
        matched = (
            self.uniis.get(ingredient.unii)
            if ingredient.unii
            else self.names.get(normalize_name(ingredient.name))
        )
        if matched is None:
            return []
        hits = []
        for requested in requests:
            cross = requested.id != matched.id
            if cross and not (
                include_cross_reactors
                and matched.group == requested.group
                and matched.group in self.panel.expansion_groups
            ):
                continue
            hits.append(
                ScreeningHit(
                    ingredient_name=ingredient.name,
                    unii=ingredient.unii,
                    requested_allergen=requested.name,
                    matched_allergen=matched.name,
                    group=matched.group,
                    cross_reactor=cross,
                    rationale=(
                        f"Conservative {matched.group} avoidance-group expansion; "
                        "not proof of individual clinical cross-reactivity."
                        if cross
                        else "Exact curated UNII or disclosed-name match."
                    ),
                )
            )
        return hits
