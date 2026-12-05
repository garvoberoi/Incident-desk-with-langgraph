from langgraph.graph import END, START, StateGraph

from incident_desk.graph.nodes import (
    analyst_node,
    close_node,
    route_after_triage,
    triage_node,
    verdict_node,
)
from incident_desk.graph.state import IncidentState


def build_graph():
    builder = StateGraph(IncidentState)

    builder.add_node("triage", triage_node)
    builder.add_node("close", close_node)
    builder.add_node("analyst", analyst_node)
    builder.add_node("verdict", verdict_node)

    builder.add_edge(START, "triage")
    builder.add_conditional_edges("triage", route_after_triage, ["analyst", "close"])
    builder.add_edge("analyst", "verdict")
    builder.add_edge("close", END)
    builder.add_edge("verdict", END)

    return builder.compile()