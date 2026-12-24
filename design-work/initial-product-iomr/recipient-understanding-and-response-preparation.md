# Understanding the recipient and preparing a response

21 December 2026. Graham raised this as an exploratory direction for Abigail while discussing repetition and reader load in CBO. He asked how Abigail could understand what a person wants to know and what they likely already understand. His example was preparing a short, prioritised list of points before a conversation and thinking about how to phrase them. The design question is how to gain that benefit at conversational speed.

## What Abigail needs to understand

For a given recipient, topic and purpose, distinguish three things:

- **What they want from this exchange.** Identify the question, decision or action they are pursuing, what they want covered, and anything they have asked to defer or omit. Give the latest request precedence when the scope changes.
- **What they likely know already.** Distinguish demonstrated understanding, something the person says they know, something Abigail has previously explained, and an inference with weaker grounds. Knowing a term may still leave the particular distinction needed for this answer unclear.
- **What the response needs to add.** Identify the few points that serve the current purpose. Where a prerequisite matters, choose whether to rely on it, cue it briefly or explain the part now needed. Preserve consequential evidence, qualifications and disagreements even when the answer is brief.

Treat each judgement as applicable to a particular person or role, topic and purpose, with grounds where available. Keep local requests such as “just the conclusion for this meeting” local. Earlier statements or demonstrated understanding can support later judgements within their scope. Silence, exposure and acquiescence each provide limited evidence of understanding. An unknown recipient can still be served from the current exchange and its stated role. This fits Abigail's [one-mind direction](OWNER-DIRECTION-20261210.md) and existing [native turn and recall path](../../docs/m26-quickstart.md).

## How to prepare without slowing ordinary turns

1. **Prepare when it pays.** At a meaningful topic transition, when resuming substantive work, or when asked to prepare for a conversation, Abigail can assemble a compact brief using pertinent context already available. Include the intended outcome, a short ordered list of things to say or ask, what can be taken as shared, and any wording worth choosing carefully. Treat the brief as revisable when the recipient changes direction.
2. **Use the ordinary turn to adjust and answer.** Start from the current request and the visible exchange. Reuse the prepared context if it still applies. Retrieve a bounded set of relevant Tirzah records when a gap warrants it. Form the short response plan in the ordinary model call. If recall is unavailable, proceed from the visible exchange with a proportionate assumption or ask one focused question when the missing fact would materially change the answer.
3. **Rehearse selectively.** For a consequential, difficult or explicitly requested conversation, try an opening or check how someone could reasonably misread a crucial point. Retain a separate rehearsal step only if the benefit warrants the added time and model cost. Use the same judgement for any deeper retrieval.
4. **Learn from the exchange.** Within Abigail's existing retention scope, keep pertinent corrections, demonstrated understanding and durable preferences where the evidence warrants it. Refresh any affected prepared context after a correction or change of intent. Use existing records and retrieval first and test whether a reusable turn brief is enough.

Before the Message contributes the recipient and wording judgement. Narrative Arc contributes the ordering of points and the progression across turns or through a substantial explanation. The CBO work supplies the distinction between teaching, cueing and developing an idea. Abigail can apply that distinction to a few relevant details in a conversation.

## Check shared understanding through conversation

When a previously discussed idea is likely to be familiar and the conversation naturally invites the person to use it, Abigail can proceed without repeating the explanation. This leaves room for the next turn to show whether the person can use the exact distinction relevant here. Their use of it is evidence about this exchange and purpose. A question, misapplication or explicit correction can reveal which part needs to be revisited. A silent or ambiguous response leaves the judgement open.

If the person hits a gap, give a short, neutral reminder of the relevant earlier point and return to the question they were pursuing. When the next step depends on the distinction and the evidence is ambiguous, one focused question about how it applies can help. Serve the immediate request directly when a probe would add needless friction. Supply the prerequisite up front when the person needs it to act or assess a consequential answer. Treat any change in the estimate of their understanding as scoped to the evidence and the topic.

## Proposed product IOMR

| Element | Candidate wording |
| --- | --- |
| Intent | Answer what the recipient is trying to understand or decide, with the least explanation they need to follow and assess it. |
| Outcome | In representative interactions, Abigail addresses the current request promptly, prioritises the points that add value, and supplies the context the recipient needs to use the answer. Corrections and changes of scope are reflected in the next applicable reply. When the conversation reveals a gap in shared understanding, Abigail restores the relevant context and returns to the person's purpose. |
| Process | Read the current intent, select pertinent evidence about the recipient's understanding and preferences, prepare a short ordered response when useful, answer, and use subsequent turns to refine the estimate of shared understanding and restore context where needed. |
| Requirements | Ground recipient judgements in attributable evidence where available. Distinguish demonstrated understanding from prior exposure and temporary preferences from durable ones. Keep routine preparation bounded within the normal turn. Preserve essential reasoning and qualifications and measure any additional retrieval or rehearsal cost. |

## First evaluation

Use an existing native host and compare the current behaviour with a small variant that supplies a prepared brief from existing memory. Start with the same model, cases and visible prompts. Include a known and an unknown recipient, two recipients with different knowledge of the same topic, a user correcting an assumption, a return in a fresh session, and an explicit change from a short answer to a detailed explanation. Include a case in which omitting a qualification would materially distort a concise answer.

Give the same opening to two recipients who previously encountered the distinction. In the next turn, one applies it correctly and the other shows a specific misunderstanding. Check that Abigail continues with the first and gives the second a targeted reminder before resuming. Include an ambiguous reply and a case that needs the prerequisite up front. Check whether any question asked improves the answer enough to warrant the extra turn.

Record whether each answer addresses the intended question early, repeats settled material, misses a needed prerequisite, preserves qualifications, or asks a question the context already answers. Measure time to first useful content and end-to-end latency, context and generation tokens, recall calls and extra model calls. Compare ordinary turns, turns that reuse prepared context and turns that benefit from deeper preparation. Use the results to decide how much of this belongs in Abigail's turn handling and when a separate rehearsal step is worthwhile.
