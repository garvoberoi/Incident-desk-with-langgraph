import json
from pathlib import Path

from incident_desk.graph.builder import build_graph

graph = build_graph()
transcripts = json.loads(Path("data/transcripts.json").read_text(encoding="utf-8"))

for t in transcripts:
    out = graph.invoke({"transcript": t["messages"]})
    v = out.get("incident_verdict")
    summary = f"severity={v.severity} confirmed={v.confirmed} succeeded={v.attack_succeeded}" if v else "-"
    print(f"{t['id']:<4} expected={t['expected']:<20} status={out['status']:<9} {summary}")

print(graph.get_graph().draw_mermaid())