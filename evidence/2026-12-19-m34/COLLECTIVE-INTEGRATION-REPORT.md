# Abigail M3.4 collective integration report

19 December 2026

Branch `codex/m34-web-research`. Implementation head `2d67145db8916d73ae6661e9b510cc46b3d3d361`. Parent `cb817132e124e8d1ccfbdf3d464e1fd4dd02d8cc` precommitted the scenario, the limits and the acceptance criteria. Baseline `753e775369888f32b1ffac8ffd1347e605d632cd` is M3.3.1. This report and the proposal update sit on the following commit.

## What ran

The fixture cycle in [replay.json](replay.json) ran from a stored brief to a published position, a fresh-session reading, a labelled source correction, a second position, a budget stop, and a resumed interrupt. It used no live search and no live model call. [scripts/replay-m34.py](../../scripts/replay-m34.py) is that cycle.

The live attempt recorded its limits before any model or web call ([live-limits.json](live-limits.json)). A brief with six model calls was refused. The job then seeded `https://en.wikipedia.org/wiki/Outer_Space_Treaty` with the recorded contrasting purpose and issued one public query. Search returned four discovery candidates, including `https://www.unoosa.org/oosa/en/ourwork/spacelaw/treaties/outerspacetreaty.html`. Three fetch attempts were refused because the response exceeded 200000 bytes. The job stopped with the model-call budget spent, no fetched document, and no position. The record is [live.json](live.json). The private notebook marker is absent from the stored query and the public brief.

## Before and after

Before any fetch, the reading was that no state obtains title and that Article II does not convey title to the United Nations. The live alternative was that the United Nations owns the Moon.

After the fixture fetches, the position was: "No state obtains title to the Moon under the 1967 treaty. Article II forbids national appropriation and does not convey that title to the United Nations." The strongest evidence was the treaty sentence that forbids national appropriation and does not convey title to the United Nations. The strongest objection was the seeded account's claim that the United Nations owns the Moon. The two gazette pages share `https://fixture.invalid/circular/1967`. The treaty page is a separate origin.

The labelled fixture `fixture:seed-revision-2` withdrew that ownership sentence. The prior position remains readable. The signature-date claim stays active. The reconsidered position is: "The seeded account withdrew its ownership sentence. Article II still forbids national appropriation and does not vest title in the United Nations." The change is recorded on the seed document. The interpretation is not recorded as changed. The strongest surviving objection is: "Article II does not state whether commercial extraction of resources is national appropriation."

The stopping job, on a budget of one query and no fetches, ended deferred. Its reopening question is: "Which sentence of the 1967 treaty, if any, assigns title to a non-party or to the United Nations?"

## Boundaries

Search receives the public query. Fetch receives the public URL. Private and local destinations, including redirects and mixed public answers, are refused. Size, content type, redirects and timeout use the precommitted limits. PDF bytes may be stored and are not interpreted. The reader of a passage receives the question, the URL, the passage and the fingerprint, and has no shell, store or publication handle. An extra candidate field is refused. Assessments stay on the five named dimensions and are not a score. Agreement with the current position is not a ground. Source text does not grant permission to act.

A misleading public page can still influence a model's reading of an excerpt. The position stays provisional. [docs/m34-research.md](../../docs/m34-research.md) states that limit.

## Checks

`tests/test_research_boundary.py` and `tests/test_research_cycle.py` passed, 8 tests. With `tests/test_intent.py` and `tests/test_reauthorise.py`, the run was 34 passed and 1 skipped. `scripts/replay-m34.py`, `scripts/replay-m331.py` and `scripts/replay-m33.py` completed. The Keturah `m3.3` manifest was not extended. Research operations are manifest `m3.4`.

The older Abigail suite was not re-run. It needs a git checkout at `.deps/tirzah`, which is gitignored and absent.

Ed archive `b944939f9bcb4baf2e0af45c8f8507efe85f1c9b` was extracted to a temporary directory with Ed's own pins and an isolated `HOME`. It passed 264 tests and emitted one Starlette deprecation warning. No Ed checkout, pin, database or proposal was changed.

## Proposal

The [SCL receipt](collective-scl.json) records the re-read revisions. The service is `fa63acd021f1f3aba673775b726a42e20078c318`. Only Abigail's pending proposal `proposal-028ef4af4248ea7e0ab80439` changed. It remains proposed and unapproved. Canonical revision `368fe1d43b961799cad531c0979fbfdb01bcd9eb28ecb40865365ad3c71e8357` is unchanged.

| Field | Value |
| --- | --- |
| Previous proposal revision | `1a81401903e90630cacf4f80593671d9b1f0852706702f0152da4c0a9e10e83b` |
| Proposal revision | `4bd171f1e520ace9250ff32c882fef78adcc3ec84e2c52158dbc4336a8496ee1` |
| Candidate | `196e81628c2c9447eb7d95668ff30d8849d5b71e9a4e35401914b87e92de45ab` |
| Validation | valid, no findings |
| Intent coverage | nine intents, all traceable, no refinement cycles, `product_ready` false while the proposal is uncommitted |
| Collective resolution | `resolve_collective` returned 0 nodes and 0 edges |

The new chain is `model-question-led-research`, served to `outcome-inspectable-research-position`, with requirements for question-led research, controlled public web access, named source assessment, evidence provenance, reconsideration and an inspectable position. `system-public-web` is the read-only retrieval participant. The requirements are inferred from this demonstration. They are not an owner instruction.

Tirzah, Mahalath, Milcah, Deborah, Keturah, the SCL proposal `proposal-5dbad8f809ee533e576b07d8`, and Ed proposal `proposal-fde0a28eb9b50d22f219a97e` match the M3.3.1 receipt. SCL proposal `proposal-c62f6d6c2c6a837f93e3d620` was left unchanged. No supplier runtime or pending proposal was updated. Abigail called the existing contracts: Tirzah for the records, Mahalath for the articulated label, Milcah for supports and undermines, Deborah for the resumable job, and Keturah for the separate `m3.4` manifest.

No canonical SCL arrays were written by hand. No proposal was approved. `.scl/lock` is not part of the commit.

## Still open

The live pages discovered for this question are larger than the frozen 200000-byte fetch bound, so no live passage was interpreted and no live position was published. The runnable adapter is `scripts/evaluate-m34.py`. The full position, the shared origin, the correction and the open stop are the labelled fixture. A later live fetch needs a public page inside that bound, or a new precommitted ceiling. This run's refusal events name the size failure and do not name the URL. A later refusal records the URL as well.

The live job has spent its five model calls, so resuming it stops again. The local mind at `evidence/2026-12-19-m34/live-mind` holds the private notebook marker and is not in the review commit. The public record is `live.json`.

Recurring execution, and any Dot or Kiro integration, are outside this batch. The proposal is not approved.

## M3.4.1

The correction-integrity follow-up is recorded in [the M3.4.1 report](../2026-12-20-m341/COLLECTIVE-INTEGRATION-REPORT.md). This page is the M3.4 record and is not rewritten.
