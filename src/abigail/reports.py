"""What a person noticed about how Abigail behaves, kept beside the mind and not in it.

A report is about Abigail, so it is not memory, and it changes nothing that is remembered. It stays on this machine.
``shared`` leaves out whatever the mind holds, so that a person can read it through and pass it on.
"""

from __future__ import annotations

import json
import platform
import time

from . import __version__, refs, suppliers

KINDS = {
    "kept-needlessly": "It kept something that was not worth keeping.",
    "forgot": "It did not remember, or did not bring up, something it should have.",
    "bad-suggestion": "A suggested task was unhelpful, or came at the wrong moment.",
    "wrong-person": "It put words, work or a commitment to the wrong person.",
    "missing-link": "Two things that belong together were not connected.",
    "slow": "Something was slow or did not work.",
    "work-not-updated": "Understanding changed, and the work did not follow.",
    "good": "Something worked well and should stay as it is.",
    "other": "Anything else.",
}


def report(mind, kind: str, words: str, about: str | None = None) -> dict:
    """Keep one observation, with what helps to look into it."""
    if kind not in KINDS:
        raise ValueError("Choose one of: " + ", ".join(KINDS))
    if not words.strip() or len(words) > 1000:
        raise ValueError("Say what happened, in at most 1000 characters.")
    if about and not refs.written(about):
        raise ValueError("--about takes a whole reference, as 'abigail look' shows it.")
    delivered = suppliers.distribution() or {}
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kind": kind, "words": words.strip(), "about": about,
           "abigail": __version__, "distribution": delivered.get("version"), "system": platform.platform(terse=True), "speed": speed(mind)}
    with (mind.home / "reports.jsonl").open("a", encoding="utf-8") as kept:
        kept.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"status": "noted", **row}


def reported(mind) -> list[dict]:
    """Every report, oldest first."""
    path = mind.home / "reports.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def speed(mind) -> dict:
    """How long the last messages waited for Abigail."""
    took = sorted(row["ms"] for row in mind.events(200, whole=True) if row.get("ms") is not None and row["event"] == "UserPromptSubmit")
    return {"messages": len(took), "usual_ms": took[len(took) // 2], "slowest_ms": took[-1]} if took else {"messages": 0}


def shared(rows: list[dict]) -> str:
    """The reports as text to pass on. The reporter's own words are in it, and nothing from the mind."""
    lines = ["Read this through before you pass it on. It holds your own words, and nothing that the mind remembers.", ""]
    for kind, meaning in KINDS.items():
        chosen = [row for row in rows if row["kind"] == kind]
        if chosen:
            lines += [f"## {kind} ({len(chosen)})", "", meaning, ""]
            for row in chosen:
                thing = f" About a {refs.parse(row['about']).kind}." if row.get("about") else ""
                pace = f" Usual wait {row['speed']['usual_ms']} ms, longest {row['speed']['slowest_ms']} ms." if row["speed"]["messages"] else ""
                lines.append(f"- {row['at'][:10]}, Abigail {row['abigail']}, {row['system']}: {row['words']}{thing}{pace}")
            lines.append("")
    return "\n".join(lines).strip() if rows else "Nothing has been reported."
