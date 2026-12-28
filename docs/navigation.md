# Looking around in a mind

`abigail.navigation.v1`, a read-only contract in `src/abigail/navigation.py`. [Noah](https://github.com/gellsmore-svg/Noah) shows a mind in the browser with it.
Nothing is stored for it, so it cannot disagree with what the owners hold.

```bash
abigail look u-3bdbe56ed4cbe34f              # a memory key, a task, an agenda item, an enquiry, or a full reference
abigail look task-0f31c2a97d5e --depth 3     # everything within three steps, with the way there
abigail look … --json                        # the same for a program
```

## References

`authority[:instance]/kind/identifier[@revision]`, for example `abigail:mind-3f9a21c4/memory/u-3bdbe56ed4cbe34f@2` or `ed/passage/John.15.4`.
This is the contract that the suite shares, `keturah.reference.v1`, and the tests hold Abigail to its published examples. The authority answers for
the thing. The instance is the mind, where the same identifier could mean something else in another one, and it stays the same through backup and
moving. A reference is an address: it gives no permission, and does not say that the thing is true. The form that Jethro 0.4 wrote,
`ed:passage:John.15.4`, is still read.

**A revision means that revision.** Without one, the reference means the thing as it now stands. With one, it is never replaced by a later one.
What a task rests on shows the words that were relied on, and beside them the present words if they differ. Before a reference is kept as
evidence, its owner is asked: it is then `verified`, `not found`, or `not checked` where the owner cannot be asked from here, with the reason.

| Service | Kinds that can be followed |
| --- | --- |
| `abigail` | `memory`, `question` (on the agenda), `enquiry`, `change` (one saved change of the mind), `thing`, `relationship`, `undertaking`, `examination` |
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

## For a program that shows a mind

`abigail view` answers requests as lines of JSON (`abigail.view.v1`, in `src/abigail/view.py`): `hello`, `understanding`, `work`, `look` and
`around`, and for the person's own part `answer` and `correct`. `graph`, `mind_itself` and `thinking` show the [web of meaning, its counts and changes, and Abigail's own thinking](meaning-and-thinking.md). It opens no port, and ends when the program that started it closes its input.
Who is looking comes from the launch, never from a request. Noah's
[design note](https://github.com/gellsmore-svg/Noah/blob/main/docs/design.md) describes how another component can be shown beside Abigail.

## Rules for the interface

- Each service answers for its own things, and nobody keeps a copy.
- A link says who recorded it. A suggestion, or grounds that have since changed, is marked as such in `standing`.
- Every call has a limit, and says when there is more.
- What is unknown is shown as unknown. Contradictions stay visible. There is no score for coherence or pertinence.
- Reading changes nothing. Correcting, withdrawing and answering for a task go through their own commands.
- Nothing about colour, layout or gestures belongs in a service.
