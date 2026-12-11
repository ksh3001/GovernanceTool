import pytest

from core.findings import Finding, FindingsFile
from core.review import ReviewFile, current_decisions, final_status, record_decision, stale_count
from core.scoring import compliance_score, summarise
from core.store import Store


def finding(cid, status, **kw):
    return Finding(control_id=cid, article=f"Art {cid}", title=f"Title {cid}", status=status, **kw)


def run_file(statuses, finished="2026-01-01T00:00:00+00:00"):
    return FindingsFile(app_id="a", framework="eu_ai_act", finished_at=finished,
                        findings=[finding(f"c{i}", s) for i, s in enumerate(statuses)])


# ---------- score ----------

def test_score_formula_matches_the_plan():
    # (met + 0.5 x partial) / applicable; not applicable is left out; not met and insufficient count as 0
    assert compliance_score(["met", "partial", "not_met", "insufficient_evidence", "not_applicable"]) == pytest.approx(1.5 / 4)
    assert compliance_score(["met", "met", "not_applicable"]) == 1.0
    assert compliance_score(["not_met"]) == 0.0


def test_score_is_none_when_nothing_applies():
    assert compliance_score([]) is None and compliance_score(["not_applicable"] * 3) is None


# ---------- decisions ----------

def test_confirm_keeps_status_and_note_is_optional():
    r, f = ReviewFile(app_id="a", framework="x"), finding("c1", "partial")
    d = record_decision(r, f, decision="confirmed", final_status=None, note="", reviewer="Asha", run="r1")
    assert (d.final_status, d.tool_status, d.decision) == ("partial", "partial", "confirmed")


def test_override_needs_a_different_status_and_a_note():
    r, f = ReviewFile(app_id="a", framework="x"), finding("c1", "met")
    with pytest.raises(ValueError, match="note is required"):
        record_decision(r, f, decision="overridden", final_status="not_met", note="  ", reviewer="Asha", run="r1")
    with pytest.raises(ValueError, match="same as the tool"):
        record_decision(r, f, decision="overridden", final_status="met", note="because", reviewer="Asha", run="r1")
    with pytest.raises(ValueError, match="Choose"):
        record_decision(r, f, decision="overridden", final_status=None, note="because", reviewer="Asha", run="r1")
    assert r.decisions == {} and r.history == []  # failed attempts leave no trace


def test_override_never_changes_the_tool_finding():
    r, f = ReviewFile(app_id="a", framework="x"), finding("c1", "met")
    record_decision(r, f, decision="overridden", final_status="partial", note="Logs lack retention.", reviewer="Asha", run="r1")
    assert f.status == "met" and r.decisions["c1"].final_status == "partial"


def test_history_keeps_every_decision_and_latest_wins():
    r, f = ReviewFile(app_id="a", framework="x"), finding("c1", "met")
    record_decision(r, f, decision="confirmed", final_status=None, note="", reviewer="Asha", run="r1")
    record_decision(r, f, decision="overridden", final_status="not_met", note="Changed my mind.", reviewer="Ravi", run="r1")
    assert len(r.history) == 2 and r.decisions["c1"].reviewer == "Ravi" and r.decisions["c1"].final_status == "not_met"


def test_reviewer_name_required():
    with pytest.raises(ValueError, match="reviewer"):
        record_decision(ReviewFile(app_id="a", framework="x"), finding("c1", "met"), decision="confirmed",
                        final_status=None, note="", reviewer=" ", run="r1")


# ---------- summary ----------

def test_dashboard_uses_reviewer_status_where_overridden():
    fs = run_file(["met", "partial", "not_met", "insufficient_evidence", "not_applicable"])
    review = ReviewFile(app_id="a", framework="eu_ai_act")
    record_decision(review, fs.findings[2], decision="overridden", final_status="partial", note="Policy exists.",
                    reviewer="Asha", run=fs.finished_at)
    record_decision(review, fs.findings[0], decision="confirmed", final_status=None, note="", reviewer="Asha", run=fs.finished_at)
    s = summarise(fs, review)
    assert s.counts == {"met": 1, "partial": 2, "not_met": 0, "insufficient_evidence": 1, "not_applicable": 1}
    assert s.score == pytest.approx(2 / 4) and s.tool_score == pytest.approx(1.5 / 4)
    assert (s.reviewed, s.overridden, s.applicable) == (2, 1, 4)


def test_gaps_list_not_met_first_then_insufficient_with_reviewer_note():
    fs = run_file(["insufficient_evidence", "not_met", "met"])
    review = ReviewFile(app_id="a", framework="eu_ai_act")
    record_decision(review, fs.findings[0], decision="overridden", final_status="not_met", note="No risk file exists.",
                    reviewer="Asha", run=fs.finished_at)
    gaps = summarise(fs, review).gaps
    assert [(g.control_id, g.status) for g in gaps] == [("c0", "not_met"), ("c1", "not_met")]
    assert gaps[0].rationale == "No risk file exists."


def test_summary_without_review():
    s = summarise(run_file(["met", "not_applicable"]), None)
    assert (s.reviewed, s.overridden, s.score, s.tool_score) == (0, 0, 1.0, 1.0)


def test_decisions_from_an_earlier_run_are_not_applied():
    old = run_file(["not_met"], finished="old")
    review = ReviewFile(app_id="a", framework="eu_ai_act")
    record_decision(review, old.findings[0], decision="overridden", final_status="met", note="Fine.", reviewer="Asha", run="old")
    new = run_file(["not_met"], finished="new")
    assert current_decisions(review, new) == {} and stale_count(review, new) == 1
    s = summarise(new, review)
    assert s.counts["not_met"] == 1 and s.stale_decisions == 1 and s.reviewed == 0
    assert final_status(new.findings[0], current_decisions(review, new)) == "not_met"


def test_review_roundtrip_in_store(tmp_path):
    store = Store(tmp_path)
    r = ReviewFile(app_id="a", framework="eu_ai_act")
    record_decision(r, finding("c1", "met"), decision="confirmed", final_status=None, note="ok", reviewer="Asha", run="r1")
    store.save("a", "review/eu_ai_act.json", r)
    assert store.load("a", "review/eu_ai_act.json", ReviewFile).decisions["c1"].note == "ok"


def test_gaps_carry_remediation_from_the_control_pack():
    from core.config import ROOT
    from core.controls import load_controls
    controls = load_controls(ROOT / "control_packs" / "eu_ai_act")
    assert all(len(c.remediation) >= 2 for c in controls)  # every control has proposed steps
    fs = run_file(["not_met", "met"])
    fs.findings[0].control_id, fs.findings[1].control_id = controls[5].id, controls[3].id  # Art. 14 not met, Art. 12 met
    gaps = summarise(fs, None, controls).gaps
    assert [g.control_id for g in gaps] == [controls[5].id] and gaps[0].remediation == controls[5].remediation
    assert summarise(fs, None).gaps[0].remediation == []  # controls are optional


def test_report_lists_proposed_solution_for_gaps():
    from core.config import ROOT
    from core.controls import load_controls
    from core.models import AppRecord, PackInfo
    from core.report import build_report_html
    controls = load_controls(ROOT / "control_packs" / "eu_ai_act")
    fs = run_file(["not_met"])
    fs.findings[0].control_id = controls[5].id
    app = AppRecord(app_id="a", name="A", repo_path="x")
    pack = PackInfo(id="eu_ai_act", name="EU AI Act", version="0.1", source="s", status="draft")
    html = build_report_html(app=app, pack=pack, tier=None, findings=fs, review=None, agreement=None,
                             coverage_partial=False, controls=controls)
    assert "Proposed solution" in html and controls[5].remediation[0].split(",")[0][:30] in html


# ---- remediation decisions and sign-off (human in the loop) ----

def _gap_setup():
    from core.findings import Finding, FindingsFile
    from core.review import ReviewFile
    fs = FindingsFile(app_id="a", framework="x", finished_at="run1", findings=[
        Finding(control_id="c1", article="Article 9", title="Risk", status="not_met", rationale="no process"),
        Finding(control_id="c2", article="Article 12", title="Logs", status="met"),
        Finding(control_id="c3", article="Article 49", title="Registration", status="not_applicable")])
    return fs, ReviewFile(app_id="a", framework="x")


def test_signoff_blocked_until_findings_and_solutions_are_decided():
    from core.review import record_action, record_decision, sign_off, signoff_blockers
    import pytest
    fs, rv = _gap_setup()
    assert len(signoff_blockers(fs, rv)) == 3  # two unreviewed findings plus the gap's solution
    with pytest.raises(ValueError, match="Not ready"):
        sign_off(rv, fs, signer="Kiran")
    by = fs.by_control()
    record_decision(rv, by["c1"], decision="confirmed", final_status=None, note="", reviewer="Kiran", run="run1")
    record_decision(rv, by["c2"], decision="confirmed", final_status=None, note="", reviewer="Kiran", run="run1")
    assert signoff_blockers(fs, rv) == ["Article 9: no decision on the proposed solution"]
    record_action(rv, by["c1"], action="accepted", owner="Platform team", note="", reviewer="Kiran", run="run1")
    assert signoff_blockers(fs, rv) == []
    assert sign_off(rv, fs, signer="Priya").signed_by == "Priya"


def test_action_rules_and_signoff_voided_by_later_change():
    from core.review import current_signoff, record_action, record_decision, sign_off
    import pytest
    fs, rv = _gap_setup()
    by = fs.by_control()
    with pytest.raises(ValueError, match="owner|Name"):
        record_action(rv, by["c1"], action="accepted", owner="", note="", reviewer="K", run="run1")
    with pytest.raises(ValueError, match="note"):
        record_action(rv, by["c1"], action="rejected", owner="", note="", reviewer="K", run="run1")
    for c in ("c1", "c2"):
        record_decision(rv, by[c], decision="confirmed", final_status=None, note="", reviewer="K", run="run1")
    record_action(rv, by["c1"], action="deferred", owner="", note="Next quarter", reviewer="K", run="run1")
    sign_off(rv, fs, signer="P")
    assert current_signoff(rv, fs)
    rv.signoff.at = "2000-01-01T00:00:00+00:00"  # a decision made after the sign-off voids it
    assert current_signoff(rv, fs) is None


def test_report_lists_every_article_and_marks_draft_until_signed_off():
    from core.models import AppRecord, PackInfo
    from core.report import build_report_html
    from core.review import record_action, record_decision, sign_off
    fs, rv = _gap_setup()
    app = AppRecord(app_id="a", name="A", repo_path="/x")
    pack = PackInfo(id="x", name="X", description="", version="1", status="reviewed", source="s", available=True)
    html = build_report_html(app=app, pack=pack, tier=None, findings=fs, review=rv, agreement=None, coverage_partial=False)
    assert "DRAFT" in html and "Article 49" in html and "Not applicable" in html and "Awaiting review" in html
    by = fs.by_control()
    for c in ("c1", "c2"):
        record_decision(rv, by[c], decision="confirmed", final_status=None, note="", reviewer="K", run="run1")
    record_action(rv, by["c1"], action="accepted", owner="Team", note="", reviewer="K", run="run1")
    sign_off(rv, fs, signer="Priya")
    html = build_report_html(app=app, pack=pack, tier=None, findings=fs, review=rv, agreement=None, coverage_partial=False)
    assert "Approved" in html and "Priya" in html and "DRAFT" not in html
