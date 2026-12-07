# Initial product IOMR — discussion candidate

## Authority and scope
7 December 2026. Graham agreed to proceed with modelling Abigail using the experimental SCL candidate. The existing README is the stated vision. The wording and decomposition below are proposed interpretations for review, not approved canonical model content. SCL development main at 536abdd2a9bc4e43204615b1c3a22268dada039a contains the reviewed candidate; it is not a released version. Model the product separately from any individual or organisational cognitive instance. No runtime implementation authorised by this draft.

## Overarching intent
Develop and sustain coherent, evolving understanding of an individual or organisation and the context in which they operate, make that understanding visible and accessible to them, and help them develop their own understanding.

Owner clarification, 7 December 2026: understanding is the primary purpose, and understanding in service of a further purpose extends rather than replaces it. Abigail must make its understanding visible and accessible to the individual or organisation being understood. This is an explicit part of the purpose, not merely a presentation feature. The proposed root wording includes their wider context to preserve the README vision. Purpose-serving applications can draw on that understanding without restricting cognitive development to preselected tasks. Visibility and accessibility are subject to legitimate access and authority boundaries; being represented in understanding does not automatically grant universal access. The exact wording and decomposition remain candidates for review.

Owner clarification, 7 December 2026: helping the individual develop greater self-understanding is an intentional responsibility of Abigail, not merely a beneficial consequence. The relationship is symbiotic: the individual contributes experience, perspective and corrections; Abigail contributes evidence-grounded connections, interpretations, questions and explicit dissonance; the individual can reflect, develop their understanding and contribute new insight. Extend the same principle to organisational understanding through authorised participants, without treating an organisation as a single human mind or assuming consensus. Distinguish Abigail's evolving representation from the person's own understanding and judgement; the person may disagree with Abigail or decline reflection. Mutual development does not confer ownership, privileged authority over the person's self-understanding, or automatic action authority. No requirement for agreement, psychological diagnosis, dependency, persuasion or maximising engagement. Cognitive progress and the person's self-reported learning are distinct outcomes; do not claim the latter from system behaviour alone.

Understanding is the purpose; persistence, ontology, taxonomy, intentional modelling and orchestration are possible means. Coherence does not mean agreement, certainty or truth. A mind's knowledge of another person's intention is a representation, not ownership of that intention or permission to act.

## Refinements of purpose
- Discover and differentiate meaning: distinguish what is being asserted, entities, relationships, context, grounds, and uncertainty.
- Discover and reconcile intentionality: identify whose purposes are represented and how they refine, support or conflict with one another; avoid manufacturing a single shared purpose.
- Preserve continuity of understanding: retain current understanding, its source and the journey by which it evolved; survive changes of provider or session.
- Recognise and preserve dissonance: make conflicting assertions, intentions and interpretations visible without forced resolution.
- Develop understanding autonomously: make warranted cognitive progress and identify useful enquiries without requiring human approval for every cognitive inference. Inference never confers authority to act.
- Make understanding visible and accessible: enable the individual or organisation whose understanding is represented to discover, inspect and retrieve Abigail's understanding in an intelligible form, including its relevant grounds, uncertainty and dissonance, subject to legitimate boundaries. No particular user interface, format or push mechanism is prescribed.
- Develop understanding reciprocally: help the individual or organisation develop their own understanding through intelligible evidence-grounded reflection, pertinent questions and the opportunity to challenge or refine Abigail's interpretation; retain independent judgement and represent disagreement without compulsory consensus.
- Respect scope and authority: distinguish whose understanding is represented, permitted access and permitted actions; derived understanding must respect boundaries. Individual and organisational minds are distinct contexts, not indiscriminately shared memory.

These are purposes, not a predetermined component architecture. The wider ontology/taxonomy, ever-present perspectives, reflective cognition and persistence approach in the README remain hypotheses for later realisations.

## First realisation — cross-document understanding
The README identifies cross-document intent discovery and consolidation as the first experiment. Use a small, synthetic set of documents describing a common subject, including overlapping purposes, ambiguity, different speakers, changed wording and conflict. The first thin slice should establish whether Abigail can form useful understanding across sources, not whether it can deliver arbitrary work or build a complete digital mind.

Proposed observable outcomes:
1. An authorised person acting for the individual or organisation being understood can discover and inspect Abigail's cross-document understanding of meaning and intentions, trace claims to supporting source locations and see conflicts, uncertainty and distinct authorities. Evidence is attribution/grounds as appropriate, not automatic proof of truth.
2. When new evidence arrives, relevant interpretations are revised or qualified, unresolved contradictions remain visible, and an earlier state remains inspectable without an artificial named baseline.
3. A person can inspect useful provisional inferences and enquiries produced from the available evidence without approving each cognitive change. Inferred intentions are not treated as commands or action permission.
4. The individual or authorised organisational participant can locate and retrieve relevant understanding within the permitted context, including uncertainty and limitations; a denied source is not exposed via derived retrieval. Access is a positive capability as well as a boundary.
5. A participant can explore a connection, tension or gap surfaced across documents, clarify or challenge Abigail's interpretation, and reflect on their own understanding. Abigail can incorporate the clarification with appropriate attribution or retain unresolved disagreement. Assess the observable opportunity and quality of the reflective exchange separately from any participant-reported change in understanding; do not guarantee or infer personal learning from assent.

No predetermined LLM, database, background process, remote service or Git requirement. A local fixture and repeatable evaluation suffice initially. Product IOMR changes use the SCL semantic service with review; cognitive changes are a separate runtime concern, and the product must not inherit compulsory human review of every cognitive inference merely because its product IOMR is governed.

## Interaction models
- A person supplies/selects authorised documents and asks Abigail to establish relevant understanding; Abigail returns an inspectable account with source grounds, intention ownership and dissonance.
- A person supplies further evidence and asks Abigail to revisit the same subject; Abigail distinguishes revised understanding and its historical state.
- Abigail evaluates a cognitive question against an authorised evidence interface and records provisional inferences or questions. This is a logical system-system interaction, not a decision to build separate processes or services.
- A person explores an interpretation or connection surfaced by Abigail; Abigail presents grounds, uncertainty and a pertinent question; the person may reflect, clarify, disagree or decline; Abigail revises or qualifies its own interpretation where warranted and preserves the distinction between the participant's view and its own.
- A person queries understanding from an authorised context; Abigail enforces the context and reports unavailable information without leaking restricted content.

The companion request captures a candidate chain and constraints, not implementation. Review semantic adequacy and exact service validation before committing. All measures are initial observable acceptance propositions rather than numerical targets already agreed.

## Federation
Abigail owns its eventual contributes_to relationships to independently useful products. Do not create copied supplier intents or require reverse links. The README identifies Tirzah, Mahalath, SCL, Deborah and Keturah as possible supporting capabilities. At initial inspection SCL's own model is still 2.0.0 with no model_id; the standard root imk.json was not found on the other four main branches. This is not proof that their models do not exist. Discover their actual model locations, identities, intent records and supported versions before proposing any links; avoid speculative IDs or supplier changes. Product integration follows demonstrated need. First slice can use a local authorised fixture, with supplier adaptation later as warranted.

## Questions for owner review
- Resolved direction: understanding itself, making it visible and accessible, and helping the individual or organisation develop their own understanding in a reciprocal relationship are primary responsibilities. Further task-serving uses are extensions. Exact formulation remains for model review.
- When different people or roles disagree, what makes an intent an organisational intent rather than merely a person's stated intent? Do not assume authority from seniority, confidence or repetition.
- How autonomous should cognitive development be in the first slice: on-demand reflection only, or independently initiated enquiries? Do not equate cognitive development with execution authority.
- What should be demonstrated first beyond cross-document intent discovery? Keep wider dynamic ontology/taxonomy, persistent cognitive identity and domain perspectives open until concrete evidence of need.
