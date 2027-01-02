"""The quote checks. Nothing here needs Docker."""

import pytest

from bugprover.evidence import EvidenceTools
from bugprover.tools import BadCall, ToolError, Tools

README = "# App\n\nThe value is\n    always 1.\nIt never changes.\n"
GOOD = {"file": "README.md", "start_line": 5, "end_line": 5, "quote": "It never changes.", "supports": "It is fixed."}


@pytest.fixture
def tools(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "README.md").write_text(README)
    (tmp_path / "report.md").write_text("It never changes.\n" * 5)
    (repo / "link.md").symlink_to(tmp_path / "report.md")
    return EvidenceTools(repo, tmp_path / "agent-tests")


def submit(tools, *evidence, verdict="NOT_A_BUG"):
    arguments = {"verdict": verdict, "explanation": "Because.", "evidence": list(evidence)}
    return tools.call("submit_verdict", arguments)


def test_real_quotes_are_accepted(tools):
    wrapped = {**GOOD, "file": "./README.md", "start_line": 3, "end_line": 4, "quote": "The value is always 1."}
    assert submit(tools, GOOD, wrapped) == "Accepted."
    assert tools.verdict["evidence"] == [GOOD, {**wrapped, "file": "README.md"}]


@pytest.mark.parametrize("change, message", [
    ({"quote": "It always changes."}, "quote is not on lines 5 to 5.*\n5: It never changes."),
    ({"quote": "it never changes."}, "quote is not on"),
    ({"start_line": 1, "end_line": 4}, "quote is not on"),
    ({"start_line": 9, "end_line": 9}, "has 5 lines"),
    ({"start_line": 5, "end_line": 4}, "has 5 lines"),
    ({"file": "missing.md"}, "was not found"),
    ({"file": "."}, "not a file"),
    ({"file": "../report.md"}, "outside the repo"),
    ({"file": "link.md"}, "outside the repo"),
])
def test_wrong_evidence_is_sent_back(tools, change, message):
    with pytest.raises(ToolError, match=f"(?s)evidence item 2.*{message}"):
        submit(tools, GOOD, {**GOOD, **change})
    assert tools.verdict is None
    assert submit(tools, GOOD) == "Accepted."  # The model can fix it.


@pytest.mark.parametrize("item, message", [
    ("It never changes.", "must be an object"),
    ({"file": "README.md", "quote": "It never changes."}, "missing: start_line"),
    ({**GOOD, "start_line": "5"}, "must be of type integer"),
    ({**GOOD, "quote": " "}, "quote is empty"),
    ({**GOOD, "supports": ""}, "supports is empty"),
])
def test_badly_formed_evidence(tools, item, message):
    with pytest.raises(BadCall, match=message):
        submit(tools, item)


@pytest.mark.parametrize("verdict", ["PROVEN_BUG", "NOT_A_BUG"])
def test_evidence_is_required(tools, verdict):
    for extra in ({}, {"evidence": []}):
        with pytest.raises(ToolError, match="needs evidence"):
            tools.call("submit_verdict", {"verdict": verdict, "explanation": "x", "test_id": "test_1", **extra})


def test_evidence_does_not_replace_the_failing_test(tools):
    with pytest.raises(ToolError, match="needs test_id"):
        submit(tools, GOOD, verdict="PROVEN_BUG")


def test_cant_tell_needs_no_evidence(tools):
    tools.call("submit_verdict", {"verdict": "CANT_TELL", "explanation": "Nothing says."})
    assert tools.verdict["verdict"] == "CANT_TELL"


def test_evidence_is_the_only_difference_between_the_variants():
    a, b = Tools.descriptions, EvidenceTools.descriptions
    assert a[:-1] == b[:-1]
    assert set(b[-1]["parameters"]["properties"]) - set(a[-1]["parameters"]["properties"]) == {"evidence"}
    assert {**b[-1], "parameters": None} == {**a[-1], "parameters": None}
