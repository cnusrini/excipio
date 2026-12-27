# SPDX-License-Identifier: Apache-2.0
import json

from conftest import ROOT

from excipio.compiler import file_sha256


def test_public_fixtures_match_recorded_hashes():
    provenance = json.loads((ROOT / "data/sample/PROVENANCE.json").read_text())
    for entry in provenance["files"]:
        assert file_sha256(ROOT / "data/sample" / entry["file"]) == entry["sha256"]
