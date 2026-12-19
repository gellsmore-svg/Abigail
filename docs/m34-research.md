# M3.4 question-led research

One research job is explicit. `research_work.run` is the path a later scheduler could call. This tranche does not start a recurring job, and it does not call Dot or Kiro.

The brief is stored before any search or fetch. It records the question, purpose, scope, current reading, the live alternative, the evidence that would distinguish them, the source kinds, the budget and the stopping conditions. Search results are discovery candidates. A passage becomes a claim only after a fetch and an exact excerpt located in the fetched text.

## Enforced boundary

- The search adapter receives the public query and nothing else. The fetch adapter receives the public URL and nothing else. Private notebook text and credentials are refused before either call.
- Retrieval is read-only HTTPS. Each redirect is resolved again. Loopback, private, link-local and other non-public addresses are refused, including addresses returned alongside a public one.
- Response size, content type, redirect count and timeout use the precommitted limits. PDF bytes may be stored as an untrusted fingerprint. They are not interpreted and cannot become a claim.
- The component that reads fetched text receives the question, URL, passage and fingerprint. It has no shell, no signed-in browser, no private store and no publication handle. A candidate with any extra field is refused. Refused text stays untrusted data.
- Publisher, document, passage and claim are separate records. Documents that copy one earlier URL share that origin, so several publications of one report count once.
- Assessments use subject competence, proximity, methodological transparency, currency and correction history. Each stores scope, grounds, assessor, revision and uncertainty. Unknown stays unknown. The dimensions can order retrieval. They are not added into a score. Agreement with the current position is not a ground.
- Permission to fetch, relevance to the question, and evidential weight are separate. Weight is the role on one claim: supports, undermines or context. Context is not sent to Milcah.
- A corrected document keeps its earlier text. Claims that used it are marked pending. Claims on other documents stay active. The previous position remains readable. A changed source is recorded separately from a changed interpretation.
- Source text does not grant permission, start an action, or replace the operating checks.

## Residual risk

These checks do not decide whether a passage is true or whether the evidence is sufficient. A misleading public page can still influence the model's reading of an excerpt. That reading is kept as a provisional, attributed position. It confers no authority to act.

Live calls use the limits in `evidence/2026-12-19-m34/scenarios.json`. An unavailable provider or an exhausted budget leaves the job and the evidence already stored so the same job can be resumed. `scripts/replay-m34.py` repeats the cycle without a live search or a live model call.
