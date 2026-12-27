# SPDX-License-Identifier: Apache-2.0
"""Run locally with: streamlit run demo/app.py"""

import re

import streamlit as st

from excipio import ExcipioEngine
from excipio.exceptions import ExcipioError
from excipio.ontology import AllergenOntology
from excipio.substitution import find_alternatives

st.set_page_config(page_title="excipio ingredient screener", layout="wide")
st.title("excipio — ingredient auditing")
st.caption("Local decision support. No patient names or identifiers. No clinical safety guarantee.")
bundle = st.text_input("Local bundle directory", "excipio_bundle")
ndcs = st.text_area("Package NDCs (separate with commas, spaces, or newlines)")
panel = AllergenOntology.load()
allergens = st.multiselect("Patch-test allergens", [a.name for a in panel.panel.allergens])
cross = st.checkbox("Expand conservative avoidance groups", value=True)
if st.button("Screen medications"):
    try:
        with ExcipioEngine.load(bundle) as engine:
            codes = [v for v in re.split(r"[,\s]+", ndcs.strip()) if v]
            if not codes:
                st.error("Enter at least one package NDC.")
            for result in engine.screen_medication_list(codes, allergens, cross):
                st.subheader(f"{result.ndc}: {result.status}")
                st.json(result.model_dump())
                if len(result.product_ids) == 1:
                    candidates = find_alternatives(
                        engine, result.ndc, allergens, include_cross_reactors=cross
                    )
                    st.write("Same-formulation candidates; equivalence requires pharmacist review")
                    st.json([c.model_dump() for c in candidates])
    except (ExcipioError, OSError, ValueError) as exc:
        st.error(str(exc))
