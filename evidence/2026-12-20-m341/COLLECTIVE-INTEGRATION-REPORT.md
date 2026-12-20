# Abigail M3.4.1 collective integration report

20 December 2026

Branch `codex/m34-web-research`. Behaviour head `602a267077e0495184afee8b08d9757618959671`. The reviewed head was `a153a77154183891556835f86f5466919bf29b4c`. Parent report at that head named behaviour `4a3a82ea8362f208d5f4e40844a4affc9495fb85`. This file, the public synthesis record, and the unapproved proposal update sit on the following commit.

Code fixes and the live cycle are separate. The regression fixes and the bounded synthesis path are in the fixture replay and the tests. The live RFC 863 job has not published a position.

## Code fixes

`Notebook.correct()` still marks claims that depend on the corrected source as pending. A position now stores the claim revision and the source revision of each ground. While one of those grounds is pending, `rq-answer` returns the position as awaiting reconsideration and withholds it from the strongest evidence and the strongest objection. `state_for()` leaves that ground out of the model view. Other claims stay usable. `rq-answer --revision N` reads the earlier position and labels each ground with its standing. `add_position` rechecks those revisions under the authority lock, so a correction during interpretation does not leave a stale result current. A stop while the position is awaiting reconsideration stays deferred.

The Grok adapter used by `rq-run` and `rq-synthesize` accepts a direct object and the wrappers `structured_output`, `result`, `output`, and `text`, including a JSON string in those fields. It validates the object against the schema for that call. Rejected output creates no claim.

A non-search Grok command allows no tools and may use two turns. Search is the only command that names web search. The installed CLI is `grok 1.0.116 (d45bc0d81417) [stable]` at `/home/cello/.local/bin/grok`.

`rq-synthesize` reads the stored claims and may publish, ask, or stop. It does not search or fetch. The precommitted limit is one call, plus one further call after a recoverable failure. A call that returns no operation is retried once and is not described as a refused operation. A validation failure is described as a refused operation. The host does not supply position wording.

The articulated label is a phrase from the question that also occurs in the position. On the second topic the replay label is "kilogram by the Planck constant". A citation is not an established origin. Fetched text that copies or restates exactly one cited source records basis `fetched-text`, attribution `origin-resolver`, and the grounds. A caller-supplied fixture origin stays `supplied-fixture`. Otherwise independence stays `unresolved`. Two retrieval URLs are not a shared evidential origin.

A search issued after the query budget is spent stops with the reason "Query budget exhausted." and keeps the active claim ids.

## Live cycle

The question is whether RFC 863 says that the TCP discard service on port 9 throws away received data and sends no response. The alternative is that the service stores the data and sends it back. The reopening condition is a sentence of RFC 863 that says the TCP service replies or listens on a port other than 9. The seed is `https://www.rfc-editor.org/rfc/rfc863.txt`. The HTML page was discovered, not seeded. `fetch_bytes` stayed 200000. No live erratum was found, so the labelled correction `fixture:rfc863-copy-2` stays reserved. It was not applied. The local minds were available. Job `rq0fb6dfe035f1be538df4a889` was continued on `evidence/2026-12-20-m341/live-mind-2`. Attempt 1 and attempt 2 records were left as they were.

| Run | Spent | Stop |
| --- | --- | --- |
| Attempt 1 | fetches 3, model calls 12, queries 3, retries 0 | Model-call budget reached before a position. Record in [attempt-1](attempt-1/live.json). |
| Attempt 2, through the query stop | fetches 4, model calls 14, queries 3, retries 0 | A further search met the spent query budget. Reason stored then: "Look for an independent public copy of RFC 863 that states the TCP discard service behavior." Record in [query-stop](attempt-2/query-stop/live.json). |
| One continuation under the same ceiling | fetches 0, model calls 5, queries 1, retries 2 | Planner failed. Record in [attempt-2/live.json](attempt-2/live.json). |
| One synthesis of the stored claims | fetches 0, model calls 7 on this mind, queries 1, retries 2 | The model stopped. Record in [synthesis/result.json](synthesis/result.json). |

The continuation reopened the job once and reset the spent counters. The stored budget stayed queries 3, fetches 4, model calls 18, retries 2, elapsed 600 seconds. It issued one query, `RFC 863 Discard Protocol site:ietf.org rfc863.txt`, and fetched nothing new. The next three planner calls failed with `Frontier CLI failed.: warning: --disallowed-tools "shell", "browser" name no tool, so they remove nothing Error: max turns reached`. Those names are not Grok tools. The old non-search command used one turn and left other tools available, so the failure was a CLI invocation failure. The research budget was not exhausted: 13 model calls, 2 queries and 4 fetches were still unused, and the retry counter was then spent. A tool-free structured probe returned `{"colour":"blue"}` before the synthesis call.

The synthesis precommit is in [scenarios.json](scenarios.json): one call, one recoverable retry, operations `position`, `ask` and `stop`, search false, fetch false. The command was:

```
python -m abigail.interactive --mind evidence/2026-12-20-m341/live-mind-2 rq-synthesize rq0fb6dfe035f1be538df4a889
```

Actual usage was 2 calls and 1 retry. The first call exited `Frontier CLI failed.: Error: max turns reached` with no shell or browser warning, so the tool-free command was the one that ran. The second call returned. Its stdout was:

```json
{
  "disposition": "deferred",
  "reason": "The TCP discard reading is supported by two passages, but their origins are unresolved, so no position is closed.",
  "learning": ["none"],
  "reopening": ["Reopen if a sentence of RFC 863 says the TCP service replies or listens on a port other than 9."],
  "status": "stopped",
  "calls": 2,
  "retries_used": 1
}
```

That retry used the wording at `36948df`. The prompt described the CLI failure as a refused operation: "The previous operation was refused: Frontier CLI failed.: Error: max turns reached". The job stores status `stopped`, standing `none`, and the reopening sentence. It does not store the stop-reason sentence. The command stdout is copied into [synthesis/result.json](synthesis/result.json). After this call the mind had spent fetches 0, model calls 7, queries 1, retries 2. A later `rq-answer` in a fresh process returned `{"status": "unavailable"}`.

The seeded plain text and the discovered HTML page are both stored. Each rendering has an active supports claim and an active context claim. Both documents resolved as independence `unresolved`, origin basis `unresolved`, origin grounds "The fetched text does not establish a common evidential origin.", and no citations. The retained text does not establish that one rendering copies the other. The shared-origin demonstration remains the SI fixture.

| Claim | Role | Document | Assertion |
| --- | --- | --- | --- |
| `cd0207a59d2` | supports | `ddc639d9993bf` HTML | RFC 863 says the TCP discard service on port 9 throws away received data and sends no response. |
| `c1b512d2543` | context | `ddc639d9993bf` HTML | The introduction says a discard service throws away received data, without naming TCP port 9 or saying that no response is sent. |
| `ca815427784` | supports | `de84c56e3b3bf` plain text | RFC 863 says the TCP discard server on port 9 throws away received data and sends no response. |
| `cf830e74ef6` | context | `de84c56e3b3bf` plain text | The described TCP discard behaviour continues until the calling user terminates the connection. |

All four claims remain active. Work item `rq0fb6dfe035f1be538df4a889` is done and still carries the earlier query-stop reason. Continuation work `rq0fb6dfe035f1be538df4a889r867ec0a7` remains claimed. Resuming it would re-enter the planner. Retries are already 0, so the next planner failure would interrupt. That resume was not run.

## Answers

The live job has no position, so there is no current answer with live grounds, no answer awaiting reconsideration, and no answer after reconsideration. The labelled fixture correction was not applied, and the original live mind was not copied for a synthetic revision.

The fixture replay does record those three readings. Before correction the position was: "No state obtains title to the Moon under the 1967 treaty. Article II forbids national appropriation and does not convey that title to the United Nations." While reconsideration was pending, `rq-answer` kept that position, set standing `awaiting-reconsideration`, and withheld the strongest evidence and the strongest objection. After reconsideration the position was: "The seeded account withdrew its ownership sentence. Article II still forbids national appropriation and does not vest title in the United Nations." The second topic then stopped with the question open: "Reopen if the SI brochure states that the 2019 revision retains the Paris prototype." The position stayed at revision 1 and awaiting reconsideration. The record is [replay.json](replay.json). That replay is deterministic and separate from the live acquisition.

## Checks

`tests/test_research_boundary.py`, `tests/test_research_cycle.py`, `tests/test_intent.py`, and `tests/test_reauthorise.py`: 43 passed, 1 skipped. `scripts/replay-m331.py`, `scripts/replay-m33.py`, and `scripts/replay-m34.py` exited 0. Ruff reports the pre-existing import order finding `I001` in `src/abigail/research_work.py`. The Keturah `m3.3` manifest was not extended. Research operations stay manifest `m3.4`.

Ed's pins and stores were not changed. The Ed suite was not re-run. Supplier contracts were not changed, and no supplier proposal was updated. The local minds `live-mind` and `live-mind-2` hold the private notebook marker and are not in the review commit.

## Proposal

Service `fa63acd021f1f3aba673775b726a42e20078c318`, invoked as `/home/cello/domains/m28-SCL/imk`. Only Abigail proposal `proposal-028ef4af4248ea7e0ab80439` changed. It remains proposed and unapproved. Canonical revision `368fe1d43b961799cad531c0979fbfdb01bcd9eb28ecb40865365ad3c71e8357` is unchanged. The receipt is [collective-scl.json](collective-scl.json).

| Field | Value |
| --- | --- |
| Previous proposal revision | `63aa54833aacc1c6d1836162cd7c27234910699eff1f0f71fa4aefcb4bb51160` |
| Proposal revision | `f9e64f2a7dc2e909362abbc4e8d85b9fcf6ecd3f4e69a729a636191189c60f14` |
| Candidate | `59cd08f5cb2f1139c0fa9c7863df736a8cb5a292fe1cc09d297ab8db2479f172` |
| Validation | valid, no findings |
| Intent coverage | nine intents, all traceable, no refinement cycles, `product_ready` false while the proposal is uncommitted |
| Collective resolution | `resolve_collective` returned 0 nodes, 0 edges, and complete true |

Validation, intent coverage, and collective resolution were separate calls. The updated records are `model-question-led-research`, `requirement-controlled-public-web`, and `requirement-question-led-research`. The new source alias is `abigail-m341-scenario`. The inference text says this is not an owner instruction. No proposal was approved. `.scl/lock` was not edited.

## Still open

Live acceptance is open. The four live claims are inspectable, and no live passage has been carried through to a position. The correction lifecycle was not run. The synthesis limit of one call plus one retry is spent.

The cheapest next check is one further `rq-synthesize` on the same job after a new precommit that allows exactly one call, still with search and fetch unavailable, using the prompt that does not describe a missing operation as a refusal. Push that precommit before the call. If that call publishes, copy the notebook, apply `fixture:rfc863-copy-2` only on the copy, and record the current answer, the answer awaiting reconsideration, and the outcome of one bounded reconsideration. If it stops again, record that judgement. Do not insert a position. Recurring execution, and any Dot or Kiro integration, remain outside this batch.
