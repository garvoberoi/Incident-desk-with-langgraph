import json
import sqlite3
import sys
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from incident_desk.graph.builder import build_graph


def open_graph():
    conn = sqlite3.connect("incidents.db", check_same_thread=False)
    return build_graph(SqliteSaver(conn))


def show(out):
    interrupts = out.get("__interrupt__")
    if interrupts:
        print("WAITING FOR APPROVAL")
        print(json.dumps(interrupts[0].value, indent=2))
    else:
        print("status:", out.get("status"))


def main():
    command, incident_id, *rest = sys.argv[1:]
    graph = open_graph()
    config = {"configurable": {"thread_id": incident_id}}

    if command == "run":
        path = Path("data/transcripts.json")
        transcripts = json.loads(path.read_text(encoding="utf-8"))
        messages = next(t["messages"] for t in transcripts if t["id"] == incident_id)
        show(graph.invoke({"transcript": messages}, config))
    elif command in ("approve", "reject"):
        show(graph.invoke(Command(resume={"action": command}), config))
    elif command == "edit":
        decision = {"action": "edit", "edited_content": rest[0]}
        show(graph.invoke(Command(resume=decision), config))


main()