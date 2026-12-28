"""A derived index over one mind, so that recall and attention read a few records and not all of them.

It holds which revision is current, which words lead to a record, and when and with whom a memory was kept. Nothing
here is evidence. It follows the record log change by change. If it is missing, damaged or of another version, it is
built again from the log.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

VERSION = 2
THINGS = ("semantics", "meanings")  # scopes whose entities and relationships are found by their words
TABLES = ("latest", "word", "memory", "telling", "leaning")
WORD = re.compile(r"[^\W_]+")
SCHEMA = """
CREATE TABLE IF NOT EXISTS state(version INTEGER, revision INTEGER);
CREATE TABLE IF NOT EXISTS latest(kind TEXT, key TEXT, scope TEXT, revision INTEGER, status TEXT,
    PRIMARY KEY(kind, key)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS by_scope ON latest(kind, scope, key);
CREATE TABLE IF NOT EXISTS word(scope TEXT, word TEXT, key TEXT, PRIMARY KEY(scope, word, key)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS word_of ON word(key);
CREATE TABLE IF NOT EXISTS memory(key TEXT PRIMARY KEY, kept_at TEXT, session TEXT, speaker TEXT, kind TEXT)
    WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS lately ON memory(kept_at);
CREATE INDEX IF NOT EXISTS lately_with ON memory(speaker, session, kept_at);
CREATE TABLE IF NOT EXISTS telling(word TEXT, key TEXT, foreseen INTEGER, PRIMARY KEY(word, key)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS telling_of ON telling(key);
CREATE TABLE IF NOT EXISTS leaning(target TEXT, key TEXT, PRIMARY KEY(target, key)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS leaning_of ON leaning(key);
"""


class Index:
    """One SQLite file beside the log."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._open()

    def _open(self):
        self.db = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None, timeout=30)
        try:
            self.db.execute("PRAGMA journal_mode = WAL")
            self.db.execute("PRAGMA synchronous = OFF")  # a lost index is only built again
            self.db.executescript(SCHEMA)
            held = self.db.execute("SELECT version FROM state").fetchone()
        except sqlite3.DatabaseError as error:
            if isinstance(error, sqlite3.OperationalError) and "locked" in str(error):
                raise
            self._discard()
            return self._open()
        if held is not None and held[0] != VERSION:
            self._discard()
            return self._open()
        self.path.chmod(0o600)

    def _discard(self):
        self.db.close()
        for ending in ("", "-wal", "-shm"):
            try:
                Path(str(self.path) + ending).unlink(missing_ok=True)
            except PermissionError:  # on Windows, while another session has it open
                from .windows import empty

                return empty(self.path)

    def close(self):
        self.db.close()

    def clear(self):
        """Empty the index, so that the next use builds it again."""
        self.db.execute("BEGIN IMMEDIATE")
        for table in ("state", *TABLES):
            self.db.execute(f"DELETE FROM {table}")
        self.db.execute("COMMIT")

    def _seen(self) -> int:
        row = self.db.execute("SELECT revision FROM state").fetchone()
        return row[0] if row else 0

    def catch_up(self, store) -> None:
        """Take in the changes published since the last use. The caller holds the store's published state."""
        now = store.revision()
        if self._seen() == now:
            return
        self.db.execute("BEGIN IMMEDIATE")
        try:
            seen = self._seen()
            if seen > now:  # the log was replaced by an earlier one, as after a restore
                for table in TABLES:
                    self.db.execute(f"DELETE FROM {table}")
                seen = 0
            latest = {}
            for change in store.changes(seen):
                for kind, key, revision in change["refs"]:
                    latest[kind, key] = max(revision, latest.get((kind, key), 0))
            for (kind, key), revision in latest.items():
                self._take(store.entry(kind, key, revision))
            self.db.execute("DELETE FROM state")
            self.db.execute("INSERT INTO state VALUES (?, ?)", (VERSION, now))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def _take(self, entry: dict) -> None:
        from .attention import words
        from .retention import UNDERSTANDING

        kind, key, revision = entry["ref"]
        scope = entry["scope"]
        self.db.execute("INSERT OR REPLACE INTO latest VALUES (?, ?, ?, ?, ?)",
                        (kind, key, scope, revision, entry.get("status")))
        if kind in ("entity", "relationship") and scope in THINGS:
            told = [entry["attributes"].get(name) or "" for name in ("name", "label", "aliases", "description", "sense", "definition", "usage")
                    ] if entry.get("attributes") else [row[name] or "" for row in entry.get("accounts", ()) for name in ("label", "meaning", "context", "perspective")]
            self.db.execute("DELETE FROM word WHERE key = ?", (key,))
            self.db.executemany("INSERT INTO word VALUES (?, ?, ?)", [(scope, word, key) for word in words(" ".join(told))])
        if kind != "source":
            return
        self.db.execute("DELETE FROM word WHERE key = ?", (key,))
        self.db.executemany("INSERT INTO word VALUES (?, ?, ?)",
                            [(scope, word, key) for word in self.terms(entry["text"])])
        if scope == UNDERSTANDING and key.endswith("-record"):
            self._remember(key.removesuffix("-record"), json.loads(entry["text"]))

    def _remember(self, key: str, record: dict) -> None:
        from .attention import words

        for table in ("memory", "telling", "leaning"):
            self.db.execute(f"DELETE FROM {table} WHERE key = ?", (key,))
        if record.get("withdrawn"):
            return
        self.db.execute("INSERT INTO memory VALUES (?, ?, ?, ?, ?)",
                        (key, record["retained_at"], record["session"], record["attribution"], record["kind"]))
        said = words(record["statement"] + " " + (record.get("context") or ""))
        foreseen = words(record.get("useful_when") or "") - said
        self.db.executemany("INSERT INTO telling VALUES (?, ?, ?)",
                            [(word, key, 0) for word in said] + [(word, key, 1) for word in foreseen])
        targets = {ref[1] for ref in record["grounds"]} | {ref[1] for _, ref in record["relates"]}
        self.db.executemany("INSERT INTO leaning VALUES (?, ?)", [(target, key) for target in targets])

    # What the engine asks.

    @staticmethod
    def terms(text: str) -> set[str]:
        return {word.casefold() for word in WORD.findall(text) if len(word) >= 3}

    @staticmethod
    def first(text: str, terms: set[str]) -> int:
        return next(match.start() for match in WORD.finditer(text) if match.group().casefold() in terms)

    def latest(self, kind, scope, after, limit, status=None) -> list[tuple[str, int]]:
        return self.db.execute(
            "SELECT key, revision FROM latest WHERE kind = ? AND scope = ? AND key > ?"
            + (" AND status = ?" if status else "") + " ORDER BY key LIMIT ?",
            (kind, scope, after or "", *([status] if status else []), limit)).fetchall()

    def keys(self, kind, scope=None, after=None, limit=None) -> list[str]:
        where, values = "kind = ?", [kind]
        if scope is not None:
            where, values = where + " AND scope = ?", [*values, scope]
        rows = self.db.execute(f"SELECT key FROM latest WHERE {where} AND key > ? ORDER BY key LIMIT ?",
                               (*values, after or "", -1 if limit is None else limit))
        return [row[0] for row in rows]

    def search(self, scope: str, terms: set[str], limit: int) -> list[tuple[str, int]]:
        """Sources that share the most distinct words with a query, as the supplier ranks them."""
        if not terms:
            return []
        marks = ",".join("?" * len(terms))
        return self.db.execute(
            f"SELECT found.key, latest.revision FROM (SELECT key, COUNT(*) AS shared FROM word WHERE scope = ? "
            f"AND word IN ({marks}) GROUP BY key ORDER BY shared DESC, key LIMIT ?) AS found "
            "JOIN latest ON latest.kind = 'source' AND latest.key = found.key ORDER BY found.shared DESC, found.key",
            (scope, *sorted(terms), limit)).fetchall()

    def named(self, scope: str, terms: set[str], limit: int) -> list[tuple[str, str, int, int]]:
        """Things and relationships that share words with a query: kind, key, revision and how many words."""
        if not terms:
            return []
        return self.db.execute(
            f"SELECT latest.kind, latest.key, latest.revision, COUNT(*) AS shared FROM word JOIN latest ON latest.key = word.key AND latest.scope = word.scope "
            f"WHERE word.scope = ? AND latest.kind IN ('entity', 'relationship') AND word IN ({','.join('?' * len(terms))}) "
            "GROUP BY latest.kind, latest.key ORDER BY shared DESC, latest.kind, latest.key LIMIT ?", (scope, *sorted(terms), limit)).fetchall()

    def counted(self) -> dict[tuple[str, str, str], int]:
        """How many records there are of each kind, by scope and status."""
        return {(scope, kind, status or ""): number for scope, kind, status, number in self.db.execute(
            "SELECT scope, kind, status, COUNT(*) FROM latest GROUP BY scope, kind, status")}

    def revisions(self, scope: str, kind: str) -> int:
        """All revisions of all records of one kind."""
        return self.db.execute("SELECT COALESCE(SUM(revision), 0) FROM latest WHERE scope = ? AND kind = ?", (scope, kind)).fetchone()[0]

    def sorts(self) -> dict[str, int]:
        """How many memories there are of each kind."""
        return dict(self.db.execute("SELECT kind, COUNT(*) FROM memory GROUP BY kind"))

    # What attention asks.

    def memories(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM memory").fetchone()[0]

    def kept_by(self, moment: str) -> set[str]:
        """The memories whose latest wording was kept at a moment or before it. Withdrawn ones are not among them."""
        return {row[0] for row in self.db.execute("SELECT key FROM memory WHERE kept_at <= ?", (moment,))}

    def moved(self) -> list[tuple[str, int, bool]]:
        """The memories that have more than one revision, the latest first, with the latest revision and whether they were withdrawn."""
        return [(key, revision, bool(gone)) for key, revision, gone in self.db.execute(
            "SELECT substr(latest.key, 1, length(latest.key) - 7), latest.revision, memory.key IS NULL FROM latest LEFT JOIN memory ON memory.key || '-record' = latest.key "
            "WHERE latest.kind = 'source' AND latest.key LIKE '%-record' AND latest.revision > 1 ORDER BY memory.kept_at DESC, latest.key")]

    def held(self, keys) -> dict[str, int]:
        """The current revision of each of these memories that has not been withdrawn."""
        found = {}
        for key in keys:
            row = self.db.execute("SELECT latest.revision FROM memory JOIN latest ON latest.kind = 'source' AND "
                                  "latest.key = ? WHERE memory.key = ?", (f"{key}-record"[:80], key)).fetchone()
            if row:
                found[key] = row[0]
        return found

    def leaning_on(self, key: str) -> list[str]:
        """Memories that rest on this one, or are linked to it."""
        return [row[0] for row in self.db.execute("SELECT key FROM leaning WHERE target = ? ORDER BY key", (key,))]

    def telling(self, asked: set[str]) -> tuple[dict[str, int], list[tuple[str, str, int]]]:
        """How many memories hold each word, and the memories that hold any of the rarer ones.

        A word that very many memories share says little about any of them. Such a word is counted, and followed only
        when the message has nothing rarer.
        """
        spread = {word: count for word in sorted(asked) if (count := self.db.execute(
            "SELECT COUNT(*) FROM telling WHERE word = ?", (word,)).fetchone()[0])}
        rarest = sorted(spread, key=lambda word: (spread[word], word))
        followed = [word for word in rarest if spread[word] <= 500] or rarest[:1]
        rows = []
        for word in followed:
            rows += self.db.execute("SELECT word, key, foreseen FROM telling WHERE word = ?", (word,)).fetchall()
        return spread, rows

    def lately(self, limit: int, speaker: str | None = None, kinds=()) -> list[str]:
        """The newest memories. With a speaker, those from conversations in which that person was heard."""
        if kinds:
            rows = self.db.execute(f"SELECT key FROM memory WHERE kind IN ({','.join('?' * len(kinds))}) "
                                   "ORDER BY kept_at DESC, key LIMIT ?", (*kinds, limit))
        elif speaker is None:
            rows = self.db.execute("SELECT key FROM memory ORDER BY kept_at DESC, key LIMIT ?", (limit,))
        else:
            rows = self.db.execute(
                "SELECT key FROM memory WHERE EXISTS (SELECT 1 FROM memory AS heard WHERE heard.speaker = ? "
                "AND heard.session = memory.session) ORDER BY kept_at DESC, key LIMIT ?", (speaker, limit))
        return [row[0] for row in rows]
