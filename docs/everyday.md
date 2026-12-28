# Everyday use

Start a session with `abigail claude` or `abigail codex`, and work as you normally would. Options after the name go to the
host, so `abigail claude --continue` works. Both hosts share one mind. The first line says which mind is open.

## What happens by itself

- **Remembering.** When something pertinent to the domain comes up, Abigail keeps it: what you said, what it inferred, an open
  question, a disagreement, or what would reopen a question. Yours and its own are kept apart.
- **Recalling.** A new session is given the few memories that bear on what you just said. You need not mention them.
- **Correcting.** Say that something was wrong. The record is revised, and the earlier wording stays in its history.
- **Forgetting.** Ask it to forget something you said, and it stops using it. Someone else's words are theirs to take back.
- **Meanings.** Say how you use a word, and that sense is offered when the word comes back. Several senses can stand side by side.
- **Work.** When you ask for something you will come back to, Abigail keeps the result with what it rested on, and looks again if that
  changes. It may suggest something for you to do. It is yours only if you say so. Say no, and it is not raised again unless something changes.
- **What does not fit.** Abigail looks into it before she brings it to you: what each side takes for granted, her own usual answer included, and what was settled before.
  If she asks you something, she shows what she did first. See [meaning and thinking](meaning-and-thinking.md).
- **Disagreement.** Different people's positions stay separate. Set `ABIGAIL_PARTICIPANT` to say who is speaking.

It does this within your session's own model call. Nothing runs when you are not using it, unless you turn that on.

## What you can ask for

- **"Scrutinise whether this follows."** Abigail sets the claim against its grounds with Milcah.
- **"What do you hold about this, and what changed?"** She counts from the records and shows the meanings before and after.
- **"Leave that until …"** It keeps the question, with what would bring it back.
- **A question about the biblical text**, if Ed is connected. It frames two readings, reads the passages, and keeps a
  provisional position with exact grounds. Ask later whether the evidence still stands, and it checks.
- **"What should we look into next?"**, if an agenda is loaded with `abigail agenda --load FILE`. It never starts by itself.

## Looking after it

| Command | Does |
| --- | --- |
| `noah` | Opens all of this in your browser: the mind, the work, and how things are related. See [Noah](https://github.com/gellsmore-svg/Noah) |
| `abigail now` | Shows what it understood lately, what is not settled, what it is doing, what it suggests and why, and what changed |
| `abigail tasks`, `abigail tasks yours` | Lists the open work, all of it or yours |
| `abigail task ID accept "…"` | Answers for your own part. Also `decline`, `later`, `done`, `enough`, `still-enough` and `release`. Without an answer, it shows the task |
| `abigail task ID misread "…"` | Takes back something that Abigail recorded as your answer, and was not |
| `abigail look KEY` | Shows one thing and what it is tied to. Add `--depth 2` to go further |
| `abigail semantics` | Shows what things mean to this mind and how they are related. `changes`, `measures`, `find` and `look` go further |
| `abigail think` | Gives Abigail one session for her own thinking. `--list` shows what is waiting, and uses no model |
| `abigail journal` | Shows what was kept lately |
| `abigail show KEY` | Shows one memory: whose it is, its grounds, what rests on it, and every earlier version. `KEY@1` shows it as it first stood |
| `abigail correct KEY "…"` | Puts one memory right by hand |
| `abigail withdraw KEY` | Stops one memory from being used |
| `abigail backup FILE`, `abigail restore FILE` | Saves the whole mind in one file, and brings it back |
| `abigail doctor` | Checks the mind, its tasks, the suppliers and the hosts |
| `abigail report KIND "…"` | Notes what Abigail did badly, or well. It stays on this machine. `abigail reports` writes the notes out to pass on, without what the mind holds |
| `abigail pause`, `abigail resume` | Stops and restarts remembering and recalling |
| `abigail retention disable` | Stops remembering and keeps what is there |
| `abigail agenda --state deferred` | Lists waiting questions, here the ones put off |
| `abigail new NAME --domain "…"` | Begins an independent mind. With `--trial`, one that `abigail discard NAME` can delete |
| `abigail minds`, `abigail use NAME` | Lists the minds here, and chooses the one that opens |
| `abigail --mind NAME …`, `noah --mind NAME` | Opens another mind once |
| `abigail exchange …` | Takes in conversations you held with another assistant and answers them, by itself if you turn that on. See [the exchange](exchange.md) |
| `abigail kiro` | Connects the Kiro of this project to the mind. See [platforms and hosts](platforms-and-hosts.md) |

## Worth knowing

- What is remembered is evidence, not established truth, and it is shown with its source.
- Your memories go to the model provider of the host you use, as part of the session.
- With Claude Code, Abigail answers first and keeps things afterwards. "Noted." under an answer means that something was kept.
  First words took about 4 seconds in trials, and up to 10 when it had to look further. With Codex it keeps things before it answers.
- A mind can hold many thousands of memories without slowing down. If the disk is full, it still recalls, keeps nothing new, and says so.
- Work that Abigail takes on is done in a session with you. It does nothing between sessions unless you allow a number of sessions a day.

The [operator reference](m26-quickstart.md) covers the lower-level commands and the optional quiet work, which stays off
unless you run it.
