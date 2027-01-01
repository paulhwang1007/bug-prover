"""Run tests against a folder of code inside a locked-down Docker container."""

import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

IMAGE = "bugprover-sandbox"
MAX_OUTPUT = 4000
TEST_TIMEOUT = 60  # Seconds.
STATUS_BY_EXIT_CODE = {0: "PASSED", 1: "FAILED", 5: "NO_TESTS"}
DOCKER_ERROR = 125  # Docker itself failed, so the test never ran.

LIMITS = [
    "--network=none",
    "--read-only",
    "--tmpfs=/tmp:size=64m",
    "--memory=512m",
    "--memory-swap=512m",
    "--cpus=1",
    "--pids-limit=128",
    "--user=65534:65534",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
]


@dataclass
class TestRun:
    __test__ = False  # Stops pytest from treating this class as a test.

    status: str  # PASSED, FAILED, BROKEN, NO_TESTS or TIMEOUT
    output: str
    exit_code: int | None = None


def run_tests(code_dir, test_path, timeout=TEST_TIMEOUT, image=IMAGE):
    """Run a test file or folder against the code in code_dir."""
    code_dir, test_path = Path(code_dir).resolve(), Path(test_path).resolve()
    target = f"/sandbox-tests/{test_path.name}"
    name = f"bugprover-{uuid.uuid4().hex}"
    command = [
        "docker", "run", f"--name={name}", *LIMITS,
        f"--mount=type=bind,src={code_dir},dst=/code,readonly",
        f"--mount=type=bind,src={test_path},dst={target},readonly",
        "--env=PYTHONPATH=/code", "--workdir=/code",
        image, "python", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", target,
    ]
    try:
        result = subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, errors="replace", timeout=timeout,
        )
        # Docker can exit with 1 when it can't connect, which looks like a failed test.
        # So ask for the container's own exit code. No container means no test ran.
        container = subprocess.run(
            ["docker", "inspect", "--format={{.State.ExitCode}}", name],
            capture_output=True, text=True,
        )
    except subprocess.TimeoutExpired:
        return TestRun("TIMEOUT", f"Stopped after {timeout} seconds.")
    finally:
        # Always delete the container. Stopping the docker command does not stop it.
        subprocess.run(["docker", "rm", "--force", name], capture_output=True)

    if result.returncode == DOCKER_ERROR or container.stdout.strip() != str(result.returncode):
        raise RuntimeError(f"Docker could not start or finish the sandbox: {result.stdout.strip()}")
    return TestRun(
        STATUS_BY_EXIT_CODE.get(result.returncode, "BROKEN"),
        shorten(result.stdout),
        result.returncode,
    )


def shorten(text):
    """Keep the end of long output, where pytest puts its summary."""
    if len(text) <= MAX_OUTPUT:
        return text
    return f"[{len(text) - MAX_OUTPUT} earlier characters cut]\n{text[-MAX_OUTPUT:]}"
