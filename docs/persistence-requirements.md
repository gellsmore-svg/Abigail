# What Abigail needs from Tirzah's storage

Written for the work on Tirzah's semantic ledger and record log (Tirzah #94, #95 and #97). It says what Abigail needs and leaves the
design to Tirzah. Abigail has not moved, and does not extend the present store.

## Where it is now

Abigail keeps a mind in Tirzah's experimental JSON store at the pinned revision. Measured on 24 December 2026 with short, invented
memories, a third of them linked:

| Memories | File | Prompt hook | Keeping one |
| ---: | ---: | ---: | ---: |
| 25 | 89 KB | 0.09 s | 0.03 s |
| 100 | 346 KB | 0.15 s | 0.07 s |
| 200 | 689 KB | 0.22 s | 0.12 s |
| 300 | 1,034 KB | 0.34 s | 0.23 s |
| 305 | full, 1 MiB | reads still work | refused |

Every write rewrites the whole file, and every read parses it. Of the full file, 61% was sources, 29% was work records and 9% was entities and assertions.
Host events were most of the work records. They are now in a log beside the mind, and the same memories then took 263 KB at 100 and
524 KB at 200, which suggests about 400 before the store is full. Existing minds keep the space their old events take.

**Nothing is lost silently.** From 80% full, each session is told once. A write that does not fit is refused whole, the file stays as
it was, and the person is told what was not kept. `abigail doctor` shows the figure. This is tested.

## Needed

| # | Requirement | Because |
| --- | --- | --- |
| 1 | A thing keeps its identity when its wording, name or description changes | Corrections and changes of meaning are the ordinary case |
| 2 | Evidence never changes, and an assertion names the exact revision it rests on | "Is this still supported?" has to have an answer |
| 3 | Relations carry a type, direction, context and grounds, in vocabularies that the consumer defines | Abigail's relations and Mahalath's senses must not collide |
| 4 | Finding what connects to several records in a few steps, within a bound, costs in proportion to the answer and not to the store | It happens in the hook before every message |
| 5 | "What do we hold now?" and "what did we hold then, and why did it change?" are both direct questions | Neither may be rebuilt from text |
| 6 | Reading many current records of a kind takes one call | Abigail now reads them 32 at a time |
| 7 | Scopes hide what a reader may not see, including that it exists | Several consumers share a store |
| 8 | Several sessions can read while one writes. A writer with an old view is told so | Claude Code and Codex can be open at once |
| 9 | A change to several records happens whole or not at all, and survives a crash | A memory and its grounds belong together |
| 10 | The authoritative records are portable text in a documented form. Any index can be deleted and rebuilt with the same result | A person's memory should outlast a program and a database |
| 11 | A limit is reported before it is reached, and a refusal leaves the store as it was | See above |
| 12 | A record can be removed for good on request, leaving a mark that something was removed | [Withdrawing](memory-and-privacy.md) now hides words and does not erase them. It conflicts with 2, so it needs a deliberate answer |

SQLite, JSONL or anything else is a way to meet these. None of them is the model of meaning.

## Moving an existing mind

1. Read the old store and write the new one beside it. Never convert in place.
2. Keep every key, revision number, date and history. Agenda, enquiry and scrutiny records cite exact revisions.
3. Check it: the same current records, the same history for each, the same recall for a fixed set of questions, and the same grounds.
4. Keep the old file until the person deletes it. `abigail backup` makes the copy.
5. Abigail reaches storage through `LocalMind.open()` and Tirzah's engine. Only code that reads `mind.json` directly has to change:
   `capacity()` and `backup` and `restore`.

## Order

Tirzah settles and merges its format. Abigail then tries it on copies of real minds with the checks above, and repins in a separate change.
