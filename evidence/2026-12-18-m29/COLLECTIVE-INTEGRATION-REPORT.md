# Abigail M2.9 collective integration report

18 December 2026. Local development trial as cello on WSL. All cognitive inputs were synthetic.

## Result

A fresh Claude Code session asked whether Juniper could leave the depot. Its earlier memory
linked readiness to Bay C. Quiet work connected that inference to a report about the bay,
distinguished weighing from release and identified a missing signature. After a correction,
another session checked whether the sheet actually belonged to Juniper. After a contrary
report, a third session kept Ana's and Ben's accounts separate and requested the original log.

These results show a useful change in the questions and evidence available to a later
session. They do not establish general reasoning reliability or authority to release a shipment.

## Isolation and compatibility

The detached worktree starts at Abigail M2.8 `22300211b432f09a9ece8620f4b4e10415b31818`.
Main at `23cce179853ef7001d084230fb5bfd0781b33080` lacks that runtime. Its installation
guide and exploratory consonance direction are carried forward. The [compatibility record](compatibility.json)
contains exact source hashes, test outputs, five clean runtime revisions and both independent Ed
pin sets. The [SCL receipt](scl-review.json) records the distinct supplier proposal revisions.
No supplier implementation change or fork was necessary.

| Trial | Source | Result |
| --- | --- | --- |
| Abigail M2.8 | Exact base archive, Python 3.12.3 | 50 passed, one optional local Ollama test skipped |
| Abigail M2.9 | Same supplier pins and test environment | 73 passed, same skip |
| Ed before and after | Two runs on an archive of `2d260b5d6271f2d7303fa5e3ccd9ce372b40f89c` | 259 passed each |
| Ed independent advance | Archive of `758ad3ee204da5df63bf052879124c44c2446093` with updated Tirzah | 260 passed |
| Ed follow-up | Archive of `b944939f9bcb4baf2e0af45c8f8507efe85f1c9b` with the same updated pins | 264 passed |

Ed development continued independently during the trial. Its Tirzah pin advanced from
`fbbc067e24b730d49b8e1e6fe5d8b5ccdb5578db` to `336521552b0f3c1a1d84f77cac415227b399f04b`.
An extra run on the later archive with the original Tirzah also passed 260 tests.
Ed ran under an isolated home with archived supplier sources, local test fixtures and a separate
virtual environment. Ed's Keturah requirement is a version floor. The test used the entry-point
discovery revision in the receipt. Initial environment probes lacked pymongo and then PyYAML.
The isolated environment supplied both and the optional Qt suite. A Starlette/httpx deprecation
warning remains. No Ed working files, branches, pins, knowledge instances or operational databases
were written by this work.

## Implementation

- Retention creates a Tirzah work item in the source transaction for concept intake, a changed
  record, new grounds or relationships, inference, learning, question, dissonance or reopening.
  A standalone initial observation remains available as evidence. Unchanged repetition creates
  no job. Existing M2.8 records participate when connected to new work. There is no bulk backfill.
- The worker traverses incoming and outgoing grounds and typed links, following stable keys and
  marking references to older revisions. It supplies up to eight current records, the prior
  trigger wording where applicable and up to two prior readings. Historical interpretations
  stay attributable to their exact work revisions. A partial neighbourhood is marked explicitly.
- A local lock limits execution to one worker per mind. Active turns, recent activity, pause,
  retention settings, elapsed time and stop signals govern execution. The provider call runs
  outside the publication lock in a temporary directory with a structured output schema.
  Claude uses safe mode, no built-in tools, strict MCP configuration and a finite CLI budget.
  The optional Codex route uses ephemeral read-only execution with user config, shell, apps,
  web search, plugins and hooks disabled. It has job and time limits and no dollar cap.
  Provider selection is explicit. A rate-limit failure never authorises a fallback.
- Abigail checks verbatim citations for every input and requires alternatives for explicit
  conflicts, dissonance or a meaning shift. These checks establish textual support only.
  Publication rechecks the store version, authority and current sources. Claim, completion and
  recall pointers share a transaction. A crash before publication leaves work pending. A retry
  can repeat a provider call. Invalid results and unavailable routes have an inspectable failed
  revision and explicit retry. A superseded trigger records its successor.
- Fresh hooks can supply two current provisional readings alongside ordinary recall. A new
  linked challenge suppresses the earlier reading before reconsideration. Changed inputs and
  loss of access also suppress it. No-change results stay in history. Quiet decisions do not
  rewrite participant statements, create self-triggering facts or promote governing commitments.

## Live evaluations

The [executable case](../../scripts/evaluate-m29.py) seeds the reports and one inference via
retention in a disposable mind. The inference depends on the report through grounds alone.
The model receives no rubric. Each answer uses a fresh process. These are tests of development
and transfer from supplied evidence. Acquisition itself was scripted.

| Case | Observed result |
| --- | --- |
| Before reflection | The [hook comparison](hook-comparison.json) supplied only the Juniper inference. The answer asked for protocol and log contents without inventing the signature rule. |
| Refinement | The native session explained that CLEAR meant weighed and one signature was missing, conditional on Juniper using Bay C. It exceeded the requested length by a small margin. |
| Meaning shift | The quiet result contrasted both senses. The native answer used Ana's revised sense and questioned sheet identity. It omitted the earlier definition in the answer, a partial match to the rubric. |
| Dissonance | The native answer attributed the duplicate claim to Ben and the CLEAR report to Ana. It asked for distinct signatures, sheet identity and applicability. Dispatch remains a human decision. |
| Unrelated control | The separate hook comparison supplied no Juniper memory for Larch and the model withheld an answer. The native Larch call timed out at 90 seconds. Its earlier baseline answer was lost when that process exited. Two native baseline retries timed out. The script now prints the baseline before starting later calls. |

[Native results](native-results.json) show Claude Code 2.1.348 with `claude-opus-5-5` and all
three lifecycle events for each successful transfer. The three quiet calls reported about
USD 0.113 in total, excluding answers and other attempts. The pre/post comparison used fresh
model calls with explicit hook output. The native runs passed only the question to the host,
which invoked its installed hooks. The two routes have different controls.

The first free-form trial rejected two responses. A diagnostic reproduction returned fenced
JSON with invented citation labels. The structured rerun bound citations to supplied keys.
An early answer overclaimed that the sheet belonged to Juniper. The revised guidance calls
out subject identity. The later native answer explicitly checked that assumption.
The [offline replay](final-replay.json) validated all three recorded decisions after adding
dependency invalidation and exercised fresh CLI hooks for all five conditions. It contains no
additional model judgements. Further Claude control probes returned HTTP 429 for both prompts.
The Claude native comparison remains incomplete.

## Codex continuation

The [live Codex comparison](codex-comparison.json) requested GPT-6.3-Astra through Codex
0.174.0 for three new quiet decisions and five separate answers. Each answer process received
the CLI hook context for its turn. The baseline knew about the Bay C dependency. It had no
signature count. The three validated results were refinement, meaning shift and dissonance in
order. Later answers identified the missing signature, the revised protocol and the disputed
second entry. The unrelated control withheld a shipment status.

The [native Codex comparison](codex-native.json) measured transfer separately. Early untrusted
project probes produced answers without hooks and were excluded. A disposable project and
isolated Codex profile scoped trust to the reviewed fixture and its three generated hooks.
The profile used the same local account. Its temporary authentication link was removed.
The model received only the user question on stdin. All five distinct ephemeral sessions recorded
SessionStart, UserPromptSubmit and Stop. Each quiet step replayed one actual Claude decision
from the earlier trial against matching source revisions through the current publication checks.
All five answers were live. This measured transfer across providers without repeating the quiet calls.

Both native Codex controls met their rubric. The pre-reflection answer withheld dispatch,
although it described the dependency more confidently than warranted. The first transfer named
the one missing signature. The correction used the new definition and attributed it to Ana,
but omitted the old meaning in the answer. This remains a partial result under the original rubric.
The challenge preserved Ben's account and asked for the original log. Larch remained unverified
without any Juniper details. These single runs do not estimate error rates.

## Historical meaning follow-up

The first native comparison omitted the older definition from the correction answer.
The hook supplied historical references, leaving the older wording to the model's summary.
The revised hook retrieves the earlier and current statements, quotes, attribution, applicability
and hashes from the exact revisions. It checks the domain and reader access and requires a
meaning-shift decision on a current input. One subsequent reconsideration can still explain
that shift. Refinement alone does not trigger this presentation.

The [repeat comparison](codex-history.json) used the same three recorded Opus decisions,
user questions and original rubric. The baseline withheld dispatch. The first transfer
identified the missing signature. On correction, Codex attributed both the earlier weighing
meaning and the later two-signature meaning to Ana. The challenge response kept both senses,
identified Ben's duplicate claim, qualified applicability and requested the original log.
The unrelated Larch response contained no Juniper details. All five completed responses met
the rubric in this run. One initial challenge attempt exited without a Stop event. The successful
retry and control used the same persisted mind without another reflection call. The earlier
partial results and the Claude rate limit remain part of the record.

## Governance and supplier follow-up

The reviewed SCL implementation at `582330474192f9e8fc53a819bc0105fd175cc2cb` matches the
tooling in `fa63acd021f1f3aba673775b726a42e20078c318`. SCL preview and intent coverage
succeeded for all six M2.8 proposals. Abigail alone needed changed requirements and model
language. SCL updated the pending proposal against its exact base and prior digest, then
validated and previewed candidate `f7875795e7c6ed00a51a17713d62d1b78a97d05410493406ef0cfab671e5eac9`
with zero findings and nine intents. Approval remains unverified. Canonical records were unchanged.

The owner directions for one mind, optional attribution, qualitative pertinence and retention
remain in force. Contextual consonance remains exploratory. Coherence-factor admission, ownership
of meaning and correspondence, and longer-term scheduling remain open. No owner approval,
Substrate repair, pin migration or shared architecture decision was made.

| Product | Capability to compare later with independent Ed evidence |
| --- | --- |
| Tirzah | Efficient reverse dependency enumeration, exact revisions, affected-work pagination and access checks across storage backends |
| Mahalath | Occurrence-level contextual senses, competing readings, refinement and changes of meaning |
| Milcah | Independent scrutiny of applicability, undermined warrants and contrary grounds |
| Deborah | Capacity, deferral and reopening across resumable investigations |
| Keturah | Host activity signals and disclosure of precise read and publication permissions |
| SCL | Independent candidate review, compatibility evidence and explicit approval boundaries |

These are future comparison topics. No supplier synthesis or dependency realignment was performed.

## Reproduction and limits

Follow the [quickstart](../../docs/m26-quickstart.md#optional-m29-quiet-work). From this checkout
set `PYTHONPATH=src`, `ABIGAIL_TIRZAH_ROOT` and `ABIGAIL_M2_{TIRZAH,KETURAH,MAHALATH,MILCAH,DEBORAH}_ROOT`
to the corresponding pinned paths. Run `python -m pytest -q -rs`. To repeat the synthetic trials
with an authorised provider, use `python scripts/evaluate-m29.py --live` and
`python scripts/evaluate-m29.py --live --native` for Claude. Use
`python scripts/evaluate-m29.py --live --codex-model gpt-6.3-astra` for the Codex hook comparison.
Each of these trials requests three quiet jobs and five answers.
To replay the recorded Claude decisions with five native Codex answers, use
`python scripts/evaluate-m29.py --prepare-replay /path/to/new-fixture`. This creates a fresh
project and local hooks without a model call. With the same environment, review the generated
hooks in Codex in the fixture's `project` directory and leave the session before entering a prompt.
Then run `python scripts/evaluate-m29.py --live --codex-replay /path/to/new-fixture`.
Use a dedicated test profile and an unused fixture mind. Supply an absolute `PYTHONPATH` to the
checkout's `src` directory or use its editable install so the hooks work from the new project.
The replay checks the configured commands, source references and recorded lifecycle events.
Tests use temporary data. No recurring service was installed.

The JSON implementation scans retained metadata in pages for each job. Model disclosure is
bounded, but large-mind scan latency and memory use remain unmeasured. Neighbourhoods beyond
the cap may omit relevant material. The host uses a 30-minute turn expiry, so long turns or
missed lifecycle events can distort quiet detection. The trial covers local POSIX locking
on WSL. Native Windows, Kiro, MongoDB, multi-machine scheduling and long-duration autonomous
reliability remain unverified.
