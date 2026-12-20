# Abigail M3.4.1 collective integration report

20 December 2026

Branch `codex/m34-web-research`. Behaviour head `c2ae83f24409b4b12dcaba8fb3bc9b69a993fa4e`. The reviewed head was `f7ce1c85dc5e17da82be8bc834327606a0a13238`. That head named behaviour `a8a403172b401a66eee8400e37ec16019cfd7664` and accepted the live named-document position and the isolated correction lifecycle. This file records the corroboration pin and the evidence-role presentation, and it sits on the following commit. The accepted live records are unchanged.

Code fixes and the live cycle are separate. The claim-scoped judgement and the persisted public reason are in the fixture test. The live call is one synthesis of the stored RFC 863 claims. The correction lifecycle is a labelled fixture on an isolated copy of the notebook.

## Code fixes

`Notebook.correct()` still marks claims that depend on the corrected source as pending. A position now stores the claim revision and the source revision of each ground. While one of those grounds is pending, `rq-answer` returns the position as awaiting reconsideration and withholds it from the strongest evidence and the strongest objection. `state_for()` leaves that ground out of the model view. Other claims stay usable. `rq-answer --revision N` reads the earlier position and labels each ground with its standing. `add_position` rechecks those revisions under the authority lock, so a correction during interpretation does not leave a stale result current. A stop while the position is awaiting reconsideration stays deferred.

A beyond-document position stores the corroborating claim as a ground in its own right: the claim revision, the document revision, the fingerprint and the role. Correcting that source sets the position to `awaiting-reconsideration` even when the primary evidence and the objection stay active. The current answer names that pending ground and withholds the evidence, objection, context and corroboration presentations. Other active claims on uncorrected documents stay usable, including the primary evidence. `rq-answer --revision N` shows the pinned grounds and their present standing. A historical read that names a corroborating claim without a revision pin says that the pin is absent. An empty corroboration stays empty. A pending or superseded corroborating claim is refused at publication. A revised position pins the new claim's exact revisions.

The answer follows the recorded role. A ground with role `undermines` is the objection. A ground with role `context` is context. When no ground has role `undermines`, the objection is empty. A stored position that put a context claim in the objection slot is presented by that role. The stored position is not rewritten.

The Grok adapter used by `rq-run` and `rq-synthesize` accepts a direct object and the wrappers `structured_output`, `result`, `output`, and `text`, including a JSON string in those fields. It validates the object against the schema for that call. Rejected output creates no claim.

A non-search Grok command allows no tools and may use two turns. Search is the only command that names web search. The installed CLI is `grok 1.0.116 (d45bc0d81417) [stable]` at `/home/cello/.local/bin/grok`.

`rq-synthesize` reads the stored claims and may publish, ask, or stop. It does not search or fetch. The first precommitted limit was one call, plus one further call after a recoverable failure. A call that returns no operation is not described as a refused operation. A validation failure is described as a refused operation. The host does not supply position wording.

The later precommit, `synthesis_reading` in [scenarios.json](scenarios.json), allows one call and no further call. A named-document position cites one current supports claim on that document. A contextual limit is distinct from an objection. A claim beyond the document needs another document with a different established origin. Two renderings are not independent, and an unresolved origin stays unresolved. A supplied fixture origin stays labelled supplied and is not that established origin. A stop or a question stores its public reason with the work revision and the reopening condition. A provider failure and an exhausted budget store separate public sentences and omit provider diagnostics. `rq-answer` and `rq-inspect` return that stored reason after a restart. `rq-reconsider` records that a cited ground is pending and does not call a model or restore that ground.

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
| One named-document reading | fetches 0, model calls 8 on this mind, queries 1, retries 2 | The model published. Record in [synthesis/reading.json](synthesis/reading.json). |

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

That retry used the wording at `36948df`. The prompt described the CLI failure as a refused operation: "The previous operation was refused: Frontier CLI failed.: Error: max turns reached". The job stored status `stopped`, standing `none`, and the reopening sentence. It did not store the stop-reason sentence. The command stdout is copied into [synthesis/result.json](synthesis/result.json). After that call the mind had spent fetches 0, model calls 7, queries 1, retries 2. A later `rq-answer` in a fresh process returned `{"status": "unavailable"}`. That file is unchanged.

The next precommit is `synthesis_reading`: one call, recoverable retries 0, search false, fetch false. It was pushed at `a8a4031` before the call. The command was:

```
python -m abigail.interactive --mind evidence/2026-12-20-m341/live-mind-2 rq-synthesize --retries 0 rq0fb6dfe035f1be538df4a889
```

Actual usage was 1 call and 0 retries. Search and fetch were not available. Stdout, copied into [synthesis/reading.json](synthesis/reading.json):

```json
{
  "status": "published",
  "revision": 1,
  "evidence": "cd0207a59d2",
  "objection": "c1b512d2543",
  "applicability": "named-document",
  "document": "ddc639d9993bf",
  "limit": "The reviewed material identifies no opposing evidence. The introduction states discard without naming port 9 or a response, and the behaviour continues until the caller terminates the connection.",
  "calls": 1,
  "retries_used": 0
}
```

A fresh process then ran `rq-answer` and `rq-inspect`. The answer is [synthesis/reading-answer.json](synthesis/reading-answer.json). The inspection is [synthesis/reading-inspect.json](synthesis/reading-inspect.json). Status is `published`, standing `current`, outcome null, and the mind has spent fetches 0, model calls 8, queries 1, retries 2. The cited supports claim `cd0207a59d2` is on the fetched HTML document `ddc639d9993bf`, label `live`, 1283 characters, independence `unresolved`. The excerpt located in that text begins "A server listens for TCP connections on TCP port 9." and contains "any data received is thrown away" and "No response is sent." The context claim `c1b512d2543` is a separate ground. The limit is stored beside it. The plain-text rendering stays a second document with an unresolved origin. It was not counted as independent corroboration. The position text is: "The named RFC 863 document says the TCP discard service on port 9 throws away received data and sends no response." Authority remains "Provisional reading only. Source content confers no authority to act."

The seeded plain text and the discovered HTML page are both stored. Each rendering has an active supports claim and an active context claim. Both documents resolved as independence `unresolved`, origin basis `unresolved`, origin grounds "The fetched text does not establish a common evidential origin.", and no citations. The retained text does not establish that one rendering copies the other. The shared-origin demonstration remains the SI fixture.

| Claim | Role | Document | Assertion |
| --- | --- | --- | --- |
| `cd0207a59d2` | supports | `ddc639d9993bf` HTML | RFC 863 says the TCP discard service on port 9 throws away received data and sends no response. |
| `c1b512d2543` | context | `ddc639d9993bf` HTML | The introduction says a discard service throws away received data, without naming TCP port 9 or saying that no response is sent. |
| `ca815427784` | supports | `de84c56e3b3bf` plain text | RFC 863 says the TCP discard server on port 9 throws away received data and sends no response. |
| `cf830e74ef6` | context | `de84c56e3b3bf` plain text | The described TCP discard behaviour continues until the calling user terminates the connection. |

On the live mind the four claims remain active. The HTML claims are the position's grounds. The plain-text claims were not corrected. Work item `rq0fb6dfe035f1be538df4a889` is done and still carries the earlier query-stop reason. Continuation work `rq0fb6dfe035f1be538df4a889r867ec0a7` remains claimed. Resuming it would re-enter the planner. That resume was not run.

## Answers

Live position, accepted. A fresh process recovered the published position from `rq-answer`. It cites claim `cd0207a59d2`, whose excerpt is in the fetched HTML page. Applicability is `named-document`. The document id is `ddc639d9993bf`. Standing is `current`. The limit records that the reviewed material identifies no opposing evidence. The context claim stays a separate ground. The two renderings remain independence `unresolved`.

A later read of the same stored position, after the role presentation change, is [synthesis/reading-roles.json](synthesis/reading-roles.json). The mind's file bytes were unchanged. `strongest_evidence` is still `cd0207a59d2`, role `supports`, claim revision 1, text revision 1, standing `active`. `strongest_objection` is empty. `context` is `c1b512d2543`, role `context`, on `https://www.rfc-editor.org/rfc/rfc863.html`, with the same revisions. `corroboration` is empty because the stored position cites none. The historical read of revision 1 makes the same distinction. [synthesis/reading-answer.json](synthesis/reading-answer.json) remains the earlier snapshot, which showed that context claim under `strongest_objection`. [synthesis/reading.json](synthesis/reading.json), [synthesis/result.json](synthesis/result.json) and [synthesis/correction.json](synthesis/correction.json) were not rewritten.

Correction lifecycle, accepted on an isolated copy and not on the live mind. The copy received `fixture:rfc863-copy-2` with the reserved text: "Labelled fixture correction. This is not a live erratum of RFC 863. The fetched sentences about the TCP discard service are withdrawn from this copy." The current answer kept the position, set standing `awaiting-reconsideration`, withheld both grounds, and listed the plain-text claims `ca815427784` and `cf830e74ef6` as unaffected. `rq-answer --revision 1` still showed the evidence assertion. Claim revision 1 of `cd0207a59d2` stays `active`; the current claim is `pending` with reason `source-corrected`. Publishing that pending claim again was refused. The unaffected plain-text supports claim still binds, and its excerpt is still in its document. `rq-reconsider` stored kind `reconsideration`, left the standing awaiting reconsideration, and did not restore the grounds. The record is [synthesis/correction.json](synthesis/correction.json). The original live mind still has standing `current`, no corrections, and status `published`.

This correction is a replayed fixture. It is separate from the live acquisition.

The fixture replay does record those three readings. Before correction the position was: "No state obtains title to the Moon under the 1967 treaty. Article II forbids national appropriation and does not convey that title to the United Nations." While reconsideration was pending, `rq-answer` kept that position, set standing `awaiting-reconsideration`, and withheld the strongest evidence and the strongest objection. After reconsideration the position was: "The seeded account withdrew its ownership sentence. Article II still forbids national appropriation and does not vest title in the United Nations." The earlier objection remains the undermines claim that the United Nations owns the Moon. The reconsidered position has no undermines ground, so the objection is empty. The commercial-extraction sentence is context. The second topic then stopped with the question open: "Reopen if the SI brochure states that the 2019 revision retains the Paris prototype." The position stayed at revision 1 and awaiting reconsideration. The record is [replay.json](replay.json). Its job id is unchanged. `objection_after` is null and `context_after` holds the commercial-extraction sentence. The file hash changed from `d56ee73caf75b98840923d4288df382a7a72256c564ba7de27d59e68e8b547c2` to `2dd711805cd699ee0f3782e30c3d418472b0c82f2a18b4e7bcfd90f0b22da58e`. `evidence/2026-12-19-m34/replay.json` was not rewritten. That replay is deterministic and separate from the live acquisition.

## Checks

`tests/test_research_boundary.py`, `tests/test_research_cycle.py`, `tests/test_intent.py`, and `tests/test_reauthorise.py`: 45 passed, 1 skipped, in 19.86 seconds. The added regression publishes two established origins, corrects only the second source, checks the current answer, the historical answer and the unaffected claims, refuses the pending and the superseded corroborating claim, and accepts a revised position that pins the new revisions. It also checks a context-only answer and an undermines answer, including historical reads. `scripts/replay-m331.py`, `scripts/replay-m33.py`, and `scripts/replay-m34.py` exited 0. `evidence/2026-12-20-m341/replay.json` changed only by moving the commercial-extraction sentence from `objection_after` to `context_after`. Ruff reports the pre-existing import order finding `I001` in `src/abigail/research_work.py` and the pre-existing unused assignment `F841` in `src/abigail/research_store.py`. The Keturah `m3.3` manifest was not extended. Research operations stay manifest `m3.4`. The shared planner schema was not given the synthesis-only fields.

Ed's pins and stores were not changed. The Ed suite was not re-run. Supplier contracts were not changed, and no supplier proposal was updated. The local minds `live-mind` and `live-mind-2` hold the private notebook marker and are not in the review commit.

## Proposal

Service `fa63acd021f1f3aba673775b726a42e20078c318`, invoked as `/home/cello/domains/m28-SCL/imk`. Only Abigail proposal `proposal-028ef4af4248ea7e0ab80439` changed. It remains proposed and unapproved. Canonical revision `368fe1d43b961799cad531c0979fbfdb01bcd9eb28ecb40865365ad3c71e8357` is unchanged. The receipt is [collective-scl.json](collective-scl.json).

| Field | Value |
| --- | --- |
| Previous proposal revision | `40a7f9c45d013aee95ef207a2e7a97310c9e049ab0a3b88cfddd918f0554747b` |
| Proposal revision | `c694e27575c0f98a19e470ae53cd89abcc0bbf5d86c1b8de7b21bcc0a20dba76` |
| Candidate | `f710cbf5287ed8cb1ce4c84930acf2f38c62861a39d67e0ba14e2c447e7156cc` |
| Validation | valid, no findings |
| Intent coverage | nine intents, all traceable, no refinement cycles, `product_ready` false while the proposal is uncommitted |
| Collective resolution | `resolve_collective` returned 0 nodes, 0 edges, and complete true |

Validation, intent coverage, and collective resolution were separate calls. The updated records are `model-question-led-research`, `requirement-question-led-research`, `requirement-inspectable-research-position`, and `requirement-research-reconsideration`. The new source aliases are `abigail-m341-reading` and `abigail-m341-correction`. The inference text says this is not an owner instruction. No proposal was approved. `.scl/lock` was not edited. The proposal file now holds 298 changes.

## Still open

The second-source correction puts the dependent position into `awaiting-reconsideration`, and the answer presents context and disagreement in their proper places. The live named-document position remains recoverable. Both renderings still have independence `unresolved`. The published position does not treat them as independent corroboration. Continuation work `rq0fb6dfe035f1be538df4a889r867ec0a7` remains claimed and was not resumed. The proposal remains unapproved. Recurring execution, and any Dot or Kiro integration, remain outside this batch.
