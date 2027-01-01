"""The grader and results table, driven by the fake model. Needs Docker."""

import json

import pytest

from bugprover import evaluate as ev
from bugprover import sandbox
from bugprover.models import FakeModel, Reply, ToolCall

GOOD_TEST = "from app import VALUE\ndef test(): assert VALUE == 2"
WRONG_TEST = "from app import VALUE\ndef test(): assert VALUE == 3"
TYPO_TEST = "def test(): assert VALUE == 2"


@pytest.fixture
def root(tmp_path):
    """One real bug and one invalid report. The code they see is the same."""
    for case, verdict in [("case-1", "PROVEN_BUG"), ("case-2", "NOT_A_BUG")]:
        (tmp_path / "cases" / case / "repo").mkdir(parents=True)
        (tmp_path / "cases" / case / "repo" / "app.py").write_text("VALUE = 1\n")
        (tmp_path / "cases" / case / "report.md").write_text("VALUE is wrong")
        (tmp_path / "grading" / case).mkdir(parents=True)
        (tmp_path / "grading" / case / "answer.json").write_text(json.dumps({"expected_verdict": verdict}))
    (tmp_path / "grading" / "case-1" / "fixed").mkdir()
    (tmp_path / "grading" / "case-1" / "fixed" / "app.py").write_text("VALUE = 2\n")
    return tmp_path


def proof(code):
    return [Reply("TOOL_CALLS", tool_calls=[
        ToolCall("write_test", {"code": code}),
        ToolCall("submit_verdict", {"verdict": "PROVEN_BUG", "explanation": "Because.", "test_id": "test_1"}),
    ])]


def verdict(name):
    return [Reply("TOOL_CALLS", tool_calls=[ToolCall("submit_verdict", {"verdict": name, "explanation": "Because."})])]


FAILURE = [Reply("CUT_OFF")]


def run(root, cases, *replies, repeats=1):
    model = FakeModel([reply for group in replies for reply in group])
    rows = ev.evaluate(cases, model, repeats, root / "results.json", root, root / "runs")
    assert json.loads((root / "results.json").read_text())["rows"] == rows
    assert model.replies == []
    return rows


@pytest.mark.parametrize("case, replies, outcome", [
    ("case-1", proof(GOOD_TEST), "caught"),
    ("case-1", proof(WRONG_TEST), "wrong proof"),
    ("case-1", proof(TYPO_TEST), "wrong proof"),
    ("case-1", verdict("NOT_A_BUG"), "missed"),
    ("case-1", verdict("CANT_TELL"), "no answer"),
    ("case-1", FAILURE, "failed run"),
    ("case-2", proof(GOOD_TEST), "false alarm"),
    ("case-2", verdict("NOT_A_BUG"), "correct"),
    ("case-2", verdict("CANT_TELL"), "no answer"),
    ("case-2", FAILURE, "failed run"),
])
def test_every_cell_of_the_grading_table(root, case, replies, outcome):
    assert [row["outcome"] for row in run(root, [case], replies)] == [outcome]


def test_table_counts_failed_and_repeated_runs(root):
    rows = run(
        root, ["case-1", "case-2"],
        proof(GOOD_TEST), proof(GOOD_TEST),
        FAILURE, verdict("NOT_A_BUG"),
        proof(TYPO_TEST), verdict("NOT_A_BUG"),
        repeats=3,
    )
    text = ev.table(rows)
    assert "| case-1 | real | caught, failed run, wrong proof |" in text
    assert "| case-2 | invalid | false alarm, correct, correct |" in text
    # One of three runs is not enough for a case to count. Failed runs stay in the totals.
    assert "Bugs caught: 0 of 1 cases, 1 of 3 runs" in text
    assert "False alarms: 0 of 1 cases, 1 of 3 runs" in text
    assert "AssertionError (2), NameError (1)" in text
    assert "CUT_OFF (1)" in text


def test_two_of_three_runs_count(root):
    rows = run(root, ["case-1"], proof(GOOD_TEST), FAILURE, proof(GOOD_TEST), repeats=3)
    assert "Bugs caught: 1 of 1 cases, 2 of 3 runs" in ev.table(rows)


def test_continues_after_a_grading_error_without_a_second_try(root, monkeypatch):
    real = sandbox.run_tests

    def broken_while_grading(code, test, **options):
        if "grading" in str(code):
            raise RuntimeError("Docker stopped")
        return real(code, test, **options)

    monkeypatch.setattr(sandbox, "run_tests", broken_while_grading)
    with pytest.raises(RuntimeError):
        run(root, ["case-1", "case-2"], proof(GOOD_TEST))
    monkeypatch.undo()
    rows = run(root, ["case-1", "case-2"], verdict("NOT_A_BUG"))  # Only case-2 is left to run.
    assert [row["outcome"] for row in rows] == ["caught", "correct"]


def test_refuses_to_mix_different_settings(root):
    run(root, ["case-2"], verdict("NOT_A_BUG"))
    with pytest.raises(ValueError, match="other settings"):
        run(root, ["case-2"], repeats=3)
