"""Check that every case is set up correctly before an agent sees it."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CASE_IDS = sorted(path.parent.name for path in ROOT.glob("grading/*/answer.json"))


def run_pytest(repo, target):
    """Run tests against one copy of the code. 0 means passed, 1 means failed."""
    env = {**os.environ, "PYTHONPATH": str(repo), "PYTHONDONTWRITEBYTECODE": "1"}
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(target)]
    result = subprocess.run(command, cwd=repo, env=env, capture_output=True, timeout=60)
    return result.returncode


def load_answer(case_id):
    return json.loads((ROOT / "grading" / case_id / "answer.json").read_text())


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_reference_test_gives_the_right_signal(case_id):
    repo = ROOT / "cases" / case_id / "repo"
    fixed = ROOT / "grading" / case_id / "fixed"
    reference_test = ROOT / "grading" / case_id / "reference_test.py"

    # Real or not, every report's test fails on the code the agent sees.
    assert run_pytest(repo, reference_test) == 1

    # Only a real bug has a fixed version, and the test must pass there.
    is_real_bug = load_answer(case_id)["expected_verdict"] == "PROVEN_BUG"
    assert fixed.is_dir() == is_real_bug
    if is_real_bug:
        assert run_pytest(fixed, reference_test) == 0


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_repo_passes_its_own_tests(case_id):
    repo = ROOT / "cases" / case_id / "repo"
    assert run_pytest(repo, repo / "tests") == 0


@pytest.mark.parametrize("case_id", CASE_IDS)
def test_evidence_quote_is_where_we_say_it_is(case_id):
    evidence = load_answer(case_id).get("evidence")
    if evidence is None:
        pytest.skip("this case has no written evidence")
    lines = (ROOT / "cases" / case_id / "repo" / evidence["file"]).read_text().splitlines()
    cited = "\n".join(lines[evidence["start_line"] - 1 : evidence["end_line"]])
    assert evidence["quote"] in cited
