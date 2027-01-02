"""Check one bug report: python3 -m bugprover.cli REPORT REPO"""

import argparse
import json
import logging
import os
import shutil
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from bugprover import agent, runlog, verifier
from bugprover.evidence import EvidenceTools
from bugprover.models import OllamaModel
from bugprover.sandbox import TEST_TIMEOUT
from bugprover.tools import Tools

DEFAULT_MODEL = "qwen3.5:9b"
PROMPTS = Path(__file__).resolve().parent.parent / "prompts"
# Git history and compiled files could reveal the fixed code.
HIDDEN = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".pytest_cache")


@dataclass
class Variant:
    """What makes A and B different. Everything else about a run is the same."""

    name: str
    instructions: str
    tools: type
    verifier_instructions: str | None = None

    @property
    def prompt_version(self):
        parts = [self.instructions, json.dumps(self.tools.descriptions)]
        if self.verifier_instructions:
            parts += [self.verifier_instructions, json.dumps(verifier.VerifierTools.descriptions)]
        return runlog.fingerprint(*parts)


def load_variant(name):
    shared = (PROMPTS / "investigator.md").read_text()
    if name == "A":
        return Variant("A", shared, Tools)
    evidence_rules = (PROMPTS / "evidence.md").read_text()
    return Variant("B", shared + evidence_rules, EvidenceTools, (PROMPTS / "verifier.md").read_text())


def run_case(report, repo, model, variant, runs=runlog.RUNS):
    """Run one variant on a copy of the repo. Return the run and the path of its log."""
    start = time.monotonic()
    report, repo = Path(report), Path(repo)
    report_text = report.read_text()
    with tempfile.TemporaryDirectory(prefix="bugprover-") as folder:
        copy = Path(folder) / "repo"
        # Keep links as links. Following them could copy in files from outside the repo.
        shutil.copytree(repo, copy, symlinks=True, ignore=HIDDEN)
        case_version = runlog.fingerprint(report_text, *repo_parts(copy))
        tools = variant.tools(copy, Path(folder) / "tests")
        run = agent.investigate(variant.instructions, report_text, tools, model)
        if variant.verifier_instructions:
            verifier.verify(run, variant.verifier_instructions, report_text, copy, model)
    path = runlog.save(
        run,
        case=repo.resolve().parent.name,
        variant=variant.name,
        settings=model.settings,
        limits={"model_calls": agent.MAX_MODEL_CALLS, "test_seconds": TEST_TIMEOUT},
        prompt_version=variant.prompt_version,
        case_version=case_version,
        seconds=time.monotonic() - start,
        folder=runs,
    )
    return run, path


def repo_parts(repo):
    """Every path in the repo with its contents, in a fixed order."""
    for path in sorted(repo.rglob("*")):
        if path.is_symlink():
            yield from (path.relative_to(repo).as_posix(), os.readlink(path))
        elif path.is_file():
            yield from (path.relative_to(repo).as_posix(), path.read_bytes())


def connect(name):
    try:
        return OllamaModel(name)
    except LookupError as error:
        sys.exit(str(error))
    except OSError as error:
        sys.exit(f"Can't reach Ollama. Start it with: ollama serve\n({error})")


def main():
    parser = argparse.ArgumentParser(description="Decide whether a bug report is real.")
    parser.add_argument("report", help="the bug report, as a text file")
    parser.add_argument("repo", help="the folder of Python code it is about")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="an Ollama model (default: %(default)s)")
    parser.add_argument("--variant", choices=["A", "B"], default="B",
                        help="A: a failing test is enough. B: also needs evidence and a verifier (default: %(default)s)")
    options = parser.parse_args()
    if not Path(options.report).is_file() or not Path(options.repo).is_dir():
        parser.error("REPORT must be a file and REPO must be a folder")
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    model = connect(options.model)
    run, path = run_case(options.report, options.repo, model, load_variant(options.variant))
    if run.failure:
        print(f"\nFailed run, so there is no verdict.\n{run.failure}")
    else:
        print(f"\n{run.verdict['verdict']}\n{run.verdict['explanation']}")
        for item in run.verdict.get("evidence", []):
            print(f"\n{item['file']}:{item['start_line']}: {item['quote']}\n  Shows: {item['supports']}")
        if run.verifier and run.verifier.verdict["decision"] == "UPHOLD":
            print(f"\nUpheld by the verifier: {run.verifier.verdict['reason']}")
    print(f"\nLog: {path}")
    sys.exit(1 if run.failure else 0)


if __name__ == "__main__":
    main()
