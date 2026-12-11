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
