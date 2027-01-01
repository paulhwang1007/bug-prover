"""The Ollama adapter, checked against a small local server instead of a real model."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from bugprover import models
from bugprover.models import OllamaModel, ToolCall

CALL = {"function": {"name": "read_file", "arguments": {"path": "app.py"}}}


@pytest.fixture
def ollama(monkeypatch):
    """Ollama's API with one canned chat answer. Keeps the last chat request."""

    class Handler(BaseHTTPRequestHandler):
        chat = (200, {})
        request = None

        def answer(self, status, body):
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            self.answer(200, {"version": "1.0", "models": [{"name": "small:1b", "digest": "abc"}]})

        def do_POST(self):
            Handler.request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.answer(*Handler.chat)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(models, "OLLAMA_URL", f"http://127.0.0.1:{server.server_port}")
    yield Handler
    server.shutdown()
    server.server_close()


def test_converts_both_ways(ollama):
    message = {"role": "assistant", "content": "", "thinking": "hmm", "tool_calls": [CALL]}
    ollama.chat = 200, {"message": message, "done_reason": "stop", "prompt_eval_count": 7, "eval_count": 3}
    model = OllamaModel("small:1b", context_length=2048)
    reply = model.send(
        [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "raw": message},
            {"role": "tool", "results": [{"name": "read_file", "content": "1: x"}, {"name": "b", "content": "2"}]},
        ],
        [{"name": "read_file"}],
    )
    assert (reply.stop_reason, reply.input_tokens, reply.output_tokens) == ("TOOL_CALLS", 7, 3)
    assert reply.tool_calls == [ToolCall("read_file", {"path": "app.py"})]
    assert reply.raw == message

    sent = ollama.request
    assert sent["messages"] == [
        {"role": "user", "content": "Hi"},
        message,
        {"role": "tool", "tool_name": "read_file", "content": "1: x"},
        {"role": "tool", "tool_name": "b", "content": "2"},
    ]
    assert sent["tools"] == [{"type": "function", "function": {"name": "read_file"}}]
    assert sent["options"]["num_ctx"] == 2048
    assert sent["truncate"] is False and sent["shift"] is False
    assert model.settings["digest"] == "abc"


@pytest.mark.parametrize(
    "tool_calls, done_reason, stop_reason",
    [([], "stop", "DONE"), ([CALL], "length", "CUT_OFF"), ([], "length", "CUT_OFF"), ([CALL], "load", "ERROR")],
)
def test_stop_reasons(ollama, tool_calls, done_reason, stop_reason):
    ollama.chat = 200, {"message": {"content": "x", "tool_calls": tool_calls}, "done_reason": done_reason}
    assert OllamaModel("small:1b").send([], []).stop_reason == stop_reason


def test_server_problems_become_errors(ollama, monkeypatch):
    model = OllamaModel("small:1b")
    ollama.chat = 500, {"error": "out of memory"}
    reply = model.send([], [])
    assert reply.stop_reason == "ERROR" and "out of memory" in reply.error
    ollama.chat = 200, {"unexpected": True}
    assert model.send([], []).stop_reason == "ERROR"
    monkeypatch.setattr(models, "OLLAMA_URL", "http://127.0.0.1:1")
    assert model.send([], []).stop_reason == "ERROR"


def test_missing_model(ollama):
    with pytest.raises(LookupError, match="small:1b"):
        OllamaModel("other:1b")
