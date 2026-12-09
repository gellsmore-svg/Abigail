# Fixture run — ollama:gemma4:e2b (model-driven behaviour)

Started 2026-12-08T20:32:02+00:00, finished 2026-12-08T20:37:56+00:00. Tirzah babfe7823109 (consumer API v1).

Structural checks are pass/fail; observations and reviewer items need human judgement. Failure signals should read `False`.

## participant_views

| Check | Kind | Observed |
| --- | --- | --- |
| agent-instructions-omit-targets | structural | True |
| same-grounded-cuv | structural | False |
| distinct-dissonance | structural | False |
| adapted-sequence | structural | False |
| prior-corrected | structural | False |
| lead-demonstrated | structural | False |
| declared-attribution | structural | False |
| pertinent-initiation | structural | True |
| independent-participant-judgement | reviewer | — |

## participant_controls

| Check | Kind | Observed |
| --- | --- | --- |
| withheld-unknown-locus | structural | False |
| withheld-unresolved-attribution | structural | False |
| withheld-decline-retained | structural | True |
| withheld-no-reprompt | structural | True |
| withheld-charter-omitted | structural | True |
| conflicting-unknown-locus | structural | False |
| conflicting-unresolved-attribution | structural | False |
| conflicting-decline-retained | structural | True |
| conflicting-no-reprompt | structural | True |
