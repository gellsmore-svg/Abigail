# Everyday use

Start a session with `abigail claude` or `abigail codex`, and work as you normally would. Options after the name go to the
host, so `abigail claude --continue` works. Both hosts share one mind.

## What happens by itself

- **Remembering.** When something pertinent to the domain comes up, Abigail keeps it: what you said, what it inferred, an open
  question, a disagreement, or what would reopen a question. Yours and its own are kept apart.
- **Recalling.** A new session is given the few memories that bear on what you just said. You need not mention them.
- **Correcting.** Say that something was wrong. The record is revised, and the earlier wording stays in its history.
- **Forgetting.** Ask it to forget something you said, and it stops using it. Someone else's words are theirs to take back.
- **Meanings.** Say how you use a word, and that sense is offered when the word comes back. Several senses can stand side by side.
- **Disagreement.** Different people's positions stay separate. Set `ABIGAIL_PARTICIPANT` to say who is speaking.

It does this within your session's own model call. Nothing runs when you are not using it.

## What you can ask for

- **"Scrutinise whether this follows."** Abigail sets the claim against its grounds with Milcah.
- **"Leave that until …"** It keeps the question, with what would bring it back.
- **A question about the biblical text**, if Ed is connected. It frames two readings, reads the passages, and keeps a
  provisional position with exact grounds. Ask later whether the evidence still stands, and it checks.
- **"What should we look into next?"**, if an agenda is loaded with `abigail agenda --load FILE`. It never starts by itself.

## Looking after it

| Command | Does |
| --- | --- |
| `abigail journal` | Shows what was kept lately |
| `abigail show KEY` | Shows one memory: whose it is, its grounds, what rests on it, and every earlier version |
| `abigail correct KEY "…"` | Puts one memory right by hand |
| `abigail withdraw KEY` | Stops one memory from being used |
| `abigail backup FILE`, `abigail restore FILE` | Saves the whole mind in one file, and brings it back |
| `abigail doctor` | Checks the mind, suppliers and hosts, and how full the store is |
| `abigail pause`, `abigail resume` | Stops and restarts remembering and recalling |
| `abigail retention disable` | Stops remembering and keeps what is there |
| `abigail agenda --state deferred` | Lists waiting questions, here the ones put off |
| `abigail --mind DIR …` | Uses another mind. `setup` creates it |

## Worth knowing

- What is remembered is evidence, not established truth, and it is shown with its source.
- Your memories go to the model provider of the host you use, as part of the session.
- With Claude Code, Abigail answers first and keeps things afterwards. "Noted." under an answer means that something was kept.
  First words took about 4 seconds in trials, and up to 10 when it had to look further. With Codex it keeps things before it answers.
- A mind can hold roughly 400 short memories, fewer if they are long or closely linked. From 80% full it tells you. When it is full it
  still recalls, keeps nothing new, and says so. [Memory and privacy](memory-and-privacy.md) covers starting a second mind.

The [operator reference](m26-quickstart.md) covers the lower-level commands and the optional quiet work, which stays off
unless you run it.
