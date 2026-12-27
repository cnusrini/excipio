# SPDX-License-Identifier: Apache-2.0
import io
import json
import zipfile

import pyarrow.parquet as pq
import pytest
from conftest import ROOT, make_spl

from excipio.compiler import compile_bundle, file_sha256, iter_sources, parse_spl
from excipio.engine import ExcipioEngine
from excipio.exceptions import BundleValidationError, SPLParseError


def parse(text):
    return list(parse_spl(io.BytesIO(text.encode())))


def test_real_dailymed_labels(tmp_path):
    manifest = compile_bundle(
        ROOT / "data/sample", tmp_path / "real", dailymed_release_date="2026-12-25"
    )
    assert manifest["counts"] == {"products": 3, "ndc_links": 4, "ingredients": 21}
    with ExcipioEngine.load(tmp_path / "real", verify_integrity=True) as engine:
        lotion = engine.inspect_ndc("71297-0010-01")[0]
        assert lotion.generic_name.lower() == "hydrocortisone lotion"
        assert lotion.routes == ["TOPICAL"]
        assert lotion.dosage_form == "LOTION"
        assert any(i.unii == "6DC9Q167V3" for i in lotion.ingredients)
        assert engine.screen_ndc("71297-0010-01", ["propylene glycol"]).status == "FLAGGED"


def test_strength_scope_and_metadata(bundle):
    with ExcipioEngine.load(bundle) as engine:
        product = engine.inspect_ndc("12345-1234-01")[0]
        assert product.ingredients[0].numerator_value == "1"
        assert product.ingredients[0].denominator_unit == "g"
        assert product.marketing_status == "active"
        assert product.version == 1
        assert product.set_id == "synthetic-cream"
    for name in ("products", "ingredients", "ndc_links"):
        file = pq.ParquetFile(bundle / f"{name}.parquet")
        assert file.schema_arrow.metadata[b"schema_version"] == b"1"
        assert file.metadata.row_group(0).column(0).compression == "ZSTD"


def test_zip_no_extraction_and_dedup(source, tmp_path):
    with zipfile.ZipFile(tmp_path / "labels.zip", "w") as archive:
        for name in ("one.xml", "../../duplicate.xml"):
            archive.writestr(name, make_spl())
        archive.writestr("image.png", b"not xml")
    manifest = compile_bundle(
        tmp_path / "labels.zip", tmp_path / "zipped", dailymed_release_date="2026-12-25"
    )
    assert manifest["parsed_xml_count"] == "2"
    assert manifest["counts"]["products"] == 1
    assert not (tmp_path / "duplicate.xml").exists()


def test_latest_version_replaces_entire_label(source, tmp_path):
    (source / "z.xml").write_text(make_spl(version=2, inactive="PETROLATUM", unii="4T6H12BN9U"))
    path = tmp_path / "out"
    compile_bundle(source, path, dailymed_release_date="2026-12-25")
    with ExcipioEngine.load(path) as engine:
        assert engine.inspect_ndc("12345-1234-01")[0].version == 2
        assert engine.screen_ndc("12345-1234-01", ["propylene glycol"]).status == "SAFE"
    # Reversed filename ordering must give identical selected products.
    (source / "a.xml").write_text(make_spl(version=3))
    compile_bundle(source, path, dailymed_release_date="2026-12-25", force=True)
    with ExcipioEngine.load(path) as engine:
        assert engine.inspect_ndc("12345-1234-01")[0].version == 3


def test_conflicting_version_is_rejected(source, tmp_path):
    (source / "z.xml").write_text(make_spl(inactive="PETROLATUM", unii="4T6H12BN9U"))
    with pytest.raises(SPLParseError, match="Conflicting"):
        compile_bundle(source, tmp_path / "out", dailymed_release_date="2026-12-25")
    assert not (tmp_path / "out").exists()
    assert not list(tmp_path.glob(".excipio-*"))


def test_force_is_transactional(source, bundle):
    before = file_sha256(bundle / "products.parquet")
    with pytest.raises(BundleValidationError, match="Output exists"):
        compile_bundle(source, bundle, dailymed_release_date="2026-12-25")
    (source / "bad.xml").write_text("<broken>")
    with pytest.raises(SPLParseError):
        compile_bundle(source, bundle, dailymed_release_date="2026-12-25", force=True)
    assert file_sha256(bundle / "products.parquet") == before
    (source / "bad.xml").unlink()
    compile_bundle(source, bundle, dailymed_release_date="2026-12-25", force=True)
    assert json.loads((bundle / "manifest.json").read_text())["parsed_xml_count"] == "3"


@pytest.mark.parametrize(
    "text",
    [
        "<document>",
        '<!DOCTYPE document [<!ENTITY x "boom">]><document>&x;</document>',
        make_spl().replace('<setId root="synthetic-cream"/>', ""),
        make_spl().replace('<versionNumber value="1"/>', '<versionNumber value="bad"/>'),
    ],
)
def test_malformed_or_unsafe_xml(text):
    with pytest.raises(SPLParseError):
        parse(text)


def test_incomplete_data_is_preserved():
    product = parse(make_spl(unii="BAD", package="1234512340", role="INGR"))[0]
    assert any("Unsupported" in issue for issue in product.issues)
    assert not product.ndcs
    assert any("No inactive" in issue for issue in product.issues)
    product = parse(make_spl(unii="BAD"))[0]
    assert product.ingredients[1].unii is None
    assert product.issues
    missing = (
        make_spl()
        .replace("<ingredientSubstance>", "<missing>")
        .replace("</ingredientSubstance>", "</missing>")
    )
    assert "Ingredient substance missing" in parse(missing)[0].issues


def test_source_errors(tmp_path):
    with pytest.raises(SPLParseError, match="Source does not exist"):
        compile_bundle(tmp_path / "missing", tmp_path / "out", dailymed_release_date="2026-12-25")
    with pytest.raises(ValueError):
        compile_bundle(tmp_path, tmp_path / "out", dailymed_release_date="invalid")
    with pytest.raises(BundleValidationError, match="contain"):
        compile_bundle(tmp_path, tmp_path / "out", dailymed_release_date="2026-12-25")
    empty = tmp_path / "empty"
    empty.mkdir()
    for text in (None, "<document/>"):
        if text is not None:
            (empty / "empty.xml").write_text(text)
        with pytest.raises(SPLParseError, match="No structured"):
            compile_bundle(empty, tmp_path / "out", dailymed_release_date="2026-12-25")
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"invalid")
    with pytest.raises(SPLParseError, match="Invalid ZIP"):
        list(iter_sources(bad))


def test_ingredient_dedup_and_multi_product(tmp_path):
    text = make_spl()
    ingredient = text[
        text.index('<ingredient classCode="IACT">') : text.index(
            "</ingredient>", text.index('<ingredient classCode="IACT">')
        )
        + len("</ingredient>")
    ]
    text = text.replace(ingredient, ingredient * 2)
    path = tmp_path / "a.xml"
    path.write_text(text)
    manifest = compile_bundle(path, tmp_path / "out", dailymed_release_date="2026-12-25")
    assert manifest["counts"]["ingredients"] == 2
    first = make_spl()
    second = make_spl(
        code="12345-9999", package="12345-9999-01", inactive="PETROLATUM", unii="4T6H12BN9U"
    )
    subject = second[second.index("<subject>") : second.index("</subject>") + len("</subject>")]
    products = parse(first.replace("</section>", subject + "</section>"))
    assert len(products) == 2
    assert products[0].ndcs == ["12345123401"]
    assert products[1].ndcs == ["12345999901"]
    assert products[1].ingredients[1].name == "PETROLATUM"


def test_force_preserves_unrelated_files(source, bundle):
    (bundle / "keep.txt").write_text("user data")
    with pytest.raises(BundleValidationError, match="extra files"):
        compile_bundle(source, bundle, dailymed_release_date="2026-12-25", force=True)
    assert (bundle / "keep.txt").read_text() == "user data"
