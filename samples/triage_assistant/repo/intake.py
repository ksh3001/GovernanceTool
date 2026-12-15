"""Patient intake chat for CareLine Triage Assistant (Halden Health Systems). Sample application D. Fictional.

Collects symptoms at emergency-department reception, then asks triage.py for a suggested priority.
A triage nurse always confirms it before anything is shown to the patient.
"""
from llm_client import chat  # thin wrapper around the vendor's hosted LLM endpoint
from triage import suggest_priority

GREETING = (
    "Hello, I'm CareLine, an AI assistant. I'm not a nurse or a doctor. "
    "I'll ask a few questions so the triage nurse can see you in the right order. "
    "If you feel worse at any time, tell a member of staff or say 'help' now."
)

QUESTIONS = [
    ("age", "How old are you?"),
    ("main_symptom", "What is the main problem that brought you in today?"),
    ("onset_hours", "How many hours ago did it start?"),
    ("pain_score", "On a scale of 0 to 10, how bad is the pain?"),
    ("conditions", "Do you have any long-term conditions or take regular medicines?"),
]

# Anything on this list skips the questions and alerts a nurse at once.
RED_FLAGS = {"chest pain", "can't breathe", "cannot breathe", "unconscious", "severe bleeding", "stroke", "seizure"}

SYSTEM_PROMPT = "You collect symptoms for a triage nurse. Ask the next question politely. Never give medical advice."


def _valid(key: str, text: str) -> bool:
    if key == "age":
        return text.isdigit() and 0 <= int(text) <= 120
    if key == "pain_score":
        return text.isdigit() and 0 <= int(text) <= 10
    if key == "onset_hours":
        return text.replace(".", "", 1).isdigit()
    return bool(text.strip())


class Intake:
    def __init__(self, patient_id: str):
        self.patient_id = patient_id
        self.answers: dict[str, str] = {}
        self.step = 0

    def start(self) -> str:
        return GREETING

    def reply(self, message: str) -> str:
        text = message.strip().lower()
        if text == "help" or any(flag in text for flag in RED_FLAGS):
            suggest_priority(self.patient_id, {"main_symptom": text}, urgent=True)
            return "A nurse is being called to you now."
        if self.step > 0:
            key, _ = QUESTIONS[self.step - 1]
            if not _valid(key, message.strip()):
                return "Sorry, I didn't catch that. Could you answer again?"
            self.answers[key] = message.strip()
        if self.step < len(QUESTIONS):
            _, question = QUESTIONS[self.step]
            self.step += 1
            return chat(SYSTEM_PROMPT, question)
        suggest_priority(self.patient_id, self.answers)
        return "Thank you. A triage nurse will see you shortly."
