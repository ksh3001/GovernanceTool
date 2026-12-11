"""Applications list: every onboarded application with search and a status filter."""
from __future__ import annotations

import streamlit as st

from core.config import ROOT, Settings
from core.models import AppRecord
from core.overview import Overview
from core.samples import install_samples
from core.store import Store
from ui import components as ui
from ui.home import _app_card
from ui.nav import header

FILTERS = ["All", "Not assessed", "Needs review", "Fully reviewed"]


def _matches(row, choice: str) -> bool:
    if choice == "Not assessed":
        return not row.assessed
    if choice == "Needs review":
        return row.assessed and row.reviewed < row.total
    if choice == "Fully reviewed":
        return row.assessed and row.total > 0 and row.reviewed >= row.total
    return True


def render(store: Store, settings: Settings, overview: Overview, apps: list[AppRecord]) -> None:
    header("Applications", mode=settings.llm_mode)
    if flash := st.session_state.pop("flash", None):
        st.success(flash)
    ui.page_title("Applications", f"{len(apps)} onboarded · each one is assessed against the rules its questionnaire selects")
    c1, c2, c3 = st.columns([3, 1.6, 1.4], vertical_alignment="center")
    query = c1.text_input("Search", placeholder="🔍  Search by name or purpose", label_visibility="collapsed",
                          key="apps_search").strip().lower()
    choice = c2.selectbox("Status", FILTERS, label_visibility="collapsed", key="apps_filter")
    if c3.button("＋  Onboard an application", type="primary", width="stretch"):
        st.session_state.page = "onboard"
        st.rerun()
    rows = {r.app_id: r for r in overview.rows}
    shown = [a for a in apps if _matches(rows[a.app_id], choice)
             and (query in a.name.lower() or query in rows[a.app_id].purpose.lower())]
    if not apps:
        ui.empty_state("🗂️", "No applications yet", "Onboard your first application, or load the bundled samples.")
        if st.button("Load sample apps"):
            added = install_samples(store, ROOT / "samples", st.session_state.frameworks, st.session_state.user)
            st.session_state.flash = f"Loaded {len(added)} sample app(s)."
            st.rerun()
    elif not shown:
        ui.empty_state("🔍", "Nothing matches", "Change the search or the status filter.")
    for app in shown:
        _app_card(settings, store, app, rows[app.app_id])
