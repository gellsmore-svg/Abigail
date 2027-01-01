# Bidirectional IOMR reconciliation — initial evidence review

2027-01-01. Abigail 0.8.5; audited main 04da39bc785e6f9fda29a4d34345b0d7b30a4c6d. SCL main fd3be852d4271cf89b63326d9a4bc11095e39dec. Model revision 1c2f8891c278d24431de96f0334e2cb85c7dd39105d0baa31a5bc2630e4f1da2.

## Scope and evidence

172 records, 113 requirements (43 implemented, 40 partial, 30 planned). SCL validate_model: valid, complete, zero findings (27 questions). Its time result reports unrecorded_changes: true relative to transaction 21; investigate separately, do not rewrite history or assume model invalidity. Supplier checkouts use exact manifest pins.

Initial runner PYTHONPATH omitted Abigail src; subprocesses and replays failed (470 passed, 78 failed, 2 skipped, 1 error). Corrected with absolute src/fixture and local pytest/ruff target. Complete rerun of python scripts/check.py --workers 8: 549 passed, 0 failed, 2 skipped, 0 errors, all five replays, two historical evidence checks and ruff passed. Skips: native Windows locking and optional live Ollama. No hosted model session, live web fetch or production mind exercised.

Supplementary offline source assessment: created a fixture document, revised proximity, verified four dimensions stayed unknown, read the earlier revision and refused agreement-based and score-bearing assessments. Passed. This establishes deterministic acceptance, not source judgement quality.

## Forward review: all 30 planned requirements

Candidate statuses; wording and acceptance unchanged. Partial denotes a demonstrated slice, not full coverage.

| Requirement ID (prefix requirement-) | Candidate | Evidence / remaining gap |
|---|---|---|
| evidence-grounding | partial | tests/test_retention.py::test_attribution_is_optional_and_relayed_claims_keep_the_intermediary. Attribution, relay and unknown identity are retained. Full acceptance across all enquiry routes and evidence roles is not demonstrated in live use. |
| intention-ownership | partial | tests/test_intent.py::test_exact_objects_links_about_links_and_negative_meanings. The explicit cognitive IOMR notebook represents attributed participant and organisation intents. Independently originated intents and ownership across ordinary interaction have not been fully exercised. |
| cognitive-chronology | partial | tests/test_intent.py::test_split_and_reversible_reconciliation_preserve_history. Historical revisions and split/reconciliation persist. Uniform as-of-time navigation across all cognitive stores and providers is not demonstrated. |
| autonomous-cognition | partial | tests/test_retention.py::test_automatic_retention_needs_no_approval_and_survives_a_fresh_process. Automatic retention and recall, and bounded background thinking, exist. Consistent relevance, non-repetition, CUV and autonomous cognitive-IOMR development across live providers remain incompletely evidenced. |
| inference-not-authority | partial | tests/test_intent.py::test_canonical_layers_are_pinned_and_read_only. The notebook cannot modify canonical SCL; restricted research tools and operator-only authority exist. All ordinary and future external execution routes need full negative controls. |
| context-boundary | partial | tests/test_meanings.py::test_nothing_in_the_graph_leaves_that_rests_on_what_has_to_stay. Derived-graph disclosure filtering and notebook revocation exist. A mind still has one audience; per-participant authentication, privacy across all derivations and semantic leakage are not established. |
| reflective-contribution | planned (retain) | Reflective enquiry exists; acceptance also calls for independent comparisons and restraint across participants and routes. Review the full comparative evidence. |
| reciprocal-correction | partial | tests/test_retention.py::test_a_speaker_corrects_what_the_same_source_told_them. Attributable correction and history exist. Independent judgement following consequential correction and conflicting evidence is not fully shown in live dialogue. |
| cognitive-purpose-coherence | planned (retain) | Cognitive IOMR and read-only governing model exist, but purpose alignment/retirement of autonomously originated intents are not established end-to-end. |
| independent-pertinence | partial | tests/test_retention.py::test_optional_visible_attention_and_durable_inquiry. Visible attention, reasoned enquiry and persisted reconsideration exist. Fresh-case independent evaluation across all five dimensions and all attention routes remains incomplete. |
| dialogic-pertinence | planned (retain) | Work preference and conversation exist, but reciprocal pertinence assessment lifecycle with disagreement is not evidenced. |
| high-pertinence-human-enquiry | partial | tests/test_cognition.py::test_a_person_is_asked_only_after_the_work_was_done_and_sees_what_it_found. Work-before-asking is exercised. Independent evaluation of both qualitative judgements, timing, capacity and both restraint controls remains incomplete. |
| semantic-intake | planned (retain) | Mahalath hooks and selective retrieval exist. Candidate extraction/submission on every input is not demonstrated. |
| deferred-semantic-resolution | planned (retain) | Maturation jobs, enquiry deferral exist; pending semantic definition and subsequent resolution path need review. |
| contextual-semantic-recognition | partial | tests/test_everyday.py::test_a_meaning_given_in_conversation_is_offered_when_the_term_returns. Recorded senses are offered on subsequent use. Uniform same-expression/different-sense and different-expression/same-sense resolution is not demonstrated across normal sessions. |
| semantic-negotiation | planned (retain) | Contextual resolution and alternatives exist, but bounded reciprocal negotiation with Mahalath is not demonstrated. |
| semantic-evolution | planned (retain) | Versioned meanings exist; governance/admission of candidate additions by Mahalath needs a separate audit. |
| cuv-semantic-correspondence | planned (retain) | Graph exists; explicit many-to-many CUV-to-meaning correspondence is not established. |
| semantic-revision-continuity | partial | tests/test_intent.py::test_semantic_reconsideration_and_old_revisions. Pinned meaning revisions and reconsideration are inspectable in an explicit notebook. General CUV-to-meaning continuity is unverified. |
| semantic-intake-context | planned (retain) | Selective scopes and source grants exist; the specific occurrence-intake workflow is not established. |
| semantic-evolution-reconsideration | partial | tests/test_maturation.py::test_reverse_transitive_reconsideration_history_and_restart. Explicit maturation follows dependent revisions and restarts. Automatic capture of every semantic evolution and integration with the current unified task pool are not demonstrated. |
| harness-during-intervention | partial | tests/test_retention.py::test_native_inquiry_tool_contract_is_explicit_and_read_only_config_cannot_write. MCP contract exists; prior live trial evidence shows mediated calls. Broad normal-session evaluation of denied, irrelevant and unsupported opportunities remains incomplete. |
| portable-quiet-worker | partial | tests/test_worker.py::test_a_host_that_stops_half_way_is_followed_by_one_that_goes_on_from_there. Worker retries and fallback are exercised. Complete live platform/host coverage and general foreground yielding remain unverified. |
| quiet-work-integrity | partial | tests/test_intent.py::test_interruption_after_deborah_completion_defers_graph_until_resume. Explicit jobs defer and resume safely. Cross-route tests of every semantic trigger, current grant, idempotence and publication interruption are incomplete. |
| position-commitment-authority-separation | planned (retain) | Model records no live evidence of commitment apart from position. Existing safeguards do not prove the three-way distinction. |
| qualitative-pertinence | partial | tests/test_retention.py::test_optional_visible_attention_and_durable_inquiry. retention.py names five qualitative dimensions and native inquiry has reasoned selection. Independent comparison and consistent use across retention, attention and enquiry are not established. |
| controlled-public-web | partial | tests/test_research_boundary.py::test_private_destinations_and_redirects_are_refused. M3.4 validates queries, destinations, schema and no-tools calls; offline replay passes. Live retrieval stopped on size bounds. End-to-end provider isolation, disclosure and live publication need validation; unattended worker does not invoke this path. |
| source-assessment | implemented | tests/test_research_boundary.py::test_assessments_keep_dimensions_and_reject_agreement_and_scores. The specific acceptance passed in the supplementary offline assessment lifecycle check: all dimensions named, unknowns remain, score and agreement refused, revision increments and earlier revision readable. This is not proof of real-world assessment quality. |
| evidence-provenance | partial | tests/test_research_cycle.py::test_cycle_discovers_shares_an_origin_and_reopens. Offline replay retains separate document, claim and passage records and shared origins. A claim links to the document containing retrieved_at rather than directly recording retrieval time; exact historical linkage and live evidence capture need verification. |
| do-not-block-later-copies | planned (retain) | Checkpoint exclusions and handover are exercised. Non-blocking future design is not proof of independent branching, prepared seeding or replication. |

## Reverse review: exposed and experimental capabilities

| Implementation family | IOMR coverage and boundary |
|---|---|
| Everyday CLI, JSON views, local mind selection, semantics export | Partly covered by model-install-and-look-after-minds, model-explore-meaning and the Noah-specific model-look-around-and-answer. No explicit CLI inspection interaction or terminal contract. Propose a separate narrow CLI model. |
| Local browser Noah | system-noah, model-look-around-and-answer and requirement-window-holds-nothing represent the local interface. No remote authenticated web access inferred. |
| Foreground MCP/harness lifecycle | Existing harness models and requirements; distinguish fixture checks from real host use. |
| Explicit cognitive IOMR, typed ontology, graph and reconciliation | Existing understanding and semantics requirements cover much; experimental commands need not be available in ordinary cognition. |
| M3.4 public web | Existing model-question-led-research, system-public-web and research requirements represent this capability. Missing integration into the unattended task pool is a genuine gap. |
| M3.2 cross-mind bridge | bridge_cli.py, bridge.py, tests/test_bridge.py and docs/m26-quickstart.md implement an explicit integration notebook. docs/memory-and-privacy.md says no command carries memories between minds; true of the ordinary supported route, misleading about all experimental code. No explicit scoped bridge interaction in model. Resolve intended experimental vs supported status before adding a contract. Do not weaken mind isolation. |
| Task pool, exchange, backup, upgrade, recovery | Model covers these; independent seed/branch, incremental backup and replication are not present. |
| Autonomous shell/engineering | No implementation or explicit requirement found. unattended.py deliberately disables shell, web and unrelated connectors. Model a permission-scoped separate execution route, not unrestricted shell in ordinary cognition. |
| Remote conversation service | CLI wrappers, MCP and file exchange are present; no general remote conversational API is inferred. |

## Scope of this proposal

First reconciliation slice: evidence-supported planned-status corrections and a narrow local CLI inspection interaction. No runtime feature, supplier pin, existing acceptance wording, access or governance rule changed. Further review of all 43 implemented and 40 partial claims against full acceptance criteria, and of module/function-level reverse coverage, remains. Coverage labels are not a measure of delivered value.

## Baseline index of every requirement

Existing implemented/partial statuses and last cited evidence are retained, not independently asserted to be fully verified. Planned rows have the candidate review above.

| ID (prefix requirement-) | Recorded | Proposed | Last recorded evidence |
|---|---|---|---|
| a-refusal-that-was-put-right-is-over | implemented | implemented | abigail-m55-xd-20261229:docs/exchange.md#is not listed any more |
| a-task-can-be-read-whole | partial | partial | abigail-m54-mt-20261229:docs/meaning-and-thinking.md#It can be read whole. |
| an-expectation-is-no-evidence | partial | partial | abigail-m52i-mt-20261228:docs/meaning-and-thinking.md#What is expected of somebody. |
| answer-adds-what-is-needed | partial | partial | abigail-m36-report-20261225:evidence/2026-12-24-m36/REPORT.md#What was measured |
| answer-before-consolidation | partial | partial | abigail-m36-report-20261225:evidence/2026-12-24-m36/REPORT.md#What failed |
| answer-is-what-came-of-it | implemented | implemented | abigail-m42-report-20261227:evidence/2026-12-27-m42/REPORT.md#The live run on Windows |
| answer-what-was-taken-in-before | implemented | implemented | abigail-m421-report-20261227:evidence/2026-12-27-m421/REPORT.md#One command |
| attention-without-repetition | partial | partial | abigail-m37-navigation-tests-20261225:tests/test_navigation.py#test_a_conversation_is_given_each_thing_once_and_told_when_it_changes |
| automatic-pertinent-retention | partial | partial | abigail-m36-report-20261225:evidence/2026-12-24-m36/REPORT.md#What was measured |
| autonomous-cognition | planned | partial | abigail-owner-direction-20261210:design-work/initial-product-iomr/OWNER-DIRECTION-20261210.md#Retention is inherent cognition — settled |
| boundaries-follow-everything | partial | partial | abigail-m421-report-20261227:evidence/2026-12-27-m421/REPORT.md#What could leave and should not have |
| bounded-response-preparation | implemented | implemented | abigail-m36-report-20261225:evidence/2026-12-24-m36/REPORT.md#What failed |
| briefing-is-chosen | implemented | implemented | abigail-m42-exchange-20261227:docs/exchange.md#By itself |
| catalogue-is-no-fence | implemented | implemented | abigail-m50-gr-20261228:tests/test_graph.py#test_the_catalogue_is_a_way_in_and_not_a_fence |
| changes-since-somebody-was-here | implemented | implemented | abigail-m52i-co-20261228:tests/test_continuity.py#test_an_answer_says_how_much_else_changed_and_where_it_stands |
| cognitive-chronology | planned | partial | abigail-vision:README.md#Vision |
| cognitive-purpose-coherence | planned | planned | abigail-initial-design:design-work/initial-product-iomr/design-basis.md#Interaction models |
| concordance-and-substantiation | partial | partial | abigail-m35-results-20261224:evidence/2026-12-24-m35/RESULTS.md#What was shown |
| context-boundary | planned | partial | abigail-m50-me-20261228:tests/test_meanings.py#test_nothing_in_the_graph_leaves_that_rests_on_what_has_to_stay |
| contextual-semantic-recognition | planned | partial | abigail-semantic-resolution-20261208:design-work/initial-product-iomr/SEMANTIC-RESOLUTION-CHANGE.md#Interaction model and proposed requirements |
| controlled-public-web | planned | partial | abigail-m341-research:docs/m34-research.md#A non-search model call allows no tools. |
| cuv-semantic-correspondence | planned | planned | abigail-semantic-maturation-20261208:design-work/initial-product-iomr/SEMANTIC-MATURATION-AND-QUIET-COGNITION.md#CUV system of record and configurable relational engine |
| deferred-semantic-resolution | planned | planned | abigail-semantic-maturation-20261208:design-work/initial-product-iomr/SEMANTIC-MATURATION-AND-QUIET-COGNITION.md#Deferred work and semantic change as cognitive trigger |
| developments-stand-in-the-folder | partial | partial | abigail-m52i-co-20261228:tests/test_continuity.py#test_nothing_is_written_there_if_nothing_is_to_be_told_unasked |
| dialogic-pertinence | planned | planned | abigail-initial-design:design-work/initial-product-iomr/design-basis.md#Interaction models |
| dissonance-and-gap-enquiry | partial | partial | abigail-m35-results-20261224:evidence/2026-12-24-m35/RESULTS.md#What was shown |
| distinct-contexts | partial | partial | abigail-everyday-results-20261224:evidence/2026-12-24-everyday/RESULTS.md#What to watch |
| do-not-block-later-copies | planned | planned | abigail-upgrade-continuity-20261231:tests/test_upgrade_continuity.py#test_validation_does_not_touch_the_folder_or_confer_authority |
| even-scrutiny | partial | partial | abigail-m50-rep-20261228:evidence/2026-12-28-m50/REPORT.md#The live trial |
| evidence-grounding | planned | partial | abigail-m331-scenario:evidence/2026-12-19-m331/scenarios.json#One synthetic Cognitive IOMR notebook |
| evidence-provenance | planned | partial | abigail-m341-replay:evidence/2026-12-20-m341/replay.json#supplied-fixture |
| exact-evidence | implemented | implemented | abigail-m38-identity-tests-20261225:tests/test_identity_and_evidence.py#test_references_are_checked_with_their_owner_or_marked_unchecked |
| exchange-attribution | implemented | implemented | abigail-m55-xg-20261229:src/abigail/data/exchange-guide.md#Never give Abigail |
| exchange-goes-on-after-failures | partial | partial | abigail-upgrade-continuity-20261231:tests/test_upgrade_continuity.py#test_the_pause_is_recorded_under_the_execution_lock_before_the_journal |
| exchange-is-evidence | implemented | implemented | abigail-m41-report-20261227:evidence/2026-12-27-m41/REPORT.md#The circle, live |
| exchange-needs-no-service | implemented | implemented | abigail-m42-exchange-20261227:docs/exchange.md#By itself |
| exchange-once | partial | partial | abigail-m41-report-20261227:evidence/2026-12-27-m41/REPORT.md#The circle, live |
| exchange-survives-its-folder | implemented | implemented | abigail-upgrade-continuity-20261231:tests/test_upgrade_continuity.py#test_a_damaged_binding_does_not_fall_back_to_the_profile |
| exchange-waits-without-a-model | implemented | implemented | abigail-m42-report-20261227:evidence/2026-12-27-m42/REPORT.md#The live run on Windows |
| explained-work | partial | partial | abigail-m38-tasks-20261225:docs/jethro-and-the-agenda.md#What a task says |
| explicit-dissonance | partial | partial | abigail-m50-rep-20261228:evidence/2026-12-28-m50/REPORT.md#The live trial |
| findings-go-where-they-are-used | partial | partial | abigail-m52i-co-20261228:tests/test_continuity.py#test_an_answer_says_how_much_else_changed_and_where_it_stands |
| finished-work-comes-back | partial | partial | abigail-m54-ag-20261229:tests/test_taken_up_again.py#test_what_no_session_could_read_comes_back_once |
| focused-inquiry-learning-and-deferral | partial | partial | abigail-agenda-results-20261224:evidence/2026-12-24-agenda/RESULTS.md#Limits |
| frontier-harness-execution | partial | partial | abigail-everyday-results-20261224:evidence/2026-12-24-everyday/RESULTS.md#What to watch |
| grounded-biblical-enquiry | partial | partial | abigail-m35-results-20261224:evidence/2026-12-24-m35/RESULTS.md#What was shown |
| handover-of-execution | implemented | implemented | abigail-upgrade-continuity-20261231:tests/test_upgrade_continuity.py#test_a_damaged_binding_does_not_fall_back_to_the_profile |
| harness-during-intervention | planned | partial | abigail-harness-quiet-worker-20261208:design-work/initial-product-iomr/HARNESS-AND-QUIET-WORKER.md#Three intervention points |
| harness-post-intervention | partial | partial | abigail-m36-report-20261225:evidence/2026-12-24-m36/REPORT.md#Where the time went |
| harness-pre-intervention | partial | partial | abigail-everyday-results-20261224:evidence/2026-12-24-everyday/RESULTS.md#What to watch |
| high-pertinence-human-enquiry | planned | partial | abigail-cuv-fixture-20261207:design-work/initial-product-iomr/CUV-REASONING-FIXTURE.md#First-fixture decisions |
| host-claims-are-exercised | partial | partial | abigail-m40-platforms-20261225:docs/platforms-and-hosts.md#Hosts |
| hosts-share-one-contract | implemented | implemented | abigail-m42-report-20261227:evidence/2026-12-27-m42/REPORT.md#Codex on native Windows |
| independent-minds | implemented | implemented | abigail-m40-minds-tests-20261225:tests/test_minds.py#test_a_copy_brought_back_is_the_same_mind_and_a_new_one_is_not |
| independent-pertinence | planned | partial | m28-abigail-native-inquiry:tests/test_retention.py#L309 |
| indexed-mind | implemented | implemented | abigail-m37-log-tests-20261225:tests/test_mind_log.py#def test_ |
| inference-not-authority | planned | partial | abigail-m34-research:docs/m34-research.md#Residual risk |
| inspectable-research-position | partial | partial | abigail-m35-results-20261224:evidence/2026-12-24-m35/RESULTS.md#What was shown |
| install-from-one-download | implemented | implemented | abigail-m40-minds-tests-20261225:tests/test_minds.py#test_a_sealed_supplier_needs_no_git_and_notices_a_change |
| intention-ownership | planned | partial | abigail-vision:README.md#Vision |
| interruption-made-good | implemented | implemented | abigail-m38-identity-tests-20261225:tests/test_identity_and_evidence.py#test_a_mind_put_back_to_an_earlier_state_is_compared_and_not_replayed |
| limits-are-choices | implemented | implemented | abigail-m51-ex-20261228:docs/exchange.md#None of the four limits a day |
| navigable-understanding | partial | partial | abigail-m38-report-20261225:evidence/2026-12-25-m38/REPORT.md#Noah |
| no-silent-loss | implemented | implemented | abigail-m37-control-tests-20261225:tests/test_controls.py#test_a_full_disk_is_reported_and_leaves_the_mind_as_it_was |
| nothing-waits-for-ever | implemented | implemented | abigail-task-lifecycle-20261231:tests/test_task_lifecycle.py#test_a_signed_out_host_gives_way_and_an_interrupted_task_stays_eligible |
| one-account-of-what-came-of-the-work | implemented | implemented | abigail-m52i-di-20261228:tests/test_digest.py#test_what_came_of_the_work_stays_when_the_journal_does_not |
| one-command-to-begin | implemented | implemented | abigail-m421-exchange-20261227:docs/exchange.md#By itself |
| one-mind | partial | partial | abigail-everyday-results-20261224:evidence/2026-12-24-everyday/RESULTS.md#What to watch |
| order-can-be-read | implemented | implemented | abigail-task-lifecycle-20261231:tests/test_task_lifecycle.py#test_ready_settles_only_the_condition_the_evidence_names |
| own-work-is-bounded | implemented | implemented | abigail-upgrade-restart-20261231:knowledge/sources/abigail-upgrade-restart-20261231.txt#test_a_running_worker_that_was_paused_is_started_again_still_paused |
| persistence-change-stays-replayable | partial | partial | noa-upgrade-recovery-20261231:knowledge/sources/noa-upgrade-recovery-20261231.txt#test_a_killed_upgrade_is_recovered_once |
| person-controls-memory | partial | partial | abigail-controls-tests-20261225:tests/test_controls.py#test_withdrawing_stops_every_use_and_shows_what_leaned_on_it |
| portable-mind | implemented | implemented | abigail-upgrade-continuity-20261231:tests/test_upgrade_continuity.py#test_a_damaged_binding_does_not_fall_back_to_the_profile |
| portable-quiet-worker | planned | partial | abigail-harness-quiet-worker-20261208:design-work/initial-product-iomr/HARNESS-AND-QUIET-WORKER.md#Quiet-period work |
| position-as-evolving-reasoning | partial | partial | abigail-m35-results-20261224:evidence/2026-12-24-m35/RESULTS.md#What was shown |
| position-commitment-authority-separation | planned | planned | abigail-commitment-inquiry-owner-20261209:design-work/initial-product-iomr/COMMITMENT-AND-INQUIRY-20261209.md#Owner clarification |
| priority-from-understanding | implemented | implemented | abigail-task-lifecycle-20261231:tests/test_task_lifecycle.py#test_a_signed_out_host_gives_way_and_an_interrupted_task_stays_eligible |
| qualitative-pertinence | planned | partial | abigail-m27-native-evidence:evidence/2026-12-10-m27/RESULTS.md#Measures |
| question-is-not-task | implemented | implemented | abigail-task-lifecycle-20261231:tests/test_task_lifecycle.py#test_withdrawn_evidence_does_not_drop_the_undertaking |
| question-led-research | partial | partial | abigail-m35-results-20261224:evidence/2026-12-24-m35/RESULTS.md#What was shown |
| quiet-work-integrity | planned | partial | abigail-m331-scenario:evidence/2026-12-19-m331/scenarios.json#One synthetic Cognitive IOMR notebook |
| realisation-reconsidered | partial | partial | abigail-m38-identity-tests-20261225:tests/test_identity_and_evidence.py#test_what_was_enough_is_asked_again_for_a_purpose_added_later |
| recipient-understanding-evidence | partial | partial | abigail-m36-report-20261225:evidence/2026-12-24-m36/REPORT.md#By priority |
| reciprocal-correction | planned | partial | abigail-initial-design:design-work/initial-product-iomr/design-basis.md#First realisation — cross-document understanding |
| reference-goes-to-its-own-mind | implemented | implemented | abigail-m40-report-20261225:evidence/2026-12-25-m40/REPORT.md#Defects found by running it, and corrected |
| reflective-contribution | planned | planned | abigail-cuv-fixture-20261207:design-work/initial-product-iomr/CUV-REASONING-FIXTURE.md#Independent evaluation |
| relationships-have-meaning | implemented | implemented | abigail-m50-gr-20261228:tests/test_graph.py#test_a_relationship_can_be_about_a_relationship_and_a_change_is_followed_through_both |
| reports-of-behaviour | implemented | implemented | abigail-m40-minds-tests-20261225:tests/test_minds.py#test_a_report_is_about_abigail_and_carries_nothing_from_the_mind |
| research-reconsideration | partial | partial | abigail-m35-results-20261224:evidence/2026-12-24-m35/RESULTS.md#What was shown |
| revisable-understanding | partial | partial | abigail-m50-gr-20261228:tests/test_graph.py#test_a_corrected_memory_shows_which_relationships_were_said_of_it_as_it_was |
| same-promises-on-each-platform | implemented | implemented | abigail-m40-windows-tests-20261225:tests/test_windows.py#test_no_write_is_lost_between_processes_while_others_read |
| semantic-evolution | planned | planned | abigail-semantic-maturation-20261208:design-work/initial-product-iomr/SEMANTIC-MATURATION-AND-QUIET-COGNITION.md#Importance, urgency and semantic evolution |
| semantic-evolution-reconsideration | planned | partial | abigail-semantic-maturation-20261208:design-work/initial-product-iomr/SEMANTIC-MATURATION-AND-QUIET-COGNITION.md#Deferred work and semantic change as cognitive trigger |
| semantic-intake | planned | planned | abigail-semantic-maturation-20261208:design-work/initial-product-iomr/SEMANTIC-MATURATION-AND-QUIET-COGNITION.md#Candidate expression intake |
| semantic-intake-context | planned | planned | abigail-semantic-intake-20261208:design-work/initial-product-iomr/SEMANTIC-INTAKE-DEFERRED-RESOLUTION.md#Proposed interaction model for review |
| semantic-negotiation | planned | planned | abigail-semantic-maturation-20261208:design-work/initial-product-iomr/SEMANTIC-MATURATION-AND-QUIET-COGNITION.md#Importance, urgency and semantic evolution |
| semantic-revision-continuity | planned | partial | abigail-cuv-correspondence-20261208:design-work/initial-product-iomr/CUV-SEMANTIC-CORRESPONDENCE.md#Semantic correspondence is evidence, not a tidy lookup |
| settled-matters-leave-the-queue | implemented | implemented | abigail-m52-ta-20261228:tests/test_tasks.py#test_finished_work_is_not_asked_about_again_because_something_agrees_with_it |
| situational-recall | partial | partial | abigail-controls-tests-20261225:tests/test_controls.py#test_a_memory_comes_to_mind_for_the_situation_it_was_kept_for |
| source-assessment | planned | implemented | abigail-m34-research:docs/m34-research.md#Enforced boundary |
| suggestion-not-commitment | partial | partial | abigail-task-lifecycle-20261231:tests/test_task_lifecycle.py#test_a_signed_out_host_gives_way_and_an_interrupted_task_stays_eligible |
| task-identity | implemented | implemented | abigail-m38-identity-tests-20261225:tests/test_identity_and_evidence.py#test_other_words_do_not_make_another_task |
| thinking-is-allowed | implemented | implemented | abigail-m51-wo-20261228:tests/test_worker.py#test_her_own_work_pauses_when_it_keeps_failing_and_the_host_is_not_to_blame |
| thinking-outlasts-session | implemented | implemented | abigail-upgrade-continuity-20261231:tests/test_upgrade_continuity.py#test_a_live_session_is_not_marked_finished_or_started_again |
| true-self-description | implemented | implemented | abigail-m50-rep-20261228:evidence/2026-12-28-m50/REPORT.md#The live trial |
| upgrade-leaves-a-usable-version | implemented | implemented | abigail-upgrade-restart-20261231:knowledge/sources/abigail-upgrade-restart-20261231.txt#test_a_running_worker_that_was_paused_is_started_again_still_paused |
| use-without-installing | implemented | implemented | abigail-m41-report-20261227:evidence/2026-12-27-m41/REPORT.md#The findings on installing, from M4.0 |
| waiting-questions | partial | partial | abigail-agenda-results-20261224:evidence/2026-12-24-agenda/RESULTS.md#The waiting questions: results |
| what-became-of-a-development | implemented | implemented | abigail-m52i-ex-20261228:docs/exchange.md#What became of a development |
| what-rests-on-a-change-is-named | implemented | implemented | abigail-m52i-mt-20261228:docs/meaning-and-thinking.md#What rests on what was put otherwise. |
| window-holds-nothing | partial | partial | abigail-m38-view-tests-20261225:tests/test_view.py#test_the_command_answers_line_by_line_and_refuses_plainly |
| work-before-asking | partial | partial | abigail-m50-rep-20261228:evidence/2026-12-28-m50/REPORT.md#The live trial |
| work-does-not-go-round | implemented | implemented | abigail-m53-ag-20261228:tests/test_taken_up_again.py#test_what_a_person_puts_right_is_never_taken_for_her_own_change |

## Next engineering increments

1. Complete acceptance-level review of remaining claims, and evaluate stable code-to-requirement markers that distinguish full/partial fulfilment, supporting infrastructure and verification.
2. Mature explicit public research against real sources on a disposable mind and integrate a distinct permission-bounded operation into the existing work pool.
3. Define separately authorised, isolated engineering execution with no production mind writes, observable bounded experiment results and candidate upgrades separate from deployment.
