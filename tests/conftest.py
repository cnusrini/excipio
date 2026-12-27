# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest

from excipio.compiler import compile_bundle
from excipio.engine import ExcipioEngine

ROOT = Path(__file__).resolve().parents[1]


def make_spl(
    *,
    set_id="synthetic-cream",
    version=1,
    code="12345-1234",
    package="12345-1234-01",
    inactive="propylene glycol",
    unii="6DC9Q167V3",
    form="CREAM",
    strength="1",
    extra="",
    role="IACT",
    route="TOPICAL",
):
    """Synthetic SPL subset; never represents a commercial medication."""
    return f'''<document xmlns="urn:hl7-org:v3"><setId root="{set_id}"/>
    <effectiveTime value="20261225"/><versionNumber value="{version}"/>
    <component><structuredBody><component><section><text>narrative</text>
    <subject><manufacturedProduct><manufacturedProduct>
    <code code="{code}" codeSystem="2.16.840.1.113883.6.69"/>
    <name>Synthetic cream</name><formCode displayName="{form}"/>
    <asEntityWithGeneric><genericMedicine><name>triamcinolone acetonide</name>
    </genericMedicine></asEntityWithGeneric>
    <ingredient classCode="ACTIB"><quantity><numerator value="{strength}" unit="mg"/>
    <denominator value="1" unit="g"/></quantity><ingredientSubstance>
    <code code="F446C597KA" codeSystem="2.16.840.1.113883.4.9"/>
    <name>TRIAMCINOLONE ACETONIDE</name></ingredientSubstance></ingredient>
    <ingredient classCode="{role}"><ingredientSubstance>
    <code code="{unii}" codeSystem="2.16.840.1.113883.4.9"/>
    <name>{inactive}</name></ingredientSubstance></ingredient>{extra}
    <asContent><containerPackagedProduct>
    <code code="{package}" codeSystem="2.16.840.1.113883.6.69"/>
    </containerPackagedProduct></asContent></manufacturedProduct>
    <consumedIn><substanceAdministration><routeCode displayName="{route}"/>
    </substanceAdministration></consumedIn>
    <subjectOf><marketingAct><statusCode code="active"/></marketingAct></subjectOf>
    </manufacturedProduct></subject></section></component></structuredBody></component></document>'''


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "xml"
    path.mkdir()
    (path / "a.xml").write_text(make_spl())
    (path / "b.xml").write_text(
        make_spl(
            set_id="synthetic-clean",
            code="12345-1235",
            package="12345-1235-01",
            inactive="PETROLATUM",
            unii="4T6H12BN9U",
        )
    )
    (path / "c.xml").write_text(
        make_spl(
            set_id="synthetic-ointment",
            code="12345-1236",
            package="12345-1236-01",
            inactive="PETROLATUM",
            unii="4T6H12BN9U",
            form="OINTMENT",
        )
    )
    return path


@pytest.fixture
def bundle(source, tmp_path):
    path = tmp_path / "bundle"
    compile_bundle(source, path, dailymed_release_date="2026-12-25")
    return path


@pytest.fixture
def engine(bundle):
    with ExcipioEngine.load(bundle) as value:
        yield value
