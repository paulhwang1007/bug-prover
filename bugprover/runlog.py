"""Save one run as JSON, with everything needed to understand or repeat it."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

RUNS = Path(__file__).resolve().parent.parent / "runs"


def save(run, *, case, variant, settings, limits, prompt_version, case_version, seconds, folder):
    now = datetime.now(timezone.utc)
    agents = [run, run.verifier] if run.verifier else [run]
    record = {
        "case": case,
        "case_version": case_version,
        "variant": variant,
        "model": settings,
        "limits": limits,
        "prompt_version": prompt_version,
        "finished_at": now.isoformat(timespec="seconds"),
        "proposed_verdict": run.proposed_verdict,  # Before any verifier.
        "verdict": run.verdict,
        "failure": run.failure,
        "traceback": run.traceback,
        "seconds": round(seconds, 1),
        "input_tokens": sum(call["input_tokens"] for each in agents for call in each.model_calls),
        "output_tokens": sum(call["output_tokens"] for each in agents for call in each.model_calls),
        "cost_usd": 0,  # shortcut: every model so far is free, add prices with the first paid one
        "bad_tool_calls": sum(each.bad_tool_calls for each in agents),
        "model_calls": run.model_calls,
        "tools": run.tools,
        "conversation": run.conversation,
        "verifier": vars(run.verifier) if run.verifier else None,
    }
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now:%Y%m%d-%H%M%S}-{uuid4().hex[:6]}.json"
    path.write_text(json.dumps(record, indent=2))
    return path


def fingerprint(*parts):
    """A short code that changes whenever any of the text or bytes does."""
    digest = hashlib.sha256()
    for part in parts:
        data = part.encode() if isinstance(part, str) else part
        digest.update(len(data).to_bytes(8, "big") + data)
    return digest.hexdigest()[:12]
