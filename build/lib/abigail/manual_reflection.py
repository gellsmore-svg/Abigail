"""Operator-run Codex reflection with an exact single-work budget."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .interactive import ADMIN
from .optional import DEBORAH, REFLECTIONS, _load, reflect_once, stage_reflection


def stage(mind, root, key, file):
    tz, _ = mind.open()
    data = json.loads(file.read_text())
    if not isinstance(data, dict) or set(data) != {"purpose", "question", "context", "alternatives", "grounds"}:
        raise ValueError("Supply one bounded inquiry subject, purpose, alternatives and exact sources.")
    data["grounds"] = tuple(tz.Ref(*ref) for ref in data["grounds"])
    data["alternatives"] = tuple(data["alternatives"])
    return stage_reflection(mind, root, key, **data).data()


def work_record(mind, key):
    _, engine = mind.open()
    ref = engine.latest(ADMIN, REFLECTIONS, "work", key)
    return engine.read(ADMIN, ref)


def release(mind, root, key, revision, reason):
    tz, engine = mind.open()
    module = _load("deborah.runtime.inquiry", root, DEBORAH)
    result = module.release_interrupted(
        engine, ADMIN, REFLECTIONS, tz.Ref("work", key, revision), reason=reason,
    )
    if "work" in result:
        result["work"] = result["work"].data()
    return result


def execute(mind, root, key, revision, project: Path, model: str):
    tz, _ = mind.open()
    work = tz.Ref("work", key, revision)

    def investigate(payload, records):
        prompt = (
            "Use only the following explicitly disclosed sources. Do not use tools. "
            "Return only a JSON object with disposition (learned, no-change, non-progress, or deferred), "
            "reason, learning (text list) and reopening (text list). Ground statements in exact source keys. "
            "Identify discriminating reopening evidence, where pertinent. Produce advisory findings.\n"
            + json.dumps({
                "inquiry": payload, "sources": [
                    {k: record[k] for k in ("ref", "sha256", "text")} for record in records
                ],
            }, ensure_ascii=False)
        )
        try:
            result = subprocess.run(
                ["codex", "exec", "--ephemeral", "--disable", "apps", "--disable", "plugins",
                 "-C", str(project.resolve()), "-s", "read-only", "-c", 'approval_policy="never"', "-m", model, "-"],
                input=prompt, capture_output=True, text=True, timeout=120, check=True,
            )
        except (subprocess.SubprocessError, OSError) as error:
            raise OSError("The authorised Codex route did not return a response.") from error
        try:
            return json.loads(result.stdout)
        except ValueError:
            return None

    outcome = reflect_once(mind, root, work, authorize=lambda ref, _: ref == work, investigate=investigate)
    for field in ("claim", "work"):
        if field in outcome:
            outcome[field] = outcome[field].data()
    return outcome
