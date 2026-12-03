from langgraph.graph import END, START, StateGraph

from incident_desk.graph.nodes import (
    close_node,
    escalate_node,
    route_after_triage,
    triage_node,
)
from incident_desk.graph.state import IncidentState


def build_graph():
    builder = StateGraph(IncidentState)

    builder.add_node("triage", triage_node)
    builder.add_node("close", close_node)
    builder.add_node("escalate", escalate_node)

    builder.add_edge(START, "triage")
    builder.add_conditional_edges(
        "triage",
        route_after_triage,
        {"escalate": "escalate", "close": "close"},
    )
    builder.add_edge("close", END)
    builder.add_edge("escalate", END)

    return builder.compile()