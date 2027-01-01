"""Run a set of cases and grade them: python3 -m bugprover.evaluate RESULTS

RESULTS is a JSON file, saved after every run. If it already exists, the evaluation
continues where it stopped. Runs that are already in it are never repeated.
"""

import argparse
import json
import logging
import tempfile
from collections import Counter
from pathlib import Path

from bugprover import runlog, sandbox
from bugprover.cli import DEFAULT_MODEL, PROMPT, connect, run_case

ROOT = Path(__file__).resolve().parent.parent
FAILED_RUN = "failed run"


def load_answer(case, root=ROOT):
    return json.loads((root / "grading" / case / "answer.json").read_text())


def grade(log, real_bug, fixed):
    """Compare one run with the answer, as in the DESIGN section 9 table."""
    if log["failure"]:
        return FAILED_RUN  # For a real bug, this also means it wasn't caught.
    verdict = log["verdict"]["verdict"]
    if verdict == "CANT_TELL":
        return "no answer"
    if verdict == "NOT_A_BUG":
        return "missed" if real_bug else "correct"
    if not real_bug:
        return "false alarm"
    with tempfile.TemporaryDirectory(prefix="bugprover-") as folder:
        test = Path(folder) / "test_submitted.py"
        test.write_text(log["verdict"]["test_code"], encoding="utf-8")
        result = sandbox.run_tests(fixed, test)
    return "caught" if result.status == "PASSED" else "wrong proof"


def evaluate(cases, model, repeats, path, root=ROOT, runs=runlog.RUNS):
    """Run and grade every case, saving as we go. Return one row per run."""
    setup = {
        "model": model.settings,
        "prompt_version": runlog.prompt_version(PROMPT.read_text()),
        "cases": cases,
        "repeats": repeats,
    }
    results = json.loads(path.read_text()) if path.exists() else {"setup": setup, "rows": []}
    if results["setup"] != setup:
        raise ValueError(f"{path} was made with other settings, prompts or cases. Use a new file.")
    rows = results["rows"]

    def save():
        path.parent.mkdir(parents=True, exist_ok=True)
        unfinished = path.with_suffix(".tmp")  # So that stopping mid-write can't lose results.
        unfinished.write_text(json.dumps(results, indent=2))
        unfinished.replace(path)

    def grade_row(row):
        row["outcome"] = grade(json.loads(Path(row["log"]).read_text()), row["real_bug"],
                               root / "grading" / row["case"] / "fixed")
        save()

    for row in rows:  # Left ungraded if Docker failed during grading.
        if row["outcome"] is None:
            grade_row(row)

    done = {(row["case"], row["repeat"]) for row in rows}
    for repeat in range(1, repeats + 1):
        for case in cases:
            if (case, repeat) in done:
                continue
            logging.info("\n%s, run %d of %d", case, repeat, repeats)
            folder = root / "cases" / case
            _, log_path = run_case(folder / "report.md", folder / "repo", model, runs=runs)
            log = json.loads(log_path.read_text())
            row = {
                "case": case,
                "repeat": repeat,
                "real_bug": load_answer(case, root)["expected_verdict"] == "PROVEN_BUG",
                "outcome": None,
                "failure": log["failure"],
                "error_types": (log["verdict"] or {}).get("error_types", []),
                "bad_tool_calls": log["bad_tool_calls"],
                "seconds": log["seconds"],
                "tokens": log["input_tokens"] + log["output_tokens"],
                "cost_usd": log["cost_usd"],
                "case_version": log["case_version"],
                "log": str(log_path),
            }
            rows.append(row)
            save()  # Before grading, so a grading error can't cause a second try.
            grade_row(row)
            logging.info("graded: %s", row["outcome"])
    return rows


def happened(rows, outcome):
    """Whether a case counts as this outcome: in at least 2 of 3 runs, or in its only run."""
    return sum(row["outcome"] == outcome for row in rows) * 2 > len(rows)


def table(rows):
    """The results as Markdown: one line per case, then the totals."""
    cases = {}
    for row in rows:
        cases.setdefault(row["case"], []).append(row)
    lines = ["| Case | Report is | Outcome of each run | Average time |", "|---|---|---|---|"]
    for case, group in cases.items():
        kind = "real" if group[0]["real_bug"] else "invalid"
        outcomes = ", ".join(row["outcome"] for row in group)
        minutes = sum(row["seconds"] for row in group) / len(group) / 60
        lines.append(f"| {case} | {kind} | {outcomes} | {minutes:.1f} min |")

    lines.append("")
    for name, outcome, real_bug in [("Bugs caught", "caught", True), ("False alarms", "false alarm", False)]:
        groups = [group for group in cases.values() if group[0]["real_bug"] == real_bug]
        in_runs = [row["outcome"] for group in groups for row in group]
        lines.append(
            f"- {name}: {sum(happened(group, outcome) for group in groups)} of {len(groups)} cases, "
            f"{in_runs.count(outcome)} of {len(in_runs)} runs"
        )
    for name, values in [
        ("All outcomes", [row["outcome"] for row in rows]),
        ("Errors in submitted tests", [error for row in rows for error in row["error_types"]]),
        ("Reasons for failed runs", [row["failure"] for row in rows if row["failure"]]),
    ]:
        counts = ", ".join(f"{value} ({count})" for value, count in Counter(values).most_common())
        lines.append(f"- {name}: {counts or 'none'}")
    lines.append(f"- Badly formed tool calls: {sum(row['bad_tool_calls'] for row in rows)}")
    lines.append(f"- Total time: {sum(row['seconds'] for row in rows) / 60:.0f} min")
    lines.append(f"- Total cost: ${sum(row['cost_usd'] for row in rows):.2f}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Run a set of cases and grade them.")
    parser.add_argument("results", type=Path, help="JSON file to save to, or to continue from")
    parser.add_argument("--set", default="tuning", help="which cases to run (default: %(default)s)")
    # Never two: a case counts when something happens in at least 2 of 3 runs.
    parser.add_argument("--repeats", type=int, choices=[1, 3], default=3, help="runs per case (default: 3)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="an Ollama model (default: %(default)s)")
    options = parser.parse_args()
    cases = sorted(path.parent.name for path in ROOT.glob("grading/*/answer.json"))
    cases = [case for case in cases if load_answer(case)["set"] == options.set]
    if not cases:
        parser.error(f"there are no cases in the set {options.set!r}")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        rows = evaluate(cases, connect(options.model), options.repeats, options.results)
    except ValueError as error:
        parser.error(str(error))
    print(table(rows))


if __name__ == "__main__":
    main()
