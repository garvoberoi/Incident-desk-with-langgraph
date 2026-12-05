"""Command-line interface: run an incident, then approve, reject or edit its patch."""

import argparse
import json
import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from incident_desk.config import DATA_PATH, DB_PATH
from incident_desk.graph.builder import build_graph


def _open_graph():
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    return build_graph(SqliteSaver(connection))


def _thread(incident_id: str) -> dict:
    return {"configurable": {"thread_id": incident_id}}


def _load_transcript(incident_id: str) -> list[dict]:
    transcripts = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    for transcript in transcripts:
        if transcript["id"] == incident_id:
            return transcript["messages"]
    raise SystemExit(f"Unknown incident id: {incident_id}")


def _print_result(result: dict) -> None:
    interrupts = result.get("__interrupt__")
    if interrupts:
        print("WAITING FOR APPROVAL")
        print(json.dumps(interrupts[0].value, indent=2))
    else:
        print(f"status: {result.get('status')}")


def _run(args: argparse.Namespace) -> None:
    graph = _open_graph()
    messages = _load_transcript(args.incident_id)
    _print_result(graph.invoke({"transcript": messages}, _thread(args.incident_id)))


def _decide(args: argparse.Namespace) -> None:
    graph = _open_graph()
    decision = {"action": args.action}
    _print_result(graph.invoke(Command(resume=decision), _thread(args.incident_id)))


def _edit(args: argparse.Namespace) -> None:
    graph = _open_graph()
    decision = {"action": "edit", "edited_content": args.content}
    _print_result(graph.invoke(Command(resume=decision), _thread(args.incident_id)))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="incident-desk",
        description="Triage LLM-app conversations, propose patches, and ask a human to decide.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="run a sample incident until it ends or pauses")
    run.add_argument("incident_id", help="sample transcript id, e.g. t3")
    run.set_defaults(handler=_run)

    for action in ("approve", "reject"):
        decide = commands.add_parser(action, help=f"{action} the patch of a paused incident")
        decide.add_argument("incident_id")
        decide.set_defaults(handler=_decide, action=action)

    edit = commands.add_parser("edit", help="replace the proposed patch with your own")
    edit.add_argument("incident_id")
    edit.add_argument("content", help="the replacement patch content")
    edit.set_defaults(handler=_edit)

    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.handler(args)


if __name__ == "__main__":
    main()
