# SPDX-License-Identifier: Apache-2.0
"""Typed, JSON-serializable public contracts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class IngredientEntry(Model):
    name: str
    unii: str | None = None
    role: Literal["active", "inactive"]
    class_code: str
    numerator_value: str | None = None
    numerator_unit: str | None = None
    denominator_value: str | None = None
    denominator_unit: str | None = None


class DrugProduct(Model):
    product_id: str
    set_id: str
    effective_time: str
    version: int
    product_code: str
    name: str
    generic_name: str = ""
    dosage_form: str = ""
    routes: list[str] = Field(default_factory=list)
    marketing_status: str = ""
    ndcs: list[str] = Field(default_factory=list)
    ingredients: list[IngredientEntry] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


class AllergenProfile(Model):
    allergens: list[str]
    include_cross_reactors: bool = True


class ScreeningHit(Model):
    ingredient_name: str
    unii: str | None
    requested_allergen: str
    matched_allergen: str
    group: str
    cross_reactor: bool
    rationale: str


class ScreeningResult(Model):
    ndc: str
    ontology_version: str
    status: Literal["SAFE", "FLAGGED", "UNKNOWN"]
    product_ids: list[str] = Field(default_factory=list)
    hits: list[ScreeningHit] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    interpretation: str = "SAFE means no listed match; it is not a clinical safety guarantee."


class AlternativeCandidate(Model):
    product: DrugProduct
    screening: ScreeningResult
    basis: str = "Same disclosed active ingredients, strengths, dosage form, and routes."
    therapeutic_equivalence: str = "Not established; pharmacist review is required."
