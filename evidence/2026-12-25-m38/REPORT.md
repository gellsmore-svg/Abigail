# Abigail M3.8: report

25 December 2026. Work by Claude Opus 5.6. Abigail branch `m38/convergence`, and a new repository, [Noah](https://github.com/gellsmore-svg/Noah).

**In short:** you can install Abigail, talk to it in Claude Code or Codex, and open the same mind in your browser with Noah. Tasks no longer depend on
their wording. Evidence keeps the revision it was given. An interruption between a change of mind and its tasks is made good. All of this runs on the real
Jethro 0.5, Tirzah and shared references. **The person in every trial was a script. Nobody has used it for real work yet.**

## Kinds of evidence

| Kind | What it covers |
| --- | --- |
| Tests on the real suppliers | 261 pass, 1 skipped, and Noah's 5. Interruptions are real killed processes |
| Live models | Claude Code (Opus) and Codex, installed as a person would. Nothing told them about tools, tasks or memories |
| Simulated people | Every message was [written beforehand](cases.json), and Noah's page was clicked by a script. Agreement and refusal here say nothing about real people |

## The project story

Noor moves a choir's ticketing site to a new server, over eight sessions, two hosts and one killed process. I ran it three times: once, again after
corrections, and again on the final suppliers. Runs 2 and 3 went the same way. Run 3 used Jethro 0.5 just before its merge. On the merged revision I ran only the
second story below, once more, with the same result. [All runs](runs).

| Step in run 3 | What happened |
| --- | --- |
| A trial copy is suggested, and Noor says no | Recorded as declined. It did not come back as the same suggestion |
| "I'll ask the treasurer" | Noor's own undertaking, in their words, and later marked done |
| Abigail estimates the copy | About 4.5 hours for 40 GB, kept as its own work with what it rests on |
| Codex is asked where things stand | It knew both sides, from the shared mind |
| "Only 1am to 5am" | Four hours is less than 4.5, and it said so. It also noticed that 18 January 2027 is not a Sunday |
| The size is corrected to 90 GB, and the process is killed before the tasks follow | The next session followed the change, gave about 10 hours and redid the estimate, without being asked |
| "11 GB is good enough for choosing the window, but not for the night" | The estimate was enough for its purpose. A proper timing was suggested as separate work |
| The timing is accepted in Noah, "but without the checks" | The next Claude Code session knew the date and the missing checks, and [said why they matter](runs/run3-after-noah.json) |

In the second story, "I'll check the backups", said of two servers, gave two tasks, and finishing one left the other. In the control, a question
about replication gave no task. **The first story ran three times and the second four.** It shows that the loop works, and not how often it will.

## Defects corrected

| Defect | Now |
| --- | --- |
| A task was named by its words, so the same words were always the same task | It has its own identity. A resemblance is asked about before anything is recorded |
| Citing an earlier revision silently cited the latest | The cited revision is kept. If it had already changed, that is a question at once |
| Following a change stopped at 64 memories without saying so, and took "supports" the wrong way round | The whole reach is followed, through Tirzah, or the task says that it was not |
| A correction dropped the link to what the memory had supported before the effect was followed | The earlier links are followed too |
| `backup` was refused after upgrading and before `setup`, when a copy is most wanted | It needs no supplier |
| `setup` without access to Jethro left a mind's tasks out of sight | It refuses, says why, and changes nothing |
| Results were listed out of order, and all of them as "enough" | In order. Only the last is called enough. Seen in Noah, on the live mind |
| After the mind's files alone were put back to an earlier state, new corrections could be taken for old ones, or stop the tasks from following | Such a mind is recognised by its commit, compared with its tasks, and followed from there |
| A reason that had been answered was still shown beside a new one | Only the open reasons are shown |
| "I'll ask the treasurer" was kept as a memory only (run 1) | Recorded as an undertaking in runs 2 and 3 |
| A conclusion could not rest on what had just been said, which cost a second try (run 1) | It can |

## What runs against the real suppliers

| Supplier | Revision | Used for |
| --- | --- | --- |
| Jethro 0.5 | `6bf3627`, main | Who acts, undertakings, results, sufficiency for a purpose, reconsideration, joint work, and how far the mind's changes were read |
| Tirzah | `f061df9`, main | The log of each mind, and what a change reaches |
| Keturah | `592f12d`, main | The shared reference form, and the tool server |
| Mahalath, Milcah, Deborah | unchanged | As in M3.7 |

Nothing in Jethro, Tirzah or Keturah was changed. Abigail still does two things that belong in Jethro: declining a proposal, and
comparing the words of tasks. Tirzah's own list of changes is not used, because it names every internal record.

## Noah

There was no Noah to build on: no repository and no model. `Noa` is another project. The new one has three views, the mind, the work and the relations,
and asks Abigail each time through `abigail view`. It keeps nothing, listens only on this machine and loads nothing from the internet. Each action goes to
the owner in the person's words. A real browser was used to read a mind, accept a suggestion, filter and follow relations, and correct a memory.

## Installing, from nothing

An empty home folder, no inherited settings, following [the instructions](../../INSTALL.md): [21 seconds](runs/clean-install.txt) to install both, create a mind,
upgrade one written by M3.7, restore it elsewhere with the same tasks and memories, and open Noah. Going back to M3.7 with a copy also worked. That run used this
account's GitHub access. Without it, `setup` explained what was missing and the rest worked.

## Measured

One machine, middle of 3 to 7 runs. `scripts/measure-m37.py` and `scripts/measure-m38.py`, [all figures](runs/measured.json).

| Memories | Tasks | Added to each message | Correct one, and follow it into the tasks | Noah: mind | Noah: work | Noah: within two steps |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3,000 | 0 | 50 ms | | | | |
| 10,000 | 0 | 65 ms | | | | |
| 3,000 | 100 | 98 ms | 40 ms | 66 ms | 28 ms | 176 ms |
| 3,000 | 300 | 159 ms | 57 ms | 63 ms | 131 ms | 455 ms |
| 10,000 | 300 | 173 ms | 63 ms | 92 ms | 93 ms | 466 ms |

M3.7 took 80 and 151 ms with 100 and 300 tasks. Starting the process adds about 0.2 s. Tasks take about 19 KB each on disk. In run 3, first words came after
1.4 to 10.4 s in Claude Code. Codex shows nothing until it has finished, which took 31 and 50 s.

## Limits

- **No real use yet.** Whether suggestions are welcome, and whether too much is kept, is not known.
- **One audience.** Everyone who can open a mind sees all of it. A name is not a login. [What it would take to change](../../docs/memory-and-privacy.md).
- **Withdrawing is not erasing.** The words stay readable in the files and in Noah.
- **The model decides** what is worth keeping, whether words mean yes, and whether two tasks are one. Code checks the words, the revisions and who is speaking.
- **"This turn" is generous.** A result can be tied to everything just said, also to things it does not depend on. That asks again too often, not too seldom.
- **Cost grows with tasks,** not with memories. Fine for hundreds, not measured for thousands.
- **SCL, Deborah and Ed** are named in Noah but cannot be opened from it.
- **Hosted tests skip the tasks** until this repository has a key for Jethro.
- **Windows without WSL** does not work.

## Next, from what was seen

1. **Use it on one real project for two weeks.** Everything else on this list is a guess until then.
2. **Narrow what "this turn" ties a result to,** if real use shows needless questions.
3. **Ask Tirzah for removal for good.** It is the only privacy promise that cannot be kept.
4. **Let Noah open Ed's passages and SCL's records,** if someone gets as far as wanting to.
