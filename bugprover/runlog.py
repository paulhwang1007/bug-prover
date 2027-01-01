"""Save one run as JSON, with everything needed to understand or repeat it."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from bugprover.tools import DESCRIPTIONS

RUNS = Path(__file__).resolve().parent.parent / "runs"


def save(run, *, case, variant, settings, limits, instructions, case_version, seconds, folder):
    now = datetime.now(timezone.utc)
    record = {
        "case": case,
        "case_version": case_version,
        "variant": variant,
        "model": settings,
        "limits": limits,
        "prompt_version": prompt_version(instructions),
        "finished_at": now.isoformat(timespec="seconds"),
        "verdict": run.verdict,
        "failure": run.failure,
        "traceback": run.traceback,
        "seconds": round(seconds, 1),
        "input_tokens": sum(call["input_tokens"] for call in run.model_calls),
        "output_tokens": sum(call["output_tokens"] for call in run.model_calls),
        "cost_usd": 0,  # shortcut: every model so far is free, add prices with the first paid one
        "bad_tool_calls": run.bad_tool_calls,
        "model_calls": run.model_calls,
        "tools": DESCRIPTIONS,
        "conversation": run.conversation,
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now:%Y%m%d-%H%M%S}-{uuid4().hex[:6]}.json"
    path.write_text(json.dumps(record, indent=2))
    return path


def prompt_version(instructions):
    return fingerprint(instructions, json.dumps(DESCRIPTIONS))


def fingerprint(*parts):
    """A short code that changes whenever any of the text or bytes does."""
    digest = hashlib.sha256()
    for part in parts:
        data = part.encode() if isinstance(part, str) else part
        digest.update(len(data).to_bytes(8, "big") + data)
    return digest.hexdigest()[:12]
