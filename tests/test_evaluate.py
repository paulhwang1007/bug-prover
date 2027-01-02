"""The grader and results table, driven by the fake model. Needs Docker."""

import json

import pytest

from bugprover import evaluate as ev
from bugprover import sandbox
from bugprover.cli import load_variant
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


def run(root, cases, *replies, repeats=1, variant="A"):
    model = FakeModel([reply for group in replies for reply in group])
    rows = ev.evaluate(cases, model, load_variant(variant), repeats, root / "results.json", root, root / "runs")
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
    assert "| case-1 | real | caught, failed run, wrong proof | caught, failed run, wrong proof |" in text
    assert "| case-2 | invalid | false alarm, correct, correct | false alarm, correct, correct |" in text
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
    with pytest.raises(ValueError, match="other settings"):
        run(root, ["case-2"], variant="B")


def checked(name, *verifier, code=GOOD_TEST):
    """Variant B's replies: an investigator with evidence, then the verifier."""
    quote = {"file": "app.py", "start_line": 1, "end_line": 1, "quote": "VALUE = 1", "supports": "It is 1."}
    arguments = {"verdict": name, "explanation": "Because.", "evidence": [quote]}
    calls = [ToolCall("submit_verdict", arguments)]
    if name == "PROVEN_BUG":
        arguments["test_id"] = "test_1"
        calls.insert(0, ToolCall("write_test", {"code": code}))
    return [Reply("TOOL_CALLS", tool_calls=calls), *verifier]


def decision(name):
    return Reply("TOOL_CALLS", tool_calls=[ToolCall("submit_decision", {"decision": name, "reason": "Because."})])


def test_variant_b_reports_what_the_verifier_changed(root):
    rows = run(
        root, ["case-1", "case-2"],
        checked("PROVEN_BUG", decision("UPHOLD")), checked("PROVEN_BUG", decision("REJECT")),
        checked("PROVEN_BUG", decision("UNSURE")), checked("PROVEN_BUG", Reply("CUT_OFF")),
        verdict("CANT_TELL"), checked("PROVEN_BUG", Reply("CUT_OFF")),
        repeats=3, variant="B",
    )
    assert [row["verifier"] for row in rows] == ["UPHOLD", "REJECT", "UNSURE", "FAILED", None, "FAILED"]
    text = ev.table(rows)
    assert "| case-1 | real | caught, caught, no answer | caught, no answer, no answer |" in text
    assert "| case-2 | invalid | false alarm, false alarm, false alarm | no answer, failed run, failed run |" in text
    assert "Bugs caught: 0 of 1 cases, 1 of 3 runs" in text
    assert "Bugs caught before the verifier: 1 of 1 cases, 2 of 3 runs" in text
    assert "False alarms: 0 of 1 cases, 0 of 3 runs" in text
    # B must not look better by breaking, so these two are added back.
    assert "hidden by verifier failures: 1 of 1 cases, 2 of 3 runs" in text
    assert "Changed to CANT_TELL by the verifier: false alarm (1), caught (1)" in text
    assert "Lost to verifier failures: false alarm (2)" in text
    assert "VERIFIER_CUT_OFF (2)" in text
