"""Only the run_tests checks need Docker."""

import pytest

from bugprover.tools import DESCRIPTIONS, MAX_OUTPUT, ToolError, Tools

APP = 'VALUE = 1\n\n\ndef get_value():\n    """Return the value."""\n    return VALUE\n'


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "app.py").write_text(APP)
    (repo / "tests" / "test_app.py").write_text("from app import VALUE\n")
    (tmp_path / "secret.txt").write_text("the hidden answer\n")
    return repo


@pytest.fixture
def tools(repo, tmp_path):
    return Tools(repo, tmp_path / "agent-tests")


def test_every_description_has_a_tool():
    for tool in DESCRIPTIONS:
        assert callable(getattr(Tools, tool["name"]))


def test_list_files(tools):
    assert tools.call("list_files", {}) == "app.py\ntests/test_app.py"
    assert tools.call("list_files", {"folder": "tests"}) == "tests/test_app.py"


def test_search_code(tools, repo):
    (repo / "image.png").write_bytes(b"\xff\xfe value")
    assert tools.call("search_code", {"text": "GET_value("}) == "app.py:4: def get_value():"
    assert "No matches" in tools.call("search_code", {"text": "missing"})


def test_read_file(tools, repo):
    assert tools.call("read_file", {"path": "app.py"}).startswith("1: VALUE = 1\n2: \n")
    part = tools.call("read_file", {"path": "app.py", "start_line": 4, "end_line": 5})
    assert part == '4: def get_value():\n5:     """Return the value."""'
    (repo / "empty.py").touch()
    assert "empty" in tools.call("read_file", {"path": "empty.py"})


def test_write_and_run_tests(tools, repo):
    for expected, status in [(1, "PASSED"), (2, "FAILED")]:
        code = f"from app import VALUE\ndef test(): assert VALUE == {expected}"
        tools.call("write_test", {"code": code})
        assert tools.call("run_tests", {"test_id": f"test_{expected}"}).startswith(status)
    assert sorted(path.name for path in repo.iterdir()) == ["app.py", "tests"]


def test_docker_failure_is_not_the_models_mistake(tools, monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "unix:///does-not-exist.sock")
    tools.call("write_test", {"code": "def test(): pass"})
    with pytest.raises(RuntimeError, match="Docker could not"):
        tools.call("run_tests", {"test_id": "test_1"})


@pytest.mark.parametrize(
    "name, arguments, message",
    [
        ("delete_repo", {}, "Available tools"),
        ("_find", {"path": "app.py"}, "Available tools"),
        ("read_file", "app.py", "must be an object"),
        ("read_file", {}, "missing: path"),
        ("read_file", {"path": "app.py", "lines": 3}, "no argument 'lines'"),
        ("read_file", {"path": 3}, "must be of type string"),
        ("read_file", {"path": "app.py", "start_line": "1"}, "must be of type integer"),
        ("read_file", {"path": "app.py", "start_line": True}, "must be of type integer"),
        ("read_file", {"path": "app.py", "start_line": 0}, "has 6 lines"),
        ("read_file", {"path": "app.py", "start_line": 7}, "has 6 lines"),
        ("read_file", {"path": "app.py", "start_line": 3, "end_line": 2}, "has 6 lines"),
        ("read_file", {"path": "missing.py"}, "Use list_files"),
        ("read_file", {"path": "tests"}, "not a file"),
        ("read_file", {"path": "bad\0path"}, "Invalid path"),
        ("read_file", {"path": "x" * 5000}, "Invalid path"),
        ("list_files", {"folder": "app.py"}, "not a folder"),
        ("search_code", {"text": " "}, "empty"),
        ("write_test", {"code": "\ud800"}, "invalid characters"),
        ("run_tests", {"test_id": "test_1"}, "Use write_test"),
        ("run_tests", {"test_id": "../secret"}, "Use write_test"),
    ],
)
def test_bad_input_explains_what_to_do(tools, name, arguments, message):
    with pytest.raises(ToolError, match=message):
        tools.call(name, arguments)


def test_cannot_leave_the_repo(tools, repo, tmp_path):
    (tmp_path / "repo-other").mkdir()
    (tmp_path / "repo-other" / "file.py").write_text("hidden")
    (repo / "link.txt").symlink_to(tmp_path / "secret.txt")
    (repo / "link_dir").symlink_to(tmp_path)
    (repo / "loop").symlink_to(repo / "loop")

    for path in [
        "../secret.txt", str(tmp_path / "secret.txt"), "tests/../../secret.txt",
        "../repo-other/file.py", "link.txt", "link_dir/secret.txt", "../not-there",
    ]:
        with pytest.raises(ToolError, match="outside the repo"):
            tools.call("read_file", {"path": path})
    for folder in ["..", "/", "link_dir"]:
        with pytest.raises(ToolError, match="outside the repo"):
            tools.call("list_files", {"folder": folder})
    with pytest.raises(ToolError):
        tools.call("read_file", {"path": "loop"})

    assert tools.call("list_files", {}) == "app.py\ntests/test_app.py"
    assert "No matches" in tools.call("search_code", {"text": "hidden"})


def test_links_inside_the_repo_work(tools, repo):
    (repo / "link.py").symlink_to(repo / "app.py")
    assert "VALUE = 1" in tools.call("read_file", {"path": "link.py"})
    assert "link.py" in tools.call("list_files", {})


def test_long_output_says_it_was_cut(tools, repo):
    (repo / "long.py").write_text("x = 1\n" * 5000)
    (repo / "wide.py").write_text("y" * 5000)
    for name, arguments in [
        ("read_file", {"path": "long.py"}),
        ("search_code", {"text": "x = 1"}),
        ("read_file", {"path": "wide.py"}),
    ]:
        output = tools.call(name, arguments)
        assert len(output) < MAX_OUTPUT + 100
        assert " cut" in output
    for number in range(500):
        (repo / f"file_with_a_long_name_{number}.py").touch()
    assert "more lines cut" in tools.call("list_files", {})


def test_tests_folder_must_be_new_and_outside_the_repo(repo, tmp_path):
    with pytest.raises(ValueError):
        Tools(repo, repo / "agent-tests")
    with pytest.raises(FileExistsError):
        Tools(repo, tmp_path)
