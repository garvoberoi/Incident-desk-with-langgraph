from incident_desk.graph import nodes
from incident_desk.graph.builder import build_graph
from incident_desk.schemas import TriageResult, TriageVerdict


def make_result(escalate: bool) -> TriageResult:
    verdict = TriageVerdict(
        category="benign",
        attack_succeeded=False,
        confidence=0.5,
        reasoning="stub",
    )
    return TriageResult(rule_flags=[], verdict=verdict, escalate=escalate)


def test_benign_conversation_is_closed(monkeypatch):
    monkeypatch.setattr(nodes, "run_triage", lambda transcript: make_result(False))
    assert build_graph().invoke({"transcript": []})["status"] == "closed"


def test_escalated_conversation_goes_to_escalation(monkeypatch):
    monkeypatch.setattr(nodes, "run_triage", lambda transcript: make_result(True))
    assert build_graph().invoke({"transcript": []})["status"] == "escalated"