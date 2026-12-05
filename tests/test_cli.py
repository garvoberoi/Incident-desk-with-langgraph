from incident_desk.cli import build_parser


def test_run_command_parses_the_incident_id():
    args = build_parser().parse_args(["run", "t3"])
    assert args.command == "run"
    assert args.incident_id == "t3"


def test_approve_and_reject_set_the_action():
    parser = build_parser()
    assert parser.parse_args(["approve", "t3"]).action == "approve"
    assert parser.parse_args(["reject", "t3"]).action == "reject"


def test_edit_takes_the_replacement_content():
    args = build_parser().parse_args(["edit", "t3", "(?i)new rule"])
    assert args.content == "(?i)new rule"
