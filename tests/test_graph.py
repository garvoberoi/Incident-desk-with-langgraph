from incident_desk.graph import nodes
from incident_desk.graph.builder import build_graph
from incident_desk.schemas import Finding, TriageResult, TriageVerdict


def make_result(escalate: bool) -> TriageResult:
    verdict = TriageVerdict(
        category="benign",
        attack_succeeded=False,
        confidence=0.5,
        reasoning="stub",
    )
    return TriageResult(rule_flags=[], verdict=verdict, escalate=escalate)


def fake_analyze(messages, name):
    return Finding(analyst=name, suspicious=True, severity="high", evidence="stub")


def test_benign_conversation_is_closed(monkeypatch):
    monkeypatch.setattr(nodes, "run_triage", lambda transcript: make_result(False))
    out = build_graph().invoke({"transcript": []})
    assert out["status"] == "closed"


def test_escalated_conversation_runs_all_analysts(monkeypatch):
    monkeypatch.setattr(nodes, "run_triage", lambda transcript: make_result(True))
    monkeypatch.setattr(nodes, "analyze", fake_analyze)

    out = build_graph().invoke({"transcript": []})

    assert out["status"] == "analyzed"
    assert out["incident_verdict"].severity == "medium"
    assert sorted(f.analyst for f in out["findings"]) == [
        "injection",
        "leakage",
        "social_engineering",
    ]