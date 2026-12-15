"""Triage log: one JSON line per event, kept for the hospital's clinical-record retention period."""
import json
import pathlib
from datetime import datetime, timezone

import yaml

CONFIG = yaml.safe_load(pathlib.Path(__file__).with_name("config.yaml").read_text())
LOG_FILE = pathlib.Path(CONFIG["audit"]["log_file"])
RETENTION_YEARS = CONFIG["audit"]["retention_years"]


def log_event(event: str, patient_id: str, model_version: str, priority: str = "", nurse_id: str = "",
              note: str = "") -> None:
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "patient_id": patient_id,
        "model_version": model_version,
        "priority": priority,
        "nurse_id": nurse_id,
        "note": note,
        "retention_years": RETENTION_YEARS,
    }
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
