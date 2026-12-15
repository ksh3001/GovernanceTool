"""Suggested triage priority and the nurse's decision. The patient never sees the suggestion, only the nurse does."""
import pathlib
from dataclasses import dataclass

import yaml

from audit_log import log_event
from model import load_model

CONFIG = yaml.safe_load(pathlib.Path(__file__).with_name("config.yaml").read_text())
MODEL = load_model(CONFIG["model"]["path"])
MODEL_VERSION = f'{CONFIG["model"]["name"]}-{CONFIG["model"]["version"]}'
PRIORITIES = ("red", "amber", "green")
_paused = False


class TriagePaused(RuntimeError):
    pass


@dataclass
class Suggestion:
    priority: str
    confidence: float
    urgent: bool


def queue_for_nurse(patient_id: str, suggestion: Suggestion, answers: dict) -> None:
    print(f"nurse queue <- {patient_id} {suggestion.priority}")  # replaced by the ED whiteboard system


def pause_triage(nurse_id: str, reason: str) -> None:
    """Any triage nurse can stop the assistant at once. Patients are then triaged by hand."""
    global _paused
    _paused = True
    log_event("paused", patient_id="", model_version=MODEL_VERSION, nurse_id=nurse_id, note=reason)


def suggest_priority(patient_id: str, answers: dict, urgent: bool = False) -> Suggestion:
    if _paused:
        raise TriagePaused("The assistant is paused. Use the manual triage process.")
    if urgent:
        suggestion = Suggestion("red", 1.0, True)
    else:
        probs = MODEL.predict_proba(answers)  # probabilities for red, amber, green
        # Under-triage is the dangerous error, so the rule leans up: any red probability above 0.25 is red.
        best = "red" if probs[0] > 0.25 else PRIORITIES[max(range(3), key=lambda i: probs[i])]
        suggestion = Suggestion(best, float(max(probs)), False)
    queue_for_nurse(patient_id, suggestion, answers)
    log_event("suggested", patient_id=patient_id, model_version=MODEL_VERSION, priority=suggestion.priority)
    return suggestion


def nurse_confirm(patient_id: str, nurse_id: str, suggested: str, final_priority: str, reason: str = "") -> str:
    """The nurse sets the final priority. Changing the suggestion needs a reason; both are logged with the nurse's id."""
    if final_priority not in PRIORITIES:
        raise ValueError("priority must be red, amber or green")
    if final_priority != suggested and not reason.strip():
        raise ValueError("a reason is required when the nurse changes the suggested priority")
    log_event("confirmed", patient_id=patient_id, model_version=MODEL_VERSION, priority=final_priority,
              nurse_id=nurse_id, note=reason if final_priority != suggested else "")
    return final_priority
