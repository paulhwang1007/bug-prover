"""Variant B's extra rule for the investigator: every quote it relies on is checked by code."""

import copy

from bugprover.tools import BadCall, ToolError, Tools, check_arguments, describe, fit, read_lines

NEED_EVIDENCE = ["PROVEN_BUG", "NOT_A_BUG"]

ITEM = describe(
    "evidence",
    "One quote from the repo.",
    required=["file", "start_line", "end_line", "quote", "supports"],
    file=("string", "File the quote is in, as shown by list_files."),
    start_line=("integer", "First line of the quote."),
    end_line=("integer", "Last line of the quote."),
    quote=("string", "The exact words on those lines, without the line numbers."),
    supports=("string", "One sentence saying what this shows the code is meant to do."),
)


def with_evidence(descriptions):
    """The same tools, with an evidence field added to submit_verdict."""
    descriptions = copy.deepcopy(descriptions)
    submit = next(tool for tool in descriptions if tool["name"] == "submit_verdict")
    submit["parameters"]["properties"]["evidence"] = {
        "type": "array",
        "description": "Quotes from the repo that show what the code is meant to do. "
        "Needed for PROVEN_BUG and NOT_A_BUG. We check that each quote is on the lines you give.",
        "items": ITEM["parameters"],
    }
    return descriptions


class EvidenceTools(Tools):
    descriptions = with_evidence(Tools.descriptions)

    def submit_verdict(self, verdict, explanation, test_id=None, evidence=None):
        checked = self._check_evidence(evidence) if verdict in NEED_EVIDENCE else []
        result = super().submit_verdict(verdict, explanation, test_id)
        self.verdict["evidence"] = checked
        return result

    def _check_evidence(self, evidence):
        if not evidence:
            raise ToolError(
                "This verdict needs evidence: quotes from the repo that show what the code is meant to do. "
                "Add them, or use CANT_TELL if the repo does not settle it."
            )
        return [self._check_item(number, item) for number, item in enumerate(evidence, 1)]

    def _check_item(self, number, item):
        name = f"evidence item {number}"
        check_arguments({**ITEM, "name": name}, item)
        for key in ("quote", "supports"):
            if not item[key].strip():
                raise BadCall(f"In {name}, {key} is empty.")
        try:
            # Also checks that the file is inside the repo, can be read, and has these lines.
            self.read_file(item["file"], item["start_line"], item["end_line"])
        except ToolError as problem:
            raise ToolError(f"In {name}: {problem}") from None
        file = self._find(item["file"])
        start, end = item["start_line"], item["end_line"]
        lines = read_lines(file)[start - 1 : end]
        # Only spacing may differ, since a sentence can continue on the next line.
        if one_line(item["quote"]) not in one_line("\n".join(lines)):
            there = fit([f"{at}: {line}" for at, line in enumerate(lines, start)], "Cite fewer lines.")
            raise ToolError(
                f"In {name}, the quote is not on lines {start} to {end} of {item['file']!r}. "
                f"Copy the exact words, or correct the line numbers. Those lines are:\n{there}"
            )
        return {**item, "file": self._name(file)}


def one_line(text):
    return " ".join(text.split())
