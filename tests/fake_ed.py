#!/usr/bin/env python3
"""A few verses behind Ed's inquiry command line, for tests without Ed's corpus.

The answers have the shapes that Ed gave at the revision in the supplier manifest.
"""

import hashlib
import json
import os
import sys
from pathlib import Path


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def answer(data, operation, asked):
    if operation == "explore chapter":
        rows = [{"reference": ref, "text": row["english"], "source_references": [ref]}
                for ref, row in data["verses"].items() if ref.rsplit(".", 1)[0] == asked["reference"]]
        return {"verses": rows}
    if operation == "verses":
        return {"verses": [{"reference": ref, "words": [
            {"occurrence_id": f"occ:scr1894:{ref}.{n}", "surface": word}
            for n, word in enumerate(data["verses"][ref]["original"].split())]} for ref in asked["references"]]}
    if operation == "relationships":
        return {"relationships": data["stated"].get(asked["reference"], [])}
    if operation == "resembling":
        return {"new": {"passages": data["resembling"]}, "old": {"passages": []}}
    sys.exit(f"error: a session does not run {operation}")


def main():
    store = Path(os.environ["ED_CORPUS"])
    data = json.loads(store.read_text())
    operation, options = sys.argv[2], dict(zip(sys.argv[3::2], sys.argv[4::2], strict=True))
    given = json.loads(sys.stdin.read() or "null")
    sessions = data.setdefault("sessions", {})
    if operation == "inquiry_open":
        name = "inquiry:" + digest([given, len(sessions)])[:20]
        sessions[name] = {"asked": given, "queries": [], "closed": False}
        out = {"session_id": name, "data": {"source_revisions": "test"}, "tools": {}}
    else:
        session = sessions[options["--session"]]
        if operation == "inquiry_run":
            if session["closed"]:
                sys.exit("error: that session is closed")
            result = answer(data, given["operation"], given["parameters"])
            session["queries"].append({**given, "digest": digest(result)})
            out = {"number": len(session["queries"]) - 1, "kept": {"digest": digest(result)}, "result": result}
        elif operation == "inquiry_close":
            session["closed"], out = True, {}
        else:
            out = {"queries": [{"number": n, "same": digest(answer(data, q["operation"], q["parameters"])) == q["digest"]}
                               for n, q in enumerate(session["queries"])]}
    store.write_text(json.dumps(data))
    print(json.dumps(out))


main()
