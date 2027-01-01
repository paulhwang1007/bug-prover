"""One way to talk to any model: send(conversation, tools) returns a Reply.

A conversation is a list of messages in our own format, which each adapter converts:
    {"role": "system" or "user", "content": text}
    {"role": "assistant", "raw": the provider's message, unchanged}
    {"role": "tool", "results": [{"name", "arguments", "content", "error"}, ...]}

Every model also has context_length, max_output and settings, which goes in the run log.
"""

import copy
import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field

OLLAMA_URL = "http://localhost:11434"


@dataclass
class ToolCall:
    name: str
    arguments: object  # Not checked yet. A model can put anything here.


@dataclass
class Reply:
    stop_reason: str  # TOOL_CALLS, DONE, CUT_OFF, REFUSED or ERROR
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    raw: object = None  # The provider's message. None if it never sent one.
    error: str = ""


class OllamaModel:
    def __init__(self, name, context_length=16384, max_output=4096, temperature=0.6, think=False, timeout=600):
        self.name = name
        self.context_length = context_length
        self.max_output = max_output
        self.timeout = timeout
        self.think = think
        self.options = {"num_ctx": context_length, "num_predict": max_output, "temperature": temperature}
        installed = {model["name"]: model["digest"] for model in self._request("/api/tags")["models"]}
        if name not in installed:
            raise LookupError(f"Ollama has no model {name!r}. Installed: {', '.join(installed) or 'none'}.")
        self.settings = {
            "provider": "ollama",
            "provider_version": self._request("/api/version")["version"],
            "model": name,
            "digest": installed[name],  # The same name can point to a newer model later.
            "options": self.options,
            "think": think,
            "timeout": timeout,
        }

    def send(self, conversation, tools):
        body = {
            "model": self.name,
            "messages": [message for entry in conversation for message in to_ollama(entry)],
            "tools": [{"type": "function", "function": tool} for tool in tools],
            "options": self.options,
            "think": self.think,
            "stream": False,
            # Fail instead of silently dropping old messages when the context is full.
            "truncate": False,
            "shift": False,
        }
        try:
            return from_ollama(self._request("/api/chat", body))
        except urllib.error.HTTPError as error:
            return Reply("ERROR", error=f"HTTP {error.code}: {error.read().decode(errors='replace')}")
        except (OSError, ValueError, KeyError) as error:  # Includes timeouts and lost connections.
            return Reply("ERROR", error=f"{type(error).__name__}: {error}")

    def _request(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(OLLAMA_URL + path, data, {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.load(response)


def to_ollama(entry):
    if entry["role"] == "assistant":
        return [entry["raw"]]
    if entry["role"] == "tool":
        return [
            {"role": "tool", "tool_name": result["name"], "content": result["content"]}
            for result in entry["results"]
        ]
    return [entry]


def from_ollama(response):
    message = response["message"]
    calls = [
        ToolCall(call["function"]["name"], call["function"].get("arguments"))
        for call in message.get("tool_calls") or []
    ]
    done_reason = response.get("done_reason")
    error = ""
    if done_reason == "length":
        stop_reason = "CUT_OFF"
    elif done_reason != "stop":
        stop_reason, error = "ERROR", f"Ollama stopped for an unknown reason: {done_reason}"
    else:
        stop_reason = "TOOL_CALLS" if calls else "DONE"
    return Reply(
        stop_reason,
        message.get("content") or "",
        calls,
        response.get("prompt_eval_count", 0),
        response.get("eval_count", 0),
        message,
        error,
    )


class FakeModel:
    """Gives scripted replies, so tests of the loop are free and repeatable."""

    settings = {"provider": "fake"}

    def __init__(self, replies, context_length=100_000, max_output=1000):
        self.replies = list(replies)
        self.context_length = context_length
        self.max_output = max_output
        self.seen = []  # The conversation as it was at each request.

    def send(self, conversation, tools):
        self.seen.append(copy.deepcopy(conversation))
        reply = self.replies.pop(0)
        if reply.raw is None:
            reply.raw = {"text": reply.text, "tool_calls": [vars(call) for call in reply.tool_calls]}
        return reply
