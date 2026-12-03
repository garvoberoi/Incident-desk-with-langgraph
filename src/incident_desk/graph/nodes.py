from incident_desk.graph.state import IncidentState
from incident_desk.triage.pipeline import run_triage


def triage_node(state: IncidentState) -> dict:
    return {"triage_result": run_triage(state["transcript"])}


def close_node(state: IncidentState) -> dict:
    return {"status": "closed"}


def escalate_node(state: IncidentState) -> dict:
    # Placeholder: the parallel analysts will replace this later.
    return {"status": "escalated"}


def route_after_triage(state: IncidentState) -> str:
    return "escalate" if state["triage_result"].escalate else "close"