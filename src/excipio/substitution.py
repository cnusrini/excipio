# SPDX-License-Identifier: Apache-2.0
"""Conservative formulation candidates; no inferred AB-rating or substitution approval."""

from decimal import Decimal, InvalidOperation

from excipio.engine import ExcipioEngine
from excipio.exceptions import ExcipioError
from excipio.models import AllergenProfile, AlternativeCandidate, DrugProduct
from excipio.ontology import normalize_name


def active_signature(product: DrugProduct) -> tuple[tuple[str, str, str, str], ...] | None:
    """Exact UNII, disclosed concentration and units; no guessed unit conversions."""
    entries = []
    for item in product.ingredients:
        if item.role != "active":
            continue
        if not all(
            (
                item.unii,
                item.numerator_value,
                item.numerator_unit,
                item.denominator_value,
                item.denominator_unit,
            )
        ):
            return None
        try:
            numerator = Decimal(item.numerator_value or "")
            denominator = Decimal(item.denominator_value or "")
            if not numerator.is_finite() or not denominator.is_finite():
                return None
            if numerator <= 0 or denominator <= 0:
                return None
            ratio = str((numerator / denominator).normalize())
        except InvalidOperation:
            return None
        entries.append(
            (item.unii or "", ratio, item.numerator_unit or "", item.denominator_unit or "")
        )
    return tuple(sorted(set(entries))) or None


def find_alternatives(
    engine: ExcipioEngine,
    ndc_code: str,
    allergens: list[str] | AllergenProfile,
    *,
    include_cross_reactors: bool = True,
) -> list[AlternativeCandidate]:
    """Find same-form/route/strength candidates with no detected profile matches.

    Products with unknown screening results are excluded. Different vehicles are not
    assumed interchangeable. No FDA approval or Orange Book AB rating is inferred.
    """
    sources = engine.inspect_ndc(ndc_code)
    profile = engine._profile(allergens, include_cross_reactors)
    if len(sources) != 1:
        raise ExcipioError("Alternatives require exactly one identified source product")
    source = sources[0]
    signature = active_signature(source)
    if signature is None or not source.dosage_form or not source.routes:
        raise ExcipioError("Source lacks complete active strength, dosage form, or route data")
    results = []
    for product in engine.products():
        if (
            product.product_id == source.product_id
            or active_signature(product) != signature
            or normalize_name(product.dosage_form) != normalize_name(source.dosage_form)
            or product.routes != source.routes
            or not product.ndcs
        ):
            continue
        # A candidate NDC must resolve uniquely across the full bundle, not just this row.
        screening = engine.screen_ndc(product.ndcs[0], profile)
        if screening.status == "SAFE":
            results.append(AlternativeCandidate(product=product, screening=screening))
    return results
