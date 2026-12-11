"""Navigation helpers shared by the pages: header bar, footer, hint and the page-switch callback."""
from __future__ import annotations

import html
from datetime import datetime

import streamlit as st


def _sign_out() -> None:
    st.session_state.clear()


def menubar() -> None:
    """Top menu: main sections, a Help menu and the user menu."""
    page = st.session_state.get("page", "home")
    active = {"home": "home", "apps": "apps", "app": "apps", "onboard": "onboard", "help": "help"}.get(page, "home")
    cols = st.columns([1, 1.2, 1.5, 1.1, 1.7, 3], vertical_alignment="center")
    for col, (label, target) in zip(cols, (("Overview", "home"), ("Applications", "apps"), ("＋ Onboard", "onboard"))):
        col.button(label, key=f"top_{target}", width="stretch", on_click=go, args=(target,),
                   type="primary" if active == target else "secondary")
    with cols[3].popover("Help ▾"):
        st.button("📘  Onboarding guide", key="hm_guide", width="stretch", on_click=go, args=("help",))
        st.button("🧪  Sample data", key="hm_samples", width="stretch", on_click=go, args=("help",))
        st.button("🎬  Demo script", key="hm_demo", width="stretch", on_click=go, args=("help",))
    user = st.session_state.get("user", "")
    with cols[4].popover(f"👤 {user[:14]} ▾"):
        st.markdown(f"**{html.escape(user)}**")
        st.caption(f"{st.session_state.get('user_role', 'Reviewer')} · @{st.session_state.get('username', '')}")
        st.button("Sign out", key="hm_signout", width="stretch", on_click=_sign_out)


def header(*trail: str, mode: str = "") -> None:
    """Top bar: where the user is (left) and who is signed in and in which mode (right)."""
    menubar()
    crumbs = ' <span class="sep">›</span> '.join(
        f'<span class="here">{html.escape(p)}</span>' if i == len(trail) - 1 else html.escape(p)
        for i, p in enumerate(trail))
    pills = [f'<span class="pill">📅 {datetime.now().strftime("%b %d, %Y")}</span>']
    if mode:
        pills.append(f'<span class="pill">LLM: {html.escape(mode)}</span>')
    st.markdown(f'<div class="appbar"><div class="crumbs">{crumbs}</div><div class="pills">{"".join(pills)}</div></div>',
                unsafe_allow_html=True)


def footer() -> None:
    st.markdown(
        '<div class="appfooter">'
        '<span>🛡️ <b>Provenix</b> · POC-Lite</span>'
        '<span>Findings support a compliance review and are not legal advice. '
        'The compliance score is an internal metric, not an official EU rating.</span>'
        '<span>Light or dark theme: top-right menu ⋮ › Settings</span>'
        '</div>', unsafe_allow_html=True)


def hint(text: str) -> None:
    """A quiet one-line callout that tells the user what to do next."""
    st.markdown(f'<div class="hint">{text}</div>', unsafe_allow_html=True)


def go(page: str, app_id: str | None = None) -> None:
    """Button callback: switch page ('home', 'onboard', 'app', 'frameworks')."""
    if page == "frameworks":
        st.session_state.framework_confirmed = False
        return
    st.session_state.page = page
    if app_id:
        st.session_state.app_id = app_id
