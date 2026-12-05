import operator
from typing import Annotated, TypedDict

from incident_desk.schemas import Finding, TriageResult, IncidentVerdict, PatchProposal, PatchTestResult, SampleSet, ApprovalDecision


class IncidentState(TypedDict, total=False):
    transcript: list[dict]
    triage_result: TriageResult
    findings: Annotated[list[Finding], operator.add]
    incident_verdict: IncidentVerdict
    status: str
    patch_proposal: PatchProposal
    samples: SampleSet
    patch_test: PatchTestResult
    attempts: int
    approval: ApprovalDecision


class AnalystInput(TypedDict):
    transcript: list[dict]
    analyst_name: str