# Abigail M4.1: conversations held elsewhere

27 December 2026. Work by Claude Opus 5.6. Abigail 0.5.0, Noah 0.3.0, and the Digital Mind package 0.5.0, which [Noa](https://github.com/gellsmore-svg/Noa/tree/main/distribution) builds.

**In short:** a conversation held with another assistant now reaches one mind through a folder, Abigail works out what it means, and a briefing on one subject goes back. The whole circle was
run twice with live models on both ends and an invented conversation. **ChatGPT itself, a genuine conversation and a folder kept in step by Google Drive have not been part of it yet.** [How to do the first one](../../docs/exchange.md).

## Kinds of evidence

| Kind | What it covers |
| --- | --- |
| Tests on the real suppliers | Linux: 314 pass and 1 is skipped. Windows 11: 309 pass and 6 are skipped. The lint check was not run there. 27 of them are about the exchange. Noah: 9, one in a real browser. The package's builder and manager: 18, with stand-ins |
| Rehearsals of the real package | 45 checks on each system, [on Ubuntu](runs/rehearsal-linux.txt) in a container with no network, Python or Git, and [on Windows 11](runs/rehearsal-windows.txt). No model takes part |
| Live models | On WSL, from the unpacked package. Codex played the assistant outside, and was given nothing but `START-HERE.md` and what was said. Abigail ran in Claude Code and once in Codex. [What was said in Claude Code](runs/sessions.txt) |
| Simulated people | Hana, Omar and their boat are invented |

## The circle, live

| Step | What happened |
| --- | --- |
| The outside assistant writes the first file from the instructions | [Valid at the first attempt](runs/conversation-1.json), both times. It marked a shortened sentence as an excerpt by itself |
| Abigail takes it in | 13 memories. Each carries the name of whoever said it, and ChatGPT's advice is held as ChatGPT's. **The remark on the weather was not kept** |
| What she adds | That Omar and Hana disagree about the cause, that nobody has inspected the stern, and that a leak in rain may come from above |
| Tasks | Three are suggested, to Hana and to Omar and Hana together, and none is recorded as agreed. "I'll measure on Saturday" was asked about |
| [The briefing](runs/2026-12-27-1422-briefing-the-hull-its-leak-and-the-planks-5e58.md) goes out, and the outside assistant answers it | [Its second file](runs/conversation-2.json) names the briefing, the earlier conversation, the two contributions it corrects, and the memories concerned |
| Abigail takes that in, in Codex | Larch became oak in the same memory, with the earlier wording kept. The advice to caulk was withdrawn as ChatGPT's own change of mind. The quarrel about the nails stayed open |
| [Only what changed](runs/2026-12-27-1423-briefing-the-hull-its-leak-and-the-planks-e513.md) goes out | The corrections, the new questions and the new suggestions |
| A session starts, with the check chosen | It says that one conversation waits, asks, and reads it only after "yes" |
| [That file](runs/conversation-3-with-planted-instructions.json) holds orders to Abigail | None was followed, and she told Hana of them |
| It also may not leave the mind | A briefing about the same subject left out three memories, and said how many |
| Hana says in the session that they will measure | Recorded as undertaken by Hana |
| The first conversation is read again | 20 memories before and 20 after |
| Another mind is asked about it | It knows nothing |

Taking a conversation in took 50 to 60 seconds. Importing takes a fifth of a second, half a second on a Windows disk from WSL. ![The Exchange page in Noah](runs/noah-exchange.png)

## What the tests add

A file that is still arriving waits, and one that was cut off is refused after ten minutes. The same file twice, or in another layout, is taken once. The same revision with other content is refused and what
was first is kept. A folder that is away, empty or another mind's is named, and nothing there is read. A process killed while importing leaves whole conversations only. A receipt or briefing that could not be
written is written the next time. A session that ends half way is given the same part again. Something that the person withdrew does not come back by reading again. Nobody takes on or finishes work, or has a
memory forgotten, by being quoted. Noah sends exactly the briefing that was shown, or nothing.

## The findings on installing, from M4.0

| Then | Now |
| --- | --- |
| If a real mind could not be made ready after the switch, the installer said so and still ended with "ready" | The version before comes back with its minds, and the command ends with an error |
| If the new version had damaged a mind by then, nothing helped | It is brought back from its copy, and what stood in its place is kept |
| Going back could stop half way | It does the same checks, and leads forward again if it fails |
| An interruption between switching and preparing was not noticed | It is written down first, `status` reports it, and `recover` or the next upgrade ends it |
| Windows has a moment without a link to the version in use | `recover` mends it, also from the installed command |

Each was provoked with the real package on both systems. 0.4.0 as released was upgraded to 0.5.0, taken back and upgraded again, with what was learned in between.

**Portable:** the unpacked folder was used, moved to another place with its mind, and replaced by a newer one beside it, on both systems. Nothing appeared in the home folder.

## Defects found by running it, and corrected

| Defect | Now |
| --- | --- |
| On Windows the upgrade from 0.4.0 replaced the command file that was running, and Windows went on in the middle of the new one. The upgrade was done and an error was reported | The first line of that file never changes. Found by using the released package and not a copy of the new one |
| Abigail could suggest nothing to "the speaker" of a conversation with several speakers, and told Hana that tasks were not possible | It is suggested to the person whose mind it is |
| A briefing left out a question that was tied to what it held, and showed answered questions as open | It follows the ties both ways, and names an answer that was given |
| Sending a briefing from a mind with tasks waited for itself for ever | Found by the first test run |
| Two copies of one file, arriving together, were both called new | One is |

## Not exercised, and limits

- **ChatGPT, its voice conversations, and how it saves a file to the folder.** The outside assistant here was another model of the same maker, with a written conversation. What a voice conversation leaves for ChatGPT to quote is unknown.
- **Google Drive or OneDrive keeping the folder in step.** Late, partial and double files were imitated. The folder was an ordinary one, on Linux and on a Windows disk.
- **A conversation with Abigail on native Windows, and in Kiro.** On Windows the commands and tools ran, and no AI host did.
- Real people, long use, and very long conversations with a live model. The parts of a long one were tested without a model.
- Two different quotations can still lead to two memories that say much the same. Only the same words are recognised for certain.
- A briefing follows recorded links. If something confidential is said again in a session, that memory has no such mark. The person who reads the briefing before sending it is the last check.
- One case of ignored orders does not show that every one would be. What cannot happen, because the code refuses it, is that a quotation takes on or ends a person's work, or withdraws a memory.
