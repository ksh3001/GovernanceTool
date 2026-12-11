"""Login page: username and password checked against data/users.json, plus self-service sign-up."""
from __future__ import annotations

import streamlit as st

from core.auth import DEMO_ACCOUNTS, ROLES, User, authenticate, create_user
from core.config import Settings


def _sign_in(user: User) -> None:
    st.session_state.update(user=user.display_name, username=user.username, user_role=ROLES.get(user.role, user.role))
    st.rerun()


def render(settings: Settings) -> None:
    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.markdown(
            '<div class="hero"><div class="brand">🛡️ Provenix</div><h1>Know your AI is compliant before the regulator asks.</h1>'
            '<div class="tag-line">Onboard an AI application, let the questionnaire choose the rules, assess the code '
            'against them, and sign off a report with every finding traced to evidence.</div>'
            '<div class="feat"><span class="fi">🧭</span><span><b>Questionnaire-driven scope.</b> Rules apply by risk tier, role and answers, each with a reason.</span></div>'
            '<div class="feat"><span class="fi">🔎</span><span><b>Evidence you can check.</b> Every finding cites exact file lines.</span></div>'
            '<div class="feat"><span class="fi">✍️</span><span><b>People stay in charge.</b> Confirm or override, with an audit trail.</span></div>'
            '</div>', unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            tab_in, tab_new = st.tabs(["Sign in", "Create account"])
            with tab_in:
                with st.form("login", border=False):
                    username = st.text_input("Username", autocomplete="username")
                    password = st.text_input("Password", type="password", autocomplete="current-password")
                    ok = st.form_submit_button("Sign in", type="primary", width="stretch")
                if ok:
                    user = authenticate(settings.data_dir, username, password)
                    if user:
                        _sign_in(user)
                    else:
                        st.error("Wrong username or password.")
                with st.expander("Demo accounts"):
                    st.caption("Created on first start. Change or remove them before sharing the app.")
                    st.table({"Username": [a[0] for a in DEMO_ACCOUNTS], "Password": [a[3] for a in DEMO_ACCOUNTS],
                              "Role": [ROLES[a[2]] for a in DEMO_ACCOUNTS]})
            with tab_new:
                with st.form("signup", border=False):
                    name = st.text_input("Your name")
                    username = st.text_input("Choose a username", key="su_user")
                    password = st.text_input("Choose a password (8+ characters)", type="password", key="su_pw")
                    ok = st.form_submit_button("Create account", type="primary", width="stretch")
                if ok:
                    try:
                        _sign_in(create_user(settings.data_dir, username, password, name))
                    except ValueError as exc:
                        st.error(str(exc))
