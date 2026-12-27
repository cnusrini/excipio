# SPDX-License-Identifier: Apache-2.0
"""The demo extra is optional; test its actual UI when installed."""

import pytest
from conftest import ROOT

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402


def test_demo_screens_local_inputs(bundle):
    app = AppTest.from_file(str(ROOT / "demo/app.py")).run()
    assert not app.exception
    app.text_input[0].set_value(str(bundle))
    app.text_area[0].set_value("12345-1234-01")
    app.multiselect[0].select("Propylene glycol")
    app.button[0].click().run()
    assert not app.exception
    assert app.subheader[0].value == "12345123401: FLAGGED"
    app.text_area[0].set_value("")
    app.button[0].click().run()
    assert app.error[0].value == "Enter at least one package NDC."
    app.text_area[0].set_value("invalid")
    app.button[0].click().run()
    assert app.error
