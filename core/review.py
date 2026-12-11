"""Human review: confirm or override each finding. The tool's own finding is never changed."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .findings import STATUS_LABELS, Finding, FindingsFile, Status, now


class ReviewDecision(BaseModel):
    control_id: str
    decision: Literal["confirmed", "overridden"]
    tool_status: Status
    final_status: Status
    note: str = ""
    reviewer: str
    run: str  # finished_at of the assessment run this decision belongs to
    at: str = Field(default_factory=now)


ACTIONS = {"accepted": "Accepted: will be fixed", "deferred": "Deferred: fix later", "rejected": "Rejected: risk accepted"}
ACTIONABLE = ("not_met", "insufficient_evidence", "partial")  # final statuses that need a remediation decision


class ActionDecision(BaseModel):
    """A person's decision on the proposed solution for one gap. Proposed solutions are never applied automatically."""
    control_id: str
    action: Literal["accepted", "deferred", "rejected"]
    owner: str = ""
    note: str = ""
    reviewer: str
    run: str
    at: str = Field(default_factory=now)


class SignOff(BaseModel):
    signed_by: str
    note: str = ""
    run: str
    at: str = Field(default_factory=now)


class ReviewFile(BaseModel):
    app_id: str
    framework: str
    decisions: dict[str, ReviewDecision] = Field(default_factory=dict)  # latest decision per control
    history: list[ReviewDecision] = Field(default_factory=list)  # every decision, oldest first (audit trail)
    actions: dict[str, ActionDecision] = Field(default_factory=dict)  # latest remediation decision per control
    action_history: list[ActionDecision] = Field(default_factory=list)
    signoff: SignOff | None = None  # final approval of the report by a named person
    signoff_history: list[SignOff] = Field(default_factory=list)


def review_path(framework: str) -> str:
    return f"review/{framework}.json"


def record_decision(review: ReviewFile, finding: Finding, *, decision: str, final_status: str | None,
                    note: str, reviewer: str, run: str) -> ReviewDecision:
    """Validate and record a decision. Raises ValueError with a message safe to show."""
    note = note.strip()
    if not reviewer.strip():
        raise ValueError("A reviewer name is required.")
    if decision == "confirmed":
        final = finding.status
    elif decision == "overridden":
        if final_status not in STATUS_LABELS:
            raise ValueError("Choose the status you are overriding to.")
        if final_status == finding.status:
            raise ValueError("The new status is the same as the tool's status. Confirm the finding instead.")
        if not note:
            raise ValueError("A note is required when overriding a finding.")
        final = final_status
    else:
        raise ValueError(f"Unknown decision {decision!r}.")
    entry = ReviewDecision(control_id=finding.control_id, decision=decision, tool_status=finding.status,
                           final_status=final, note=note, reviewer=reviewer.strip(), run=run)
    review.decisions[finding.control_id] = entry
    review.history.append(entry)
    return entry


def current_decisions(review: ReviewFile | None, findings: FindingsFile) -> dict[str, ReviewDecision]:
    """Decisions that belong to this run. Decisions from an earlier run are not applied."""
    if review is None:
        return {}
    return {cid: d for cid, d in review.decisions.items() if d.run == findings.finished_at}


def stale_count(review: ReviewFile | None, findings: FindingsFile) -> int:
    return 0 if review is None else len(review.decisions) - len(current_decisions(review, findings))


def final_status(finding: Finding, decisions: dict[str, ReviewDecision]) -> str:
    d = decisions.get(finding.control_id)
    return d.final_status if d else finding.status


def record_action(review: ReviewFile, finding: Finding, *, action: str, owner: str, note: str, reviewer: str,
                  run: str) -> ActionDecision:
    """Record what a person decided about the proposed solution for a gap. Raises ValueError with a safe message."""
    owner, note = owner.strip(), note.strip()
    if action not in ACTIONS:
        raise ValueError("Choose accept, defer or reject.")
    if not reviewer.strip():
        raise ValueError("A reviewer name is required.")
    if action == "accepted" and not owner:
        raise ValueError("Name the person or team who will fix it.")
    if action != "accepted" and not note:
        raise ValueError("A note is required when you defer or reject a proposed solution.")
    entry = ActionDecision(control_id=finding.control_id, action=action, owner=owner, note=note,
                           reviewer=reviewer.strip(), run=run)
    review.actions[finding.control_id] = entry
    review.action_history.append(entry)
    return entry


def current_actions(review: ReviewFile | None, findings: FindingsFile) -> dict[str, ActionDecision]:
    if review is None:
        return {}
    return {cid: a for cid, a in review.actions.items() if a.run == findings.finished_at}


def actionable_ids(findings: FindingsFile, decisions: dict[str, ReviewDecision]) -> list[str]:
    return [f.control_id for f in findings.findings if final_status(f, decisions) in ACTIONABLE]


def signoff_blockers(findings: FindingsFile, review: ReviewFile | None) -> list[str]:
    """What still needs a person before the report can be signed off. Empty means ready."""
    decisions, actions = current_decisions(review, findings), current_actions(review, findings)
    by = findings.by_control()
    out = [f"{f.article}: finding not yet confirmed or overridden" for f in findings.reviewable
           if f.control_id not in decisions]
    out += [f"{by[c].article}: no decision on the proposed solution" for c in actionable_ids(findings, decisions)
            if c not in actions]
    return out


def sign_off(review: ReviewFile, findings: FindingsFile, *, signer: str, note: str = "") -> SignOff:
    if not signer.strip():
        raise ValueError("A name is required to sign off.")
    if blockers := signoff_blockers(findings, review):
        shown = "; ".join(blockers[:5]) + (f"; and {len(blockers) - 5} more" if len(blockers) > 5 else "")
        raise ValueError(f"Not ready to sign off. Still needed: {shown}.")
    entry = SignOff(signed_by=signer.strip(), note=note.strip(), run=findings.finished_at)
    review.signoff = entry
    review.signoff_history.append(entry)
    return entry


def current_signoff(review: ReviewFile | None, findings: FindingsFile) -> SignOff | None:
    """The sign-off if it is for this run and nothing was decided after it. Any later change voids it."""
    if review is None or review.signoff is None or review.signoff.run != findings.finished_at:
        return None
    later = [d.at for d in current_decisions(review, findings).values()] + \
            [a.at for a in current_actions(review, findings).values()]
    return None if any(t > review.signoff.at for t in later) else review.signoff
