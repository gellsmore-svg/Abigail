# Abigail — Digital Mind

> "a woman of good understanding" — 1 Samuel 25:3 (KJV)

Abigail is a portable, persistent and evolving digital mind architecture, intended to develop an evidence-grounded, semantically precise and intentionally structured understanding of the world in which it operates.

Its fundamental responsibility is **understanding**: not merely remembering information, but progressively understanding what that information means, how it relates to other information, why it matters and how that understanding changes over time.

## Vision

Abigail is intended to support both individual and organisational digital minds. An individual mind may span many aspects of human experience; an organisational mind may represent shared understanding within a defined purpose, scope and authority boundary.

The long-term vision encompasses:

| Cognitive capability | Purpose |
| --- | --- |
| Cognitive IOMR | Discover and refine intents, outcomes, process models, requirements and constraints. |
| Dynamic ontology | Identify entities and their relationships as understanding develops. |
| Dynamic taxonomy | Organise knowledge through evolving, purpose-relevant classifications. |
| Explicit dissonance | Preserve conflicting evidence, interpretations and intentions without manufacturing agreement. |
| Ever-present domains | Supply foundational perspectives from which understanding can develop without assuming their contents. |
| Reflective cognition | Consolidate evidence, discover relationships, revise understanding and generate pertinent enquiries. |
| Historical cognition | Preserve the provenance and evolution of both observed information and Abigail's interpretations. |

Cognitive IOMR is a central capability within Abigail, rather than the entirety of the product. The wider objective is a coherent, evolving cognitive model.

## Foundational direction

The following principles describe the intended direction, pending formalisation in the authoritative product IOMR model:

- **Evidence-grounded understanding:** Distinguish observations, assertions, inferences and uncertainty. Preserve the provenance of cognitive elements and relationships.
- **Coherence without false consensus:** Represent dissonance explicitly; revise interpretations when warranted and preserve alternative perspectives where appropriate.
- **Autonomous cognitive development:** Allow understanding to evolve without requiring human approval of every cognitive change. Inference must not confer authority to act.
- **Continuity and portability:** Cognitive identity and historical understanding should survive changes in language model, storage technology, execution environment and service provider.
- **Local-first, on-demand operation:** A continuously running service should not be a prerequisite for cognitive persistence. Network-accessible operation may be supported where appropriate.
- **Storage independence:** Favour a portable JSON representation, including discrete Git-compatible snapshots. Consider embedded SQLite for indexed, transactional operation and server-backed persistence where justified by actual workloads.
- **Appropriate information boundaries:** Distinguish individual and organisational minds, preserve access boundaries through derived understanding, and keep cognitive instance data separate from product source code.

Git-compatible snapshots are intended to support sharing, portability, inspection and development collaboration. Git is not a substitute for cognitive provenance or revision history, and live cognitive state need not be continuously committed.

## Ecosystem

Abigail is intended to integrate complementary, independently useful capabilities:

| Product | Responsibility |
| --- | --- |
| [Tirzah](https://github.com/gellsmore-svg/tirzah) | Memory, evidence and contextual retrieval. |
| [Mahalath](https://github.com/gellsmore-svg/mahalath) | Precise semantic differentiation. |
| [SCL](https://github.com/gellsmore-svg/SCL) | Intentional modelling and structural constraints. |
| [Deborah](https://github.com/gellsmore-svg/Deborah) | Process modelling and orchestration. |
| [Keturah](https://github.com/gellsmore-svg/keturah) | Capability discovery and exposure. |

Abigail will seek to preserve the independence and general applicability of each product. Integration boundaries and persistence requirements will be established through modelling and evaluated against actual use cases.

## Development approach

The provisional approach is to establish a coherent product within this repository, with explicit internal capability boundaries. Independent components may be extracted later if their responsibilities and use cases justify it.

Two distinct models must be recognised:

- **Product IOMR:** The authoritative, deliberately governed model describing what Abigail is intended to realise.
- **Cognitive instance model:** The continuously evolving understanding maintained by an individual Abigail instance.

The intended first experimental realisation is cross-document intent discovery and consolidation, with evidence, semantic precision, explicit dissonance and intentional retrieval. Wider cognitive capabilities will be developed incrementally through learning from realisations.

## Project status

**Foundational definition — pre-model and pre-implementation.**

This README records the product vision and provisional architectural direction. It is not an authoritative IOMR model, a formal specification or a commitment to a particular implementation.

The next milestone is to establish Abigail's authoritative product IOMR using SCL once the current enhancements to SCL and its metamodel have been completed and validated.

No implementation, schemas, API contracts, persistence adapters or runtime infrastructure are introduced at this stage.

## Licence

Apache 2.0, see [LICENSE](LICENSE).
