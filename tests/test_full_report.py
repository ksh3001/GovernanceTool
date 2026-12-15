"""Every sample app gets a report that accounts for all rules and all 113 articles."""
import pytest

from core.answer_key import load_answer_key
from core.articles import load_article_map
from core.assess import run_assessment
from core.config import ROOT, Settings
from core.controls import load_controls
from core.ingest import ingest
from core.llm import LLMClient
from core.models import AppRecord
from core.packs import discover_packs
from core.questionnaire import Questionnaire
from core.report import build_report_html
from core.tiers import control_applicability, load_classifier
from tests.test_scope import KeyModel

PACK = ROOT / "control_packs" / "eu_ai_act"


@pytest.mark.parametrize("sample", ["hr_cv_screener", "support_chatbot", "loan_assistant", "triage_assistant"])
def test_report_covers_every_rule_and_every_article(sample, tmp_path):
    folder = ROOT / "samples" / sample
    q = Questionnaire.model_validate_json((folder / "questionnaire.json").read_text(encoding="utf-8"))
    controls = load_controls(PACK)
    tier = load_classifier(PACK)(q)
    applic = control_applicability(controls, tier.tier, q)
    settings = Settings(llm_mode="fake", demo_password="", azure_endpoint="", azure_api_key="", azure_deployment="",
                        azure_api_version="x", data_dir=tmp_path, packs_dir=ROOT / "control_packs")
    findings = run_assessment(app_id=sample, framework="eu_ai_act", controls=controls, applicability=applic, q=q, tier=tier,
                              ingested=ingest(str(folder / "repo"), str(folder / "docs")),
                              llm=LLMClient(settings, fake_handler=KeyModel(load_answer_key(folder / "answer_key.yaml"))))
    assert len(findings.findings) == len(controls) == 21  # every rule has a finding, applicable or not
    pack = next(p for p in discover_packs(settings.packs_dir) if p.id == "eu_ai_act")
    html = build_report_html(app=AppRecord(app_id=sample, name=sample, repo_path=str(folder)), pack=pack, tier=tier,
                             findings=findings, review=None, agreement=None, coverage_partial=False, controls=controls,
                             article_map=load_article_map(PACK))
    for c in controls:
        assert c.article in html
    for n in (1, 50, 113):
        assert f"Article {n}</strong>" in html
    assert html.count("Article ") >= 113
    assert "Satisfied" in html or "Not satisfied" in html
    assert "Not satisfied" in html or "Partially satisfied" in html or sample == "support_chatbot"
    assert "DRAFT" in html  # no human has approved it yet
