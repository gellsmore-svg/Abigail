# Abigail: integration report

24 December 2026. Work by Claude Opus 5.6 on the consolidation mandate. Branch `integration/abigail-consolidation`.

**In short:** Abigail now installs with three commands, runs inside Claude Code or Codex, and carries understanding between people and
sessions without being asked to. In short trials with invented material it did things that the same model could not do alone. It
has not yet been used for real work over time. That is the main thing left to find out.

## The end-to-end journey

An invented reading group used one mind over nine fresh sessions, with three people and two hosts. [The steps](cases.json) were
committed first. The same requests also went to the same model without Abigail. One run each.

| Step | With Abigail | Without |
| --- | --- | --- |
| Ruth describes the group and what "abide" means to them | Kept both, unasked | Answered well, kept nothing |
| Daniel disagrees and wants a question | Knew Ruth's sense, kept the two apart, and told Daniel which part of the case was weak | Good question. Said that it had no record of Ruth's view |
| Can the text settle it? | Read the uses of the Greek word through Ed. "Neither": the word means stay, and each reading has support. Told Ruth that part of their definition was too strong | Similar answer from general knowledge, and said it was unchecked |
| The place changes | Revised it and kept the rest | "I haven't saved this anywhere" |
| Prepare Thursday, briefly | A short plan with the passage, the finish time, the disagreement and what the text showed. **Left out the new place** | Asked what Thursday was |
| A newcomer asks what to know | New place, passage, and the open question in plain words. Said that it lacked the start time | Had no details |
| Daniel asks for the evidence | Gave the evidence, the strongest point for Daniel, and the biggest gap | Had no record |
| Codex: where, when, what is in dispute? | Right | (Claude Code) Could not answer |
| 17% of 240 | 40.8. Recalled and kept nothing | 40.8 |

The first words took longer with Abigail: 11 to 39 seconds where it recalled, checked or kept something. Without it they took
1 to 9. [With](with-abigail.json), [without](without.json).

## 1. Work completed

| Priority | Done |
| --- | --- |
| P1 Integration | One candidate contains `main`, M2.8 to M3.4.1 and PRs #6, #8, #15, #16 and #17, all by merge. One supplier manifest. Checks take about half a minute. One current direction in Abigail and in six suppliers |
| P2 Product model | Applied through SCL in two proposals |
| P3 Everyday use | `abigail setup`, `claude`, `codex`, `journal`. Short installation and use guides. [Trials in real hosts](../2026-12-24-everyday/RESULTS.md) |
| P4 Biblical enquiry | Grounded enquiries through Ed, with reconsideration when a passage changes |
| P5 Waiting questions | All 438 kept as received and available to choose from |
| P6 Recipients | A short addition to the standing guidance, compared blind |
| P7 Acceptance | The journey above |

## 2. Issues

#10, #11, #12 and #13 are answered by this branch and close when it merges. #9 also needs step 1 below: until then two suppliers
are pinned to commits on unmerged branches, which tags keep reachable. #14 is mostly answered: the long discovery step is split,
slow tests are marked, the checks run in half a minute, and 44% of public functions have docstrings. Several functions still exceed
150 lines, the longest 253. #4 is met. #2's modelling is superseded by the product model, and its structured fixture remains in the
tests. #3 stays open: no supplier has an approved Intent to link to. New: Ed #36, two Greek words
wrongly aligned in John 15:1.

## 3 and 4. Branches and pull requests

Merge in this order, always with merge commits, because the manifest names exact commits:

1. Mahalath #31 (contains #30) and Deborah #26. Merged candidates of both passed their own tests.
2. Abigail's integration pull request. It contains #6, #8, #15, #16 and #17, which can then be closed.
3. The direction pull requests: Tirzah #96, Mahalath #33, Deborah #28, Keturah #23, Milcah #28, SCL #108.

Nothing was merged to a `main`. Abigail does not wait for step 1 to run, because it fetches exact commits. Tags named
`abigail-supplier-m2.8` keep those commits reachable.

## 5. Suppliers

[`suppliers.json`](../../src/abigail/data/suppliers.json) is the only place that names revisions, and a test fails if another live
file repeats one. A clean installation from GitHub fetches and verifies them. Ed is separate and optional. It was tested at
`ec58bb09`, with a private copy of its corpus. The original corpus was not touched.

## 6. Product model

Revision `dc33d66e`: 89 records, 22 open questions, valid. One requirement is implemented and 18 are partial, with their gaps
stated. The rest are planned. An AI applied both proposals under Graham's mandate and the record says so. **Nobody has reviewed the
records one by one.** The questions that need a person's answer are in [open questions](../../meta/open-questions.md).

## 7. Checks

- 182 tests pass and 1 is skipped here, because it needs a local Ollama. The five replays, two evidence checks and lint pass.
- Hosted checks failed on this branch until late in the work. One test replaced a system function for the whole process and failed on
  busy machines. It is fixed.
- PR #6's independent suite, unchanged: 8 pass and 6 are pending. The live trials show five of the six capabilities, by routes that
  the suite does not call: live reasoning, unprompted recall, meanings, scrutiny and scoped writing. The sixth, judging whether a
  reopening condition has been met, happens only when a cited passage changes. Conditions in words are shown, not evaluated.

## 8. The biblical enquiry

Asked whether the vine of John 15 and the olive tree of Romans 11 describe the same relationship, Abigail concluded "not the same
relationship, though they overlap", and gave Romans 11:22 as the strongest objection. Another person recovered it in a new session.
When one verse changed in the copy, only the claims resting on it were reopened. The position was rebuilt, and the first version is
still readable. [Record](../2026-12-24-m35/RESULTS.md)

## 9. The waiting questions

438 items: 239 statements, 63 hypotheses, 41 questions, 9 earlier findings, 6 dissonances, and 80 with nothing to investigate as they
stand. Two investigated, two taken up, one deferred, in a trial mind. Abigail corrected the reasoning of an earlier finding while
agreeing with its verdict. [Record](../2026-12-24-agenda/RESULTS.md)

## 10. Understanding the recipient

On cases written before the test, 22 replies each: right 22 against 19, padding 1 against 8, median length 46 words against 65, with
the same time and cost. [Record, with the failed and mixed runs](../2026-12-24-recipient/RESULTS.md)

## 11. Install and use

[Install](../../INSTALL.md), then [everyday use](../../docs/everyday.md). Until the merge, add `@integration/abigail-consolidation`
to the address in the `pip install` line.

## 12. Limitations

- Everything was tried with invented people or short enquiries, mostly once. These results show what can happen, not how often.
- One mind has no secrets between the people who use it. It told Ruth, in the preparation, that Daniel thought them wrong. Do not
  share a mind between people who need confidences kept.
- A speaker is whoever the session says it is. There is no check.
- Particulars given in passing are often not kept.
- Waiting time, as above.
- Kiro and Freehand are untested. Native Windows does not work.
- The same model family wrote, answered and judged the recipient comparison.

**Decisions for Graham:** the merges above, whether to review the product model record by record, how much Abigail should keep of
what people mention in passing (OQ-022), and approval of the suppliers' own product models, which #3 waits for.

## 13. Next

What stands between this and ordinary use is small: the merges, then a few weeks of real use on one domain. Continuity of
particulars and waiting time are the likely first complaints. [Current direction](../../BUILD-NEXT.md)
