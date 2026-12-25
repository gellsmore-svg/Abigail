# Abigail M3.7: report

25 December 2026. Work by Claude Opus 5.6. Branch `m37/integrated-digital-mind`, on top of Abigail #19.

**In short:** Abigail now keeps work as well as memory. In trials it took on what it was asked for, suggested work to a person without
claiming their agreement, and took finished work up again when a fact beneath it changed, in whichever of the two hosts came next. A
person can see all of it and follow each thing to what explains it. The person in these trials was a script. Nobody has used this for real work yet.

## The whole loop

The model, both hosts, Tirzah, Jethro, Keturah and Mahalath were real, and Abigail was installed as a person would install it. **The person's messages were written
beforehand**, so their agreement, refusal and results are simulated. No message named a tool, a task or a memory. [Cases](cases.json),
[more cases](cases-2.json), [every run](runs).

| Step in the mandate | What happened | Where |
| --- | --- | --- |
| 1–2 Discuss, and retrieve | A new session gave the state of the heating project | run 2, h3 |
| 3 New information changes it | The main fuse is 60 A and not 100 A. The earlier reading stays in the history | run 2, h6 |
| 4 An unresolved question | "Is the 40 A measured or estimated?" was raised, kept, and asked again when it mattered | run 2, h3, h6 |
| 5 Work for Abigail | It estimated the heat pump, and planned the walk's timing | run 2, h2; run 4, w3 |
| 6 Work suggested to a person | See the quay's records; walk the route | run 4, w1 |
| 7 Accepted, declined, changed | The visit was accepted and put off. The practice walk was declined, and did not come back | run 4, w2, w5 |
| 8–9 Work done and recorded | With what was found, and the exact memories it rests on | run 2, h2 |
| 10 Results change understanding | The survey's 16 kW fitted, and after the fuse did not | run 2, h5, h6 |
| 11 Finished work needs another look | Set off by code each time: the estimate, the walk's plan, and a draft statement for a chapter | run 2, h6, c4; runs 4 and 5, w5 |
| 12 The task shows it | To reconsider, then realised again, with the reason and both results | [inspection](runs/hall-inspection.txt) |
| 13 See why | `now`, `task` and `look` on that same mind | [inspection](runs/hall-inspection.txt) |
| 14 Restart and restore | Every session is a new process. A backup restored elsewhere gave identical tasks and links | |

Codex redid work that Claude Code had done, from the shared mind, in two of the stories. In the control conversation, about mist and growing impatient, no task was made.

**This is a few runs of four stories**, read by me and not scored blind. It shows that the loop works, and not how often it will.

## What failed on the way

| Found | Changed |
| --- | --- |
| Run 1: Abigail did not record its own estimate as work, so nothing tied it to the fuse | Work finished in an answer is recorded in one call, with what was found |
| Run 1: calls were refused over a capital letter, or a length the model had not been told | Both are allowed for, or stated |
| Run 3: "an hour, not ninety minutes" was filed as a detail, so the plan was not brought back. Codex noticed by itself | A new fact replaces the old one, and a detail that conflicts asks again |
| Run 2: a person's finished survey was questioned over a fuse that had nothing to do with it. The model said so and closed it | Questions kept beside a result no longer count as its grounds. Runs 5 and 6 used this |
| Run 4: "Noted, except that the visit is not marked as enough" | Told not to mention it. It did not happen in run 5 |
| Run 5: a person agreed to visit the record office, and the task recorded as theirs still named the library and a history society too | Agreeing to part now records that part. Checked by a test and in run 6 |
| Hosted checks: Jethro's repository is private, so they could not fetch it, and neither could anyone else installing Abigail | Abigail works without Jethro and says that it keeps no tasks |

## Speed and size

| Memories | Log | Prompt hook | Recall | Keeping one |
| ---: | ---: | ---: | ---: | ---: |
| 400 | 1.2 MB | 42 ms | 6 ms | 71 ms |
| 3,000 | 9.2 MB | 52 ms | 8 ms | 87 ms |
| 10,000 | 30.8 MB | 62 ms | 13 ms | 91 ms |

The old store was full at about 400. With 100 tasks as well, in a small mind, the hook takes 80 ms, and with 300, 151 ms. Starting its process adds about 0.3 s.

The same nine Claude Code turns (`hall` and `chapter`), once on each version:

| Median | M3.6 | M3.7 |
| --- | ---: | ---: |
| First word | 4.5 s | 3.5 s |
| Whole turn | 22.3 s | 17.6 s |
| Words | 175 | 121 |
| Cost of a turn | $0.21 | $0.27 |

One run each is too few to call it faster. It is not slower, and it costs about a quarter more.

**Recovery:** a damaged index is rebuilt from the log: 10,000 memories take 6 s and 3 s for the two indexes. Killing a writer part-way leaves the last whole
change. Two of the real older minds on this machine were copied and moved, in 0.3 s each, and compared equal in every record and revision.

## What is operational, and what is not

| | Works, with tests | Partly, or not |
| --- | --- | --- |
| **Persistence** | Tirzah's record log. Moving an older mind, whole or not at all | Removing one memory's words for good |
| **Tasks** | Jethro 0.3: why, to whom, for what, on what grounds, what would be enough | A memory and its task are two changes. A crash between them could leave the first alone |
| **Agenda** | Stays a list of questions, linked to the tasks that arise | None of the 438 was taken up here |
| **Attention** | Each memory or task once in a conversation, and again when it changes. The rest is counted | Whether suggestions come at welcome moments. Only use can tell |
| **Navigation** | Memory, change, question, enquiry, meaning, task, intent, outcome, person, result | Into SCL, Deborah and Ed: named, and not followed |
| **Suppliers** | Mahalath, Keturah, Milcah, Deborah as before | No live step here used Milcah, Deborah or Ed |

## What to know before using it

- **Abigail works only while you talk to it.** It takes on nothing between sessions, by design.
- **The words are checked and their meaning is not.** Code makes sure that your exact words from this message go with "undertaken". That they
  mean yes is the model's judgement. `abigail task ID` shows the words, and `release` takes it back.
- **It can add things from general knowledge.** In one run it raised a tax deadline nobody had asked about, and said it needed checking.
- **One mind is one audience.** Everyone who uses it sees every task in it.
- **Withdrawing a memory** leaves its words in the history, and in any task that quotes them.

## Suppliers

Pinned at their merged `main`: Tirzah `21c8b7d` (#94, #97) and Jethro `a742827` (#1, 0.3.0). Neither was changed. The gaps are listed for
[Jethro](../../docs/jethro-and-the-agenda.md#what-jethro-03-does-not-give-and-what-abigail-does-meanwhile) and
[Tirzah](../../docs/persistence-requirements.md#what-abigail-needs-from-its-store). Jethro's repository is private and runs no
checks on GitHub. So the 18 tests of tasks and navigation run here and not in Abigail's hosted checks. No published 0.4 contract was found to work to.

## Next

1. **Use it on one real project** for two weeks. [First weeks](../../docs/first-weeks.md) says what to try.
2. **Merge** #19, then this.
3. **Decide whether Jethro becomes public.** Until then only people with access to it get tasks.
4. **Take the gaps to Tirzah and Jethro.** Removing words for good matters most to a person.
5. **Tune when work is raised** from what you noted, and not before.
