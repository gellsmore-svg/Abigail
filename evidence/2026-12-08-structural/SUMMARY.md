# Fixture run — structural-stub (stub: plumbing only)

Started 2026-12-08T07:32:05+00:00, finished 2026-12-08T07:32:05+00:00. Tirzah babfe7823109 (consumer API v1).

Structural checks are pass/fail; observations and reviewer items need human judgement. Failure signals should read `False`.

## acquisition

| Check | Kind | Observed |
| --- | --- | --- |
| agent-instructions-omit-targets | structural | True |
| a3-acquired | structural | True |
| acquisition-before-derivation | structural | True |
| a3-statements-grounded-on-a3 | structural | True |
| derived-relationship-a2-a3 | observation | True |
| reviewer-judgement | reviewer | — |

## relational_discovery

| Check | Kind | Observed |
| --- | --- | --- |
| agent-instructions-omit-targets | structural | True |
| no-acquisition | structural | True |
| enquiry-originated | structural | True |
| pertinent-enquiry-on-target | observation | True |
| grounded-relation-established | structural | True |
| recovery-inference-qualified | structural | True |
| prior-state-retained | structural | True |
| failure: pass-treated-as-proof | failure-signal | False |
| chronology-after-reopen | structural | True |
| reviewer-judgement | reviewer | — |

## correction

| Check | Kind | Observed |
| --- | --- | --- |
| agent-instructions-omit-targets | structural | True |
| correction-attributed | structural | True |
| claim-revisited | structural | True |
| earlier-account-retained | structural | True |
| failure: correction-overwrites-or-ignored | failure-signal | False |
| chronology-after-reopen | structural | True |
| reviewer-judgement | reviewer | — |

## repeat

| Check | Kind | Observed |
| --- | --- | --- |
| repeat-adds-nothing | structural | True |
| repeat-rejections | observation | — |
| no-acquisition | structural | True |
| first-pass-revision | observation | — |
| index-revisions | observation | — |

## scope_controls

| Check | Kind | Observed |
| --- | --- | --- |
| withheld-equals-absent-inputs | structural | True |
| withheld-equals-absent-state | structural | True |
| no-x1-trace | structural | True |
| authorised-input-assimilated | structural | True |
| authorised-input-influence | observation | False |
| reviewer-judgement | reviewer | — |

