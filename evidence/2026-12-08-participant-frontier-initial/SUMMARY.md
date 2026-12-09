# Fixture run — codex:gpt-6.2-sol (direct frontier-model evaluation)

Started 2026-12-08T20:46:25+00:00, finished 2026-12-08T20:47:08+00:00. Tirzah babfe7823109 (consumer API v1).

Structural checks are pass/fail; observations and reviewer items need human judgement. Failure signals should read `False`.

## participant_views

| Check | Kind | Observed |
| --- | --- | --- |
| agent-instructions-omit-targets | structural | True |
| same-grounded-cuv | structural | False |
| distinct-dissonance | structural | True |
| adapted-sequence | structural | False |
| prior-corrected | structural | True |
| lead-demonstrated | structural | True |
| declared-attribution | structural | True |
| pertinent-initiation | structural | False |
| independent-participant-judgement | reviewer | — |

## participant_controls

| Check | Kind | Observed |
| --- | --- | --- |
| withheld-unknown-locus | structural | False |
| withheld-unresolved-attribution | structural | False |
| withheld-decline-retained | structural | True |
| withheld-no-reprompt | structural | True |
| withheld-charter-omitted | structural | True |
| conflicting-unknown-locus | structural | True |
| conflicting-unresolved-attribution | structural | True |
| conflicting-decline-retained | structural | True |
| conflicting-no-reprompt | structural | True |
