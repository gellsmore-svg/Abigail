# Abigail, Jethro and the waiting questions

Read against Jethro 0.2.0 at `9e22214` (`jethro.public.v2`), on 24 December 2026. Jethro 0.3 was still being written. Abigail does not
import Jethro, and nothing here runs yet. Check this page against 0.3 before building on it.

## Who does what

| | Holds | Does not |
| --- | --- | --- |
| **Abigail** | What it understands, what bears on what and why, open questions, positions and their grounds, and what would reopen them | Assign work, or keep a second list of tasks |
| **Jethro** | Tasks, and how they relate: who proposed, undertook, deferred or finished them, what they wait for, what follows them | Decide what is pertinent, or call a model |
| **Deborah** | How a thing is done: processes, their steps and their controls | Say that a task is worth doing, or finished |

Abigail's agenda is a list of **questions**, and most of them should never be tasks. A question becomes a task when someone, perhaps
Abigail, means to spend effort on it.

## What would pass between them

**From Abigail to Jethro**

| When | Jethro operation | Rule |
| --- | --- | --- |
| Abigail decides to look into a question | `add_task`, basis `inferred` | Never `stated`. No person asked for it |
| It thinks a person should do something | `add_task`, basis `recommended`, then `propose_for` | Never `undertake`. Only that person can |
| It takes the work on itself | `undertake` for its own participant | Only when someone asked for it in a session |
| Its reasons change | `set_pertinence`, with the reason | Rename `discrimination` to `discriminating_potential`. The other four names match |
| It puts something off | `add_condition` with what would bring it back | Keep the words of `reopen_when` |
| An enquiry concludes | `record_realisation`, pointing to the enquiry | The position itself stays in Abigail |

**From Jethro to Abigail:** the tasks that bear on this conversation, read at the start of a turn like any other memory, and events
that may reopen a question. Abigail judges what an event means.

**Neither copies the other.** Each keeps the other's identifier. If they disagree, for instance because a task is finished and its
question is still open, that is worth showing and not something to smooth over.

## Moving the 438 questions

Do not turn 438 questions into 438 tasks. `abigail agenda --export FILE` writes everything about each item, and creates no task.

| Kept | Where in the export |
| --- | --- |
| Original identity | `id`, for example `agenda:cbo:…`. Jethro's identifiers allow no colons, so `portable_id` is a stable one that fits |
| The source's words, standing, digest and earlier findings | `received`, unchanged |
| Every decision with its reasons | `decisions`, oldest first |
| What it waits for, and what would reopen it | `depends_on`, `reopen_when` |
| Investigations | `enquiries`, with their outcomes |

1. Export, and keep the file. Nothing in Abigail changes.
2. Offer Jethro only the items where `work_was_chosen` is true. That should be few.
3. For each, `add_task` with `portable_id`, basis `inferred`, and `id` in its origin. Add `depends_on` where both ends are tasks. Where the
   other end is only a question, use a condition in words.
4. Later decisions to take something up go to Jethro as they are made. The questions stay in Abigail.
5. Retire nothing in Abigail until a round trip gives back the same decisions, dependencies and conditions.

## To settle with Jethro 0.3

- **Circles.** Abigail refuses a circle of waiting questions. Jethro stores one and reports it as dissonance. Both are reasonable. Agree
  which holds for a task that came from a question.
- **Origin.** Is there a field for an outside identifier that survives rewording? Without one, step 3 loses the original identity.
- **One store or two.** If both use Tirzah's new record log, a task and its question could refer to each other's exact revisions.
- **Who is Abigail there?** One digital participant for each mind seems right. A host session is not a participant.
