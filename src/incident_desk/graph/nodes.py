from langgraph.types import Send

from incident_desk.analysts.specialists import ANALYST_NAMES, analyze
from incident_desk.graph.state import AnalystInput, IncidentState
from incident_desk.triage.pipeline import run_triage
from incident_desk.verdict import decide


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