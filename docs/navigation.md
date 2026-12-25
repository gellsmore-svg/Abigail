# Looking around in a mind

`abigail.navigation.v1`, a read-only contract in `src/abigail/navigation.py`. Noah, or anything else that shows a mind, can be built on it.
Nothing is stored for it, so it cannot disagree with what the owners hold.

```bash
abigail look u-3bdbe56ed4cbe34f              # a memory key, a task, an agenda item, an enquiry, or a full reference
abigail look task-0f31c2a97d5e --depth 3     # everything within three steps, with the way there
abigail look … --json                        # the same for a program
```

## References

`service[:mind]/kind/id[@revision]`, for example `abigail:mind-3f9a21c4/memory/u-3bdbe56ed4cbe34f@2`. The service owns the thing. The mind is
named where an identifier could mean something else in another mind, and it stays the same through backup and moving. Without a revision, the
reference means the thing as it now stands. A reference is an address: it gives no permission, and does not say that the thing is true.

| Service | Kinds that can be followed |
| --- | --- |
| `abigail` | `memory`, `question` (on the agenda), `enquiry`, `change` (one saved change of the mind) |
| `jethro` | `task`, `intent`, `outcome`, `participant`, `result`, `process` |
| `mahalath` | `meaning` |
| `ed` | `passage`. It leads to the enquiries that consulted it. Ed holds the text |
| `scl`, `deborah`, `milcah`, `keturah` | Named, with a note of where to ask. They cannot be followed from here yet |

## What comes back

| Part | Says |
| --- | --- |
| `ref`, `service`, `kind`, `title` | Which thing, and whose |
| `current` | Whether this is how it now stands. Nothing, where only the owner knows |
| `about` | The owner's own particulars |
| `links` | `type`, `to`, `title`, `basis` (who recorded the link) and `standing` |
| `more`, `complete` | Whether a limit left anything out |

## Rules for the interface

- Each service answers for its own things, and nobody keeps a copy.
- A link says who recorded it. A suggestion, or grounds that have since changed, is marked as such in `standing`.
- Every call has a limit, and says when there is more.
- What is unknown is shown as unknown. Contradictions stay visible. There is no score for coherence or pertinence.
- Reading changes nothing. Correcting, withdrawing and answering for a task go through their own commands.
- Nothing about colour, layout or gestures belongs in a service.
