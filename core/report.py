"""Standalone HTML report. Save as PDF with the browser's Print command."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .agreement import Agreement
from .articles import ArticleMap, article_rows, coverage_counts
from .findings import STATUS_LABELS, FindingsFile
from .models import AppRecord, PackInfo
from .review import ACTIONS, ReviewFile, current_actions, current_decisions, current_signoff, final_status, signoff_blockers
from .scope import summarise_scope
from .scoring import summarise
from .tiers import TierResult

_env = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"),
                   autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)


RESULT_LABELS = {"met": "Satisfied", "partial": "Partially satisfied", "not_met": "Not satisfied",
                 "insufficient_evidence": "Not satisfied: no evidence found", "not_applicable": "Not applicable"}


def matrix_rows(findings: FindingsFile, review: ReviewFile | None) -> list[dict]:
    """One row for every article in the framework, applicable or not, with the person's decision beside it."""
    decisions, actions = current_decisions(review, findings), current_actions(review, findings)
    rows = []
    for f in findings.findings:
        d, a = decisions.get(f.control_id), actions.get(f.control_id)
        final = final_status(f, decisions)
        if f.status == "not_applicable":
            human = "No decision needed"
        elif d:
            human = f"{'Overridden' if d.decision == 'overridden' else 'Confirmed'} by {d.reviewer}"
        else:
            human = "Awaiting review"
        rows.append({"control_id": f.control_id, "article": f.article, "title": f.title, "status": final, "result": RESULT_LABELS[final],
                     "why": (d.note if d and d.note else f.rationale), "human": human, "pending": human == "Awaiting review",
                     "action": (f"{ACTIONS[a.action]}" + (f" · owner {a.owner}" if a.owner else "") + f" · {a.reviewer}"
                                if a else ""),
                     "action_note": a.note if a else ""})
    return rows


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.0f}%"


def build_report_html(*, app: AppRecord, pack: PackInfo, tier: TierResult | None, findings: FindingsFile,
                      review: ReviewFile | None, agreement: Agreement | None, coverage_partial: bool, controls=None,
                      scope_rules=None, scope=None, article_map: ArticleMap | None = None) -> str:
    summary = summarise(findings, review, controls)
    decisions = current_decisions(review, findings)
    top = max(max(summary.counts.values()), 1)
    bars = [{"key": k, "label": STATUS_LABELS[k], "count": n, "pct": round(100 * n / top)} for k, n in summary.counts.items()]
    matrix = matrix_rows(findings, review)
    all_articles = article_rows(article_map, {r["control_id"]: r["status"] for r in matrix}) if article_map else []
    actions = current_actions(review, findings)
    signoff = current_signoff(review, findings)
    return _env.get_template("report.html").render(
        results=RESULT_LABELS, matrix=matrix, all_articles=all_articles,
        article_counts=coverage_counts(article_map) if article_map else {}, actions=actions, action_labels=ACTIONS, signoff=signoff,
        blockers=signoff_blockers(findings, review),
        app=app, pack=pack, tier=tier, findings=findings, summary=summary, decisions=decisions,
        agreement=agreement, labels=STATUS_LABELS, bars=bars, coverage_partial=coverage_partial,
        score_text=_pct(summary.score), tool_score_text=_pct(summary.tool_score),
        reviewer_names=sorted({d.reviewer for d in decisions.values()}),
        scope_rules=scope_rules or [], scope=scope,
        scope_summary=summarise_scope(scope_rules) if scope_rules else None,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))


def report_filename(app: AppRecord, framework: str) -> str:
    return f"provenix-{app.app_id}-{framework}-report.html"
