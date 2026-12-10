# M2.7 collective integration report: one mind, automatic retention and pertinence

10 December 2026. Nothing was merged and nothing was approved. Every IOMR
amendment went through the actual SCL service and is valid but unapproved.

## Pull requests in this tranche

| Repo | PR | What it contains | IOMR |
| --- | --- | --- | --- |
| Abigail | #7 | Automatic retention (`retain`, hook context, the five qualitative dimensions); native evaluation (RESULTS.md) | proposal-028ef4af amended to b24853e2, valid |
| SCL | #103 (on #100) | Plain-English explanation of the RS blocker; candidate rule that unresolvable legacy pins do not block the projection patch; 321 tests pass | n/a |
| Relational-Substrate | #28 (on #27) | Truth/reality clarification reconciled into a candidate input (449 operations), valid on the option-D scratch base; no manuscript change | candidate only |
| Tirzah | #92 (on #91) | Key occupancy assessed in real use: documented and deferred, with a reopening condition | proposal-7eca459b amended to 996556df, valid |
| Deborah | #25 (on #24) | Qualitative pertinent-selection contract; 4/4 precommitted frontier cases met | proposal-08a5bd5d amended to b08de5ac, valid |
| Keturah | #20 | Simplest retention configuration; the Codex per-call prompt would reintroduce per-item approval | proposal-674a9978 amended to 0508dc10, valid |
| Milcah | #25 | Advisory applicability and sufficiency qualifiers; original waypoint cases rerun, 5/5 met | not amended in this tranche |
| Mahalath | none | **Not done in this tranche** (semantic attention slice) | none |

## Behavioural evidence

**Abigail native run** (RESULTS.md):
- Met: T1–T5, T7, T8-choice and C7.
- Partial: T6 (Ben's question was not kept as its own record) and T8 (the
  deferral was not retained).
- No false retentions and no attribution errors. Cost $1.32.

**Deborah:**
- New independent evidence led to reopen; a repost led to no-change.
- Discriminating work was attended, and unfocused work was deferred with a
  reopening condition.
- A changed intent led to reopen.

**Milcah:** support with dissonance, gaps, inapplicable grounds and
insufficient grounds are now distinguishable.

## Limitations

- Pertinent context recall is lexical. It surfaced distractors in B04, B12
  and B13.
- Deborah's selection does not yet feed Abigail `retain`.
- Milcah's `stop` reason does not yet separate defeaters from direct
  conflicts.
- The Codex host approval configuration has not been verified.

## Decisions still with the owner

1. SCL #103 option D, which would unblock live RS validation. After that,
   what to do with the four legacy pins.
2. The RS #28 wording and propositions.
3. When something is admitted as a coherence factor. This stays deferred,
   and nothing was built for it.

## Codex follow-up

The table and behavioural results above are the original Claude run. The
follow-up completed the seven open PR branches with these changes. Each
branch remains under review.

| Review | Follow-up revision | Result |
| --- | --- | --- |
| [Abigail #7](https://github.com/gellsmore-svg/Abigail/pull/7) | `196207d` before this report | Quotes bound to the current host turn, optional personal and original-source attribution, revision-preserving corrections, and explicit retention approval scoped to the single native tool. |
| [Tirzah #92](https://github.com/gellsmore-svg/tirzah/pull/92) | `6181d45c0191514c1576d37d854461bcc21aa1d8` | Adopted-contract read in an authorised transaction, used by Abigail to preserve strict types and exact references while adding retention relationships. The global-key decision remains deferred. |
| [Milcah #25](https://github.com/gellsmore-svg/Milcah/pull/25) | `f7d15e4833ce9b36e24c1dd9dfa19361291cb651` | Scope-only advisory qualifiers survive structured output, with field validation. Abigail uses this version when the operator enables scrutiny. |
| [Keturah #20](https://github.com/gellsmore-svg/keturah/pull/20) | `d15fa7cab54c1b3dc6ce1c50fbee5d093d22eb93` | Verified the native approval setting via Abigail. Runtime MCP remains pinned to `cddbb960f5b7df15cf775e470cf8c5918a3cc345`. |
| [Deborah #25](https://github.com/gellsmore-svg/Deborah/pull/25) | `202f32c0a4d3e5944cde84eeb395a894fb538e46` | Invalid judgements are rejected before allocation. All four original model responses replayed with matching plans, including no-change and reopening cases. |
| [SCL #103](https://github.com/gellsmore-svg/SCL/pull/103) | `fe50769a42e4b53f289676919babdcaf906aa79a` | The repair exception checks every reference and compares the surviving partial views. A partially refused context cannot mask a second live pin. |
| [Relational Substrate #28](https://github.com/gellsmore-svg/Relational-Substrate/pull/28) | `68cadb8690b7deb6557908e807f71e6ab5a37ef2` | Rehearsed a combined 453-operation candidate with both the historical proposal and the author's truth/reality overlay. |
| [Mahalath #30](https://github.com/gellsmore-svg/mahalath/pull/30) | `73c62700d1c1ae5008874c9f872207ad1faffa6b` | Existing Codex semantic integration used at its prior pin. No Claude M2.7 branch was present. |

### Interactive evidence and installation

Enter the synthetic archive report from the [precommitted cases](codex-takeover-cases.json)
in an authorised disposable mind using the [quickstart](../../docs/m26-quickstart.md).
Use the [exact supplier manifest](../../design-work/initial-product-iomr/m2-supplier-pins.json).
The operator can enable retention, inspect what was learned, pause, disable
retention and remove the project hooks. No new permanent host configuration
is required.

In Codex 0.174.0 with GPT-6.2 Sol, the first session retained two records
without asking permission for either. One captured an unnamed speaker's
report, and one captured a separate inference with an exact ground. Explicit
recall prompted as configured. The second session used a new Codex profile
and the same mind. It asked to run the recall tool and the operator
cancelled it. The response still cited Tuesday's completion and the checksum
mismatch while leaving restore reliability unverified. Those details were
absent from the second prompt. Review the [allowlisted native transcript](codex-takeover-native.json).
The first trial ran the in-progress turn-binding and approval changes with
the earlier Tirzah pin `5eb53ab3ca5d79a07c67d399c0c0b2c939b91768`.
The fresh trial used the new Tirzah pin and Abigail source
`8f99a327d985a3a8c8ca05fa3f2dcb82165e0c58`. The native transcript records
the successful interactive rerun after a dotted Codex command-line override
failed to match the literal tool name. Further changes were checked
deterministically. Claude Code's original evidence predates the follow-up.

Abigail ran 44 local tests with the exact runtime suppliers, including a
strict contract and an unadopted draft, graph discovery without common
words, correction history and cross-turn refusal. One optional Ollama case
was skipped. Milcah ran 348 tests, Deborah 222, Keturah 50, and SCL 321
tests plus 48 subtests. Tirzah passed its hosted pytest checks. Relational
Substrate passed its hosted checks and the combined rehearsal.

### Model review and limitations

The reviewed SCL service at `b771e31fc4d9da619f1bdb3c08bb36d9865165be`
validated pending proposals. The following revisions remain unapproved.

| Repository | Exact proposal revision | Validation |
| --- | --- | --- |
| Abigail | `6bf2a342492b65bea013dd85c8bc60b50d1f7071d49312e80bc0a82860bb7460` | Valid after replacing the five staged owner operations by ID and aligning the existing one-mind and automatic-retention requirements. The first-fixture attribution and authority records remain historical and contextual. |
| Keturah | `63de0808809569df04504278a133899f3108273d58c2cad173c4f5c805f1e5a2` | Valid after recording the verified host behaviour. |
| Tirzah | `996556df0afcf21c79e72421af9bf56f02b24c3cedb74fa61b6bd4e7b6934cd7` | Valid. |
| Deborah | `b08de5ac8adcaa8a10d647d298429887b8d599f3fd4477f88cecac5ce5b154cb` | Valid. |
| Milcah | `67463b8817fcd7cd7c29749106a578b2f0d104e46bec76266a5d4af2dcaed2c7` | Existing proposal remains valid. |

The Substrate rehearsal used SCL #103 in disposable checkouts. Trusted
scratch replay preserved four legacy view refusals and validated candidate
`784770d140eb6cc1617ac08650e1b1ea7e4eed7851e81e044ccefca5eccaa03c`
with zero findings. The candidate has no author approval. The manuscript,
live canonical model and live projections remain outside the rehearsal.
SCL's separate [IOMR authoritative boundary workflow](https://github.com/gellsmore-svg/SCL/actions/runs/48661829512)
still reports a startup failure.

The explicit recall tool has bounded graph discovery. Automatic recall
uses lexical matching and can still surface distractors. The enabled
domain guides the model's qualitative judgement. Known attribution depends
on the launch setting and host-visible evidence. Deborah's plan remains
advisory and separate from Abigail retention. Admission of coherence
factors, approval of the SCL repair, the four legacy pin decisions, and
formal adoption of the Substrate wording and propositions remain open
for owner review. Test hybrid recall against distractors and inspect
provenance again before increasing automatic retrieval scope.
