import re

from core.articles import article_result, article_rows, coverage_counts, load_article_map
from core.config import ROOT
from core.controls import load_controls

PACK = ROOT / "control_packs" / "eu_ai_act"


def test_all_113_articles_are_mapped_once():
    amap = load_article_map(PACK)
    assert [a.number for a in amap.articles] == list(range(1, 114))
    assert sum(coverage_counts(amap).values()) == 113


def test_every_rule_belongs_to_an_assessed_article():
    amap = load_article_map(PACK)
    by_number = {a.number: a for a in amap.articles}
    for c in load_controls(PACK):
        entry = by_number[int(re.search(r"\d+", c.article).group())]
        assert entry.treatment == "assessed" and c.id in entry.controls, c.id
    assigned = {cid for a in amap.articles for cid in a.controls}
    assert assigned == {c.id for c in load_controls(PACK)}  # Articles 47 and 48 share the Article 43 rule


def test_worst_status_wins_for_an_article_with_several_rules():
    amap = load_article_map(PACK)
    art50 = next(a for a in amap.articles if a.number == 50)
    assert len(art50.controls) == 4
    finals = {c: "met" for c in art50.controls} | {art50.controls[1]: "not_met"}
    assert article_result(art50, finals) == "not_met"
    assert article_result(art50, {c: "not_applicable" for c in art50.controls}) == "not_applicable"
    assert article_rows(amap, finals)[49]["status"] == "not_met"
