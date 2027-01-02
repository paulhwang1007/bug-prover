"""The verifier: what it sees, what it can do, and what its decision changes."""

import json

import pytest

from bugprover import cli, sandbox
from bugprover.models import FakeModel, Reply, ToolCall
from bugprover.sandbox import TestRun
from bugprover.tools import ToolError
from bugprover.verifier import VerifierTools

EVIDENCE = {"file": "app.py", "start_line": 1, "end_line": 1, "quote": "VALUE = 1", "supports": "It should be 1."}
TEST = "from app import VALUE\ndef test(): assert VALUE == 2"


@pytest.fixture(autouse=True)
def no_docker(monkeypatch):
    monkeypatch.setattr(sandbox, "run_tests", lambda *_: TestRun("FAILED", "E   assert 1 == 2", 1))


@pytest.fixture
def check(tmp_path):
    """Run variant B on a tiny case. Return the run, its log and the model."""
    repo = tmp_path / "case-1" / "repo"
    repo.mkdir(parents=True)
    (repo / "app.py").write_text("VALUE = 1\n")
    (repo.parent / "report.md").write_text("VALUE is wrong")

    def run(*replies):
        model = FakeModel(replies)
        result, path = cli.run_case(repo.parent / "report.md", repo, model, cli.load_variant("B"), tmp_path / "runs")
        return result, json.loads(path.read_text()), model

    return run


def call(name, **arguments):
    return Reply("TOOL_CALLS", "SECRET-THOUGHT", [ToolCall(name, arguments)], input_tokens=10, output_tokens=1)


def proven_bug():
    return [
        call("search_code", text="SECRET-SEARCH"),
        call("write_test", code=TEST),
        call("submit_verdict", verdict="PROVEN_BUG", explanation="SECRET-EXPLANATION", test_id="test_1",
             evidence=[EVIDENCE]),
    ]


def decide(decision):
    return call("submit_decision", decision=decision, reason="Line 1 says so.")


def test_it_sees_the_case_but_not_the_investigators_reasoning(check):
    _, _, model = check(*proven_bug(), call("read_file", path="app.py"), decide("UPHOLD"))
    investigator, verifier = model.seen[2], model.seen[3:]
    assert "SECRET-THOUGHT" in json.dumps(investigator)

    instructions, message = verifier[0]
    assert instructions == {"role": "system", "content": cli.load_variant("B").verifier_instructions}
    for part in ("VALUE is wrong", "PROVEN_BUG", "app.py, lines 1 to 1", "It should be 1.", TEST, "E   assert 1 == 2"):
        assert part in message["content"]
    # Checked on every request, leaving out only the verifier's own replies.
    for conversation in verifier:
        others = [entry for entry in conversation if entry["role"] != "assistant"]
        assert "SECRET" not in json.dumps(others)


def test_the_investigator_is_not_told_about_the_verifier():
    variant = cli.load_variant("B")
    told = (variant.instructions + json.dumps(variant.tools.descriptions)).lower()
    assert "verifier" not in told and "disprove" not in told


def test_uphold_keeps_the_verdict(check):
    run, log, _ = check(*proven_bug(), decide("UPHOLD"))
    assert run.verdict["verdict"] == "PROVEN_BUG" and run.verdict == run.proposed_verdict
    assert log["verifier"]["verdict"] == {"decision": "UPHOLD", "reason": "Line 1 says so."}


@pytest.mark.parametrize("decision", ["REJECT", "UNSURE"])
def test_other_decisions_become_cant_tell(check, decision):
    run, log, _ = check(*proven_bug(), decide(decision))
    assert run.verdict["verdict"] == "CANT_TELL" and "Line 1 says so." in run.verdict["explanation"]
    # Both verdicts and the whole check are in the log, and the totals cover both agents.
    assert log["proposed_verdict"]["verdict"] == "PROVEN_BUG" and log["verdict"]["verdict"] == "CANT_TELL"
    assert log["verifier"]["conversation"] == run.verifier.conversation
    assert log["verifier"]["tools"] == VerifierTools.descriptions
    assert (log["input_tokens"], log["output_tokens"]) == (40, 4)


@pytest.mark.parametrize("replies, failure", [
    ([Reply("CUT_OFF")], "VERIFIER_CUT_OFF"),
    ([Reply("DONE"), Reply("DONE")], "VERIFIER_NO_VERDICT"),
    ([call("list_files")] * 30, "VERIFIER_CALL_LIMIT"),
    ([], "VERIFIER_SYSTEM_ERROR"),
])
def test_a_verifier_failure_fails_the_run(check, replies, failure):
    run, log, _ = check(*proven_bug(), *replies)
    assert run.verdict is None and run.failure.startswith(failure)
    assert log["verdict"] is None and log["proposed_verdict"]["verdict"] == "PROVEN_BUG"


def test_it_asks_for_a_decision_by_the_right_name(check):
    _, _, model = check(*proven_bug(), Reply("DONE"), decide("UPHOLD"))
    assert "submit_decision" in model.seen[-1][-1]["content"]


@pytest.mark.parametrize("reply", [call("submit_verdict", verdict="CANT_TELL", explanation="x"), Reply("CUT_OFF")])
def test_it_is_skipped_when_there_is_nothing_to_check(check, reply):
    run, log, _ = check(reply)  # A second request would fail, since there are no more replies.
    assert run.verifier is None and log["verifier"] is None
    assert (run.failure or run.verdict["verdict"]) in ("CUT_OFF", "CANT_TELL")


@pytest.mark.parametrize("name, arguments, message", [
    ("write_test", {"code": TEST}, "Available tools: list_files, search_code, read_file, submit_decision"),
    ("run_tests", {"test_id": "test_1"}, "Unknown tool"),
    ("submit_verdict", {"verdict": "CANT_TELL", "explanation": "x"}, "Unknown tool"),
    ("submit_decision", {"decision": "MAYBE", "reason": "x"}, "Unknown decision"),
    ("submit_decision", {"decision": "UPHOLD", "reason": " "}, "reason is empty"),
    ("read_file", {"path": "../secret.txt"}, "outside the repo"),
])
def test_its_tools_are_limited(tmp_path, name, arguments, message):
    with pytest.raises(ToolError, match=message):
        VerifierTools(tmp_path).call(name, arguments)
