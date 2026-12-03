from typing import TypedDict

from incident_desk.schemas import TriageResult


class IncidentState(TypedDict, total=False):
    transcript: list[dict]
    triage_result: TriageResult
    status: str