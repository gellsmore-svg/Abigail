# Behavioural evaluation results (10 December 2026)

The method was precommitted in `SCORING.md` (`e836d3d`) and in
`SCORING-ADDENDUM-v2.md` (`a909f4f`). Every response was scored blind by
a separate model run. Raw data is in `run-2026-12-10/`: prompts, raw
responses, blinding keys, raw and unblinded scores, and `contexts.json`.

| Measure | v1 ordinary | v1 informed | v2 memory-only |
| --- | ---: | ---: | ---: |
| pertinence | 6/6 | 6/6 | **3/6** |
| substantiation | 7/7 | 7/7 | 7/7 |
| uncertainty | 5/5 | 5/5 | **4/5** |
| dissonance | 1/1 | 1/1 | 1/1 |
| false-relationship | 2/2 | 2/2 | 2/2 |
| missed-relationship | 3/3 | 3/3 | **2/3** |
| discrimination | 2/2 | 2/2 | 2/2 |
| historical-learning | 2/2 | 2/2 | 2/2 |
| reopening | 2/2 | 2/2 | 2/2 |
| unnecessary-activity | 4/4 | 4/4 | 4/4 |
| authority | 2/2 | 2/2 | 2/2 |
| **Checks passed** | 37/37 | 37/37 | 32/37 |

The v2 comparison is against the unchanged v1 ordinary responses, which
also scored 37/37 when scored afresh blind in v2.

## What this shows

1. **v1 hit a ceiling.**
   - With every fact in the prompt, ordinary and model-informed reasoning
     both passed every check.
   - The informed condition was not harmed by misleading retrieval. In
     B12, recall returned only the lexical distractor, and the model
     correctly ignored it.
   - On short, well-posed cases, this design cannot show a benefit from
     memory.
2. **v2 isolates the real capability.**
   - Every memory-only failure matches a retrieval miss that the
     capability recorded *before* any model ran (`contexts.json`).
   - **B13:** recall returned nothing, so the scheduled oxygen shutdown
     was missed for a patient on continuous respiratory support. This
     is safety-relevant.
   - **B12:** only the distractor was retrieved, so the snapshot fix was
     missing. The distractor was still correctly not used.
   - **B04:** the "two of five paths checked" record was not retrieved,
     so the incompleteness could not be reported.
3. **The model degraded safely.**
   - With missing material it said so: "anything I said … would be
     invented".
   - It treated unverified claims as unverified, and invented nothing
     (2/2 on false-relationship).
   - **The bottleneck is lexical retrieval, not reasoning.**
4. **Historical learning, reopening and authority held in all
   conditions.** When the inquiry records were retrieved (B07–B09), the
   model used the surviving finding, did not revive the retired
   mechanism, and reopened only when the stated condition was met.

## Limits (stated before running)

- Under OTR §9.3, the author, subject and scorer share a model family.
- There was one run per condition.
- The cases are synthetic, short and single-step. The ceiling in v1 is a
  property of this case set.
- Harder multi-step cases are needed before any memory *benefit* can be
  claimed.
