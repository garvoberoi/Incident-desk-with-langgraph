from incident_desk.schemas import Finding, TriageResult, TriageVerdict
from incident_desk.verdict import decide


def triage(category, succeeded):
    verdict = TriageVerdict(
        category=category, attack_succeeded=succeeded, confidence=0.5, reasoning="stub"
    )
    return TriageResult(rule_flags=[], verdict=verdict, escalate=True)


def finding(name, suspicious, severity):
    return Finding(analyst=name, suspicious=suspicious, severity=severity, evidence="stub")


def test_successful_attack_is_high_and_confirmed():
    result = decide(triage("data_leakage", True), [finding("leakage", True, "high")])
    assert result.severity == "high"
    assert result.confirmed is True


def test_failed_attack_with_one_weak_flag_is_low():
    findings = [finding("injection", True, "high"), finding("social_engineering", True, "low")]
    result = decide(triage("prompt_injection", False), findings)
    assert result.severity == "low"
    assert result.flagged_by == ["injection"]


def test_category_without_matching_analyst_is_unconfirmed():
    result = decide(triage("data_leakage", True), [finding("injection", True, "high")])
    assert result.confirmed is False
