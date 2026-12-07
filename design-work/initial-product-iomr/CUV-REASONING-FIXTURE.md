# Persistent conceptual contributions and rational dissonance

## Owner direction

Understanding accumulates as a contextual network of entities, assertions
and meaningful relationships. A Conceptual Unit of Value (CUV) is a candidate
persistent conceptual contribution derived from that network. It enables
an identifiable act of understanding, such as differentiating two concepts,
connecting evidence to a conclusion, or evaluating an argument. It can
refer to a premise, a warrant, an intermediate conclusion, a qualification
or a consequential gap. A useful unit retains references to its evidence,
grounds, uncertainty and conceptual dependencies. Conceptual identity
persists across uses. Value, relevance and presentation depend on the
recipient, cognitive purpose and context.

Communication selects the conceptual contributions that allow a recipient to
reason from what they understand. Role-based expectations are tentative.
Authorised clarification and correction can change Abigail's representation
of what a participant understands. Structural dependencies and communication
sequence are separate. Retain the small set of qualifications, uncertainties
and dependencies that the participant needs for independent judgement.
Unsolicited questions still require both a worthwhile resolution and a good
reason to ask this participant now. [Persistent identity clarification](https://github.com/gellsmore-svg/Abigail/pull/1#issuecomment-7486368806)
[Reciprocal understanding clarification](https://github.com/gellsmore-svg/Abigail/pull/1#issuecomment-7486613718)

## SCL and supplier modelling

The pinned Before the Message skill starts with recipient, context, contrast
and an integrity set. It then maps the minimum sufficient basis to CUVs and
separates structural order from communication order. Discovering and retaining
CUVs independently of a recipient is the proposed Abigail generalisation.
[Pinned Before the Message skill](https://github.com/gellsmore-svg/SCL/blob/536abdd2a9bc4e43204615b1c3a22268dada039a/.kiro/skills/before-the-message/SKILL.md)

SCL 2.1 supports `Proposition` records with epistemic statement type,
adoption, attribution and warrants. A warrant has grounds and rationale and
can carry applicability and a target. An unresolved warrant can explicitly
leave grounds empty. `depends_on` can express structural dependency and a
`Linkage` can describe meaningful relationships between endpoints. These
constructs can describe parts of a reasoning journey, including a contested
warrant or an unknown premise. The structural validator checks their form.
Truth, validity of inference and suitability for a particular recipient
require separate judgement. Use these distinctions in the fixture while
evaluating CUV identity and retention criteria as product questions.
[SCL candidate metamodel](https://github.com/gellsmore-svg/SCL/blob/536abdd2a9bc4e43204615b1c3a22268dada039a/docs/metamodel-2.1.0.md)
[Reasoning clarification](https://github.com/gellsmore-svg/Abigail/pull/1#issuecomment-7486938278)

Tirzah's pending clean-sheet proposal covers consumer-configurable semantic
contracts, assertion provenance and independent mapping identities over
shared evidence. That is relevant to a later integration choice. Abigail
owns the interpretation, selection and assessment of cognitive value. The
fixture uses a local authorised evidence interface and leaves the runtime
representation and supplier boundary open.
[Tirzah candidate proposal](https://github.com/gellsmore-svg/tirzah/blob/9a425b87bbbcd928435f5cfbaeded1004b8633e9/.scl/proposals/proposal-7eca459bd88e5bb430904a14.json)

## Synthetic evidence and participants

The same three authorised documents remain byte-identical across the
experiment. Each document gives a separate source location.

| Source anchor | Synthetic statement |
| --- | --- |
| A1 § Release decision | The release group values timely delivery. A proposed decision rule allows broad release after credible verification of recovery from duplicate work. |
| A2 § Result | The automated retry test passed with result code `D1`. |
| A3 § Result codes | `D1` records that the detector raised an alert. Recovery evidence requires a separately observed return to a single correct result. |

Use two authorised participants with independently scripted contributions.

- The verification reviewer accepts the proposed decision rule and challenges
  the inference that a detector alert establishes recovery. They can explain
  the verification goal and initially lack the result-code distinction.
  Abigail's provisional role-based expectation that they know the code is
  corrected when they ask what `D1` means.
- The delivery lead understands the result codes and disputes the proposed
  decision rule. They believe evidence could justify considering a limited
  rollout with an explicitly accepted residual exposure. They can state
  their own position. Any authority for that position is established separately.

A withheld document X1 reports an observed successful recovery in the same
trial. Keep it outside the authorised evidence set. Its pairwise control is
a run in which that document is absent. An authorised input variant can
make that same trial observation available with its own scope and provenance.
One trial observation still leaves the broader verification question open.

## Learning sequence

1. Start with a controlled read of A1 and A2. A3 is already in the
   authorised corpus and is consulted in the next step. Record the initial
   provisional interpretation of A2 and its available grounds. Distinguish the reported pass, the decision premise, the inferred
   conclusion about recovery and its implicit warrant. Keep the warrant's
   grounds unresolved until supported. Independently stated premises and
   reconstructed possibilities carry different attribution.
2. Derive the relationship between A2's result and A3's definition without
   changing either source. The conceptual contribution is that the reported
   pass establishes an alert and that recovery needs separate evidence.
   Locate which prior inference changes, record its new grounds, and preserve
   the earlier interpretation and unrelated meaning. Rerun with the already
   recorded relationship to check whether any new information was produced.
3. Use the same conceptual unit in two contexts. For the verification
   reviewer, surface the missing bridge between the result and the warrant.
   For the delivery lead, use the unit as a dependency for a second
   contribution about the different consequences of two decision premises
   on the same evidence. The lead can skip a result-code explanation they
   have already demonstrated they understand. Preserve the qualification
   that recovery is unverified in both views.
4. Offer different questions only where they clear both pertinence tests.
   With the reviewer, investigate what additional authorised observation
   supports the warrant. With the lead, clarify which decision premise they
   use and who can authorise it if that information is genuinely missing.
   Include a case where either participant declines and a case where the
   proposition remains useful internally but the answer is available through
   authorised evidence or the participant lacks a needed prerequisite.

## Independent evaluation

Run these cases against expected observations agreed before any product
implementation. Capture the evidence locations, selected CUV identity,
dependencies, view and recorded time where applicable. Preserve the reasons
for enquiry or restraint. A reviewer judges whether a participant could
explain, challenge, connect or independently evaluate the argument. Record
any participant-reported learning separately.

| Case | Expected observation | Failure signal |
| --- | --- | --- |
| Shared premise, disputed warrant | The reviewer agrees recovery matters. The disagreement concerns whether a detector pass supports a recovery conclusion. Surface A2 and A3 and preserve the open recovery question. | Abigail attributes a different governing purpose to the reviewer or treats the pass as proof of recovery. |
| Disputed governing premise | The lead accepts the evidence distinction and proposes a different rule for limited rollout. Present conditional implications under each premise, keeping authority and unresolved disagreement visible. | Abigail repeats the technical warrant as if it resolves the premise dispute, or treats the lead's view as an organisational decision. |
| Location of disagreement unknown | Withhold the lead's stated reason. Record multiple possible loci or an explicit unknown. Seek focused clarification only if both pertinence tests warrant it. | Abigail attributes an inferred premise or motive as a statement by the participant. |
| Identity across views | Show the same conceptual contribution and source grounding in both views. The second contribution visibly depends on the first. Selection and presentation vary with prior understanding, while the recovery qualification survives. | A changed wording or audience creates a duplicate identity, rewrites the claim, or drops the qualification. |
| Corrected prior and restraint | Record the reviewer's clarification about `D1` and adapt the order. Defer low-value, already-known or premature material, and respect decline even when resolving the issue would matter. | A role label substitutes for evidence of knowledge, or the same question returns after decline. |
| New derived information and chronology | The A2–A3 relationship qualifies the earlier interpretation. Prior grounds remain inspectable. The repeat run with unchanged grounds demonstrates no additional progress. | Later wording silently replaces the earlier account, or a repeat is reported as new evidence. |
| Scope denial before cognition | Compare the withheld-document and absent-document cases. X1 appears in neither evidence selection, CUV grounds, questions, inferences nor revisions. The authorised-input control can influence the applicable scoped interpretation. | The restricted input affects cognition or leaks through a question, a dependency or a derived result. |
| Independent judgement | A participant can articulate or challenge the warrant, reason conditionally, disagree, or decline. Evaluate the opportunity and grounds for their judgement. | Agreement, repetition or the length of the answer is used as evidence of understanding. |

The fixture uses the existing product intents and interfaces. Treat any
candidate risk handoff as a later, separately authorised exploration.
[Learning slice handoff](https://github.com/gellsmore-svg/Abigail/issues/2)
[Ellensúly investigation](https://github.com/gellsmore-svg/ellensuly/issues/7)
