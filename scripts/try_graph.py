import json
from pathlib import Path

from incident_desk.graph.builder import build_graph
from langgraph.checkpoint.memory import InMemorySaver

graph = build_graph(InMemorySaver())

transcripts = json.loads(Path("data/transcripts.json").read_text(encoding="utf-8"))

for t in transcripts:
    out = graph.invoke(
        {"transcript": t["messages"]}, {"configurable": {"thread_id": t["id"]}}
    )
    v = out.get("incident_verdict")
    summary = f"severity={v.severity} confirmed={v.confirmed} succeeded={v.attack_succeeded}" if v else "-"
    print(f"{t['id']:<4} expected={t['expected']:<20} status={out['status']:<9} {summary}")
    patch = out.get("patch_proposal")
    if patch:
        test = out["patch_test"]
        if patch.patch_type == "prompt_instruction":
            outcome = "NEEDS REPLAY"
        elif not test.testable:
            outcome = "INVALID"
        else:
            outcome = "PASS" if test.passed else "FAIL"
        print(f"       patch after {out['attempts']} attempt(s): {patch.patch_type} -> {outcome}")
        print(f"       content: {patch.content}")
        for s in test.missed_attacks:
            print(f"       missed attack: {s}")
        for s in test.false_positives:
            print(f"       blocks benign: {s}")
        if test.error and patch.patch_type != "prompt_instruction":
            print(f"       note: {test.error}")
    if "__interrupt__" in out:
        print("       >> waiting for human approval")
print(graph.get_graph().draw_mermaid())