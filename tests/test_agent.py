"""The loop, driven by the fake model. Only the PROVEN_BUG checks need Docker."""

import json

import pytest

from bugprover import agent, cli, sandbox
from bugprover.models import FakeModel, Reply, ToolCall
from bugprover.sandbox import TestRun
from bugprover.tools import Tools, error_types

FAILING = "from app import VALUE\ndef test(): assert VALUE == 2"


@pytest.fixture
def case(tmp_path):
    repo = tmp_path / "case-1" / "repo"
    repo.mkdir(parents=True)
    (repo / "app.py").write_text("VALUE = 1\n")
    (repo.parent / "report.md").write_text("VALUE is wrong")
    return repo.parent


@pytest.fixture
def investigate(case, tmp_path):
    def run(*replies, max_calls=30, **options):
        model = FakeModel(replies, **options)
        tools = Tools(case / "repo", tmp_path / "agent-tests")
        return agent.investigate("Instructions", "VALUE is wrong", tools, model, max_calls), model

    return run


def calls(*pairs, **options):
    return Reply("TOOL_CALLS", tool_calls=[ToolCall(*pair) for pair in pairs], **options)


def verdict(name, **arguments):
    return calls(("submit_verdict", {"verdict": name, "explanation": "Because.", **arguments}))


def results(run):
    return [result for entry in run.conversation if entry["role"] == "tool" for result in entry["results"]]


def test_real_failure_is_accepted(investigate):
    run, model = investigate(
        calls(("list_files", {}), ("write_test", {"code": FAILING})),
        calls(("run_tests", {"test_id": "test_1"})),
        verdict("PROVEN_BUG", test_id="test_1"),
    )
    assert run.failure is None
    assert run.verdict["verdict"] == "PROVEN_BUG"
    assert run.verdict["test_code"] == FAILING
    assert [test["status"] for test in run.verdict["test_runs"]] == ["FAILED", "FAILED"]
    assert run.verdict["error_types"] == ["AssertionError"]

    # Both results went back together, and the conversation only ever grew.
    assert [result["name"] for result in model.seen[1][-1]["results"]] == ["list_files", "write_test"]
    for earlier, later in zip(model.seen, model.seen[1:]):
        assert later[: len(earlier)] == earlier


@pytest.mark.parametrize(
    "code, message",
    [("from app import VALUE\ndef test(): assert VALUE == 1", "PASSED"), ("import missing", "BROKEN")],
)
def test_false_claim_of_failure_is_rejected(investigate, code, message):
    run, _ = investigate(
        calls(("write_test", {"code": code})),
        verdict("PROVEN_BUG", test_id="test_1"),
        verdict("NOT_A_BUG"),
    )
    assert message in results(run)[1]["content"]
    assert run.verdict["verdict"] == "NOT_A_BUG"


def test_unstable_test_is_rejected(investigate, monkeypatch):
    statuses = iter(["FAILED", "PASSED"])
    monkeypatch.setattr(sandbox, "run_tests", lambda *_: TestRun(next(statuses), ""))
    run, _ = investigate(
        calls(("write_test", {"code": FAILING})), verdict("PROVEN_BUG", test_id="test_1"), verdict("CANT_TELL")
    )
    assert "FAILED, then PASSED" in results(run)[1]["content"]
    assert run.verdict["verdict"] == "CANT_TELL"


@pytest.mark.parametrize(
    "arguments, message, bad_calls",
    [
        ({"verdict": "PROVEN_BUG", "explanation": "x"}, "needs test_id", 0),
        ({"verdict": "PROVEN_BUG", "explanation": "x", "test_id": "test_9"}, "Unknown test ID", 0),
        ({"verdict": "NOT_A_BUG", "explanation": " "}, "explanation is empty", 0),
        ({"verdict": "NOT_A_BUG"}, "missing: explanation", 1),
        ({"verdict": "MAYBE", "explanation": "x"}, "Unknown verdict", 1),
        ("NOT_A_BUG", "must be an object", 1),
    ],
)
def test_incomplete_verdict_is_sent_back(investigate, arguments, message, bad_calls):
    run, _ = investigate(calls(("submit_verdict", arguments)), verdict("NOT_A_BUG"))
    assert message in results(run)[0]["content"]
    assert run.bad_tool_calls == bad_calls
    assert run.verdict["verdict"] == "NOT_A_BUG"


def test_tool_mistakes_go_back_to_the_model(investigate):
    run, _ = investigate(
        calls(("no_such_tool", {}), ("read_file", None), ("read_file", {"path": "missing.py"})),
        verdict("CANT_TELL"),
    )
    assert [result["error"] for result in results(run)[:3]] == ["BadCall", "BadCall", "ToolError"]
    assert run.bad_tool_calls == 2
    assert run.verdict["verdict"] == "CANT_TELL"


def test_only_the_first_verdict_counts(investigate):
    both = calls(*[("submit_verdict", {"verdict": v, "explanation": "x"}) for v in ("CANT_TELL", "NOT_A_BUG")])
    run, _ = investigate(both)
    assert run.verdict["verdict"] == "CANT_TELL"


def test_asks_once_for_a_missing_verdict(investigate):
    run, model = investigate(Reply("DONE", "It looks fine."), verdict("NOT_A_BUG"))
    assert model.seen[1][-1] == {"role": "user", "content": Tools.reminder}
    assert run.verdict["verdict"] == "NOT_A_BUG"


def test_second_stop_without_a_verdict_fails(investigate):
    run, _ = investigate(Reply("DONE"), Reply("DONE"))
    assert run.failure.startswith("NO_VERDICT") and run.verdict is None


@pytest.mark.parametrize("stop_reason", ["CUT_OFF", "REFUSED", "ERROR", "SOMETHING_NEW"])
def test_other_stop_reasons_fail_without_running_tools(investigate, stop_reason):
    reply = verdict("NOT_A_BUG")
    reply.stop_reason = stop_reason
    run, _ = investigate(reply)
    assert run.failure == stop_reason
    assert run.verdict is None and results(run) == []


def test_call_limit(investigate):
    run, model = investigate(*[calls(("list_files", {})) for _ in range(5)], max_calls=3)
    assert run.failure.startswith("CALL_LIMIT")
    assert len(model.seen) == 3


def test_stops_before_the_context_is_full(investigate):
    reply = calls(("list_files", {}), input_tokens=8500, output_tokens=600)
    run, model = investigate(reply, context_length=10_000, max_output=1000)
    assert run.failure.startswith("CONTEXT_FULL")
    assert len(model.seen) == 1


def test_docker_failure_stops_the_run(investigate, monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "unix:///does-not-exist.sock")
    run, _ = investigate(calls(("write_test", {"code": FAILING})), calls(("run_tests", {"test_id": "test_1"})))
    assert run.failure.startswith("SYSTEM_ERROR: Docker could not")
    assert "RuntimeError" in run.traceback and len(run.model_calls) == 2


def test_variant_a_is_unchanged():
    """Its recorded results in DESIGN section 3 are only valid for this exact version."""
    assert cli.load_variant("A").prompt_version == "0b65b9fee244"


def test_error_types():
    output = (
        "t.py:2: in test_a\n    f()\nE   NameError: name 'f' is not defined\n"
        "t.py:4: in test_b\n    assert x == 1\nE   assert 2 == 1\nE    +  where 2 = x\n"
        "t.py:6: in test_c\n    assert x, 'no'\nE   AssertionError: no\nE   assert 0"
    )
    assert error_types(output) == ["NameError", "AssertionError", "AssertionError"]


def test_run_case_hides_answers_and_saves_a_log(case, tmp_path):
    repo = case / "repo"
    for hidden in (".git", "__pycache__"):
        (repo / hidden).mkdir()
        (repo / hidden / "answer.txt").write_text("the fix")
    (repo / "link.txt").symlink_to(tmp_path / "secret.txt")
    (tmp_path / "secret.txt").write_text("hidden")

    def run(folder):
        model = FakeModel([calls(("list_files", {}), input_tokens=10, output_tokens=5), verdict("NOT_A_BUG")])
        result, path = cli.run_case(case / "report.md", repo, model, cli.load_variant("A"), runs=tmp_path / folder)
        return result, json.loads(path.read_text())

    result, log = run("runs")
    assert results(result)[0]["content"] == "app.py"
    assert log["case"] == "case-1" and log["verdict"]["verdict"] == "NOT_A_BUG"
    assert (log["input_tokens"], log["output_tokens"], log["cost_usd"]) == (10, 5, 0)
    assert log["model"] == {"provider": "fake"} and len(log["model_calls"]) == 2
    assert log["conversation"] == result.conversation
    assert log["variant"] == "A" and log["verifier"] is None and log["proposed_verdict"] == log["verdict"]

    # The case version changes when the case does, and only then.
    assert run("runs")[1]["case_version"] == log["case_version"]
    (repo / "app.py").write_text("VALUE = 2\n")
    assert run("runs")[1]["case_version"] != log["case_version"]
