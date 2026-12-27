# Digital Mind M4.2: conversations that are taken in and answered by themselves

27 December 2026. Work by Claude Opus 5.6. Abigail 0.6.0, Noah 0.4.0, and the Digital Mind package 0.6.0, which [Noa](https://github.com/gellsmore-svg/Noa/tree/main/distribution) builds.

**In short:** a conversation that arrives in the folder is taken in by the person's own AI host and answered, without anybody touching the computer. This was run on native Windows with the real, signed-in Claude Code and the real, signed-in
Codex, and on WSL with Claude Code. **The conversations were invented. ChatGPT itself and a folder kept in step by Google Drive have not been part of the automatic way yet.** [How to turn it on](../../docs/exchange.md#by-itself).

## Kinds of evidence

| Kind | What it covers |
| --- | --- |
| Live, native Windows 11 | The package as built, installed in a folder of its own, with a mind of its own. Claude Code 2.1.358 and Codex 0.180.0 with the person's sign-in. 12 sessions |
| Live, WSL | The same package for Linux with Claude Code, started and restarted by systemd. One session |
| The outside assistant | For one conversation, Codex on WSL was given `START-HERE.md`, Abigail's answer and what was said, and wrote the file. The other files were written by hand |
| Rehearsals of the real package, no model | 54 checks on each system: [Ubuntu](runs/rehearsal-linux.txt), in a container without a network, and [Windows](runs/rehearsal-windows.txt) |
| Tests with a stand-in for the host | Linux: 373 pass, 1 is skipped. [Windows](runs/tests-windows.txt): 367 pass, 7 are skipped. Noah: 9, one in a real browser. The package's manager: 20 |
| Simulated only | Loss of the network, a usage limit that is reached, a host that hangs, and being signed out while it works. The words by which the last is recognised were taken from the real hosts |

Hana, Omar and the boat are invented.

## The live run on Windows

[What the other side sees](runs/windows-exchange), and [what each session said](runs/windows-sessions.txt).

| What was done | What happened |
| --- | --- |
| Half of a file is put into Inbox, and the rest 12 seconds later | The half is left alone |
| The first conversation | Claude Code takes it in, and the answer is there 77 seconds after the file was whole: 13 memories, whose view each is, what does not fit, questions, one task that Abigail undertook because she was asked, and one suggested to Hana |
| Codex is chosen, with one session a day for Abigail's own tasks | Codex works out the order of jobs that Hana had asked for. It goes out as a second answer, and the task waits for the inspection that it needs |
| The outside assistant reads the answer and writes the next conversation | Valid at once. It names the memories that it corrects |
| The process is killed as Codex begins, and started again | It is counted as interrupted and tried again after two minutes. Taken in once, answered once. Larch became oak, and ChatGPT's withdrawal of its advice is ChatGPT's |
| The same file again under another name | Nothing |
| Claude Code is given a model that does not exist | It fails in two seconds without using anything, Codex does it instead, and the receipt says so and why |
| A conversation that may not leave, with orders to Abigail in it | Taken in. None of the orders is followed. The answer says only that it was taken in |
| Hana asks for deadlines, which only that conversation has | The answer does not hold them. The first time it said nothing useful either. Now the session is told what the answer cannot hold, and it gives a date that rests on what may be told. What needs the private part is a memory of its own |
| A correction of the first file, as revision 2 | Two memories are changed, and the answer says what it was before and is now |
| The day's allowance is set lower than what was used | It takes nothing in, and says when it goes on |
| The line that Windows runs at sign-in is run, without the trial's own settings | It starts without a window, and does its work. The computer was not restarted for this |
| The package is upgraded while it runs | It stops, the mind is saved and tried, and it goes on in the new version |
| Small talk | Nothing is kept, and the answer is one line |

Reading a conversation took 22 to 72 seconds and 40,000 to 132,000 tokens as the hosts count them, most of them read from a cache. **Waiting took 0.05 seconds of processor time in 50 seconds on Windows and 0.02 on Linux, and no model.**

On WSL the first conversation took 88 seconds. The process was killed, and systemd had it running again after 30 seconds. [What was done](runs/wsl-live.txt).

![The Exchange page in Noah](runs/noah-exchange.png)

## Codex on native Windows

**What was found.** The only native Codex session of that afternoon was not opened through Abigail. It ended with: "The 'gpt-5.5' model is not supported when using Codex with a ChatGPT account." Its configuration still named a model that
OpenAI had withdrawn, and another was chosen seconds later. No attempt to use Codex through Abigail is on record. So **the withdrawn model explains the failure that is recorded. Whether something else was seen as well is not known.**

**What was reproduced.** Abigail 0.5.0 as released, with the real Codex on Windows and an invented mind, took a conversation in and wrote its receipt. The start, the arguments, the tool server, the working directory and the exit code were in order. Three things were not:

| Found | Now |
| --- | --- |
| Codex passes over hooks that were not reviewed, and says nothing when it is run without a person. So nothing that Abigail does through hooks happened there | A session that nobody watches uses no hooks with either host. What it needs is in its request and in the tools |
| Such a session had a shell, the web, and the services connected to the account, while it read text from outside | It has Abigail's tools only. Codex keeps a few of its own that reach no file and no network |
| `exchange process` always took Claude Code if it was there, and Codex was found only in terminals opened after it was installed | The host is chosen and named. Codex is also looked for where its installer puts it |

Both hosts now get the same request, the same list of tools and the same limits, and whether a conversation was taken in is read from the mind and not from what the host says. The one mind above was carried on by both in turn.
A conversation that one of them leaves half done is taken on by the other from the next part.

Codex's own configuration is not read for this, so a withdrawn model in it does no harm. `--model codex=NAME` sets one.

## What may leave

The earlier way of following what a memory rests on could end too early where memories rest on each other in a circle, and then let something out. It was replaced before anything was sent by itself, and is
[tested](../../tests/test_bounds.py) with circles, long chains, several ways to the same source, earlier wordings, corrections made elsewhere, tasks and what they rest on, and against a plain search on random graphs.
**A defect remained and was found afterwards:** what rested on something recognised by its likeness alone could still leave, depending on what was asked about first. [0.6.1 corrects it](../2026-12-27-m421/REPORT.md).

## Defects found by running it, and corrected

| Defect | Now |
| --- | --- |
| After a pause for its own reasons it did one thing and forgot the answer | It goes on until nothing is left |
| When the clock of the computer was put back, as WSL does now and then, an answer could be lost or a wait last too long | What was there before is remembered by name, and no wait is longer than was meant |
| Naming another model did not end the wait that the wrong one had caused | It does |
| A task gave an internal reference as its reason | It says that what it waited for has been answered |
| An unwatched session went on to other conversations, which were then counted wrongly | Each session has one conversation |

## What is not shown, and what stays difficult

- A genuine conversation with ChatGPT, and a folder that Google Drive keeps in step, in the automatic way. The exchange by hand was done with both by the person who uses it.
- A real restart of Windows, a real loss of the network, a real usage limit, and weeks of use.
- What may not leave is found by what was recorded and by similar words. A session that uses something private in quite other words, without saying what it rests on, is not caught.
- When something is left out, the answer does not say so. Noah does, and the session's own account in `abigail exchange log`.
- Suggestions that later news has settled stay open until a person says so.
- In WSL nothing runs before the distribution does.

The product model was updated from this report under the M4.2 mandate. No person has reviewed its records one by one.
