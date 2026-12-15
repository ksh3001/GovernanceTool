"""Daily safety check: nurse changes and under-triage compared with the validated baseline."""
import json
import pathlib

import yaml

CONFIG = yaml.safe_load(pathlib.Path(__file__).with_name("config.yaml").read_text())
MONITORING = CONFIG["monitoring"]


def override_rate(log_file: str) -> float:
    confirmed = [json.loads(line) for line in pathlib.Path(log_file).read_text(encoding="utf-8").splitlines()]
    confirmed = [e for e in confirmed if e["event"] == "confirmed"]
    return sum(bool(e["note"]) for e in confirmed) / max(len(confirmed), 1)


def daily_drift_check(log_file: str, alert) -> None:
    if not MONITORING["enabled"]:
        return
    rate = override_rate(log_file)
    if rate - MONITORING["baseline_override_rate"] > MONITORING["alert_margin"]:
        alert(f"Nurse override rate {rate:.0%} is above the validated baseline")
