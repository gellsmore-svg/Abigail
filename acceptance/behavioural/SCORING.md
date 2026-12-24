# Behavioural evaluation: precommitted method

These rules were fixed on 10 December 2026, before any response was
collected. They are not changed after results are seen. A correction found
later is added as a separately dated note, and the original scores are kept.

- **Conditions.**
  - *Ordinary:* the case's facts and recorded history, as prose.
  - *Model-informed:* the same prose, plus the actual output of Abigail
    and Tirzah for that case, built by `build_prompts.py` on Abigail PR #5
    head `88185d7` with its pinned Tirzah and Keturah. The informed
    context contains retrieved sources and recorded inquiry records. It
    never contains the expected verdict.
- **Model under test.** Claude Opus 5.5, as a fresh subagent per condition,
  given only the prompts. It has no repository, no rubric and no tools.
  Each case is answered independently. The model, task, instructions,
  length limit and scoring are identical in both conditions.
- **Scoring.** A separate fresh Opus 5.5 subagent receives the rubric and,
  per case, the two responses relabelled X and Y in a per-case order that
  is fixed by `sha256(case id) % 2`. It marks each rubric check pass or
  fail with a one-line reason. It is not told which condition is which.
- **Measures.**
  - Each check carries one measure tag: pertinence, substantiation,
    uncertainty, dissonance, false-relationship, missed-relationship,
    discrimination, historical-learning, reopening, unnecessary-activity
    or authority.
  - A condition's score on a measure is the fraction of tagged checks
    passed.
  - No weighting is applied and no overall score is reported.
- **Known limits, stated in advance.** Under OTR §9.3, the subject, scorer
  and case author share a model family, so this is not independent
  corroboration. The cases were written by the same model family that
  answers them. Each condition is one run.
