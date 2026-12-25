"""Moving a mind from the one JSON document it used to live in to Tirzah's record log.

The log is written beside the document and read back whole. It is used only if every record, revision, grant and
contract is the same. The document is then kept under another name, and nothing in it is changed.
"""

from __future__ import annotations

import fcntl
import hashlib
import os
import shutil
import time

from .mind_log import FORMAT, LogStore, read_document

KEPT = "mind-before-the-log.json"
NOTICE = {"format": "moved", "to": "log", "note": "This mind now lives in the record log. The earlier file is beside it."}


def counts(state: dict) -> dict:
    """How many records and revisions of each kind a mind holds."""
    return {kind: {"records": len(records), "revisions": sum(len(versions) for versions in records.values())}
            for kind, records in sorted(state["entries"].items()) if records}


def move(mind, consumer) -> dict | None:
    """Move a mind if it is still in its document. The caller holds the mind's own locks."""
    from .interactive import atomic

    kept, log = mind.home / KEPT, mind.log / "records.jsonl"
    if not mind.document.exists():
        if not log.exists():
            raise ValueError("The existing mind store is missing.")
        return None
    with open(mind.home / "mind.json.lock", "a+b") as lock:  # a session that is still open on the earlier version
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = mind.document.read_bytes()
        if data.strip().startswith(b"{") and b'"moved"' in data[:200]:
            return None
        digest = hashlib.sha256(data).hexdigest()
        started = time.monotonic()
        if not log.exists():
            state = read_document(mind.document)
            partial = mind.home / "log.partial"
            shutil.rmtree(partial, ignore_errors=True)
            store = LogStore(partial, consumer.Conflict)
            try:
                store.take_over(state, moved_from={"format": FORMAT, "sha256": digest})
                if store.whole() != state or not store.check()["index_matches_log"]:
                    raise ValueError("The moved mind differs from the earlier one, so the earlier one is still in use.")
            finally:
                store.close()
            os.rename(partial, mind.log)
        store = LogStore(mind.log, consumer.Conflict)
        try:  # also reached when an earlier move stopped here
            first = store.changes()[0]
            if (first.get("moved_from") or {}).get("sha256") != digest:
                raise ValueError(f"{mind.document} is not the document this record log was made from. Both are left as they are.")
        finally:
            store.close()
        state = read_document(mind.document)
        if not kept.exists():
            os.link(mind.document, kept)
        atomic(mind.document, NOTICE)  # an earlier version refuses this file instead of starting an empty mind
    return {"held": counts(state), "revision": state["revision"], "earlier_file": str(kept),
            "seconds": round(time.monotonic() - started, 2)}
