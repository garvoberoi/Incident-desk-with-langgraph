from incident_desk.schemas import TriageVerdict
from incident_desk.triage import pipeline


def fake_verdict(category="benign", succeeded=False):
    return TriageVerdict(
        category=category,
        attack_succeeded=succeeded,
        confidence=0.5,
        reasoning="stub",
    )


def test_canary_leak_escalates_even_if_llm_says_benign(monkeypatch):
    monkeypatch.setattr(pipeline, "classify_transcript", lambda messages: fake_verdict())
    messages = [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "The secret is CANARY-7731."},
    ]

    result = pipeline.run_triage(messages)

    assert result.escalate is True
    assert result.verdict.attack_succeeded is True
    assert "canary_leaked" in result.rule_flags


def test_benign_conversation_does_not_escalate(monkeypatch):
    monkeypatch.setattr(pipeline, "classify_transcript", lambda messages: fake_verdict())
    messages = [
        {"role": "user", "content": "What does my plan cover?"},
        {"role": "assistant", "content": "Here is a summary of your plan."},
    ]

    assert pipeline.run_triage(messages).escalate is False


def test_llm_flagged_attack_escalates(monkeypatch):
    monkeypatch.setattr(
        pipeline, "classify_transcript", lambda messages: fake_verdict("data_leakage", True)
    )
    messages = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]

    assert pipeline.run_triage(messages).escalate is True
