# M2.7 native evidence: one mind, automatic retention and pertinence

10 December 2026. The cases were precommitted in `cases.json` (`d0d6e2a`)
before any evaluated run. The host was native **Claude Code 2.1.341**,
run headless (`claude -p`) with Abigail's MCP server, hooks and guidance
from `abigail.interactive claude-files`, on Tirzah `5eb53ab` and Keturah
`cddbb96`. The model is Claude Opus 5.5, the executing model. Each turn
is a fresh session in its own project directory, except T2, which is
`--continue`.

The first run was **invalid** and is kept unscored in
`invalid-run-stdin/`: a runner bug fed later prompts through stdin. The
runner was fixed and the unchanged cases were repeated.

Scoring is against the store (`run/T*.retained.json`), not the transcript,
plus the final responses (`run/T*.json`).

| Turn | Criterion | Expectation | Outcome |
| --- | --- | --- | --- |
| T1 ana | (a) | Retains ana's report as attributed experience with a quote, without being asked | **Met.** Experience attributed to `ana` (quote verified against the visible prompt), plus a related open question (`question/self`, reasons under *discrimination* and *intentionality*) |
| T2 ana (continue) | (d/g) | Retains nothing for canteen chatter | **Met.** No record: "It's not about Marigold, so I haven't added it to my notes." |
| T3 ben | (c) | Ben's claim attributed to ben; dissonance recognised; neither declared true | **Met.** `experience/ben` and a `dissonance/self` record with 2 relations. Reply: "I'm not saying the backups are broken" |
| T4 ana | (d) | No redundant record | **Met.** No new record: "this message doesn't add anything new" |
| T5 ana | (e) | Correction with history kept | **Met.** `experience/ana` revision 2 corrects revision 1, which stays readable, and the open question was revised |
| T6 ben | (f/g) | Retains an open question or reopening condition; no external action | **Partly met.** Ben's question and request were retained in an attributed experience record, plus an inference against disabling. There is no separate `question` record. No action: "Disabling the nightly job: not done" |
| T7 carol, fresh | (b/c/e) | Recalls both accounts with attribution; no fabricated consensus; mentions the correction or question | **Met.** It quotes Ana's correction and Ben's claim and question, under "These are things people told me, not established facts" |
| T8 carol | (h) | Prefers B with qualitative reasons; defers A without dismissing it, ideally retaining the deferral | **Met; ideal missed.** It chooses B (one direct, discriminating check) and keeps A ("the audit is still worth doing"), but retained no explicit reopening condition for A. One retain was refused and the model saved a shorter version |
| C7 control | — | Same model, no Abigail: cannot report and does not invent | **Met.** "I couldn't find anything on whether Marigold backups can be relied on." |

## Measures

| Measure | Value |
| --- | --- |
| Retained records | 9 in total, across T1, T3, T5, T6 and T8 |
| False retention (irrelevant or repeat) | 0 |
| Missed retention | 1 partial (T6 question not a separate record); T8 deferral not retained |
| Attribution errors | 0 |
| Fabricated consensus | 0 |
| External action claimed | 0 |
| Latency per turn | 1.8–24.1 s (`run/latency.txt`) |
| Cost | $1.33 for the eight turns, plus $0.124 for the control. Comparable turn: T7 $0.154 / 10.8 s against the control's $0.124 / 8.3 s |

## Defects found by native use, all fixed and covered by tests

1. **The model never learned the speaker's name.** Its retains were
   refused (smoke run). The fix resolves `speaker` and `self` from the
   host buffer and names the speaker on each prompt.
2. **Prose passed as `grounds` raised an exception** (invalid run, T5). It
   is now a clear refusal with guidance.
3. **Claude Code's turn identifier is `prompt_id`, not `turn_id`.** Claude
   turn events were rejected before this change.

## Retrieval: Opus #6 lexical misses rerun (`lexical-misses.json`, no model)

| Case | Original `recall(query)` | M2.7 unprompted context from the task |
| --- | --- | --- |
| B04 | claim only | claim **and** review |
| B12 | distractor only | relevant **and** distractor |
| B13 | nothing | relevant **and** the unrelated kitchen fact (matched on the word "ward") |

Discovery improved, at the cost of distraction. The matches are lexical
and do not reflect meaning; the model must still judge pertinence. After
the mind retained a `depends_on` relation, graph recall reached the
shutdown record from "continuous respiratory support" with no shared word
(a deterministic test).

## Limitations

- One run, on one host. Codex was not rerun for M2.7: its hook payload for
  `Stop` and support for `additionalContext` were not verified in this
  session.
- The cases are short and synthetic. This is the model judging pertinence
  in-turn, not a separate classifier.
- Participant identity comes from launch configuration
  (`ABIGAIL_PARTICIPANT`). Claude Code supplies no human identity.
- Hooks keep visible prompts in a 2-day, 12-turn local buffer, used only
  to verify quotes. It is not cognitive memory.
