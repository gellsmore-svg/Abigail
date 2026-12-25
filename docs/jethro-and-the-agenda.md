# Abigail, Jethro and the waiting questions

How Abigail uses Jethro 0.3 (`jethro.public.v2`) at the revision in `src/abigail/data/suppliers.json`. This runs, in `src/abigail/tasks.py`.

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
| Where does it stand? | Suggested, undertaken, in progress, done, realised, waiting, declined, set aside or to reconsider. Worked out when asked, and not stored |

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

## What Jethro 0.3 does not give, and what Abigail does meanwhile

These are for Jethro to consider. Abigail did not change it.

| Missing | Meanwhile |
| --- | --- |
| A way to decline a proposal | The proposal is retired with "Declined" and the person's words |
| Evidence on a realisation | A separate `evidenced_by` relation to the result |
| A place for constraints | In the detail of the relation to the outcome |
| An end to an execution once the task is realised | Its standing is read from the realisation |
| Reading a few tasks without loading the workspace | The whole is loaded. Fine for hundreds of tasks, see the [report](../evidence/2026-12-25-m37/REPORT.md) |
