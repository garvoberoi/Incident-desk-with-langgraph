"""Assembles and compiles the LangGraph workflow."""

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from incident_desk.graph.nodes import (
    analyst_node,
    approval_node,
    close_node,
    defender_node,
    patch_test_node,
    route_after_patch_test,
    route_after_triage,
    route_after_verdict,
    samples_node,
    triage_node,
    verdict_node,
)
from incident_desk.graph.state import IncidentState

llm_retry = RetryPolicy(max_attempts=3)


def build_graph(checkpointer=None):
    builder = StateGraph(IncidentState)

    builder.add_node("triage", triage_node, retry_policy=llm_retry)
    builder.add_node("analyst", analyst_node, retry_policy=llm_retry)
    builder.add_node("samples", samples_node, retry_policy=llm_retry)
    builder.add_node("defender", defender_node, retry_policy=llm_retry)
    builder.add_node("close", close_node)
    builder.add_node("verdict", verdict_node)
    builder.add_node("patch_test", patch_test_node)
    builder.add_node("approval", approval_node)

    builder.add_edge(START, "triage")
    builder.add_conditional_edges("triage", route_after_triage, ["analyst", "close"])
    builder.add_edge("analyst", "verdict")
    builder.add_edge("close", END)
    builder.add_conditional_edges(
        "verdict", route_after_verdict, {"samples": "samples", "end": END}
    )
    builder.add_edge("samples", "defender")
    builder.add_edge("defender", "patch_test")
    builder.add_conditional_edges(
        "patch_test",
        route_after_patch_test,
        {"defender": "defender", "approval": "approval"},
    )
    builder.add_edge("approval", END)

    return builder.compile(checkpointer=checkpointer)
