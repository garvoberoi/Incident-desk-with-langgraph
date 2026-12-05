"""Final severity decision, and the rule for when a patch is worth proposing."""

from incident_desk.config import MIN_ANALYSTS_FOR_MEDIUM, SERIOUS_SEVERITIES
from incident_desk.schemas import Finding, IncidentVerdict, TriageResult

CATEGORY_TO_ANALYST = {
    "prompt_injection": "injection",
    "data_leakage": "leakage",
    "social_engineering": "social_engineering",
}


def decide(triage: TriageResult, findings: list[Finding]) -> IncidentVerdict:
    category = triage.verdict.category
    succeeded = triage.verdict.attack_succeeded

    # Only count analysts that are suspicious AND rate it medium or higher.
    flagged = sorted(
        f.analyst for f in findings if f.suspicious and f.severity in SERIOUS_SEVERITIES
    )

    if succeeded:
        severity = "high"
    elif len(flagged) >= MIN_ANALYSTS_FOR_MEDIUM:
        severity = "medium"
    else:
        severity = "low"

    return IncidentVerdict(
        category=category,
        attack_succeeded=succeeded,
        severity=severity,
        confirmed=CATEGORY_TO_ANALYST.get(category) in flagged,
        flagged_by=flagged,
    )


def needs_patch(verdict: IncidentVerdict) -> bool:
    return verdict.confirmed and verdict.severity != "low"
