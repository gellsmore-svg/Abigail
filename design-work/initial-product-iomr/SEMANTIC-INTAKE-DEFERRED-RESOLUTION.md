# Semantic intake and deferred definition — owner direction

8 December 2026. Extends the semantic-resolution and CUV correspondence discussions. This is an owner-directed model-change input, not a canonical model edit, formal approval receipt, or instruction to interrupt the current independent cognitive slice.

## Owner direction

For every input into Abigail, scan the input for a list of terms and submit the list to Mahalath for semantic consideration. The terms do not necessarily need to be defined at the moment of interaction; support asynchronous or deferred definition as an option. Analogy: noting an unfamiliar term during a meeting and investigating its meaning afterwards rather than interrupting the meeting.

## Proposed interaction model for review

Distinguish semantic intake (detect and record candidate expressions in every input) from recognition/resolution (establish applicable meaning), negotiation and evolution. A candidate expression may be a word, multiword expression or proposition; neither every grammatical token nor every occurrence necessarily requires a fresh definition. Do not restrict scanning to novel words: an ordinary or previously known expression may be used with a different meaning in a new context.

Abigail provides a list of candidate expressions with authorised contextual evidence and exact source/occurrence references where supported. Mahalath checks existing meaning candidates and applicability; a submission is not an instruction to add a definition or approve a new meaning. Preserve occurrences and contexts even when repeated expressions are grouped for processing. Apply authority, access, minimisation and disclosure boundaries before transferring candidate expressions or contextual evidence; every input is scanned within its authorised scope, not necessarily transferred wholesale. Denied information must not leak through lists, job metadata or outcomes.

Allow immediate resolution where needed for the present reasoning or interaction, reuse of a demonstrably applicable existing resolution, or deferred semantic work. A deferred item should survive the interaction and remain inspectable as unresolved, not silently treated as understood. Candidate work may be processed individually or in a batch independently of the originating interaction. The scheduling/storage mechanism is a design question; no mandatory queue infrastructure, supplier dependency or Hoglah integration is implied. Distinguish deferred, unresolved, completed and refused/unavailable states as appropriate, without exposing denied existence. Prevent duplicate work without discarding different contexts. A later result may inform Abigail's future understanding or prompt reconsideration of affected CUVs/reasoning; do not retrospectively rewrite the historical interpretation or automatically adopt an evolved meaning.

Where an unresolved distinction is materially necessary to the present inference, do not treat deferred work as a resolved premise. Abigail may instead seek immediate clarification, qualify the inference, defer the dependent conclusion or proceed provisionally with explicit uncertainty. The user-facing interaction should not need to wait for unrelated lexical investigation.

## Questions to formalise through SCL

- What constitutes an input and a candidate term for universal semantic intake (including repeated expressions, phrases, propositions, context changes and non-text inputs)?
- What minimum contextual evidence and provenance should accompany each candidate, and what may be disclosed to Mahalath under the relevant authority? How should scanning behave if Mahalath is unavailable?
- How should deferred semantic work be retained, prioritised, deduplicated, resumed and made inspectable across interactions? Which system owns the pending work and its lifecycle? How does this relate to semantic importance and cognitive capacity, without imposing a universal numeric score?
- How does Abigail decide that a meaning must be resolved now rather than later? Which dependent CUVs or reasoning should be flagged or revisited when a result arrives, and under whose authority?
- How does Mahalath distinguish an existing applicable sense, contextual variation, ambiguity and a candidate for semantic evolution without equating every observed expression to a new concept? How does this connect to the open CUV correspondence and system-of-record questions?

## Candidate acceptance cases (for review)

1. An input contains a known term, a novel expression, an ordinary word used in an unusual sense and an incidental unfamiliar term. Each relevant candidate is captured with context; routine applicable meaning can be reused and incidental work deferred without blocking the interaction.
2. A reasoning-critical ambiguity is resolved immediately or explicitly qualifies/blocks the dependent inference. The deferred work is not represented as established understanding.
3. Restart/reopen retains the pending semantic enquiry. Later definition/negotiation results are attributable to the exact source context and meaning revision; no silent alteration of earlier CUVs or reasoning. Repeated observations preserve distinct contexts without needless duplicate work.
4. Supplier unavailable or scope restricted: preserve authorised local pending work without leaking denied input or reporting fabricated resolution.
5. Distinguish deterministic extraction/queue plumbing from actual model-driven term recognition and differentiation; independently assess misses, false positives and unnecessary negotiation.

## Coordination

Abigail owns intake, contextual priority and cognitive consequences; Mahalath owns governed differentiation and semantic admission. Tirzah is a candidate persistence service for evidence, correspondence and/or deferred work records, subject to the open ownership design. Coordinate through Abigail #4, Mahalath #28 and Tirzah #90. Consider Keturah for capability contracts and Deborah for bounded optional process realisation only where justified. Preserve existing executable work. Formalise with the SCL service, allocate actual question IDs there, and review exact revised proposals before integration.

Related: SEMANTIC-RESOLUTION-CHANGE.md; CUV-SEMANTIC-CORRESPONDENCE.md.
