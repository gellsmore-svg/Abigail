# Relational differentiation and overlapping taxonomies

18 December 2026 · Abigail M3.0 extension · Development worktree owned by cello

## Behaviour

The live trial used a pump and a sensor that both carried the label Amber.
Abigail recorded three distinct judgements about the same directed pair.

| Proposition | Standing | Relevant evidence |
| --- | --- | --- |
| S2 and P17 share a label | Inferred | Mai and Ivo each report the same wording. |
| S2 and P17 occupy the same bay | Inferred | Both place their respective asset in bay four of the east workshop. |
| S2 controls P17 | Contradicted | Rue reports a suggestion of control. Eli reports that inspection found no control path. Both accounts remain attached. |

[Namesake results](namesakes.json) contain separate identities, two shared endpoint references,
exact quotations, attribution, source revisions, applicability, alternatives and Milcah receipts.
No identity, equivalence or cause was asserted. Explicit contradiction challenges the proposition
recorded in the claim field. It never negates every other connection between the endpoints.

In the [vessel trial](shared-asset.json), Abigail derived two memberships from the reported
attributes of V8. Its red tag met the paired-lift criterion for this week's dispatch. Its ceramic
lining met the lining-review criterion for annual inspection. The same vessel is an instance
in both assessments. The classes belong to distinct purpose-scoped schemes. Lining-review is
itself the subject of a non-hierarchical overlap with seal-review. The report of overlap does
not establish that V8 is a member of seal-review.

The [first vessel run](first-shared-asset.json) exposed a bug. Different class descriptions
produced separate identities for the same inspection scheme. The corrected worker requires a
single definition of each scheme in its batch. Both inspection classes now reference the same
Tirzah taxonomy entity. Their class-specific purposes and applicability remain distinct.

The first three assessments filled the live call's budget. A [focused follow-up](follow-up.json)
asked about another relationship between the inspection classes, without naming the predicate.
It stored peer status alongside overlap. All four assessments remained current. The two membership
applications are inferences across records. Overlap and peer status were already reported by Wen.
Restoring those relationships in structured form earns no independent discovery credit.

## Execution and assessment

The [two scenarios and criteria](scenarios.json) were frozen in
`03e8057ae60421aca83708771600f0c580de4939` before implementation. The runner checks their digest.
Only attributed reports enter each initial temporary mind. The initial model sees no assessment
criteria or explicit edges. The follow-up replays the saved initial decision into a fresh mind
and exposes that history plus a focused question. Codex CLI requested `gpt-6.3-astra` on synthetic
data. Both initial cases were run twice during development. The complete saved results represent
the corrected run. The first vessel failure is retained separately.

The [automated scenarios](../../../tests/test_relations.py) exercise five standings. Only an
operator can establish a supported current revision with a recorded reason. An unexamined design
question progresses to examined but unsubstantiated without changing a separate established
spatial judgement. Another case preserves a location dispute while treating its challenge as
context for the name comparison. The tests also exercise concepts, reversed direction, another
purpose, a custom relation type, correction, stale exclusion and rejection of invalid batches.
Operator establishment and the two open standings were tested with deterministic proposals.
The live calls produced inferred and contradicted assessments.

To reproduce with the [pinned environment](../../../docs/m26-quickstart.md#typed-relationships-and-overlapping-taxonomies),
run these commands from the checkout.

```bash
python scripts/evaluate-relations.py --replay
python scripts/evaluate-relations.py --replay --follow-up
python -m pytest -q -rs
```

Replay compares the full stored result, excluding the provider route, and runs real validation,
scrutiny, publication and inspection. It makes no provider calls. For a separately authorised
live run replace `--replay` with `--live --provider codex --model gpt-6.3-astra`. The follow-up
uses the original recorded first pass. Model responses may vary.

## Storage and boundaries

- Typed assessment identity includes the domain, ordered node IDs, extensible relationship type,
  purpose and applicability. Use a specific type for each predicate. Standing can evolve through
  revisions. Different contexts or types can coexist. A missing entry carries no negative finding.
- Node identity includes kind, defining source key, local key and any taxonomy ID. Taxonomy
  identity uses the domain, defining source key and scheme key. Definitions have their own
  revisions. A class is a first-class endpoint. Nothing automatically propagates membership,
  equivalence or causation. Identification across different anchors and paraphrases remains open.
- Tirzah records an `assessment` edge with evidence spans and a same-key CUV and source holding
  its typed interpretation. Read the standing and citation polarities before using any edge.
  An edge can represent an open or rejected proposition. Contextual citations identify what was
  considered. Only supporting and contrary citations enter Milcah transition scrutiny. This
  checks evidence linkage, without independently proving the model's interpretation.
- A local operator decision concerns one exact revision and purpose. It cannot grant access,
  external action or IOMR approval. The existing domain-wide invalidation rule remains conservative.
  Older evidence and decisions remain inspectable. No universal consonance score was introduced.
- A discovery page contains up to eight inputs and three assessments. A new focus can examine
  further relationships on the same evidence. An anchor index retains up to 32 IDs. Recall checks
  up to eight candidate IDs and includes at most four current readings. Listing pages contain up
  to 16 assessments before filters. Silence on a page is never evidence of absence.
- A temporary mind created by the original `8d4bfcb` runtime retained its original unit unchanged
  after the extension added a typed assessment. Both remained available under their respective
  Tirzah contract revisions. The original four-case M3.0 replay remains in the regression suite.

[Verification](verification.json) records the tests and exact revisions. No supplier branch or
pin changed. Ed was checked only through its separate archived environment. [SCL](scl-review.json)
validated the extension to the pending proposal. The canonical model and owner decisions remain
unchanged.
