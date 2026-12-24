# Federated product-intent contributions

Graham requires eventual product-intent federation with independently governed
suppliers. The first Abigail fixture uses local evidence and can proceed on
its own once its model is approved. This matrix records candidate purpose
matches and the current identity checks. [Abigail issue #3](https://github.com/gellsmore-svg/Abigail/issues/3)

## State on 24 December 2026

Each supplier now declares a model identity on `main`: `tirzah-semantic-engine`, `mahalath`, `deborah`, `keturah` and `milcah`.
Ed declares `ed-bible-translation` on its research branches. None of them has an Intent in its canonical records on any branch.
Their Intents exist only in proposals that nobody has approved. Abigail's model therefore holds no `contributes_to` links, because
a link would point at a record that does not exist. Once one supplier's proposal is approved, add its link and check it with
`resolve_collective`. The checks below are older and are kept as the record.

## Provider checks

On 7 December 2026, read-only GitHub inspection checked the main trees and
the design or scaffold refs listed below. The Abigail target IDs are from
the pending product proposal. Supplier intent IDs marked proposed were
observed in service proposals. The applicable provider models and active
canonical Intent records must be verified before creating any links.

| Supplier and candidate contribution | Abigail target | Observed provider and readiness |
| --- | --- | --- |
| Tirzah supplies preserved evidence and evolving semantic relationships for earlier and current understanding. | `intent-continuity` | Proposed 2.1.0 model `tirzah-semantic-engine` with `intent-preserve-evidence` and `intent-evolve-semantic-relationships` in `proposal-7eca459bd88e5bb430904a14`. The design ref at `8e08afc` has an empty canonical Intent set. Main at `92eb70d` has no product model config. [Tirzah PR #88](https://github.com/gellsmore-svg/tirzah/pull/88) |
| Ellensúly supplies contextual risk and incomplete-understanding review when materially consequential dissonance warrants it. | `intent-preserve-dissonance` | Proposed 2.1.0 model `ellensuly` with `intent-epistemic-incompleteness` and `intent-authorised-candidate-submission` in `proposal-6373a46a043314b2872c26d7`. The design ref at `d94f078` has an empty canonical Intent set. Main at `1cb2b3c` has no product model config. [Ellensúly design tranche](https://github.com/gellsmore-svg/ellensuly/issues/8) |
| Mahalath can contribute precise meaning differentiation, contextual definitions and provenance. | `intent-differentiate-meaning` | PR #27 at `2acf502` has a 2.0.0 consumer scaffold without a model ID or canonical Intent. Main at `19476db` has no product model config. The independent product model is requested in #28 and its identity is unresolved. [Mahalath issue #28](https://github.com/gellsmore-svg/mahalath/issues/28) |
| Deborah can contribute bounded process descriptions and realisation constraints for cognitive work with explicit outcomes and stopping conditions. | `intent-autonomous-understanding` | PR #21 at `5e4b661` has a 2.0.0 consumer scaffold without a model ID or canonical Intent. Main at `90971ac` has no product model config. The independent product model is requested in #22 and its identity is unresolved. [Deborah issue #22](https://github.com/gellsmore-svg/Deborah/issues/22) |
| SCL supplies governed intentional modelling and preservation of shared coherent context. | `intent-discover-intentionality` | Pinned `536abdd` and main at `00be7cd` expose canonical `intent-govern-framework`, `intent-externalise-context` and `intent-preserve-coherent-context-across-uses`. The 2.0.0 framework self-model has no `model_id`, so a qualified provider identity remains unresolved. [SCL framework configuration](https://github.com/gellsmore-svg/SCL/blob/00be7cd1ee77d9e83bceac6339a254095b2ffe2b/imk.json) |
| Keturah may contribute discovery of available capabilities when there is a direct relationship to Abigail's scope or authorised enquiry. | `intent-scope-authority`, if a direct purpose is confirmed | PR #16 at `af48462` has a 2.0.0 scaffold without a model ID or canonical Intent. Main at `8499f9e` has no product model config. Product intent federation and runtime capability negotiation have separate scopes. [Keturah PR #16](https://github.com/gellsmore-svg/keturah/pull/16) |
| Milcah may contribute scrutiny of rational coherence when it directly supports locating disagreement. | `intent-preserve-dissonance`, if a direct purpose is confirmed | PR #20 at `e253eeb` has a 2.0.0 scaffold without a model ID or canonical Intent. Main at `031d975` has no product model config. A supplying Intent remains unresolved. [Milcah PR #20](https://github.com/gellsmore-svg/Milcah/pull/20) |
| Hoglah supplies queueing. A direct product-intent contribution is unresolved. | Unresolved | PR #18 at `23f75f3` has a 2.0.0 scaffold without a model ID or canonical Intent. Main at `5ff53b2` has no product model config. [Hoglah PR #18](https://github.com/gellsmore-svg/hoglah/pull/18) |

## Staging conditions

In the pinned SCL 2.1 candidate, Abigail owns each `contributes_to` edge
from a verified active external `model_id::record_id` to its local Intent.
The consumer-side `federation.json` catalogue maps model identities to
explicitly authorised read-only local folders. GitHub trees are evidence
for this matrix. The provider for a collective read is an authorised local
checkout or folder for the applicable integrated model.

All observed suppliers still lack an eligible identity, an integrated active
Intent or both. For a future batch, verify the exact provider revision, model
ID and Intent independently of the folder name. Stage the smallest genuine
set of edges through the SCL service. Exercise `resolve_collective` against
consumer-owned provider fixtures with a shared descendant, cycles and explicit
missing, denied and retired cases. Check recorded cutoffs per provider and
keep partial results visible. The collective view and local intent coverage
serve separate review purposes.
[Pinned SCL federation contract](https://github.com/gellsmore-svg/SCL/blob/536abdd2a9bc4e43204615b1c3a22268dada039a/docs/metamodel-2.1.0.md#federated-intents)
