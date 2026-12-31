# How a mind is stored

A mind is kept in Tirzah's record log, `tirzah.record_log.RecordLog`, at the revision in `src/abigail/data/suppliers.json`.
Abigail's part is `src/abigail/mind_log.py`, `mind_index.py` and `moving.py`.

## Where it is now

| File | Is |
| --- | --- |
| `log/records.jsonl` | The mind. Text, one entry to a line, only ever added to |
| `log/index.sqlite`, `log/recall.sqlite` | Tirzah's index, and Abigail's for finding memories by their words. Both can be deleted, and are made again |
| `tasks/records.jsonl` | The tasks, kept by Jethro in a log of the same kind |

Tirzah's semantic engine, which Abigail uses for everything, expects a store that gives it the whole state and takes the whole state back.
The record log is not such a store. `LogStore` stands between them: it reads only what is asked for, and writes only what changed. It was
tested beside the supplier's own store with the same random edits, and gave the same answers.

| Memories | Log | Prompt hook | Recall | Keeping one |
| ---: | ---: | ---: | ---: | ---: |
| 400 | 1.2 MB | 42 ms | 6 ms | 71 ms |
| 3,000 | 9.2 MB | 52 ms | 8 ms | 87 ms |
| 10,000 | 30.8 MB | 62 ms | 13 ms | 91 ms |

The older file held about 400 memories, in 1 MiB. The indexes take about seven times the space of the log.
Starting the hook's process adds about 0.3 s, whatever the size. `scripts/measure-m37.py` measures all of this.

## Moving an existing mind

`abigail setup` does it. It builds the log beside the old file, compares the two whole, and only then uses the log. Every key, revision, date,
ground and history is kept. The old file stays as `mind-before-the-log.json` until you delete it. If it is interrupted, run it again.
An older Abigail refuses a mind that has moved, and does not start an empty one.

## What Abigail needs from its store

| # | Requirement | State |
| --- | --- | --- |
| 1 | A thing keeps its identity when its wording changes | Met |
| 2 | Evidence never changes, and an assertion names the exact revision it rests on | Met |
| 3 | Relations carry a type, direction, context and grounds | Met |
| 4 | Finding what connects to several records costs in proportion to the answer | Met |
| 5 | "What do we hold now?" and "what did we hold then?" are both direct questions | Met |
| 6 | Reading many current records of a kind takes one call | Met by Abigail's own index |
| 7 | Scopes hide what a reader may not see | Met by the engine. Anyone who can read the directory can read all of it |
| 8 | Several sessions can read while one writes, and a writer with an old view is told | Met |
| 9 | A change to several records happens whole or not at all, and survives a crash | Met, tested by killing writers. A memory and a task are two changes, and an interruption between them is [made good](jethro-and-the-agenda.md) |
| 10 | The records are portable text, and any index can be rebuilt | Met |
| 11 | A refusal leaves the store as it was | Met |
| 12 | A record can be removed for good | **Not met.** [Withdrawing](memory-and-privacy.md) hides words and does not erase them |

**For Tirzah to consider:** removal for good, a store for its own semantic engine over the record log, and a search by words in the ledger. Abigail
supplies the last two for itself. What a change reaches now comes from Tirzah.

## What is kept, and what is made again

A backup is one archive. `checkpoint.json` inside it names the commit each authoritative log had reached while those logs were held still.
Derived indexes are not in the archive. They are rebuilt from the log. The archive is not encrypted. Its file mode is `0600`.

| Class | What | How it is kept |
| --- | --- | --- |
| Authoritative | `log/records.jsonl`, the cognitive record log | Append-only Tirzah log. A backup holds its lock, then records the last completed commit and the hash of the file |
| Authoritative | `tasks/records.jsonl`, the task record log | The same kind of log, written by Jethro. The position up to which it has followed the cognitive log is a feed record in this log |
| Authoritative | `profile.json` | Identity, domain, and configuration, including paths that belong to one computer |
| Authoritative | `execution.json`, `execution-claims.jsonl` | Which installation may claim work, and each attempt, written before the work. Absence of `execution.json` means this installation may claim work |
| Authoritative, historical | `mind-before-the-log.json` | The document a mind used before the record log, when that move has not yet discarded it |
| Derived | `index.sqlite`, `recall.sqlite`, `manifest.json` | Rebuilt by checking the log. Left out of a backup |
| Recoverable external | The exchange folder | Outside the mind. What was taken in is in the record log. A file that is still only in the inbox is not in the archive |
| Machine-specific | `turns/`, `host/`, `given/` | The next launch writes them again. Left out of a backup |
| Operational | `care.jsonl`, `events.jsonl`, `reports.jsonl`, `exchange-worker/state.json` | Copied. `events.jsonl` is not held by the checkpoint locks, and understanding does not rest on it. The worker state is a processing checkpoint, not the cognitive record |
| Transient | Lock files | Not the mind. Left out |

A memory and the task that follows it are still two commits. The checkpoint records both positions, so a restore can catch the tasks up instead of guessing. Incremental replay, a branch, a seed and a replica are not built here. The commit positions are what those would start from.

Writes that do not take `authority.lock` or the log locks: the hook's `events.jsonl`, `care.jsonl` apart from a backup's own note, and `reports.jsonl`. A backup says so. It does not pretend those files were held still.

## A later change to what is stored

This tranche does not migrate old records into a new shape, and it does not enrich what a mind understood. A later change that affects what is stored says:

- which earlier record and operation formats it can still read
- what a missing older field means. Missing is not false, not neutral, and not done
- any default, and why that default is warranted
- whether the change is only a new representation of the same facts, or new understanding
- whether older records must be filled in
- how far that filling has got, when it is finished, and how it is recovered if it stops
- whether ordinary use is safe while some records are not yet filled in

A new representation is determined by the old bytes. New understanding is written as its own record, with where it came from, how sure it is, and the revision it was made at, so a later replay reads that record instead of inferring it again. Missing evidence is left missing.
