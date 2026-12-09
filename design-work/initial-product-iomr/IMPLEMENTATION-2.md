# Participant views and dialogue — increment 2

Abigail now records participant-specific presentations over shared CUVs. A presentation is a
revisable Tirzah mapping to exact assertions, with a note for display order, explanation,
dissonance locus, and attribution. The fixture checks that a changed presentation retains the
same recovery CUV and grounds across both participants. On-disc Tirzah history also retains a
role-based assumption after dialogue changes Abigail’s estimate of what the participant understands.

The reflection cycle stores both enquiry judgements. Participant-directed initiation requires
high resolution value and an independently warranted ask in the active context. Capacity and a
grounded prior decline can keep a worthwhile enquiry internal. The authority control requires
both the organisational statement and independent charter evidence for declared attribution.
A withheld or conflicting charter leaves attribution unresolved while preserving expressed views.

## Verification

```sh
python -m pytest -q
PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner structural
PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner frontier \
  --model gpt-6.2-sol --effort low --cases participant_views participant_controls --out /tmp/abigail-frontier
PYTHONPATH=src:fixture python -m abigail_fixture.run --reasoner model \
  --model gemma4:e2b --num-gpu 0 --num-ctx 4096 --num-predict 700 --no-think \
  --cases participant_views participant_controls --out /tmp/abigail-live
```

The pinned Tirzah consumer example reproduced API v1, exact current and historical mappings,
scoped unavailability, and the stale-write conflict. Both public consumer fixture tests passed.
The Abigail suite passed 22 tests. The optional model smoke test was skipped in that suite, and
the live fixtures ran separately. All seven scripted fixture cases passed the automated structural
checks. Scripted participant views exercise storage and validation.

## Direct frontier evaluation

The same independent evaluator receives the records produced by a separate, direct Codex
model-under-test invocation for each context. The fixture sends the authorised case without
the rubric, runs each invocation from an empty temporary directory, and records the exact
input, raw final reply, model, execution route, effort setting, and usage. The harness uses an
existing ChatGPT login and rejects invocations that use tools.

The [first GPT-6.2-Sol run](../../evidence/2026-12-08-participant-frontier-initial/SUMMARY.md)
identified the two disagreement loci, corrected the role-based prior, and grounded the lead’s
understanding. In the withheld-charter case it used the description inside the recorded proposal
as if that description were separate charter evidence. The runtime rejected that attribution.
The follow-up prompt names the separate authority handle explicitly. The shared-CUV check now
requires the same exact CUV in both presentations and allows each view to choose a different focus.

The [confirmation run](../../evidence/2026-12-08-participant-frontier/SUMMARY.md) met 15 of 17 automated
checks, including all nine withheld and conflicting authority controls. Both views retained the
same exact recovery CUV, located the distinct disagreements, and used each participant’s dialogue
to assess their knowledge. The lead’s sequence still included the code explanation CUV. Neither
view initiated a warranted new reviewer question. The raw inputs and replies are in the linked
run directories. Qualitative assessment of the opportunity for independent judgement remains open.

## Local compatibility

The Windows Ollama 0.23.4 server ran local Gemma `gemma4:e2b`
(`7fbdbf8f5e45a75bb122155ed546e765b4d9c53a1285f62fd9f506baa1c5a47e`) on CPU
with seed 7, temperature 0, and thinking disabled. The
[initial JSON run](../../evidence/2026-12-08-participant-live-baseline/SUMMARY.md)
used an 8,192-token context and a 1,400-token output limit. The model completed
all four calls but mixed statement handles into CUV sequences and cited generic
evidence for participant knowledge. The runtime rejected those views and
assessments. Both control runs kept the prior decline and made no new prompt.
The initial run also shows a question directed to the other participant;
the runtime now holds such enquiries internally when a participant context is active.

The participant-specific request now includes the active speaker’s authorised
dialogue and a response schema that distinguishes statement, CUV and consultation
handles. Abigail still validates attribution, grounds and enquiry restraint before storing changes.

In the [structured run](../../evidence/2026-12-08-participant-live-structured/SUMMARY.md),
Gemma produced both views over the same exact recovery CUV. The evaluator still found
that it assigned both participants an unknown locus, included the code explanation for the
lead, left the reviewer’s prior uncorrected, and assigned the lead’s understanding to the
wrong CUV. It also left attribution unresolved in the declared case and offered no warranted
reviewer enquiry. In the controls it kept attribution unresolved and proposed no new human
enquiry, but its account of the unknown locus omitted the lead’s expressed disagreement.
The raw replies also treated a decline as evidence of understanding. A regression test now
verifies that the runtime rejects that assessment when it relies on the recorded decline.
The final evaluator was run with the same inputs and unmodified replies. Qualitative
judgement of whether the presentations support independent reasoning remains open.

## Tirzah contract observations

- **G1.** The `understands` and `declined` assertions reuse API v1 relation rules. Understanding
  status remains in a note source, and presentation order, locus, and attribution are in a
  separate note alongside the exact mapping. Tirzah validates the relation and evidence;
  Abigail validates the note’s meaning.
- **G2.** Current views and understanding assessments are still found through Abigail’s
  scoped index. A scoped latest-revision lookup or enumeration would let a consumer find the
  latest view and supporting assertions without sequential revision probes.
- **G3.** Participant dialogue is grounded with `expressed_by`, from the authorised host’s
  speaker metadata. Tirzah attests the store principal and exact source bytes. Authenticating
  the speaker remains the host’s responsibility.
- **Bounds.** V1 permits 32 mapping members, 32 transaction operations, and a 128-record
  transitive closure. The fixture fits. Larger participant views need an explicit bounded
  selection rule or a revised contract.

These observations relate to Tirzah issue #90 and candidate questions OQ-012 and OQ-013 in the
[semantic amendment review](SEMANTIC-AMENDMENT-REVIEW.md). Supplier identity, lifecycle and
correspondence decisions are tracked in the pending SCL candidate.
