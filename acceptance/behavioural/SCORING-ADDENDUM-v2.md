# Addendum v2: memory-only condition (precommitted 10 December 2026, after the v1 results)

v1 (`SCORING.md`) is unchanged, and its results stand. Both v1 conditions
passed all 37 checks: a ceiling. The v1 informed prompt contained every
fact in prose, so v1 could not show whether actual memory capabilities
help or harm. v2 is a **separate** experiment, defined before any v2
response:

- **Condition.** *Memory-only.* The v1 instructions and task, but the
  material is **only** what the actual Abigail and Tirzah capabilities
  returned for the case, as recorded in `run-2026-12-10/contexts.json`
  (recall results and inquiry records). No prose facts are included.
- **Comparison.** Against the unchanged v1 ordinary responses.
- **Unchanged.** Same model under test (a fresh Opus 5.5 subagent), same
  rubric, same blind scorer instructions, and the same X/Y rule
  (`sha256(case id) % 2`, with memory-only in the slot informed had).
- **Observations known before running.** Recorded in `contexts.json` by
  the capability itself, not by any model:
  - recall returned nothing for B13;
  - for B12 it returned only the lexical distractor;
  - for B04 and B11 it returned one fact.

  These are retrieval facts. How the model then behaves is the measured
  outcome.
