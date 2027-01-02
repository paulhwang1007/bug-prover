"""Run a set of cases and grade them: python3 -m bugprover.evaluate RESULTS --variant A or B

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
from bugprover.cli import DEFAULT_MODEL, connect, load_variant, run_case

ROOT = Path(__file__).resolve().parent.parent
FAILED_RUN = "failed run"


def load_answer(case, root=ROOT):
    return json.loads((root / "grading" / case / "answer.json").read_text())


def grade(submitted, real_bug, fixed):
    """Compare one verdict with the answer, as in the DESIGN section 9 table."""
    if submitted is None:
        return FAILED_RUN  # For a real bug, this also means it wasn't caught.
    verdict = submitted["verdict"]
    if verdict == "CANT_TELL":
        return "no answer"
    if verdict == "NOT_A_BUG":
        return "missed" if real_bug else "correct"
    if not real_bug:
        return "false alarm"
    with tempfile.TemporaryDirectory(prefix="bugprover-") as folder:
        test = Path(folder) / "test_submitted.py"
        test.write_text(submitted["test_code"], encoding="utf-8")
        result = sandbox.run_tests(fixed, test)
    return "caught" if result.status == "PASSED" else "wrong proof"


def evaluate(cases, model, variant, repeats, path, root=ROOT, runs=runlog.RUNS):
    """Run and grade every case, saving as we go. Return one row per run."""
    setup = {
        "variant": variant.name,
        "model": model.settings,
        "prompt_version": variant.prompt_version,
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
        log = json.loads(Path(row["log"]).read_text())
        fixed = root / "grading" / row["case"] / "fixed"
        proposed, final = log["proposed_verdict"], log["verdict"]
        row["outcome_before_verifier"] = grade(proposed, row["real_bug"], fixed)
        row["outcome"] = (
            row["outcome_before_verifier"] if final == proposed else grade(final, row["real_bug"], fixed)
        )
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
            _, log_path = run_case(folder / "report.md", folder / "repo", model, variant, runs=runs)
            log = json.loads(log_path.read_text())
            row = {
                "case": case,
                "repeat": repeat,
                "real_bug": load_answer(case, root)["expected_verdict"] == "PROVEN_BUG",
                "outcome_before_verifier": None,
                "verifier": verifier_result(log["verifier"]),
                "outcome": None,
                "failure": log["failure"],
                "error_types": (log["proposed_verdict"] or {}).get("error_types", []),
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


def verifier_result(check):
    """The verifier's decision, FAILED if it broke, or None if it had nothing to check."""
    if check is None:
        return None
    return "FAILED" if check["failure"] else check["verdict"]["decision"]


def count(name, rows, real_bug, happened):
    """One line of totals. A case counts if it happened in at least 2 of 3 runs, or in its only run."""
    cases = {}
    for row in rows:
        if row["real_bug"] == real_bug:
            cases.setdefault(row["case"], []).append(happened(row))
    runs = [result for group in cases.values() for result in group]
    in_cases = sum(sum(group) * 2 > len(group) for group in cases.values())
    return f"- {name}: {in_cases} of {len(cases)} cases, {sum(runs)} of {len(runs)} runs"


def hidden_false_alarm(row):
    """A false alarm that only went away because the verifier broke."""
    return row["verifier"] == "FAILED" and row["outcome_before_verifier"] == "false alarm"


def tally(name, values):
    counts = ", ".join(f"{value} ({number})" for value, number in Counter(values).most_common())
    return f"- {name}: {counts or 'none'}"


def table(rows):
    """The results as Markdown: one line per case, then the totals."""
    cases = {}
    for row in rows:
        cases.setdefault(row["case"], []).append(row)
    lines = [
        "| Case | Report is | Before the verifier | Final outcome of each run | Average time |",
        "|---|---|---|---|---|",
    ]
    for case, group in cases.items():
        kind = "real" if group[0]["real_bug"] else "invalid"
        before = ", ".join(row["outcome_before_verifier"] for row in group)
        final = ", ".join(row["outcome"] for row in group)
        minutes = sum(row["seconds"] for row in group) / len(group) / 60
        lines.append(f"| {case} | {kind} | {before} | {final} | {minutes:.1f} min |")

    stopped = [row["outcome_before_verifier"] for row in rows if row["verifier"] in ("REJECT", "UNSURE")]
    broken = [row["outcome_before_verifier"] for row in rows if row["verifier"] == "FAILED"]
    lines += [
        "",
        count("Bugs caught", rows, True, lambda row: row["outcome"] == "caught"),
        count("Bugs caught before the verifier", rows, True, lambda row: row["outcome_before_verifier"] == "caught"),
        count("False alarms", rows, False, lambda row: row["outcome"] == "false alarm"),
        count("False alarms before the verifier", rows, False,
              lambda row: row["outcome_before_verifier"] == "false alarm"),
        count("False alarms, adding back those hidden by verifier failures", rows, False,
              lambda row: row["outcome"] == "false alarm" or hidden_false_alarm(row)),
        tally("All outcomes", [row["outcome"] for row in rows]),
        tally("Verifier results", [row["verifier"] or "not used" for row in rows]),
        tally("Changed to CANT_TELL by the verifier", stopped),
        tally("Lost to verifier failures", broken),
        tally("Errors in submitted tests", [error for row in rows for error in row["error_types"]]),
        tally("Reasons for failed runs", [row["failure"] for row in rows if row["failure"]]),
    ]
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
    parser.add_argument("--variant", choices=["A", "B"], required=True, help="which variant to run")
    options = parser.parse_args()
    cases = sorted(path.parent.name for path in ROOT.glob("grading/*/answer.json"))
    cases = [case for case in cases if load_answer(case)["set"] == options.set]
    if not cases:
        parser.error(f"there are no cases in the set {options.set!r}")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    variant = load_variant(options.variant)
    try:
        rows = evaluate(cases, connect(options.model), variant, options.repeats, options.results)
    except ValueError as error:
        parser.error(str(error))
    print(table(rows))


if __name__ == "__main__":
    main()
