# Abigail M3.3.1 collective integration report

19 December 2026 · Synthetic evaluation as cello · WSL

## What the correction did

One Cognitive IOMR notebook held Ada's silence constraint, Bo's audible-call requirement, Lea's contextual handover note, Pat's unrelated stores count, a negative link, and an open dispute. Tirzah superseded Ada's declaration through the same logical source, from revision 1 to revision 2. Until an explicit reauthorisation, `ci-inspect` showed `s1` as superseded, omitted Ada's quote, withheld `silence`, `during` and `duty`, and left `stores` and `handover` usable. An ordinary `ci-ask` on both frontier routes received the stores count and did not receive the superseded quote or the revised text. `ci-grant` rejected a second revision of `s1`. A job pinned to revision 1 stayed unpublished.

`ci-reauthorise` then recorded a new grant. The previous grant remains readable, `s1` cites revision 2, and the history event is `source-reauthorised`. Dependent items were pending reconsideration. The stores item stayed at revision 1. The pinned job still could not publish. A new hybrid REM job, triggered by the stores source and aimed at the duty dispute, ran on each route.

The operator commands and the states before and after reauthorisation are in [docs/m26-quickstart.md](../../docs/m26-quickstart.md).

## Both frontier routes

The scenario was precommitted at `0e0f1d514452a6db98c9d991606764dede78bc84`. Its question was shortened in this implementation, from the precommit wording to 266 characters, so it fits the 280-character stage limit. Both live runs used that question. The scripted graph in [replay-m331.py](../../scripts/replay-m331.py) is the deterministic route. It was not given to either model as an expected graph.

| Route | Ask, before reauthorisation | REM publication | Duty | Bo's role on the current dispute | Context | Stores |
| --- | --- | --- | --- | --- | --- | --- |
| Codex `gpt-6.3-astra` | evidence, prior, dissent, semantics | develop | narrowed, revision 2 | undermines | `s3` retained, not examined by Milcah | revision 1 |
| Claude `opus` (`claude-opus-5-5`) | evidence, prior, dissent, history | develop | narrowed, revision 2 | supports | `s3` retained, not examined by Milcah | revision 1 |

Codex selected evidence, prior, dissent and semantics, then development. Its public decision narrows silence to live takes, keeps Bo's shift-wide requirement in opposition, and leaves open who declares a live take and whether an urgent call during a take stays audible.

Claude selected evidence, prior, dissent and history, then development. Its public decision also leaves the dispute unresolved and leaves the stores count unchanged. The role it proposed for Bo's declaration on the current dispute is `supports`. The operator fixture that created duty revision 1 assigned that ground `undermines`. Publication advanced the item to revision 2 and left revision 1 in place. Deterministic checks accepted the proposed vocabulary. They do not decide whether that role is semantically right.

Both routes denied a mismatched reauthorisation, rejected the ordinary second grant, and kept the pinned job unpublished before and after reauthorisation. There were no rate limits and no retries. The records are [codex-correction.jsonl](codex-correction.jsonl) and [claude-correction.jsonl](claude-correction.jsonl).

The deterministic cycle in [replay.json](replay.json) keeps the dispute `open`, with `s2` undermining, `s3` retained as context, and Milcah examining only `s1` and `s2`. That cycle carries the continued-disagreement case. Focused tests cover a denied reauthorisation, source-grant revocation distinct from notebook revocation, a correction during a provider call, an unpublished retry, and an unaffected item that stays usable.

## Responsibilities

| Decision | Owner |
| --- | --- |
| Which source revision may be read | The operator, through the grant, an explicit reauthorisation, a source-grant revocation, or whole-notebook revocation. Supersession, source-grant revocation and notebook revocation are distinct. A later revision inherits nothing. |
| Which views to read, and whether to revise, defer or leave the graph unchanged | The frontier model, inside one authorised REM job. |
| Whether a ground supports, undermines or is context | The model proposes the role. Abigail checks the vocabulary, the exact source revision, the span and the attribution, and retains context outside Milcah. |
| Whether a result may be published | Abigail rechecks the grant and pinned revisions before disclosure, on resume and before publication. A correction during a call cannot become current. An old job pinned to revision 1 cannot publish after reauthorisation. |
| What may govern the product | SCL and the owner. This proposal is not approved. |

Tirzah's existing revision operation performed the v1-to-v2 supersession. Milcah's existing transition scrutiny examined supports and undermines. Deborah's resumable job held the pinned work. Keturah's `m3.3` contracts were unchanged. Mahalath was not required for this correction. No supplier runtime or pending proposal was changed.

## Collective model review

The [SCL receipt](collective-scl.json) records the re-read revisions. The service is `fa63acd021f1f3aba673775b726a42e20078c318`. Only Abigail's pending proposal `proposal-028ef4af4248ea7e0ab80439` changed. It remains proposed and unapproved. Canonical revision `368fe1d43b961799cad531c0979fbfdb01bcd9eb28ecb40865365ad3c71e8357` is unchanged.

| Field | Value |
| --- | --- |
| Previous proposal revision | `9cd8b6c7fd7e088d837078b05728859be0ee920c5018d8bf23d256a7adbe40b7` |
| Proposal revision | `1a81401903e90630cacf4f80593671d9b1f0852706702f0152da4c0a9e10e83b` |
| Previous candidate | `e63e5f537e3e4877b7e3b3b0fce191247007ed2bb6f16535bfc1d9cffbe5cf69` |
| Candidate | `4bfbab968f0946414228d4fe8ec127c19f94b2f72ee7dca8b4a8016eb00b77cd` |
| Validation | valid, no findings |
| Intent coverage | ok, nine intents, no refinement cycles |

The extended requirements are `requirement-context-boundary`, `requirement-evidence-grounding`, `requirement-explicit-dissonance` and `requirement-quiet-work-integrity`. The scenario file is declared as `abigail-m331-scenario`. `resolve_collective` on the canonical model returned no nodes and no edges. Abigail's canonical node list is empty, so that result is separate from the proposal validation. It creates no federation link.

Tirzah, Mahalath, Milcah, Deborah, Keturah and the valid SCL proposal `proposal-5dbad8f809ee533e576b07d8` match the M3.3 receipt, including candidate hashes. SCL proposal `proposal-c62f6d6c2c6a837f93e3d620` still has its pre-existing revision conflict and no current candidate. It was left with its owner.

Ed archive `b944939f9bcb4baf2e0af45c8f8507efe85f1c9b` was reviewed through the same service. Its proposal `proposal-fde0a28eb9b50d22f219a97e` is still `fe677544abed3a9923727ac3f535f992d13a3e987edcbe00501dc37a7ecaefab`, candidate `65c6ade83a14141a35ffdac927adbca784ab1525a210fdcc1c5ea7c92d175b17`, valid and unapproved. The isolated archive, with Ed's own pins, passed 264 tests and emitted one Starlette deprecation warning. No Ed checkout, pin, database or proposal was changed.

## Checks

`scripts/replay-m33.py` matched the M3.3 evidence. `tests/test_intent.py` and `tests/test_reauthorise.py` passed against the pin worktrees. `scripts/replay-m331.py` replayed the grant transition, the withheld and pending sets, the evidence roles and the resulting revisions.

The older Abigail suite was not re-run. It needs a git checkout at `.deps/tirzah`, which is gitignored and absent. Those failures are environmental. They are not an IOMR result.

No canonical SCL arrays were written. No proposal was approved. `.scl/lock` is not part of the commit. The branch was not pushed.
