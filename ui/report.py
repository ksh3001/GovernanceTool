"""Report section: preview and download the HTML report."""
from __future__ import annotations

import streamlit.components.v1 as components
import streamlit as st

from core.agreement import Agreement
from core.findings import FindingsFile
from core.models import AppRecord, PackInfo
from core.report import build_report_html, report_filename
from core.review import ReviewFile, current_signoff, review_path, sign_off, signoff_blockers
from core.store import Store
from core.tiers import TierResult


def _signoff_panel(store: Store, app: AppRecord, framework: str, findings: FindingsFile,
                   review: ReviewFile | None) -> None:
    """Final human approval. Blocked until every finding and every proposed solution has a person's decision."""
    review = review or ReviewFile(app_id=app.app_id, framework=framework)
    done = current_signoff(review, findings)
    if done:
        st.success(f"Approved by {done.signed_by} on {done.at}." + (f" “{done.note}”" if done.note else "")
                   + " Any later decision removes this approval.")
        return
    blockers = signoff_blockers(findings, review)
    if blockers:
        st.warning(f"DRAFT report: {len(blockers)} item{'s' if len(blockers) != 1 else ''} need a person's decision "
                   "before it can be approved.")
        with st.expander("What is still needed"):
            st.markdown("\n".join(f"- {b}" for b in blockers))
        return
    st.info("Every finding and every proposed solution has a decision. A person must now approve the report.")
    with st.form(f"signoff_{framework}"):
        note = st.text_input("Approval note (optional)")
        ok = st.form_submit_button("Approve report", type="primary")
    if ok:
        try:
            sign_off(review, findings, signer=st.session_state.user, note=note)
        except ValueError as exc:
            st.error(str(exc))
        else:
            store.save(app.app_id, review_path(framework), review)
            st.rerun()


def render(store: Store, app: AppRecord, pack: PackInfo, tier: TierResult | None, findings: FindingsFile,
           review: ReviewFile | None, agreement: Agreement | None, coverage_partial: bool, controls=None,
           scope_rules=None, scope=None, article_map=None) -> None:
    _signoff_panel(store, app, pack.id, findings, review)
    html = build_report_html(app=app, pack=pack, tier=tier, findings=findings, review=review,
                             agreement=agreement, coverage_partial=coverage_partial, controls=controls,
                             scope_rules=scope_rules, scope=scope, article_map=article_map)
    c1, c2 = st.columns([1, 3])
    c1.download_button("Download report (HTML)", data=html, file_name=report_filename(app, pack.id),
                       mime="text/html", type="primary", key=f"dl_{pack.id}")
    c2.caption("Open the file in a browser and use Print → Save as PDF for a PDF copy. "
               "The report includes your review decisions as they stand now.")
    components.html(html, height=900, scrolling=True)
