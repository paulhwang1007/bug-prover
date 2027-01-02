"""The actions a model can take. Every input is checked, because a model wrote it."""

import re
from pathlib import Path

from bugprover import sandbox

MAX_OUTPUT = 4000
MAX_LINE = 300
PYTHON_TYPES = {"string": str, "integer": int, "array": list}
VERDICTS = ["PROVEN_BUG", "NOT_A_BUG", "CANT_TELL"]


class ToolError(Exception):
    """A mistake the model can fix. The message tells it what to do next."""


class BadCall(ToolError):
    """The call itself was badly formed: an unknown tool or wrong arguments."""


def describe(name, description, required=(), **properties):
    return {
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {
                key: {"type": kind, "description": text} for key, (kind, text) in properties.items()
            },
            "required": list(required),
        },
    }


# What the model sees. Paths are always relative to the repo.
DESCRIPTIONS = [
    describe(
        "list_files",
        "List every file in the repo, or in one folder of it, including subfolders.",
        folder=("string", "Folder to list, such as 'tests'. Leave out to list the whole repo."),
    ),
    describe(
        "search_code",
        "Find every line in the repo that contains some text. Returns file:line: content. "
        "Ignores upper and lower case. Matches plain text only, not regular expressions.",
        required=["text"],
        text=("string", "Text to find, such as a function name."),
    ),
    describe(
        "read_file",
        "Read a file from the repo, with line numbers. "
        "Long files are cut off, so use start_line to continue.",
        required=["path"],
        path=("string", "File to read, as shown by list_files."),
        start_line=("integer", "First line to read. Defaults to 1."),
        end_line=("integer", "Last line to read. Defaults to the end of the file."),
    ),
    describe(
        "write_test",
        "Save a new pytest file and return its test ID. This does not run it or change the repo. "
        "Import the repo's code the way its own tests do.",
        required=["code"],
        code=("string", "The complete Python test file, including imports."),
    ),
    describe(
        "run_tests",
        "Run a saved test against the repo and return the result. "
        "PASSED: every test passed. FAILED: a test failed, either because the code is wrong "
        "or because the test is wrong. BROKEN: the test could not run properly. "
        "NO_TESTS: no test functions were found. TIMEOUT: it took too long.",
        required=["test_id"],
        test_id=("string", "The ID that write_test returned."),
    ),
    describe(
        "submit_verdict",
        "Finish by giving your verdict. PROVEN_BUG: the code breaks its intended behavior. "
        "It needs the ID of a test that fails because of the bug, and we run that test again to check. "
        "NOT_A_BUG: the current behavior is intended. "
        "CANT_TELL: the repo does not settle it.",
        required=["verdict", "explanation"],
        verdict=("string", "PROVEN_BUG, NOT_A_BUG or CANT_TELL."),
        explanation=(
            "string",
            "Why. For PROVEN_BUG, say what the code is meant to do and why the test fails. "
            "For CANT_TELL, say what is missing.",
        ),
        test_id=("string", "The failing test. Needed only for PROVEN_BUG."),
    ),
]


class Tools:
    """The tools for one run, tied to one repo copy and one new folder for tests."""

    descriptions = DESCRIPTIONS  # Also the list of tools a model may call.
    reminder = "You stopped without a verdict. Call submit_verdict now to finish."

    def __init__(self, repo, tests_dir):
        self.repo = Path(repo).resolve(strict=True)
        self.tests_dir = Path(tests_dir).resolve()
        if self.tests_dir.is_relative_to(self.repo):
            raise ValueError("tests_dir must be outside the repo copy")
        self.tests_dir.mkdir(parents=True)  # Fails if it exists, so runs never mix.
        self.tests = {}
        self.verdict = None  # Set once, when a verdict is accepted.

    def call(self, name, arguments):
        """Run the tool a model asked for and return text, or raise ToolError."""
        tool = next((tool for tool in self.descriptions if tool["name"] == name), None)
        if tool is None:
            names = ", ".join(tool["name"] for tool in self.descriptions)
            raise BadCall(f"Unknown tool {name!r}. Available tools: {names}.")
        check_arguments(tool, arguments)
        return getattr(self, name)(**arguments)

    def list_files(self, folder="."):
        path = self._find(folder)
        if not path.is_dir():
            raise ToolError(f"{folder!r} is not a folder. Use read_file to read a file.")
        files = [self._name(file) for file in self._files(path)]
        return fit(files, "List a subfolder to see fewer files.") or "This folder has no files."

    def search_code(self, text):
        if not text.strip():
            raise ToolError("The search text is empty. Give some text to find.")
        matches = []
        for file in self._files(self.repo):
            try:
                lines = read_lines(file)
            except (OSError, UnicodeDecodeError):
                continue  # Not readable as text, such as an image.
            matches += [
                f"{self._name(file)}:{number}: {line}"
                for number, line in enumerate(lines, 1)
                if text.casefold() in line.casefold()
            ]
        return fit(matches, "Search for something more specific.") or (
            "No matches. This searches for plain text, so try a shorter word."
        )

    def read_file(self, path, start_line=1, end_line=None):
        file = self._find(path)
        if not file.is_file():
            raise ToolError(f"{path!r} is not a file. Use list_files to see available paths.")
        try:
            lines = read_lines(file)
        except (OSError, UnicodeDecodeError):
            raise ToolError(f"{path!r} can't be read as text. Choose another file.") from None
        if not lines:
            return "This file is empty."
        if end_line is None:
            end_line = len(lines)
        if not 1 <= start_line <= len(lines) or end_line < start_line:
            raise ToolError(
                f"Invalid line range. {path!r} has {len(lines)} lines, starting at 1, "
                "and end_line can't be before start_line."
            )
        numbered = [f"{number}: {line}" for number, line in enumerate(lines, 1)]
        return fit(numbered[start_line - 1 : end_line], "Use start_line to continue.")

    def write_test(self, code):
        try:
            data = code.encode()
        except UnicodeEncodeError:
            raise ToolError("The test contains invalid characters. Write it again.") from None
        test_id = f"test_{len(self.tests) + 1}"
        path = self.tests_dir / f"{test_id}.py"
        path.write_bytes(data)
        self.tests[test_id] = path
        return f"Saved as {test_id}. Use run_tests to run it."

    def run_tests(self, test_id):
        run = sandbox.run_tests(self.repo, self._test(test_id))
        code = "" if run.exit_code is None else f" (exit code {run.exit_code})"
        return f"{run.status}{code}\n{run.output}"

    def submit_verdict(self, verdict, explanation, test_id=None):
        if self.verdict is not None:
            raise ToolError("A verdict was already accepted.")
        if verdict not in VERDICTS:
            raise BadCall(f"Unknown verdict {verdict!r}. Use one of: {', '.join(VERDICTS)}.")
        if not explanation.strip():
            raise ToolError("The explanation is empty. Say why you chose this verdict.")
        accepted = {"verdict": verdict, "explanation": explanation, "test_id": test_id}
        if verdict == "PROVEN_BUG":
            accepted |= self._confirm_failure(test_id)
        self.verdict = accepted
        return "Accepted."

    def _confirm_failure(self, test_id):
        """Run the test ourselves, twice. Never take the model's word that it failed."""
        if not test_id:
            raise ToolError("PROVEN_BUG needs test_id, the ID of a test that fails because of the bug.")
        path = self._test(test_id)
        runs = [sandbox.run_tests(self.repo, path) for _ in range(2)]
        first, second = (run.status for run in runs)
        if first != second:
            raise ToolError(f"{test_id} gave {first}, then {second}. Write a test with the same result every time.")
        if first != "FAILED":
            raise ToolError(
                f"{test_id} gave {first}, but PROVEN_BUG needs a test that gives FAILED. "
                "Fix the test, or choose another verdict if the code works as intended."
            )
        return {
            "test_code": path.read_text(encoding="utf-8"),
            "test_runs": [vars(run) for run in runs],
            "error_types": error_types(runs[0].output),
        }

    def _test(self, test_id):
        if test_id not in self.tests:
            saved = ", ".join(self.tests) or "none yet"
            raise ToolError(f"Unknown test ID {test_id!r}. Saved tests: {saved}. Use write_test to add one.")
        return self.tests[test_id]

    def _find(self, path):
        """Turn a model's path into a real one, refusing anything outside the repo."""
        try:
            real = (self.repo / path).resolve()  # Also follows symbolic links.
            inside = real.is_relative_to(self.repo)
            exists = inside and real.exists()
        except (OSError, ValueError, RuntimeError):  # Such as a null byte or a link loop.
            raise ToolError("Invalid path. Use list_files to see available paths.") from None
        if not inside:
            raise ToolError(f"{path!r} is outside the repo. Use list_files to see available paths.")
        if not exists:
            raise ToolError(f"{path!r} was not found. Use list_files to see available paths.")
        return real

    def _files(self, folder):
        """All files under a folder, leaving out links that lead outside the repo."""
        return sorted(
            file for file in folder.rglob("*")
            if file.is_file() and file.resolve().is_relative_to(self.repo)
        )

    def _name(self, file):
        return file.relative_to(self.repo).as_posix()


def check_arguments(tool, arguments):
    """Check a model's arguments against the description it was given."""
    name, schema = tool["name"], tool["parameters"]
    if not isinstance(arguments, dict):
        raise BadCall(f"The arguments for {name} must be an object with named values.")
    missing = [key for key in schema["required"] if key not in arguments]
    if missing:
        raise BadCall(f"{name} is missing: {', '.join(missing)}.")
    for key, value in arguments.items():
        if key not in schema["properties"]:
            allowed = ", ".join(schema["properties"])
            raise BadCall(f"{name} has no argument {key!r}. It accepts: {allowed}.")
        kind = schema["properties"][key]["type"]
        if type(value) is not PYTHON_TYPES[kind]:  # isinstance would accept True as an integer.
            raise BadCall(f"{key} must be of type {kind}.")


def error_types(output):
    """The error behind each failure in pytest's output, to spot typos in tests. Only for the log."""
    # Look at the first "E" line of each group, since later ones continue its message.
    found = re.findall(r"(?:\A|\n)(?!E )[^\n]*\nE +(assert\b|[\w.]+(?=:|\n|\Z))", output)
    return ["AssertionError" if name == "assert" else name for name in found]


def read_lines(file):
    return file.read_text(encoding="utf-8").splitlines()


def fit(lines, hint):
    """Join lines up to the size limit, and say so if anything was cut."""
    kept, size = [], 0
    for line in lines:
        if len(line) > MAX_LINE:
            line = f"{line[:MAX_LINE]} [{len(line) - MAX_LINE} characters cut]"
        size += len(line) + 1
        if size > MAX_OUTPUT:
            kept.append(f"[{len(lines) - len(kept)} more lines cut. {hint}]")
            break
        kept.append(line)
    return "\n".join(kept)
