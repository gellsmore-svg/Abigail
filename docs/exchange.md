# Conversations held elsewhere

You may think a subject through with another assistant, for example with ChatGPT on your phone. The exchange brings such a conversation to one mind of
Abigail's, and takes her answer back, [by itself](#by-itself) once you turn that on. It uses a folder. Google Drive or OneDrive may keep that folder in step, and an ordinary folder works as well.
Abigail does not talk to Google, Microsoft or OpenAI for this, and needs no key or account.

This is not the [bridge between two minds](memory-and-privacy.md) of Abigail's, which carries understanding from one to the other.

## The first exchange

**1. You: connect the folder.** For a new mind, in one step:

```bash
abigail new research --domain "WHAT IT IS ABOUT" --participant YOUR-NAME --exchange "FOLDER"
```

For a mind that you have: `abigail --mind research exchange connect "FOLDER"`. Inside WSL you may give the Windows path as it is, in quotes: `"C:\Users\name\Documents\Sync\Research"`.
This makes `Inbox`, `Outbox` and `Receipts` where they are missing, and puts `START-HERE.md`, `exchange.schema.json` and `abigail-exchange.json` beside them.
Files that are there already stay. The folder now belongs to this mind, and no other mind will read it.

**2. You: hand over the instructions.** Give `START-HERE.md` to the other assistant, by letting it read the folder or by attaching the file. It has the name of the mind and yours in it.

**3. Talk with that assistant** about the subject. Then say:

> Send this conversation to Abigail, as START-HERE.md says.

**4. The assistant** writes one `.json` file into `Inbox`. If it can only give you a file, save it there yourself. A Google Doc does not work: it has to be a plain file.

From here on it can go [by itself](#by-itself). By hand it goes like this:

**5. You: look, and take it in.** Wait until the folder is in step, then:

```bash
abigail --mind research exchange inbox      # what waits, and what is wrong with it. This changes nothing
abigail --mind research exchange process    # imports it, and opens your AI host once to have Abigail take it in
```

`process` ends with what changed in her understanding, what does not fit, what is open, and what she suggests. You can also ask for this in a session: *"Take in what is in the exchange."*
Something that you said you would do is not yet your task. Tell her in a session to record it, or take the suggestion on in Noah.

**6. You: read what she made of it.** Open `noah --mind research`, and choose **Exchange**. Each conversation shows the memories
and tasks that came of it. Put right what is wrong.

**7. You: send a briefing.**

```bash
abigail --mind research exchange brief --about "A FEW TELLING WORDS"           # shows it. Nothing leaves
abigail --mind research exchange brief --about "A FEW TELLING WORDS" --send    # puts it in Outbox
```

**8. Go on with the other assistant:** *"Read the newest briefing in Outbox. What is still open?"* When you have talked further, step 3 again. Afterwards `--changes` sends only what is new on that subject.

## By itself

Turn it on once for a mind:

```bash
abigail --mind research exchange automatic on --host claude --fallback codex    # without --fallback only the one host is ever used
abigail --mind research exchange start
abigail --mind research exchange at-login on     # start it whenever you sign in to this computer
```

Then nothing has to be done on this computer for a conversation. One that arrives in `Inbox` is imported, taken in by your AI host with your own sign-in, and answered in `Outbox`. The other assistant reads
the answer, you go on talking, and what you send next is taken in with what came before.

**While it waits it uses no AI.** A small process looks at the names, sizes and times in `Inbox` every five seconds, and asks a model only when a whole new conversation is there. It looks instead of listening for file events,
because folders that a company keeps in step do not announce them reliably.

**The answer** is put together from what Abigail kept, and not from what the model said at the end. It holds what is new because of this conversation: understanding, corrections, what does not fit, open questions and what she asks you,
tasks that she undertook, and tasks that are only suggested to you. It names the conversation that it answers. What was said through this folder before is not said again. If nothing came of it, it says so in one line.

### What you can set

`abigail exchange automatic` shows it all. **Exchange** in Noah has the same settings and buttons.

| | |
| --- | --- |
| `--host claude`, `--fallback codex`, or `--hosts claude --hosts codex --hosts grok` | Who does it, in the order they are tried. Another host is never used unless you named it, and the receipt says when it was. Grok is used when a session can be given to it alone |
| `--model claude=NAME` | A model. Without it the host uses its own usual one. **Your own Codex configuration, its model included, is not read for this** |
| `--returns exchanged` or `related` | What an answer may hold: only what went through this folder, which is the usual setting, or also what is directly tied to it |
| `--never KEY` | A memory that is never to leave, with all that rests on it |
| `--no-answer` | Take in, and send nothing |
| `--sessions-a-day 20`, `--tokens-a-day none`, `--minutes 20` | What it may use. `none` is no limit. Tokens are counted as the host reports them, those that it reads from its cache included. A conversation of a page took 40,000 to 200,000 |
| `--attempts 3` | How often a conversation is tried that fails for its own reasons, before it waits for you |
| `--think-a-day 0` | How many sessions a day Abigail may use for her own [thinking](meaning-and-thinking.md). **0 is off, and `none` is no limit.** This needs no folder. What she finds stays in the mind |
| `--own-work-a-day 0` | How many sessions a day Abigail may use for tasks that she undertook because of a conversation. 0 is off: she records them and does not carry them out. `none` is no limit. She has no web and no files there |
| `--no-limits` | None of the four limits a day. It turns her own thinking and tasks on too. Any of them can be set again on its own |
| `--digest-days 7`, `--horizon-weeks 12` | The usual look at what was done and at what came of it, and how far back a look reaches. `abigail exchange digest` shows it. What is older is kept, and a look can ask to go beyond the usual reach |
| `--stall-minutes 10` | How long a session that had already spoken, or written into the mind, may then sit with neither before the next host goes on. 0 waits until the session's own time is up. A session that has not spoken yet is left to finish: some hosts speak only at the end |

`pause` and `resume`, `start` and `stop`, `status`, `log` and `retry` do what they say.

`abigail exchange digest` is the usual look: the last seven days of sessions and of conversations that were imported, and what came of that work. `--preceding` is the stretch before that. `--days` sets how long a look is, and `--ending` sets where it ends. `--beyond` shows a stretch older than the usual twelve weeks. These are looks. They do not remove what the mind keeps, including past that reach. The twelve weeks are how far a look reaches unless it asks to go further. They are not a limit on what is kept. `--conversation`, `--participant` and `--application` say where one of those goes on, at its latest revision, when that one can be told apart. Two people with the same name, or two channels of one application, are left apart. Earlier revisions are kept.

What came of the work is read from the mind's records, not written by a model: understanding that was developed or put otherwise, a relationship that was newly recorded, a dissonance that is resolved or still open, a finding or a challenge of her own, a question that is new or that changed, and a decision with the grounds that were recorded. What other people said is the activity around that, and is listed as a change only when the record of it changed. The journal of sessions keeps the last 2,000 runs, so a count of old sessions can leave earlier ones out. The records of what was understood are not cut off with that journal, and a look can still find an earlier revision.

`abigail exchange digest --since NAME` lists what has changed since that person was last taken in, by their id or their name, when exactly one person matches. It includes older pertinent changes that bear on those conversations, past the usual seven days. An expectation of what someone may yet say is kept apart from the records. It is not evidence, and a look does not list it as though it were.

When something substantive is kept, and it may leave this mind, one file is written into `Outbox/developments`, once, and named in `developments.json`. `recent.json` names those that fall in the usual look. A file that is already there is not written again. A conversation that must stay in this mind, and what rests on it, is not written there. One development can name more than one conversation, when it was heard in more than one. Writing the file, the file being there, somebody looking at it, and it being taken up afterwards are four different facts. The folder does not turn one of them into another.

Two more commands use no model. `abigail exchange check` says whether everything is in place: folder, host, sign-in and process. `abigail exchange answer` answers what was taken in before you turned
this on, once, without reading it again. Such an answer holds all that came of that conversation, also what you may have sent in a briefing.

**On Windows, one command does all of this** for a mind that has a folder: it upgrades, sets a careful first allowance (6 sessions and 1,000,000 tokens a day), answers what was taken in before, and starts. Run again, it keeps your settings.

```powershell
irm https://github.com/gellsmore-svg/Noah/releases/latest/download/update.ps1 | iex
```

### What it can do, and what it cannot

The session that reads a conversation has Abigail's tools and no others: no files of yours, no commands, no web, and none of the services that your Claude or ChatGPT account is connected to. This matters, since the text comes from outside.
It is started without your own settings, hooks and plugins, and closes when it is done.

**What may not leave this mind stays**, with everything that rests on it, however far away and also in a circle. The session is told which memories those are, so that it keeps apart what can be said without them.
Two things find them: the links that were recorded, and, as a safety net, likeness of words. What Abigail words much like something that came of such a conversation, or that you named with `--never`, stays too, with all that rests on it.
**This is no guarantee of secrecy.** Words are compared and not meaning. A session that says something private in quite other words, and does not say what it rests on, is not caught. Nor is Abigail's own rewording of
something that was only never said through this folder, unless she recorded what it rests on. Use a separate mind for what must never reach that folder.

### When something goes wrong

| What happens | What it does |
| --- | --- |
| The computer restarts, or the process is ended | It goes on from the last part that was finished. With `at-login` it starts by itself |
| Nothing is waiting | It looks every few seconds and asks no host. That is not a fault in a host |
| No network, the host's own limit, or a session that had started and then neither spoke nor wrote | It waits, or the next named host goes on from what was already kept. The preferred host is tried again at the next session, once its wait is over |
| The host is signed out | It looks now and then whether you have signed in, which costs nothing, and says so in `status`, in Noah and in the receipt |
| A named host cannot be given a session on its own | It is skipped. No further model is asked to watch the hosts |
| The day's allowance is used up | It says when it goes on. That is the allowance, and not a fault in a host |
| A conversation fails three times | It is left, and says why. `abigail exchange retry` tries again |
| A file arrives twice, or is announced twice | It is taken in once, and answered once |
| Work was partly done when a host stopped | What was kept stays, and that same work is not begun again. Work that did not move can be taken up by the next host |
| The journal holds only the last 2,000 runs | A count of sessions can leave earlier ones out. What came of the work stays in the records, and can still be found |

**In WSL** it can start when the distribution starts, and Windows does not start that by itself. If you use Windows, install the Windows package and run it there. One mind runs in one place.
A folder that you use without installing (`digital-mind portable`) is started by hand.

## What Abigail does with a conversation

- **It is evidence.** It is kept whole, as it arrived, in a part of her record that recall does not search. She reads it in parts, and keeps what is pertinent to the mind's domain.
- **Whose words they are comes from the file, and not from her.** She quotes the exact words, and Abigail's own code looks up who said them. A summary counts as the word of the assistant that wrote it.
- **Nothing in it is carried out.** A message inside a conversation that tells her to do something is something that was written there, and no more.
- **Nobody takes on work by being quoted**, finishes it, or has a memory forgotten. You do that yourself, in a session, by command or in Noah.
- **The same conversation is taken in once.** If it is read again (`process NAME --again`), what came of the same words is recognised, even in other wording, and what you withdrew stays withdrawn.
  This compares the quoted words and not the meaning, so two different quotations can still lead to two memories that say much the same.

No model is used to import, to brief or to put an answer together. None starts by itself unless you turned that on. If you did not, with `exchange connect FOLDER --check-at-start` a session looks in the Inbox when it opens, imports what is new, and tells you.
It takes nothing in until you agree.

## What leaves

Only a briefing that you send, the [answers](#by-itself) if they go by themselves, and receipts. A briefing has what shares telling words with your subject, what that is directly tied to, and the tasks that rest on it: 30 memories at most, unless you say `--limit`.
It is put together without a model, so read it before you send it. `--without KEY` leaves out a memory and everything that rests on it.

If a file says `"boundaries": {"may_leave_this_mind": false}`, whatever comes of that conversation stays out of every briefing, and so does whatever rests on it. The command says how many were left out.
**This follows recorded links. It does not find the same thing said again in a conversation without that mark.** You are the last check.

Receipts hold the file's name, its id, numbers and problems, and nothing that the mind holds. Whoever can read the folder, the company that keeps it in step included, can read all that is in it.

## When something is not right

| What you see | What it means |
| --- | --- |
| `still arriving` | The file ends too early or cannot be read yet. It is tried again the next time. After ten minutes it counts as cut off |
| `refused` | The reasons are listed, all at once, here and in `Receipts`, where the other assistant can read them and send the file again |
| “says something else” | The same `id` and `revision` with other content. What was here first is kept. A real correction needs `"revision": 2` |
| “meant for the mind …” | The file names another mind. It was not taken in |
| “is not there” | The drive is not connected or not in step. The mind works on without it |
| “no longer says whose it is” | `abigail-exchange.json` is gone. If it is the right folder, connect it again |

An interruption does no harm: a conversation is imported whole or not at all, a part that was not finished is given again, and a briefing that could not be written is written the next time.
Abigail never changes or deletes a file in `Inbox`. Clear out old ones yourself when you like.

## The format

[`exchange-guide.md`](../src/abigail/data/exchange-guide.md) is what `START-HERE.md` is made from: the format for an assistant, with an example and how to read a briefing.
[`exchange.schema.json`](../src/abigail/data/exchange.schema.json) is the same as JSON Schema. `abigail exchange guide` prints the instructions for a mind.

The format is `abigail.exchange/1`. A file may hold fields that are not in it: they are kept, named in the receipt and not used. A change that older files cannot follow gets another number.
A file may be JSON, or Markdown or text with the JSON in a block. Limits: 1.2 MB, 1000 contributions, 20,000 characters in each.
