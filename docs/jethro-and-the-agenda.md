# Abigail, Jethro and the waiting questions

How Abigail uses Jethro 0.5 (`jethro.public.v4`) at the revision in `src/abigail/data/suppliers.json`. This runs, in `src/abigail/tasks.py`.

## Who does what

| | Holds | Does not |
| --- | --- | --- |
| **Abigail** | What it understands, what bears on what and why, open questions, positions and their grounds, and what would reopen them | Keep a second list of tasks |
| **Jethro** | Tasks, and how they relate: who proposed, undertook, declined or finished them, what they wait for, what follows them | Decide what is pertinent, or call a model |
| **Deborah** | How a thing is done: processes, their steps and their controls | Say that a task is worth doing, or finished |

Abigail's agenda is a list of **questions**, and most of them should never be tasks. A question becomes a task when someone, perhaps
Abigail, means to spend effort on it. The task then names the question it came from, and the question shows the tasks that arose from it.

## What a task says

| Asked | Held by Jethro as |
| --- | --- |
| Why, and to whom? | An assessment of pertinence for each participant, with the reason |
| What for? | The intent it serves, and the outcome that would be enough |
| What gave rise to it? | References to exact revisions of memories. A task without grounds is refused |
| What does it wait for, or keep to? | Dependencies, conditions, and constraints on the outcome |
| Where does it stand? | Suggested, undertaken, in progress, done, realised, waiting, declined, put off, let go, set aside or to reconsider. Worked out when asked, and not stored |

## Three rules

**A suggestion is not a commitment.** Work suggested to a person is proposed, never undertaken. Only the person who is speaking can take it
on, decline it or report on it, and their exact words are kept with the change. Abigail can undertake only its own work. The check on the
words is made by code. That the words mean yes is the model's judgement.

**Done is not enough.** That something was carried out, and that it achieved what it was for, are recorded separately.

**Changed understanding asks again.** Abigail follows its own log. When a memory that a finished task rests on is corrected, withdrawn or
contradicted, or something between them is, the task comes back as a question with the reason. It is not undone. Someone says it is still
enough, or does it again. An answer to a question brings forward the work that waited for it.

## The 438 questions

They stay questions. None was turned into a task, and none will be in bulk. `abigail agenda --export FILE` still writes everything about each.

## What Jethro took over in 0.4 and 0.5

Each of these was a workaround in Abigail until M3.8.

| Now done by Jethro | How Abigail uses it |
| --- | --- |
| Who is acting | The launch names the participant. The model cannot. What is typed in Noah or at the command line is marked as such |
| What a task rests on | A reference with its exact revision, and what it is for |
| Following a change | Jethro saves how far it has read the mind's changes together with what they did. A mind that was put back to an earlier state is compared, not replayed |
| Results, and evidence for a judgement | Kept on the task, with the references that show it |
| Enough for one purpose and not another | A judgement that names the purpose. The task stays open for the rest, and a purpose added later asks again |
| Working together | One task that several join, each with their own part |

## Two tasks, or one?

A task has its own identity. Its words can change, and the earlier words stay in its history. When new work looks like a task that is already
held, by its words or by what it is for, Abigail records nothing yet. It is shown the task and asked: is this the same one, a different one, or
one that follows from it? The answer needs a reason. Jethro 0.5 can find such tasks too. Abigail still looks for them itself, because it also compares the words, and Jethro on principle does not. So "check the backups" can be two tasks for two servers, and one task can be worded three ways.

## After an interruption

The mind is saved first, and the tasks follow. If the program is stopped between the two, the next command or session follows the change then. `abigail
doctor` says how many changes are still to be followed. How far a change reaches is found through Tirzah, whole or not at all: if it could not all be
followed, the task says so.

## What Abigail still does itself

| Missing in Jethro 0.5 | Meanwhile |
| --- | --- |
| A way to decline a proposal | The proposal is retired with "Declined" and the person's words |
| Reading a few tasks without loading the workspace | The whole is loaded. Fine for hundreds of tasks, see the [report](../evidence/2026-12-25-m38/REPORT.md) |
