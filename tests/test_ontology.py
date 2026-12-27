# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest
import yaml

from excipio.exceptions import BundleValidationError, UnknownAllergenError
from excipio.models import IngredientEntry
from excipio.ontology import AllergenOntology, Panel


def ingredient(name="METHYLPARABEN", unii="A2I8C7HI9T"):
    return IngredientEntry(name=name, unii=unii, role="inactive", class_code="IACT")


def test_synonyms_and_expansion():
    panel = AllergenOntology.load()
    assert panel.resolve("  1,2-PROPANEDIOL ").id == "propylene_glycol"
    assert panel.resolve("6dc9q167v3").id == "propylene_glycol"
    hits = panel.matches(ingredient(), ["propylparaben"])
    assert hits[0].cross_reactor and "Conservative" in hits[0].rationale
    assert panel.matches(ingredient(), ["propylparaben"], False) == []
    assert panel.matches(ingredient(), ["benzyl alcohol"]) == []
    # A disclosed different UNII wins over a coincidentally matching name.
    assert panel.matches(ingredient(unii="0000000000"), ["methylparaben"]) == []
    assert panel.matches(ingredient(unii=None), ["methyl paraben"])
    assert panel.matches(ingredient("unlisted", None), ["methylparaben"]) == []
    with pytest.raises(UnknownAllergenError):
        panel.resolve("typo-allergen")
    hit = panel.matches(ingredient("DMDM HYDANTOIN", "BYR0546TOW"), ["formaldehyde"])[0]
    assert hit.group == "formaldehyde_releasers"
    assert panel.resolve("Imidurea").uniis == ["M629807ATL"]


def test_panel_resource_and_external(tmp_path):
    panel = AllergenOntology.load()
    path = tmp_path / "custom.yaml"
    path.write_text(yaml.safe_dump(panel.panel.model_dump()))
    assert AllergenOntology.load(path).panel == panel.panel
    root = Path(__file__).resolve().parents[1]
    assert (root / "data/ontologies/nacdg_core_allergens.yaml").read_text() == (
        root / "src/excipio/resources/nacdg_core_allergens.yaml"
    ).read_text()
    path.write_text("invalid: [")
    with pytest.raises(BundleValidationError):
        AllergenOntology.load(path)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d.update(schema_version="99"),
        lambda d: d["allergens"][1]["synonyms"].append("PG"),
        lambda d: d["allergens"][0]["uniis"].append("invalid"),
        lambda d: d["allergens"][1]["uniis"].append("6DC9Q167V3"),
    ],
)
def test_invalid_panels(mutate):
    data = AllergenOntology.load().panel.model_dump()
    mutate(data)
    with pytest.raises(BundleValidationError):
        AllergenOntology(Panel.model_validate(data))
