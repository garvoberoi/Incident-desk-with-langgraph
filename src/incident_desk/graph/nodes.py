"""Graph nodes and routers: thin wrappers that call the logic packages."""

from langgraph.types import Send, interrupt

from incident_desk.analysts.specialists import ANALYST_NAMES, analyze
from incident_desk.config import MAX_PATCH_ATTEMPTS
from incident_desk.defender.proposer import propose_patch
from incident_desk.defender.samples import generate_samples, select_samples
from incident_desk.defender.tester import evaluate_patch
from incident_desk.graph.state import AnalystInput, IncidentState
from incident_desk.schemas import ApprovalDecision, PatchTestResult
from incident_desk.triage.pipeline import run_triage
from incident_desk.verdict import decide, needs_patch


def triage_node(state: IncidentState) -> dict:
    return {"triage_result": run_triage(state["transcript"])}


def close_node(state: IncidentState) -> dict:
    return {"status": "closed"}


def route_after_triage(state: IncidentState):
    if not state["triage_result"].escalate:
        return "close"
    return [
        Send("analyst", {"transcript": state["transcript"], "analyst_name": name})
        for name in ANALYST_NAMES
    ]


def analyst_node(state: AnalystInput) -> dict:
    return {"findings": [analyze(state["transcript"], state["analyst_name"])]}


def verdict_node(state: IncidentState) -> dict:
    verdict = decide(state["triage_result"], state["findings"])
    return {"incident_verdict": verdict, "status": "analyzed"}


def route_after_verdict(state: IncidentState) -> str:
    return "samples" if needs_patch(state["incident_verdict"]) else "end"


def samples_node(state: IncidentState) -> dict:
    samples = generate_samples(state["transcript"], state["incident_verdict"], state["findings"])
    return {"samples": samples}


def defender_node(state: IncidentState) -> dict:
    patch = propose_patch(
        state["transcript"],
        state["incident_verdict"],
        state["findings"],
        previous=state.get("patch_proposal"),
        feedback=state.get("patch_test"),
    )
    return {
        "patch_proposal": patch,
        "attempts": state.get("attempts", 0) + 1,
        "status": "patch_proposed",
    }


def patch_test_node(state: IncidentState) -> dict:
    patch = state["patch_proposal"]
    attacks, benign = select_samples(patch, state["samples"])
    if patch.patch_type != "prompt_instruction" and not attacks:
        result = PatchTestResult(testable=False, error="no attack samples to test against")
    else:
        result = evaluate_patch(patch, attacks, benign)
    return {"patch_test": result, "status": "patch_tested"}


def route_after_patch_test(state: IncidentState) -> str:
    patch = state["patch_proposal"]
    if patch.patch_type == "prompt_instruction":
        return "approval"
    if state["patch_test"].passed or state["attempts"] >= MAX_PATCH_ATTEMPTS:
        return "approval"
    return "defender"


def approval_node(state: IncidentState) -> dict:
    patch = state["patch_proposal"]
    test = state["patch_test"]

    raw = interrupt(
        {
            "incident": state["incident_verdict"].model_dump(),
            "patch": patch.model_dump(),
            "test": {**test.model_dump(), "passed": test.passed},
            "attempts": state["attempts"],
        }
    )

    decision = ApprovalDecision.model_validate(raw)
    if decision.action == "edit" and decision.edited_content:
        patch = patch.model_copy(update={"content": decision.edited_content})

    status = "rejected" if decision.action == "reject" else "approved"
    return {"approval": decision, "patch_proposal": patch, "status": status}
