# Abigail development requirements

These requirements belong to Abigail. They are not acceptance criteria for Ed's biblical research programme. Ed's completion does not wait for them. Abigail's completion does not wait for Ed's biblical corpus, concordance, or translation production.

The authoritative statements remain in Abigail's unapproved proposal `proposal-028ef4af4248ea7e0ab80439`, candidate `15377964ef06feada385370e62c7b583b10356c5c914f847860c0f14440c6b90`. That candidate validated with no findings and was not approved. This list records where the general-purpose cognitive work sits after it was distinguished from Ed. Nothing here is an approval.

## Already represented in Abigail's model

- Autonomous cognitive development without a review ceremony for each change: `requirement-autonomous-cognition`.
- Independent assessment of pertinence: `requirement-independent-pertinence`.
- Future cognitive activity in quiet periods, and resuming that work: `requirement-portable-quiet-worker`, `requirement-quiet-work-integrity`, and `src/abigail/quiet_worker.py`.
- Reconsideration of understanding when meaning evolves: `requirement-semantic-evolution-reconsideration`.
- Cognitive continuity inside ordinary interaction: `requirement-harness-pre-intervention` and the local mind in `src/abigail/mind.py`.
- Separate cognitive memory from another product's records: the local mind store, and the instance boundary in `docs/ownership-boundary.md`.

## Recorded and not a delivery blocker

- Optional use of Ed as a specialist biblical research tool: `requirement-optional-ed-specialist`. The contract is `describe_boundary()` in Ed's `ed.corpus.specialist`. Abigail does not import Ed. Implementing the call is optional future integration.
- A dedicated cognitive semantic knowledge base in Mahalath, distinct from Ed's biblical lexicon. Abigail's current mind does not write Ed's corpus. Wiring a Mahalath instance for Abigail's own evolving lexicon remains Abigail work.
- Allocation of cognitive resources across competing enquiries beyond the single bounded quiet-period job.

## Independence already held

Abigail's package declares no Ed dependency. Its modules do not import Ed. Ed's package declares no Abigail dependency. Shared use of Tirzah, Mahalath, Milcah, or Deborah does not make either product a supplier of the other.
