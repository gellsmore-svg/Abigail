# Abigail M3.6: report

25 December 2026. Work by Claude Opus 5.6. Branch `m36/operational-readiness`, Abigail #19.

**In short:** Abigail now starts to answer in about 4 seconds instead of 9, says less that is beside the point, and brings back passing
particulars when a later conversation needs them. A person can correct, withdraw, back up and restore what it remembers. All of this
was shown on invented conversations. Nobody has yet used it for real work over weeks.

## What was measured

Two sets of conversations, written before any run: [a community garden](cases.json) over 18 turns in eight threads, with 39 unrelated memories
added after the first session, and [a pottery studio](recipients.json) over 11 turns, which no guidance was tuned on. The model was Opus in
Claude Code. A judge that did not know which version it was reading scored each reply. The judge was the same model, so its verdicts are not independent.

| | Garden, before | Garden, now | Studio, before | Studio, now |
| --- | ---: | ---: | ---: | ---: |
| Replies | 54 | 36 | 22 | 22 |
| Right | 54 | 36 | 22 | 22 |
| Everything needed was there | 54 | 36 | 22 | 22 |
| Padding | 8 | 2 | 4 | 1 |
| Words, median | 70 | 41 | 178 | 89 |
| **First word, median** | **8.5 s** | **3.7 s** | **10.2 s** | **3.6 s** |
| Whole turn, median | 9.2 s | 11.3 s | 11.0 s | 15.3 s |
| Cost of a turn, median | $0.11 | $0.13 | $0.12 | $0.15 |

- **Continuity was already sound on these cases.** Both versions found the tap, the moved key, the withdrawn helper and the broken lock among
  the unrelated memories. The new version did it with less searching, and not better.
- **Restraint held.** A migraine and a family quarrel were mentioned in passing. Neither was kept, in either new run.
- **The cost:** a turn costs about a fifth more and ends later, because keeping things now happens after the answer.

## Where the time went

| Before the first word, average in seconds | Before | Now |
| --- | ---: | ---: |
| Host starting | 0.45 | 0.49 |
| Abigail's hook: recall, relationships, meanings | 0.23 | 0.24 |
| Waiting for the model to begin a step | 4.67 | 1.97 |
| Thinking | 1.92 | 1.34 |
| Writing calls to recall, retain and define | 1.67 | 0.19 |
| Running those calls, saving included | 0.12 | 0.05 |

Storage and retrieval were never the problem. Each call to a tool costs another round with the model. Two changes removed most of them:

1. **A short list comes with each message.** It holds up to eight memories that share telling words with the message, that were kept for a situation like it, that
   are tied to one of those, or that this person mentioned lately. It gives the reason for each, and says whether there is more to find.
2. **The answer comes first.** In Claude Code, the stop hook then asks once what the turn leaves to keep.

## What failed

| Tried | What happened |
| --- | --- |
| Asking the model to answer first and keep things afterwards, by instruction | Repeated whole answers. Twice it kept nothing. Once it told someone it was recording that they had withdrawn, and the next plan put them back on the job. [Run](runs/answer-first-failed.json) |
| Both in one step | The same faults. [Run](runs/same-step-failed.json) |
| Keeping things first, without searching | Lost nothing, and was no faster: 10.1 and 9.3 s. Codex works this way |
| Asking from the stop hook, and telling the model to write nothing more | It wrote a filler sentence each time, and 18 of 18 replies were padded. It now writes "Noted." |
| A preparation step for consequential messages | On three such messages, twice each, both arms were right, complete and free of padding. It was no better, so it was not added |

## By priority

| | Implemented and tested | Shown only in short trials, or not at all |
| --- | --- | --- |
| **P0** Consolidation | Mahalath #31, Deborah #26, Abigail #18 and six direction pull requests merged. #9 closed | |
| **P1** Continuity | The list above. `useful_when`, which names the later situation. Changed facts replace old ones | Weeks of real use |
| **P2** Recipients | Disagreement is answered, and not explained away. Brevity | What a person has *forgotten* is inferred from the conversation. Nothing records it separately |
| **P3** Latency | As measured. A timeline of each turn in `scripts/trial.py` | Codex, which still keeps things before it answers |
| **P4** Jethro | Three agenda faults fixed. `abigail agenda --export`. [Boundary and migration](../../docs/jethro-and-the-agenda.md) | The integration waits for Jethro 0.3 |
| **P5** Storage | A warning from 80% full, and a refusal that says what was lost. [Requirements](../../docs/persistence-requirements.md) | The move itself waits for Tirzah |
| **P6** Biblical enquiry | Ed #37. Guidance on translation, rival readings and a person's own framework | No new enquiry was run, so the guidance is untested |
| **P7** Control of memory | `show`, `correct`, `withdraw`. Withdrawing in conversation, for one's own words only. [How sharing works](../../docs/memory-and-privacy.md) | Removing words for good is not possible yet |
| **P8** Navigation | `abigail show` as a first interface. [Requirements](../../docs/navigation.md) | Everything else listed there |
| **P9** Operation | `backup`, `restore`, and an update that keeps the mind | [First weeks](../../docs/first-weeks.md): scenarios that nobody has run |

**Ed #36:** the fault is in Clear Bible's published alignment, not in Ed's import or search. It is not alone: 183 of 7,916 New Testament verses in the BSB alignment, and
221 of 7,928 in the YLT one, disagree with their own glosses, usually by one word. Ed #37 shows a caution beside them and changes no data.

## What to do next

1. **Use it.** [First weeks](../../docs/first-weeks.md) says how. This will show more than further trials.
2. **Decide OQ-022.** Abigail now keeps a passing particular if it can name the later situation that would need it. Is that the right line?
3. **Merge** Abigail #19. Then Ed #37, which waits for Ed #35.
4. **When Jethro 0.3 is published,** check the boundary page against it, and try the export with the few questions that were taken up.
5. **When Tirzah's record log is merged,** try it on a copy of a real mind.
6. **Measure Codex** with the same timeline.

Ed #37 has one failed check: GitHub's storage for build archives is full on the account. The build and the tests passed.
