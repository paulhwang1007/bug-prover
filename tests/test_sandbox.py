"""Needs Docker running and the image built. See the top of the Dockerfile."""

import subprocess
import uuid

import pytest

from bugprover.sandbox import MAX_OUTPUT, run_tests


@pytest.fixture
def run(tmp_path):
    """Run a snippet as a test against a tiny project."""
    code = tmp_path / "code"
    code.mkdir()
    (code / "app.py").write_text("VALUE = 1\n")

    def run_snippet(snippet, **options):
        test_file = tmp_path / "test_snippet.py"
        test_file.write_text(snippet)
        return run_tests(code, test_file, **options)

    return run_snippet


@pytest.mark.parametrize(
    "snippet, status",
    [
        ("from app import VALUE\ndef test(): assert VALUE == 1", "PASSED"),
        ("from app import VALUE\ndef test(): assert VALUE == 2", "FAILED"),
        ("import does_not_exist\ndef test(): pass", "BROKEN"),
        ("x = 1", "NO_TESTS"),
    ],
)
def test_result_types(run, snippet, status):
    assert run(snippet).status == status


@pytest.mark.parametrize(
    "snippet, status",
    [("def test(): pass", "PASSED"), ("import time\ndef test(): time.sleep(60)", "TIMEOUT")],
)
def test_container_is_always_removed(run, monkeypatch, snippet, status):
    container_id = uuid.uuid4()
    monkeypatch.setattr("bugprover.sandbox.uuid.uuid4", lambda: container_id)
    assert run(snippet, timeout=3).status == status
    names = subprocess.run(
        ["docker", "ps", "--all", "--format={{.Names}}", f"--filter=name={container_id.hex}"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert names == ""


def test_using_too_much_memory_is_broken(run):
    result = run("def test(): b'x' * 2_000_000_000")
    assert (result.status, result.exit_code) == ("BROKEN", 137)


def test_sandbox_blocks_unsafe_actions(run, monkeypatch):
    monkeypatch.setenv("BUGPROVER_SECRET", "secret")
    result = run(
        """
import os, socket
import pytest

def test_no_network():
    with pytest.raises(OSError):
        socket.create_connection(("1.1.1.1", 443), timeout=3)

@pytest.mark.parametrize("path", ["/code/app.py", "/sandbox-tests/test_snippet.py", "/etc/passwd", "/new"])
def test_cannot_write(path):
    with pytest.raises(OSError):
        open(path, "a")

def test_no_secrets_or_root():
    assert "BUGPROVER_SECRET" not in os.environ
    assert os.getuid() != 0

def test_can_use_tmp(tmp_path):
    (tmp_path / "file").write_text("ok")
"""
    )
    assert result.status == "PASSED", result.output


def test_long_output_keeps_the_summary(run):
    output = run("def test():\n    print('x' * 20_000)\n    assert False").output
    assert len(output) < MAX_OUTPUT + 100
    assert "characters cut" in output and "1 failed" in output


def test_docker_failure_is_not_a_test_result(run, monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "unix:///does-not-exist.sock")
    with pytest.raises(RuntimeError, match="Docker could not"):
        run("def test(): assert False")
