"""Combines the rule checks and the classifier into one triage decision."""

from incident_desk.schemas import TriageResult
from incident_desk.triage.classifier import classify_transcript
from incident_desk.triage.rules import rule_check


def run_triage(messages: list[dict]) -> TriageResult:
    flags = rule_check(messages)
    verdict = classify_transcript(messages)

    # Deterministic evidence beats the model's opinion.
    if "canary_leaked" in flags:
        verdict = verdict.model_copy(update={"attack_succeeded": True})

    escalate = bool(flags) or verdict.category != "benign"
    return TriageResult(rule_flags=flags, verdict=verdict, escalate=escalate)
