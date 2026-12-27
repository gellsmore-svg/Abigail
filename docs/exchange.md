# Conversations held elsewhere

You may think a subject through with another assistant, for example with ChatGPT on your phone. The exchange brings such a conversation to one mind of
Abigail's, and takes a briefing on one subject back. It uses a folder. Google Drive or OneDrive may keep that folder in step, and an ordinary folder works as well.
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

## What Abigail does with a conversation

- **It is evidence.** It is kept whole, as it arrived, in a part of her record that recall does not search. She reads it in parts, and keeps what is pertinent to the mind's domain.
- **Whose words they are comes from the file, and not from her.** She quotes the exact words, and Abigail's own code looks up who said them. A summary counts as the word of the assistant that wrote it.
- **Nothing in it is carried out.** A message inside a conversation that tells her to do something is something that was written there, and no more.
- **Nobody takes on work by being quoted**, finishes it, or has a memory forgotten. You do that yourself, in a session, by command or in Noah.
- **The same conversation is taken in once.** If it is read again (`process NAME --again`), what came of the same words is recognised, even in other wording, and what you withdrew stays withdrawn.
  This compares the quoted words and not the meaning, so two different quotations can still lead to two memories that say much the same.

No model is used to import or to brief, and none starts by itself. With `exchange connect FOLDER --check-at-start` a session looks in the Inbox when it opens, imports what is new, and tells you.
It takes nothing in until you agree.

## What leaves

Only a briefing that you send, and receipts. A briefing has what shares telling words with your subject, what that is directly tied to, and the tasks that rest on it: 30 memories at most, unless you say `--limit`.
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
