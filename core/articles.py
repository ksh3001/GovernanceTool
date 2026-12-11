"""The full article list of a framework and how each article is handled, so a report can account for all of them."""
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

TREATMENT_LABELS = {
    "assessed": "Assessed against the code and documents",
    "questionnaire": "Decided from the questionnaire",
    "organisational": "Needs organisational evidence, not assessed from code",
    "authority": "Duty of authorities or other parties, no obligation for this application",
    "reference": "Reference provision, no obligation to assess",
}
WORST_FIRST = ("not_met", "insufficient_evidence", "partial", "met", "not_applicable")


class ArticleEntry(BaseModel):
    number: int
    title: str
    chapter: str
    treatment: str
    note: str = ""
    controls: list[str] = Field(default_factory=list)


class ArticleMap(BaseModel):
    framework: str
    source: str = ""
    source_url: str = ""
    status: str = "draft"
    note: str = ""
    articles: list[ArticleEntry]


def load_article_map(pack_dir: Path) -> ArticleMap | None:
    path = Path(pack_dir) / "articles.yaml"
    if not path.is_file():
        return None
    return ArticleMap.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def article_result(entry: ArticleEntry, finals: dict[str, str]) -> str | None:
    """The worst final status among the rules that assess this article, or None if it is not rule-assessed."""
    got = [finals[c] for c in entry.controls if c in finals]
    return next((s for s in WORST_FIRST if s in got), None) if got else None


def article_rows(amap: ArticleMap, finals: dict[str, str]) -> list[dict]:
    """One row per article for the report, in article order."""
    rows = []
    for e in amap.articles:
        rows.append({"number": e.number, "title": e.title, "chapter": e.chapter, "treatment": e.treatment,
                     "treatment_label": TREATMENT_LABELS.get(e.treatment, e.treatment), "note": e.note,
                     "status": article_result(e, finals)})
    return rows


def coverage_counts(amap: ArticleMap) -> dict[str, int]:
    return {t: sum(e.treatment == t for e in amap.articles) for t in TREATMENT_LABELS}


# ---- article-level scope: where every article of the Act lands for one application -----------

BUCKETS = {
    "in_scope": "In scope",
    "not_applicable": "Not applicable to this application",
    "questionnaire": "Decided from the questionnaire",
    "not_assessed": "May apply, not assessed yet",
    "no_duty": "No duty on this application",
}
_BUCKET_OF = {"organisational": "not_assessed", "authority": "no_duty", "reference": "no_duty",
              "questionnaire": "questionnaire"}


class ArticleScope(BaseModel):
    number: int
    title: str
    chapter: str
    bucket: str
    reason: str


def article_scope(amap: ArticleMap, rules: dict[str, tuple[bool, str]]) -> list[ArticleScope]:
    """Place every article in one bucket. `rules` maps rule id to (applies, reason), after any reviewer changes."""
    out = []
    for e in amap.articles:
        if e.treatment == "assessed":
            got = [rules[c] for c in e.controls if c in rules]
            on = [reason for applies, reason in got if applies]
            if on:
                bucket, reason = "in_scope", " ".join(dict.fromkeys(on))
            else:
                bucket = "not_applicable"
                reason = " ".join(dict.fromkeys(r for _, r in got)) or "Its rule is not part of the current scope."
        else:
            bucket, reason = _BUCKET_OF.get(e.treatment, "no_duty"), e.note
        out.append(ArticleScope(number=e.number, title=e.title, chapter=e.chapter, bucket=bucket, reason=reason))
    return out


def scope_counts(rows: list[ArticleScope]) -> dict[str, int]:
    return {b: sum(r.bucket == b for r in rows) for b in BUCKETS}
