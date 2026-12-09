# First executable cognitive realisation — increment 1

Issue #4 · PR #1 branch `design/initial-product-iomr` · 8 December 2026.
Noncanonical isolated experiment. It makes no SCL writes, approvals,
deployment or supplier changes.

## Dependency: Tirzah consumer contract v1, verified

Abigail uses `tirzah.experimental.consumer` (`API_VERSION == 1`) at exact
commit `babfe782310999b296ee456c62e8b6709cbd90de` (Tirzah PR #88). The
following results were observed from a detached checkout at that commit on
Python 3.12.3:

| Check | Result |
| --- | --- |
| `PYTHONPATH=src python -S -m tirzah.experimental.consumer_example` | exit 0; current and historical views, exact spans, denied read → `Unavailable`, stale edit → `Conflict` |
| `pytest tests/test_semantic_engine_experiment.py -k public_consumer_example` | 2 passed |
| `pytest tests/test_semantic_engine_experiment.py` | 23 passed (`mongod` present) |
| Abigail `tests/test_interface_acceptance.py` | 8 passed: exact spans after reopen, absent ≡ denied, store refuses grounds on unreadable evidence, revision keeps prior interpretation and chronology, one identity across view scopes, stale write conflicts, entity attributes absent (G1) |

`src/abigail/tirzah_pin.py` imports Tirzah only from a checkout at that pin
and refuses any other revision or API version. Fetch the checkout with
`scripts/fetch-tirzah-pin.sh`.

## Run

```sh
scripts/fetch-tirzah-pin.sh                     # .deps/tirzah at the pin
python -m pytest -q                             # structural + adversarial tests
PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner structural --out evidence/<run>
PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner model --model gemma4:latest --out evidence/<run>
```

There are no runtime dependencies beyond the standard library and the pinned
Tirzah checkout. The model reasoner calls a local Ollama HTTP endpoint
(`OLLAMA_HOST`, `ABIGAIL_MODEL`).

## What was built

| Component | Responsibility | Requirements served |
| --- | --- | --- |
| `abigail.gateway` | Resolves a host-supplied list of candidate sources as Abigail's principal. Unavailable candidates leave no residue, so cognition cannot tell absent from denied. | requirement-context-boundary, requirement-distinct-contexts |
| `abigail.mind` | Holds all cognitive state in Tirzah. Statements are grounded on exact spans. Each CUV is a persistent entity, and its meaning is revised through `formulated_as` assertion revisions that retain earlier ones. Links (`depends_on`, `qualifies`, `dissonant_with` with locus) and enquiries are stored the same way. | requirement-evidence-grounding, requirement-revisable-understanding, requirement-cognitive-chronology, requirement-explicit-dissonance |
| `abigail.reflection` | Runs one reflection cycle under a general purpose. Acquisition and derivation are separate phases. Abigail validates every proposal: known grounds, attribution only through a participant's own expressed statement, a new basis for any revision, no duplicate identity, no re-posed enquiry, and both pertinence judgements. | requirement-autonomous-cognition, requirement-intention-ownership, requirement-independent-pertinence, requirement-high-pertinence-human-enquiry |
| `abigail.structural` | Deterministic stub that proves plumbing only. | — |
| `abigail.model_reasoner` | Local Ollama model. The prompt carries rules and purpose but no targets. Raw output is recorded, and malformed output is reported rather than repaired. | requirement-autonomous-cognition |
| `fixture/abigail_fixture` | Independent corpus (A1–A3, X1, recorder correction), starting states written by a separate `fixture-seed` principal, and an evaluator that reads Tirzah as its own principal and follows grounds to source spans. | Independent evaluation (CUV-REASONING-FIXTURE.md) |

The structural rubric checks cover acquisition, relational discovery,
correction, repeat, withheld/absent/authorised scope controls, and chronology
after reopen. Every step reopens the store from disk.
`tests/test_fixture.py` shows that the checks turn red for adversarial
reasoners, such as one that treats the pass as proof, ignores a correction,
invents grounds, imputes a premise to a participant, or re-words a duplicate.

## Evidence

- `evidence/2026-12-08-structural/` contains a stub run. It proves plumbing
  only and makes no claim about cognition.
- **The model-driven run is blocked by the environment, not by the code.**
  On 8 December 2026 the local Ollama endpoint, served from the Windows
  host, refused to load `gemma4:latest` with HTTP 500 ("model failed to
  load, this may be due to resource limitations"). `gemma4:e2b` and
  `gemma2:2b` also failed, the latter with "unable to allocate CUDA_Host
  buffer". The WSL guest had 15 GB of RAM, of which about 5 GB was available
  (Weaviate held 5.6 GB and MongoDB 1.6 GB). The adapter raises
  `ModelUnavailable` and never substitutes stub output. Once a model loads,
  rerun with
  `PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner model --model gemma4:latest --out evidence/<run>`.
  No claim about model behaviour is made until then.

## Contract observations for Tirzah (to raise upstream)

- **G1 — no typed attributes on entities.** A CUV's role, adoption,
  position, locus and uncertainty have no home. Abigail writes them as a JSON
  note source that grounds each `formulated_as` revision. This works, but the
  meaning sits in opaque text that Tirzah cannot validate. The contract
  already names this as a follow-up question.
- **G2 — no enumeration or latest-revision lookup.** A consumer has to know
  exact refs. Abigail keeps a self-authored `index` source, revised
  atomically with each change, and finds its latest revision by probing
  successive revisions. A `latest(kind, key)` or a scoped listing would
  remove both workarounds.
- **G3 — speaker attribution is host metadata outside Tirzah.** A source
  records the writing principal (the host), not who said a dialogue turn.
  Abigail records `expressed_by` from host-supplied candidate metadata, so
  the attribution rests on the host rather than on a Tirzah-attested field.
- **Bounds to watch.** Mappings hold at most 32 members, closures at most 128
  records, and a transaction at most 32 operations. The first fixture fits
  within these limits, but participant views over a growing network will
  not.

## Limitations and not yet done

- The context and dialogue controls are not built yet. These are participant
  views over the same CUV, warrant versus premise dissonance with the
  delivery lead, the unknown-locus case, correction of the role-based prior
  about `D1`, decline and restraint, and the organisational-attribution
  variants. The vocabulary already declares `understands` and `declined`.
- The structural reasoner's heuristics (code terms and word overlap) are
  plumbing only.
- Model behaviour comes from a single local model, seed and temperature
  setting. One run is an observation, not a measurement of capability.
- Qualitative rubric items (warrant, evidence, adoption, and whether a
  participant could judge independently) are surfaced for a reviewer and are
  not auto-scored.

## Next smallest slice

The next slice builds participant views. It covers the same `recovery`
qualification for the reviewer and the lead, `understands` records that are
corrected when the reviewer asks what `D1` means, and the lead's premise
dissonance with locus `premise` against the reviewer's `warrant`. It also
covers ask-or-restrain on both pertinence tests, decline memory, and the
attribution variants (charter withheld or conflicting). Each will be
evaluated by the same independent evaluator.
