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
- A corrected document keeps its earlier text. Claims that used it are marked pending. Claims on other documents stay active. A position records the claim revision and the source revision of each ground. When one of those grounds is pending, the current answer says the position awaits reconsideration and does not present the stale ground as evidence. `rq-answer --revision N` reads that earlier position and labels each ground with its standing. Publication rechecks the revisions, so a correction that arrives during interpretation cannot leave the stale result current.
- A corroborating claim is pinned with its claim revision, document revision, fingerprint and role. Correcting that corroborating source puts the dependent position into awaiting reconsideration even when the other grounds stay active. A historical read shows those pinned grounds and their present standing. A historical read of a position that names a corroborating claim without a revision pin says that the pin is absent. A pending or superseded corroborating claim is refused at publication. A later position pins the exact revisions of the newly valid grounds.
- The label of an articulation is a phrase from the question that also occurs in the position. It is not a fixed phrase from one topic.
- A link found in a fetched page is a citation. It becomes a common evidential origin only when the text says it copies or restates that one source. The mapping stores its attribution and grounds. A supplied fixture origin is labelled `supplied-fixture`. Insufficient evidence leaves independence unresolved.
- The Grok adapter accepts the object directly or under `structured_output`, `result`, `output` or `text`, including a JSON string in those fields. It validates the object against the schema for that call, including the role vocabulary for an interpretation. Output that fails the schema creates no claim.
- A non-search model call allows no tools. It may use two turns so one rejected tool attempt can still return the object. Search is the only call that may use web search.
- `rq-synthesize` reads the stored claims and may publish, ask, or stop. It does not search or fetch. The limit is one call, plus at most one further call after a recoverable failure. A call that returns no operation is not described as a refused operation. A validation failure is described as a refused operation.
- A named-document position cites one current supports claim on that document. A contextual limit is distinct from an objection. A claim beyond the document needs another document with a different established origin. Two renderings are not independent, and an unresolved origin stays unresolved. A supplied fixture origin stays labelled supplied and is not that established origin.
- An answer presents an undermines claim as the objection and a context claim as context. When no claim has the role undermines, the objection is empty. A stored position that used the objection slot for a context claim is presented by that recorded role.
- A stop or a question stores its public reason with the work revision and the reopening condition. A provider failure, an interruption and an exhausted budget store a separate public reason and omit provider diagnostics. `rq-answer` and `rq-inspect` return that stored reason after a restart. `rq-reconsider` records that a cited ground is pending and does not call a model or restore that ground.
- Source text does not grant permission, start an action, or replace the operating checks.

## Residual risk

These checks do not decide whether a passage is true or whether the evidence is sufficient. A misleading public page can still influence the model's reading of an excerpt. That reading is kept as a provisional, attributed position. It confers no authority to act.

Live calls use the limits in `evidence/2026-12-19-m34/scenarios.json`. An unavailable provider or an exhausted budget leaves the job and the evidence already stored so the same job can be resumed. `scripts/replay-m34.py` repeats the cycle without a live search or a live model call.
