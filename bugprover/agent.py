"""The agent loop: ask the model, run the tools it asks for, repeat until there is a verdict."""

import json
import logging
import time
import traceback
from dataclasses import dataclass, field

from bugprover.tools import BadCall, ToolError

MAX_MODEL_CALLS = 30
CHARACTERS_PER_TOKEN = 3  # A cautious guess, for text the model hasn't counted yet.

log = logging.getLogger(__name__)


@dataclass
class Run:
    """Everything that happened. It ends with either a verdict or a failure, never both."""

    conversation: list
    tools: list  # What the model was told about them.
    model_calls: list = field(default_factory=list)
    bad_tool_calls: int = 0
    verdict: dict | None = None
    proposed_verdict: dict | None = None  # The investigator's own, from before any verifier.
    verifier: "Run | None" = None
    failure: str | None = None
    traceback: str | None = None


def investigate(instructions, report, tools, model, max_calls=MAX_MODEL_CALLS):
    run = converse(instructions, f"Bug report:\n\n{report}", tools, model, max_calls)
    run.proposed_verdict = run.verdict
    return run


def converse(instructions, message, tools, model, max_calls=MAX_MODEL_CALLS):
    """Start a new conversation and keep going until there is a verdict or a failure."""
    run = Run([{"role": "system", "content": instructions}, {"role": "user", "content": message}],
              tools.descriptions)
    try:
        run.failure = loop(run, tools, model, max_calls)
    except Exception as error:  # Our system broke. Keep what we have so it can be logged.
        run.failure = f"SYSTEM_ERROR: {error}"
        run.traceback = traceback.format_exc()
    if run.failure is None:
        run.verdict = tools.verdict
    return run


def loop(run, tools, model, max_calls):
    """Run until there is an accepted verdict. Return why it failed, or None if it didn't."""
    asked_for_verdict = False
    tokens = estimate_tokens([run.conversation, tools.descriptions])

    for number in range(1, max_calls + 1):
        if tokens + model.max_output > model.context_length:
            return f"CONTEXT_FULL: about {tokens} tokens used of {model.context_length}"

        start = time.monotonic()
        reply = model.send(run.conversation, tools.descriptions)
        run.model_calls.append({
            "stop_reason": reply.stop_reason,
            "input_tokens": reply.input_tokens,
            "output_tokens": reply.output_tokens,
            "seconds": round(time.monotonic() - start, 1),
            "error": reply.error,
        })
        log.info("model call %d: %s", number, reply.stop_reason)
        if reply.raw is not None:
            run.conversation.append({"role": "assistant", "raw": reply.raw})

        if reply.stop_reason == "TOOL_CALLS":
            message = {"role": "tool", "results": []}
            run.conversation.append(message)
            for call in reply.tool_calls:
                message["results"].append(use_tool(run, tools, call))
                if tools.verdict is not None:
                    return None
        elif reply.stop_reason == "DONE":
            if asked_for_verdict:
                return "NO_VERDICT: the model stopped twice without one"
            asked_for_verdict = True
            message = {"role": "user", "content": tools.reminder}
            run.conversation.append(message)
        else:
            return f"{reply.stop_reason}: {reply.error}".rstrip(": ")

        tokens = reply.input_tokens + reply.output_tokens + estimate_tokens(message)

    return f"CALL_LIMIT: no verdict after {max_calls} model calls"


def use_tool(run, tools, call):
    error = None
    try:
        content = tools.call(call.name, call.arguments)
    except ToolError as problem:
        content, error = f"Error: {problem}", type(problem).__name__
        run.bad_tool_calls += isinstance(problem, BadCall)
    log.info("  %s -> %s", call.name, content.partition("\n")[0][:100])
    return {"name": call.name, "arguments": call.arguments, "content": content, "error": error}


def estimate_tokens(messages):
    return len(json.dumps(messages)) // CHARACTERS_PER_TOKEN
