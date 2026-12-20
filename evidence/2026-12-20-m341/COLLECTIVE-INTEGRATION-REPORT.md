# Abigail M3.4.1 collective integration report

20 December 2026

Branch `codex/m34-web-research`. Behaviour head `4a3a82ea8362f208d5f4e40844a4affc9495fb85`. The reviewed head was `9b80dbefac108d9f736f33c68b9bf8667588599a`. Parent report: [M3.4](../2026-12-19-m34/COLLECTIVE-INTEGRATION-REPORT.md). This file, the public continuation record, and the unapproved proposal update sit on the following commit.

Code fixes and the live cycle are separate. The regression fixes are in the fixture replay and the tests. The live RFC 863 job has not published a position.

## Code fixes

`Notebook.correct()` still marks claims that depend on the corrected source as pending. A position now stores the claim revision and the source revision of each ground. While one of those grounds is pending, `rq-answer` returns the position as awaiting reconsideration and withholds it from the strongest evidence and the strongest objection. `state_for()` leaves that ground out of the model view. Other claims stay usable. `rq-answer --revision N` reads the earlier position and labels each ground with its standing. `add_position` rechecks those revisions under the authority lock, so a correction during interpretation does not leave a stale result current. A stop while the position is awaiting reconsideration stays deferred.

The Grok adapter used by `rq-run` accepts a direct object and the wrappers `structured_output`, `result`, and `output`, including a JSON string in those fields. It validates the object against the schema for that call. Rejected output creates no claim.

The articulated label is a phrase from the question that also occurs in the position. On the second topic the replay label is "kilogram by the Planck constant". A citation is not an established origin. Fetched text that copies or restates exactly one cited source records basis `fetched-text`, attribution `origin-resolver`, and the grounds. A caller-supplied fixture origin stays `supplied-fixture`. Otherwise independence stays `unresolved`.

A search issued after the query budget is spent stops with the reason "Query budget exhausted." and keeps the active claim ids. The planner prompt tells the model to publish or stop once one supports claim and one undermines or context claim are stored. That sentence does not supply position wording.

## Live cycle

The question is whether RFC 863 says that the TCP discard service on port 9 throws away received data and sends no response. The alternative is that the service stores the data and sends it back. The reopening condition is a sentence of RFC 863 that says the TCP service replies or listens on a port other than 9. The seed is `https://www.rfc-editor.org/rfc/rfc863.txt`. The HTML page was not seeded. `fetch_bytes` stayed 200000. No live erratum was found, so the labelled correction `fixture:rfc863-copy-2` was reserved for after a live position. It was not applied.

| Run | Spent | Stop |
| --- | --- | --- |
| Attempt 1 | fetches 3, model calls 12, queries 3, retries 0 | Model-call budget reached before a position. Record in [attempt-1](attempt-1/live.json). |
| Attempt 2, through the query stop | fetches 4, model calls 14, queries 3, retries 0 | A further search met the spent query budget. Reason stored then: "Look for an independent public copy of RFC 863 that states the TCP discard service behavior." Record in [query-stop](attempt-2/query-stop/live.json). |
| One continuation under the same ceiling | fetches 0, model calls 5, queries 1, retries 2 | Planner failed. Record in [attempt-2/live.json](attempt-2/live.json). |

The continuation reopened job `rq0fb6dfe035f1be538df4a889` once and reset the spent counters. The stored budget stayed queries 3, fetches 4, model calls 18, retries 2, elapsed 600 seconds. The run issued one query, `RFC 863 Discard Protocol site:ietf.org rfc863.txt`. It fetched nothing new. The next three planner calls failed with `Frontier CLI failed.: warning: --disallowed-tools "shell", "browser" name no tool, so they remove nothing Error: max turns reached`. The retry budget was then exhausted and the job status is `interrupted`. `rq-answer` returned `{"status": "unavailable"}`.

The seeded plain text and the discovered HTML page are both stored. Each has an active supports claim and an active context claim. Both documents resolved as independence `unresolved`, origin basis `unresolved`, with no citations. That is the live origin result. The shared-origin demonstration remains the SI fixture.

The job is resumable. The work item is still claimed. Remaining budget if resumed: 13 model calls, 2 queries, 4 fetches, and 0 retries. The next planner failure stops immediately. No further live call was made after the retry budget was spent.

## Answers

The live job has no position, so there is no current answer before correction, no answer while reconsideration was pending, and no answer after reconsideration.

The fixture replay does record those three readings. Before correction the position was: "No state obtains title to the Moon under the 1967 treaty. Article II forbids national appropriation and does not convey that title to the United Nations." While reconsideration was pending, `rq-answer` kept that position, set standing `awaiting-reconsideration`, and withheld the strongest evidence and the strongest objection. After reconsideration the position was: "The seeded account withdrew its ownership sentence. Article II still forbids national appropriation and does not vest title in the United Nations." The second topic then stopped with the question open: "Reopen if the SI brochure states that the 2019 revision retains the Paris prototype." The position stayed at revision 1 and awaiting reconsideration. The record is [replay.json](replay.json).

## Checks

`tests/test_research_boundary.py`, `tests/test_research_cycle.py`, `tests/test_intent.py`, and `tests/test_reauthorise.py`: 40 passed, 1 skipped. `scripts/replay-m331.py`, `scripts/replay-m33.py`, and `scripts/replay-m34.py` exited 0. The Keturah `m3.3` manifest was not extended. Research operations stay manifest `m3.4`.

Ed's pins and stores were not changed. The Ed suite was not re-run. Supplier contracts were not changed, and no supplier proposal was updated. The local minds `live-mind` and `live-mind-2` hold the private notebook marker and are not in the review commit.

## Proposal

Service `fa63acd021f1f3aba673775b726a42e20078c318`, invoked as `/home/cello/domains/m28-SCL/imk`. Only Abigail proposal `proposal-028ef4af4248ea7e0ab80439` changed. It remains proposed and unapproved. Canonical revision `368fe1d43b961799cad531c0979fbfdb01bcd9eb28ecb40865365ad3c71e8357` is unchanged. The receipt is [collective-scl.json](collective-scl.json).

| Field | Value |
| --- | --- |
| Previous proposal revision | `4bd171f1e520ace9250ff32c882fef78adcc3ec84e2c52158dbc4336a8496ee1` |
| Proposal revision | `63aa54833aacc1c6d1836162cd7c27234910699eff1f0f71fa4aefcb4bb51160` |
| Candidate | `4b398068e12c2db56cc83f72f583f7e5619392805ddfc5c6a726edd7881cc04f` |
| Validation | valid, no findings |
| Intent coverage | nine intents, all traceable, no refinement cycles, `product_ready` false while the proposal is uncommitted |
| Collective resolution | `resolve_collective` returned 0 nodes and 0 edges |

Validation, intent coverage, and collective resolution were separate calls. The updated requirements are `requirement-controlled-public-web`, `requirement-evidence-provenance`, `requirement-research-reconsideration`, and `requirement-inspectable-research-position`. The inference text says this is not an owner instruction. No proposal was approved. `.scl/lock` was not edited.

## Still open

Live acceptance is open. The four live claims are inspectable, and no live passage has been carried through to a position, a pending answer, or a reconsideration. The labelled fixture correction was not applied. A later resume has no retries left. Recurring execution, and any Dot or Kiro integration, remain outside this batch.
