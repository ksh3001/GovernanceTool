"""Help page: the onboarding guide, sample data and the demo script, rendered from files in the repo."""
from __future__ import annotations

import json

import streamlit as st

from core.config import ROOT, Settings
from core.samples import sample_forms
from ui import components as ui
from ui.nav import header


def _read(rel: str) -> str:
    path = ROOT / rel
    return path.read_text(encoding="utf-8") if path.is_file() else f"*{rel} is missing from this copy of the repository.*"


def render(settings: Settings) -> None:
    header("Help", mode=settings.llm_mode)
    ui.page_title("Help and guides", "How to onboard an application, sample data to try, and the demo script")
    guide, samples, demo, demo2 = st.tabs(["Onboarding guide", "Sample data", "Demo: loan app", "Demo: new repo"])
    with guide:
        if st.button("＋  Start onboarding now", type="primary", key="help_start"):
            st.session_state.page = "onboard"
            st.rerun()
        st.markdown(_read("docs/ONBOARDING_GUIDE.md"))
    with samples:
        st.caption("Questionnaire answers for each bundled sample. Use them as templates for your own application.")
        for f in sample_forms(ROOT / "samples"):
            with st.expander(f"{f.name}" + ("  ·  use this one to demo onboarding" if f.ready_for_demo else ""),
                             expanded=f.ready_for_demo):
                st.markdown(f"**Purpose:** {f.questionnaire.purpose}")
                st.code(json.dumps(f.questionnaire.model_dump(), indent=2), language="json")
                st.download_button("Download questionnaire.json", json.dumps(f.questionnaire.model_dump(), indent=2),
                                   file_name=f"{f.key}_questionnaire.json", mime="application/json", key=f"dl_{f.key}")
    with demo:
        st.markdown(_read("DEMO_SCRIPT.md"))
    with demo2:
        st.markdown(_read("docs/DEMO_NEW_REPO.md"))
