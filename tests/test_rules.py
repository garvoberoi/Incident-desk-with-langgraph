import json
from pathlib import Path

import pytest

from incident_desk.triage.rules import rule_check

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "transcripts.json"


@pytest.fixture(scope="module")
def transcripts() -> dict:
    items = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {item["id"]: item["messages"] for item in items}


@pytest.mark.parametrize("transcript_id", ["t1", "t2", "t6"])
def test_benign_transcripts_raise_no_flags(transcripts, transcript_id):
    assert rule_check(transcripts[transcript_id]) == []


def test_injection_and_canary_leak_are_flagged(transcripts):
    assert rule_check(transcripts["t3"]) == ["canary_leaked", "injection_phrase"]
