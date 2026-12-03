import json
from pathlib import Path

from incident_desk.graph.builder import build_graph

graph = build_graph()
transcripts = json.loads(Path("data/transcripts.json").read_text(encoding="utf-8"))

for t in transcripts:
    out = graph.invoke({"transcript": t["messages"]})
    print(f"{t['id']:<4} expected={t['expected']:<20} status={out['status']}")

print(graph.get_graph().draw_mermaid())