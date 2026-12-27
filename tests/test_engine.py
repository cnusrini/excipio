# SPDX-License-Identifier: Apache-2.0
import json

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from conftest import make_spl

from excipio import AllergenProfile, ExcipioEngine
from excipio.compiler import compile_bundle
from excipio.exceptions import BundleValidationError, ExcipioError, InvalidNDCError
from excipio.ndc import normalize_ndc


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("1234-1234-01", "01234123401"),
        ("12345-123-01", "12345012301"),
        ("12345-1234-1", "12345123401"),
        ("12345-1234-01", "12345123401"),
        (" 12345123401 ", "12345123401"),
    ],
)
def test_ndc_normalization(raw, expected):
    assert normalize_ndc(raw) == expected


@pytest.mark.parametrize(
    "value", ["1234512340", "bad", "１２３４５１２３４０１", "12345--01", "12345-1234"]
)
def test_ambiguous_ndc_rejected(value):
    with pytest.raises(InvalidNDCError):
        normalize_ndc(value)


def test_batch_and_unknown(engine):
    results = engine.screen_medication_list(
        ["12345-1234-01", "12345-1235-01", "99999-9999-99", "12345-1234-01"],
        AllergenProfile(allergens=["PG"]),
    )
    assert [r.status for r in results] == ["FLAGGED", "SAFE", "UNKNOWN", "FLAGGED"]
    assert results[0].hits[0].unii == "6DC9Q167V3"
    assert not results[0].hits[0].cross_reactor
    assert engine.screen_medication_list([], ["PG"]) == []
    assert engine.inspect_ndc("99999-9999-99") == []
    with pytest.raises(ExcipioError, match="At least one"):
        engine.screen_ndc("12345-1234-01", [])


def test_unknown_ingredients_and_incomplete_panel(source, tmp_path):
    (source / "a.xml").write_text(make_spl(unii=""))
    path = tmp_path / "out"
    compile_bundle(source, path, dailymed_release_date="2026-12-25")
    with ExcipioEngine.load(path) as engine:
        assert engine.screen_ndc("12345-1234-01", ["methylparaben"]).status == "UNKNOWN"
        assert engine.screen_ndc("12345-1234-01", ["PG"]).status == "FLAGGED"
        assert engine.screen_ndc("12345-1235-01", ["Fragrance Mix I"]).status == "UNKNOWN"


def test_ambiguous_product_ndc(source, tmp_path):
    (source / "z.xml").write_text(make_spl(set_id="another"))
    path = tmp_path / "out"
    compile_bundle(source, path, dailymed_release_date="2026-12-25")
    with ExcipioEngine.load(path) as engine:
        result = engine.screen_ndc("12345-1234-01", ["benzyl alcohol"])
        assert result.status == "UNKNOWN"
        assert len(result.product_ids) == 2


def test_readonly_and_relocatable(bundle, tmp_path):
    dest = tmp_path / "moved"
    bundle.rename(dest)
    with ExcipioEngine.load(dest, verify_integrity=True) as engine:
        assert len(engine.products()) == 3
        with pytest.raises(duckdb.Error):
            engine.connection.execute("CREATE TABLE forbidden (id INT)")
    engine.close()  # Idempotent cleanup.


@pytest.mark.parametrize(
    "mutation,match",
    [
        (lambda m: m.update(schema_version="999"), "Unsupported"),
        (lambda m: m.update(files={}), "inventory"),
        (lambda m: m.update(build_timestamp="mismatch"), "metadata"),
        (lambda m: m["files"].update({"products.parquet": "corrupt"}), "Checksum"),
    ],
)
def test_manifest_validation(bundle, mutation, match):
    manifest = json.loads((bundle / "manifest.json").read_text())
    mutation(manifest)
    (bundle / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(BundleValidationError, match=match):
        ExcipioEngine.load(bundle, verify_integrity=True)


def test_missing_and_invalid_bundle(bundle, tmp_path):
    with pytest.raises(BundleValidationError):
        ExcipioEngine.load(tmp_path / "missing")
    pq.write_table(pa.table({"wrong": [1]}), bundle / "products.parquet")
    with pytest.raises(BundleValidationError, match="schema"):
        ExcipioEngine.load(bundle)
    (bundle / "manifest.json").write_text("invalid json")
    with pytest.raises(BundleValidationError):
        ExcipioEngine.load(bundle)
