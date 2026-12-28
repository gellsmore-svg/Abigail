# Abigail — Digital Mind

> "a woman of good understanding" — 1 Samuel 25:3 (KJV)

Abigail is a portable, persistent and evolving digital mind architecture, intended to develop an evidence-grounded, semantically precise and intentionally structured understanding of the world in which it operates.

Its fundamental responsibility is **understanding**: not merely remembering information, but progressively understanding what that information means, how it relates to other information, why it matters and how that understanding changes over time.

## Try the Digital Mind

[Download the latest public package](https://github.com/gellsmore-svg/Noah/releases) for native Windows, Linux or WSL. It includes Abigail, Noah, Jethro and the pinned suppliers, with a bundled Python. Install it for one user or run it in portable mode; neither requires MongoDB or Docker. You bring your own signed-in AI host.

- [Installation and upgrades](INSTALL.md) · [Everyday use](docs/everyday.md)
- [Conversation exchange](docs/exchange.md): bring conversations from another assistant into a mind using a shared or synchronised folder, and return briefings. See the release notes for automatic exchange support and its limitations.
- [Noah](https://github.com/gellsmore-svg/Noah) lets you browse understanding, follow relationships and manage the work arising from it.

This is an experimental product. Start with one non-confidential domain, and report what it remembers or projects poorly. The software and mind data are separate; the mind stays local, although the chosen AI host receives the context it needs to reason.

## Vision

Each Abigail instance is one mind. It can preserve understanding across many aspects of experience and distinguish its own understanding from perspectives expressed by people or organisations. The attribution and applicability of a perspective depend on the available evidence and authority.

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

The following principles describe the intended direction, formalised in the [product IOMR model](TRACEABILITY.md):

- **Evidence-grounded understanding:** Distinguish observations, assertions, inferences and uncertainty. Preserve the provenance of cognitive elements and relationships.
- **Coherence without false consensus:** Represent dissonance explicitly; revise interpretations when warranted and preserve alternative perspectives where appropriate.
- **Autonomous cognitive development:** Allow understanding to evolve without requiring human approval of every cognitive change. Inference must not confer authority to act.
- **Continuity and portability:** Cognitive identity and historical understanding should survive changes in language model, storage technology, execution environment and service provider.
- **Local-first, on-demand operation:** A continuously running service should not be a prerequisite for cognitive persistence. Network-accessible operation may be supported where appropriate.
- **Storage independence:** Favour a portable JSON representation, including discrete Git-compatible snapshots. Consider embedded SQLite for indexed, transactional operation and server-backed persistence where justified by actual workloads.
- **Appropriate information boundaries:** Preserve applicable information boundaries through derived understanding and keep cognitive instance data separate from product source code.

Git-compatible snapshots are intended to support sharing, portability, inspection and development collaboration. Git is not a substitute for cognitive provenance or revision history, and live cognitive state need not be continuously committed.

## Ecosystem

Abigail is intended to integrate complementary, independently useful capabilities:

| Product | Responsibility |
| --- | --- |
| [Tirzah](https://github.com/gellsmore-svg/tirzah) | Memory, evidence and contextual retrieval. |
| [Mahalath](https://github.com/gellsmore-svg/mahalath) | Precise semantic differentiation. |
| [SCL](https://github.com/gellsmore-svg/SCL) | Intentional modelling and structural constraints. |
| [Deborah](https://github.com/gellsmore-svg/Deborah) | Process modelling and orchestration. |
| [Milcah](https://github.com/gellsmore-svg/Milcah) | Scrutiny of whether an argument holds together. |
| [Jethro](https://github.com/gellsmore-svg/Jethro) | Tasks, who undertakes them, and when they need another look. |
| [Noah](https://github.com/gellsmore-svg/Noah) | A window on a mind and its work, in the browser. |
| [Keturah](https://github.com/gellsmore-svg/keturah) | Capability discovery and exposure. |
| [Ed](https://github.com/gellsmore-svg/Ed) | Biblical text, words and grammar, as evidence. Optional. |

Abigail will seek to preserve the independence and general applicability of each product. Integration boundaries and persistence requirements will be established through modelling and evaluated against actual use cases.

## Development approach

The provisional approach is to establish a coherent product within this repository, with explicit internal capability boundaries. Independent components may be extracted later if their responsibilities and use cases justify it.

Two distinct models must be recognised:

- **Product IOMR:** The authoritative, deliberately governed model describing what Abigail is intended to realise.
- **Cognitive instance model:** The continuously evolving understanding maintained by an individual Abigail instance.

The first experimental realisation was cross-document intent discovery and consolidation, with evidence, semantic precision and explicit dissonance. Development now follows what real use shows is missing.

## Project status

Abigail runs today inside Claude Code or Codex, on Linux, WSL and Windows. It remembers what is pertinent to a domain you choose, recalls it unprompted in
later sessions, takes corrections, and keeps its history. It keeps the work that arises from what it understands, and asks again
when that changes. Noah shows all of it in the browser. With [Ed](https://github.com/gellsmore-svg/Ed) connected it can conduct
grounded enquiries into the biblical text. It is experimental, and used by few people so far.

- [Install it](INSTALL.md), then see [everyday use](docs/everyday.md).
- [What it has been shown to do, and where it falls short](evidence/2026-12-27-m41/REPORT.md)
- [Conversations held elsewhere](docs/exchange.md), for example with ChatGPT: how they reach Abigail, and how she answers without being asked each time
- [Platforms and hosts](docs/platforms-and-hosts.md)
- [Current development direction](BUILD-NEXT.md)

## Licence

Apache 2.0, see [LICENSE](LICENSE).
