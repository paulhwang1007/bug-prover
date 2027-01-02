"""Variant B's second agent. It starts fresh and tries to disprove the investigator's verdict."""

from pathlib import Path

from bugprover import agent
from bugprover.tools import BadCall, ToolError, Tools, describe

DECISIONS = ["UPHOLD", "REJECT", "UNSURE"]
READING_TOOLS = ["list_files", "search_code", "read_file"]


class VerifierTools(Tools):
    """Tools for reading the repo and giving a decision. It can't write or run tests."""

    descriptions = [tool for tool in Tools.descriptions if tool["name"] in READING_TOOLS] + [
        describe(
            "submit_decision",
            "Finish by giving your decision. UPHOLD: you could not disprove the verdict. "
            "REJECT: a specific problem makes it wrong or unproven. UNSURE: you can't settle it.",
            required=["decision", "reason"],
            decision=("string", "UPHOLD, REJECT or UNSURE."),
            reason=("string", "Why. Name the file and lines that decided it."),
        ),
    ]
    reminder = "You stopped without a decision. Call submit_decision now to finish."

    def __init__(self, repo):
        self.repo = Path(repo).resolve(strict=True)
        self.verdict = None

    def submit_decision(self, decision, reason):
        if decision not in DECISIONS:
            raise BadCall(f"Unknown decision {decision!r}. Use one of: {', '.join(DECISIONS)}.")
        if not reason.strip():
            raise ToolError("The reason is empty. Say why you chose this decision.")
        self.verdict = {"decision": decision, "reason": reason}
        return "Accepted."


def verify(run, instructions, report, repo, model):
    """Check the run's verdict, and change the run to match what the verifier decides."""
    proposed = run.verdict
    if proposed is None or proposed["verdict"] == "CANT_TELL":
        return  # Nothing the verifier could change.
    check = agent.converse(instructions, what_it_sees(report, proposed), VerifierTools(repo), model)
    run.verifier = check
    if check.failure:
        # Our system failed, so there is no answer. This must not look like CANT_TELL.
        run.verdict, run.failure, run.traceback = None, f"VERIFIER_{check.failure}", check.traceback
    elif check.verdict["decision"] != "UPHOLD":
        run.verdict = {
            "verdict": "CANT_TELL",
            "explanation": f"The verifier answered {check.verdict['decision']} to {proposed['verdict']}: "
            f"{check.verdict['reason']}",
        }


def what_it_sees(report, proposed):
    """The verifier's first message. Leaves out the investigator's explanation on purpose."""
    parts = [f"Bug report:\n\n{report}", f"Proposed verdict: {proposed['verdict']}", "Evidence:"]
    for number, item in enumerate(proposed["evidence"], 1):
        parts.append(
            f"{number}. {item['file']}, lines {item['start_line']} to {item['end_line']}\n"
            f"Quote: {item['quote']}\n"
            f"Said to show: {item['supports']}"
        )
    if proposed["verdict"] == "PROVEN_BUG":
        result = proposed["test_runs"][0]
        parts.append(f"Test:\n\n{proposed['test_code']}")
        parts.append(f"Test result: {result['status']}\n{result['output']}")
    return "\n\n".join(parts)
