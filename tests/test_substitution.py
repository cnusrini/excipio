# SPDX-License-Identifier: Apache-2.0
import pytest
from conftest import make_spl

from excipio.compiler import compile_bundle
from excipio.engine import ExcipioEngine
from excipio.exceptions import ExcipioError
from excipio.substitution import active_signature, find_alternatives


def test_alternatives_match_full_formulation(engine):
    result = find_alternatives(engine, "12345-1234-01", ["PG"])
    assert len(result) == 1
    assert result[0].product.set_id == "synthetic-clean"
    assert result[0].screening.status == "SAFE"
    assert "Not established" in result[0].therapeutic_equivalence
    assert find_alternatives(engine, "12345-1235-01", ["PG"]) == []
    assert find_alternatives(engine, "12345-1234-01", ["Fragrance Mix I"]) == []
    with pytest.raises(ExcipioError, match="exactly one"):
        find_alternatives(engine, "99999-9999-99", ["PG"])


@pytest.mark.parametrize("value", [None, "0", "-1", "nan", "abc", "Infinity"])
def test_bad_strengths(engine, value):
    product = engine.products()[0]
    ingredient = product.ingredients[0].model_copy(update={"numerator_value": value})
    assert active_signature(product.model_copy(update={"ingredients": [ingredient]})) is None
    assert active_signature(product.model_copy(update={"ingredients": []})) is None


def test_incomplete_source_and_different_strength(source, tmp_path):
    (source / "b.xml").write_text(
        make_spl(
            set_id="synthetic-clean",
            package="12345-1235-01",
            strength="2",
            inactive="PETROLATUM",
            unii="4T6H12BN9U",
        )
    )
    path = tmp_path / "out"
    compile_bundle(source, path, dailymed_release_date="2026-12-25")
    with ExcipioEngine.load(path) as engine:
        assert find_alternatives(engine, "12345-1234-01", ["PG"]) == []
    (source / "a.xml").write_text(make_spl(strength=""))
    compile_bundle(source, path, dailymed_release_date="2026-12-25", force=True)
    with ExcipioEngine.load(path) as engine:
        with pytest.raises(ExcipioError, match="lacks complete"):
            find_alternatives(engine, "12345-1234-01", ["PG"])
