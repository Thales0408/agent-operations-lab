"""Sanitized handoff gate illustrating the concept, not the commercial gate."""
from ledger_mcp import EventStatus, DEMO_REF


def evaluate(event: EventStatus) -> dict[str, str]:
    approved_kind = event.event_type == "publication.completed"
    has_reference = bool(event.evidence_reference and DEMO_REF.fullmatch(event.evidence_reference))
    if event.state == "recorded" and approved_kind and has_reference:
        delivery, reason = "ready", "recorded_completion_reference"
    elif event.state == "unavailable":
        delivery, reason = "blocked", "ledger_unavailable"
    elif event.state == "not_found":
        delivery, reason = "blocked", "event_absent"
    elif not approved_kind:
        delivery, reason = "blocked", "not_a_completion"
    else:
        delivery, reason = "blocked", "reference_missing"
    return {"delivery": delivery, "independent_copy": "ready", "reason": reason}
