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


def test_article_scope_for_the_loan_sample_adds_up_to_113():
    from core.articles import article_scope, scope_counts
    from core.questionnaire import Questionnaire
    from core.tiers import control_applicability, load_classifier
    q = Questionnaire.model_validate_json((ROOT / "samples/loan_assistant/questionnaire.json").read_text())
    controls = load_controls(PACK)
    tier = load_classifier(PACK)(q)
    applic = control_applicability(controls, tier.tier, q)
    rules = {a.control_id: (a.applies, a.reason) for a in applic}
    rows = article_scope(load_article_map(PACK), rules)
    n = scope_counts(rows)
    assert sum(n.values()) == len(rows) == 113
    assert n == {"in_scope": 18, "not_applicable": 2, "questionnaire": 3, "not_assessed": 15, "no_duty": 75}
    by = {r.number: r for r in rows}
    assert by[47].bucket == "in_scope" and by[53].bucket == "not_applicable" and "general-purpose" in by[53].reason
