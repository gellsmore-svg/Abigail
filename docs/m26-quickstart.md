# Operator reference

Most people need only [installation](../INSTALL.md) and [everyday use](everyday.md). This page covers the lower-level commands
and optional work that a person starts by hand. Its sections name the milestone and tool versions that each was tested with.
[`suppliers.json`](../src/abigail/data/suppliers.json) holds the current supplier revisions.

## Optional M3.3 cognitive IOMR

Use a disposable mind with one authorised retention domain. The trusted operator controls
the local stores, grants and supplier checkouts. Protect these directories and their backups.
Never use an Ed project or a production mind for these exercises. Use the M3.2 supplier
bootstrap below and export the absolute pinned checkout paths in the same shell.

```bash
export PYTHONPATH="$PWD/src"
export ABIGAIL_M2_TIRZAH_ROOT="$trial/suppliers/tirzah"
export ABIGAIL_M2_KETURAH_ROOT="$trial/suppliers/keturah"
export ABIGAIL_M2_MAHALATH_ROOT="$trial/suppliers/mahalath"
export ABIGAIL_M2_MILCAH_ROOT="$trial/suppliers/milcah"
export ABIGAIL_M2_DEBORAH_ROOT="$trial/suppliers/deborah"
export ABIGAIL_TIRZAH_ROOT="$ABIGAIL_M2_TIRZAH_ROOT"
python scripts/replay-m33.py
python -m pytest -q tests/test_intent.py
```

Replay uses only synthetic reports and captured decisions. For read-only canonical
correspondence and its regression test, additionally export `ABIGAIL_M2_SCL_ROOT` pointing
at the SCL checkout that `scripts/bootstrap-m2.py --tools` fetches.

Review the retained statements, attributions, keys and exact revisions using
`abigail --mind "$mind" retained`. Set the shell variables below from this review.
One grant covers the selected complete statements and their attributions for one purpose
and provider. Tag their provenance using declaration, observation, report, method,
organisation, product, constraint, comparison, request, clarification or inference.
The tags describe the input, without deciding whether its contents are true.

```bash
purpose='Understand the reported aims and unresolved constraints'
abigail --mind "$mind" ci-grant --revision 0 --purpose "$purpose" --provider codex \
  --input "$first" "$first_revision" declaration --input "$second" "$second_revision" organisation
abigail --mind "$mind" ci-inspect
abigail --mind "$mind" ci-inspect s1
abigail --mind "$mind" ci-stage --mode hybrid --trigger s1 --question 'What aims conflict and what would distinguish them?'
```

Use the returned work ID for `job`. Only `ci-run` and `ci-ask` below invoke a model.
They spend provider capacity and disclose authorised data, including questions, selected
meanings and public decisions. Run only when authorised. The Claude alternative requires
its own mind granted to `claude` and uses `--provider claude --model opus`.

```bash
abigail --mind "$mind" ci-run "$job" --provider codex --model gpt-6.3-astra --seconds 240 --idle 30
abigail --mind "$mind" ci-work "$job"
abigail --mind "$mind" ci-inspect
abigail --mind "$mind" ci-ask --provider codex --model gpt-6.3-astra 'What remains unresolved?'
```

Use `ci-inspect KEY` for a cognitive item, relationship, type, dispute, source handle,
meaning ID, named term or SCL target. For an older item use `ci-inspect KEY --revision 1`.
Use `ci-work JOB --revision N` for a historical work transition. Check the publication
receipt separately from Deborah's completion. Foreground activity or `pause` interrupts
work. After `resume`, explicitly repeat the same run to resume a claim, recover a
checkpoint or finish a pending publication. Each job has three attempts. Staging the
same trigger and question against the same grant is idempotent.

Append an authorised new source with `ci-grant` using the same purpose, provider and
current grant revision. That command still rejects another revision of a source key the
notebook already holds. Give a later cycle its new input handle, for example
`ci-stage --trigger s3 --reopen "$dispute" --question 'Does the clarification narrow the conflict?'`.
Use a pending item as trigger for semantic review. No job runs automatically.

A model assigns each ground one role on one proposition: `supports`, `undermines` or
`context`. `supports` bears for the proposition, including a negative proposition.
`undermines` bears against it. `context` supplies scope and stays on the Abigail item.
Milcah examines only `supports` and `undermines`. The same source may take different
roles on different propositions. Deterministic checks cover identity, revision, span,
attribution, role vocabulary, permission and revision integrity. They do not decide
truth, semantic fit or sufficiency.

When Tirzah supersedes a granted source, `ci-inspect` shows that handle as `superseded`.
Its quote leaves current evidence. Items grounded on it, and disputes or relationships
that depend on those items, are withheld. Items grounded only on sources that remain
current stay inspectable, and `ci-ask` can use them. A job pinned to the superseded
revision cannot publish. `ci-grant` cannot repair the notebook while any non-revoked
source is superseded.

Authorise the current revision explicitly. Set `grant` from `ci-inspect`.

```bash
abigail --mind "$mind" ci-reauthorise s1 --revision "$grant" --from-revision 1 \
  --to-revision 2 --purpose "$purpose" --provider codex
```

Before this command the handle is superseded and an ordinary follow-up omits its quote.
After it, the same handle cites revision 2. `ci-inspect` keeps the previous grant in
`history`. Dependent items are pending reconsideration and are not presented as settled
current understanding. An unrelated item keeps its revision. Stage a new job to
reconsider the affected dispute. The earlier job still cannot publish.

Withdraw one source without closing the notebook:

```bash
abigail --mind "$mind" ci-revoke-source s1 --revision "$grant" --purpose "$purpose" --provider codex
```

Source-grant revocation, notebook revocation and supersession are distinct. A revoked
source is not adopted by a later revision. Reauthorisation is refused when the purpose,
provider, grant revision or source revision does not match, when the named revision is
not current, when the mind is paused, or when that source grant or the notebook has
been revoked.

`ci-revoke` permanently closes application access to this notebook. `ci-ask` and
`ci-run` recheck the grant and source revisions before disclosure, on resume and before
publication. A correction during a provider call prevents that result from becoming
current. `ci-work` shows the checkpoint or the unpublished job. Previously sent data
cannot be retracted from a provider.

For the synthetic quiet example use these commands only where the selected occurrence
and revised scope have been verified. A term references a Mahalath meaning. A role binding
names the aspect of a particular item to which the meaning applies.

```bash
abigail --mind "$mind" ci-define quiet --revision 0 --ground s1 --label quiet \
  --sense 'No audible alerts on night duty' --function property-denoting --function contextual
abigail --mind "$mind" ci-bind "$key" --revision "$revision" --term quiet --term-revision 1 \
  --role applicability --reason 'Bound to this duty only'
abigail --mind "$mind" ci-define quiet --revision 1 --ground s1 --basis s3 --label quiet \
  --sense 'No audible alerts during live takes' --function property-denoting --function contextual
```

Use `ci-rename`, `ci-withdraw`, `ci-split` or `ci-reconcile` with the key, exact
`--revision` and `--reason`. Rename takes `--label`. Split takes `--children FILE`, a
JSON array of two objects with new key, label, sense and grounds (source handles)
covering the parent's evidence. Reconcile takes `--other KEY` and produces an explicit
local relationship. Withdraw that relationship to reverse the reconciliation.

Use `ci-reference HANDLE --project PATH --layer metamodel --identity Intent --model-revision DIGEST`
or select `--layer product` and a canonical record ID. Review the excerpt and authorise
disclosure of the target to this notebook's provider first. The model revision is the
exact SCL revision from `get_context`. A proposal candidate or Git commit cannot substitute.
No command here changes SCL. The [report](../evidence/2026-12-19-m33/COLLECTIVE-INTEGRATION-REPORT.md)
describes the bounded live trials and limitations.

## Optional M3.2 cross-domain integration

Use a separate operator-controlled integration mind for each purpose. The local operator
must be authorised for the source minds and the integration. This is a single-host trust
model. Protect every directory, backup and command log. Anyone with filesystem access to
the stores could read retained history outside the application. Keep the hub out of ordinary
host installation. Do not use an Ed mind or an operational database for trials.

Begin with two separately initialised M3.1 minds with retention enabled and distinct
domain names. Set `left` and `right` to their directories. Inspect each contributor's
`ontology-concepts` and `ontology-concept` output. Choose the current concept ID, revision
and the key of a reviewed ground from each. For an identifiable taxonomy use its current
entity revision and anchor key. Taxonomy sharing covers the complete anchor statement.
Set the supplier variables to the corresponding directories from the pinned bootstrap.

```bash
hub=$(mktemp -d)
purpose='Compare practices for a synthetic methods seminar'
abigail --mind "$hub" init --tirzah-root "$ABIGAIL_M2_TIRZAH_ROOT" --keturah-root "$ABIGAIL_M2_KETURAH_ROOT"
abigail --mind "$hub" retention enable --domain 'Methods seminar'
abigail --mind "$hub" bridge-init --purpose "$purpose" --member "$left" --member "$right"
abigail --mind "$left" bridge-share "$left_id" --revision "$left_revision" --ground "$left_ground" \
  --hub "$hub" --purpose "$purpose" --authority 'Testing contributor' --applicability 'One run' --provider codex
abigail --mind "$right" bridge-share "$right_id" --revision "$right_revision" --ground "$right_ground" \
  --hub "$hub" --purpose "$purpose" --authority 'History contributor' --applicability 'One account' --provider codex
abigail --mind "$hub" bridge-duplicates --provider codex
```

Each source approves disclosure to the hub of its domain, label, kind, selected excerpts,
attribution, authority, applicability and local audit references. The model sees the
descriptive fields and excerpts under opaque handles, the purpose and the hub's public
relationship vocabulary. Review these fields first. Repeat `--ground` for up to four
grounds. Repeat `--provider` only for explicitly authorised routes. A new grant replaces
the old one. A second route requires a separate run and has its own history.

The next block spends provider capacity. Run it only with permission. Discovery uses
one call plus a separate review when links are proposed. A subsequent question makes one
call. For Claude use `--provider claude --model opus` after authorising that route.

```bash
abigail --mind "$hub" bridge-run --provider codex --model gpt-6.3-astra --seconds 240
abigail --mind "$hub" bridge-view --provider codex
abigail --mind "$hub" bridge-ask --provider codex --model gpt-6.3-astra 'What is the limited correspondence?'
```

Use `bridge-view --provider codex --revision 1` for authorised history. A change to
permissions, selected grounds, concept revision or active vocabulary can require a fresh run.
An unavailable source blocks access. To stop sharing, run
`abigail --mind "$left" bridge-revoke "$left_id" --hub "$hub"`. Revocation withholds
dependent text on future reads, including history. It cannot recall material already sent.
Pause a participant to interrupt a run. Use `ontology-contest`, `ontology-withdraw` or
`ontology-restore` with the concept ID, `--revision` and `--reason` at the source.
Restore requires current evidence. Renew the grant explicitly after a revision or split.

For possible duplicates use the two handles from `bridge-duplicates`. Exact label matches
are leads. An operator can also nominate differently named candidates of the same kind.
Use the printed revision for each subsequent decision. Directional outcomes describe the
left candidate relative to the right candidate.

```bash
abigail --mind "$hub" bridge-nominate "$a" "$b" --provider codex --revision 0 \
  --reason 'Same spelling' --dissent 'Different domains'
abigail --mind "$hub" bridge-examine "$a" "$b" --provider codex --revision 1 \
  --outcome 'merge rejected' --reason 'Different senses' --dissent 'Lexical match remains'
abigail --mind "$hub" bridge-hearing "$a" "$b" --provider codex
abigail --mind "$hub" bridge-types
abigail --mind "$hub" bridge-define nearby --revision 0 --definition 'Within one district' \
  --classification spatial --classification contextual
```

An examined `same identity` outcome records a local alias. Reverse it using `bridge-reverse`
with the same arguments as nomination and the current revision. Neither operation updates
source concepts, permissions or Mahalath meanings. Use the current revision to redefine a
type and `bridge-types --name nearby --revision 1` to inspect its earlier definition.

For offline verification export the pinned M2 roots for Tirzah, Keturah and Mahalath
and set `PYTHONPATH=src` in the checkout. Run `python scripts/replay-m32.py` and
`python -m pytest tests/test_bridge.py -q`. For an authorised new synthetic trial use
`python scripts/evaluate-m32.py --live --phase baseline --provider codex --model gpt-6.3-astra`
then repeat with `--phase persistent`. Run the same pair with `--provider claude --model opus`.
Save stdout separately for every attempt.

## Optional M3.1 consolidation

Use the M3.1 checkout and the synthetic setup and supplier roots described below.
The new `--consolidate` option enables conceptual discovery with a separate review.
Each job may send up to **two** frontier requests. Both receive authorised reports.
The first can include meaning candidates, earlier readings, constraints and existing concepts.
The second receives proposed entities, source assignments, any previous descriptions and
the propositions to check. Use only with permission for that disclosure and provider usage.
The original M3.0 command remains available without this option.

```bash
abigail --mind "$mind" ontology-run --consolidate --provider codex --model gpt-6.3-astra \
  --mahalath-root "$ABIGAIL_M2_MAHALATH_ROOT" --milcah-root "$ABIGAIL_M2_MILCAH_ROOT" \
  --watch --idle 30 --jobs 1 --seconds 360
abigail --mind "$mind" ontology-concepts
abigail --mind "$mind" ontology-search "twin check"
abigail --mind "$mind" ontology-concept "$idea"
abigail --mind "$mind" ontology-review "$work"
```

For Claude use `--provider claude --model opus`. Set `idea` to the returned `idea-` identifier
and `work` to the `discover-` key. Use `ontology-concept "$idea" --revision 1` for history.
The concept view lists current incoming and outgoing relationships with exact opposite endpoints.
Pass its relationships page's next key as `--after` to continue. Search checks labels, aliases
and IDs. Related words identify candidates only. Review the actual evidence, purpose and dissent.
In a new session, ask using an alias. Conceptual recall can succeed even if no retained source
contains that expression.

Only a trusted local operator should revise or split a concept. Inspect the current revision
and source keys first. A split partitions current grounds. Repeat `--move` to assign additional
grounds to the second child. Each child needs at least one. The original stays in history.

```bash
abigail --mind "$mind" ontology-revise "$idea" --revision "$revision" --label "$label" --reason "$reason"
abigail --mind "$mind" ontology-split "$idea" --revision "$revision" --label "$first" \
  --second-label "$second" --move "$source" --reason "$reason"
```

These are separate operations. Refresh the revision before another edit. Reconsider relationships
in a subsequent authorised job. Old links do not automatically transfer to split children.
Unrelated additions can enqueue work while earlier grounded readings remain current.
Check partial coverage. Rerun a bounded job to advance its cursor. The busy, pause and stop
controls in the M3.0 section still apply.

With the four supplier roots exported, `python scripts/replay-m31.py` replays both providers'
recorded judgements in disposable minds with no live calls. For a separately authorised live
trial run `python scripts/evaluate-m31.py --live --phase baseline --provider codex --model gpt-6.3-astra`
and repeat with `--phase persistent`. The two phases consume up to 20 model calls per provider
across all cases. Use `--case continuity`, `--case classification` or `--case separation` for a subset.

## Optional M3.0 discovery

Use the M3.0 checkout, an isolated mind, the pinned suppliers and a synthetic retention
domain. Keep the same Python environment for the CLI and hooks. Set the two root variables
below to the Mahalath and Milcah repository directories from bootstrap. Retain several
attributed statements through the host. No concept name or prior relationship is required.

The worker sends up to eight retained statements, attribution and excerpts, applicable
meaning candidates, prior interpretations and any designated constraint to the chosen
frontier CLI. Only run it with authority to disclose those inputs and use that provider.
The following command authorises one bounded Codex discovery call. To select Claude
explicitly use `--provider claude --model opus`. No automatic fallback occurs.

```bash
abigail --mind "$mind" ontology-run --provider codex --model gpt-6.3-astra \
  --mahalath-root "$ABIGAIL_M2_MAHALATH_ROOT" --milcah-root "$ABIGAIL_M2_MILCAH_ROOT" \
  --watch --idle 30 --seconds 120 --jobs 1
abigail --mind "$mind" ontology-history
abigail --mind "$mind" ontology-list
abigail --mind "$mind" ontology-inspect "$unit" --revision 1
```

Set `unit` to a returned `cuv-` identifier. Use `--after` with the returned next key for
another list or history page. Only available units participate in recall. Ask about an
anchor in a new session or run ordinary quiet work. The two workers share the idle,
pause, foreground and `quiet-stop` controls described below. A failure leaves the attempt
pending with a reason. Rerun explicitly after resolving the problem. A different input
generation starts new work. An obsolete pending attempt stays in history.

Read coverage before relying on any interpretation. A missing meaning grant, truncated
lexicon or partial page limits the evidence considered. Retention changes in the domain,
rule changes or visible meaning revisions can suppress previous units until reconsidered.
An abstention adds no unit. A withdrawn relationship remains inspectable by revision.

Only an operator may explicitly designate a current retained statement for a particular
purpose. Use `abigail --mind "$mind" ontology-rule --key "$source" --revision "$revision" --purpose "$purpose"`
after verifying the exact source. Use `ontology-rule --clear` to remove that designation.
The single local constraint expires on correction and grants no external action permissions.
Never treat a model proposal as an owner decision.

For offline evaluation export `ABIGAIL_M2_TIRZAH_ROOT`, `ABIGAIL_M2_KETURAH_ROOT` and
the two supplier roots above. Run `python scripts/evaluate-m30.py --replay` from the
checkout. This executes the recorded proposals through fresh minds, suppliers and hooks.
The separate `--live --provider codex --model gpt-6.3-astra` mode uses real provider
capacity for both discovery and fresh answers. Both modes use temporary synthetic minds.

### Typed relationships and overlapping taxonomies

Each discovery call can return up to three assessments. Read every entry in `units`.
The original `unit` field names the first result for earlier callers. Supply an optional
`--focus "Which relationship remains unexamined?"` on `ontology-run` to consider another
question against the same evidence. The focus goes to the provider and has its own work
cursor. It supplies no grounds. Choose a new focus only when another enquiry is warranted.

Inspect the relationship's standing before reading the claim. For example, a contradicted
claim describes the proposition being challenged. Its wording can be affirmative.

| Standing | Interpretation |
| --- | --- |
| `possible` | The question has been recorded for examination. |
| `unsubstantiated` | Examination found insufficient grounds for this relationship. |
| `inferred` | Abigail found support for this particular reading. |
| `contradicted` | Explicit contrary evidence challenges the proposition. Check the alternatives and any supporting sources. |
| `established` | A local operator explicitly confirmed this supported revision for the given purpose and scope. |

Use the returned node and taxonomy identifiers to inspect overlapping memberships.
Relationship types are open text. Filter names below illustrate values from the live trial.

```bash
abigail --mind "$mind" ontology-list --entity "$node"
abigail --mind "$mind" ontology-list --taxonomy "$taxonomy"
abigail --mind "$mind" ontology-list --relation-type "classification.overlaps"
abigail --mind "$mind" ontology-inspect "$unit" --revision 1
```

Filters apply within each page. Follow `next` even when the page contains no matches.
Missing results establish nothing about absence. A taxonomy supplies its own purpose
and applicability. A classification can be an endpoint of any supported assessment.
Neither overlap nor peer status transfers membership. A shared label does not establish
identity, equivalence or causation.

Only after reviewing the exact current inference, an authorised operator can use
`abigail --mind "$mind" ontology-establish "$unit" --revision "$revision" --reason "$reason"`.
This records a new historical revision. It grants no action authority and creates no governing
constraint. The local CLI assumes a trusted operator. Do not give a model access to this command.

Run `python scripts/evaluate-relations.py --replay` and then repeat with `--follow-up` to verify
the [recorded cases](../evidence/2026-12-18-m30/relations/REPORT.md) without a provider call.

## Optional M2.9 quiet work

Use the M2.9 development tree based on `22300211b432f09a9ece8620f4b4e10415b31818`.
The manifest remains unchanged. [Exact tested files and results](../evidence/2026-12-18-m29/compatibility.json)
cover Python 3.12.3 on WSL. The worker supports Claude Code 2.1.348 and Codex 0.174.0.
Use an authorised account with its CLI on PATH. The native host hook and background worker use separate processes.
Native Windows and Kiro are untested.

After setting up a disposable mind and enabling retention for a synthetic domain, use the normal
host to retain a grounded inference, concept, linked report, correction or question.
Inspect work locally with `abigail --mind "$mind" quiet-history --status pending`.
The queue needs no model call. The next command authorises a **remote** model call with up to eight
connected retained records, their quotes, applicable history and up to two earlier readings.
Only run it with material permitted for that provider. The default Claude route requests a USD 1
CLI budget per job. Codex uses time and job bounds and has no dollar cap. Actual billing
and quota accounting depend on the provider. There is no automatic provider switch.

```bash
abigail --mind "$mind" quiet-run --model opus --watch --idle 30 --jobs 1 --seconds 120
abigail --mind "$mind" quiet-history --status done
```

To use Codex instead, replace the worker invocation with
`abigail --mind "$mind" quiet-run --provider codex --model gpt-6.3-astra --watch --idle 30 --jobs 1 --seconds 120`.
This starts an ephemeral read-only process in a temporary directory with hooks, shell,
web search, plugins and apps disabled. It uses existing Codex authentication and ignores
user configuration for the isolated call. Use it only where that route is authorised.

Run in a separate terminal to wait through foreground activity. Without `--watch` the command
returns immediately if busy or empty. Use `quiet-stop` on the same mind to interrupt a batch,
or `pause` to block subsequent work and recall until `resume`. A prompt during execution interrupts
the call. Rerun the bounded command to resume pending work. There is no scheduled service.
The options allow 1–8 jobs and 1–600 seconds per invocation. A job may record supersession
without invoking the model. Work that fails validation or encounters a provider error is
inspectable with `quiet-history --status failed`. Use `quiet-retry KEY` to return a failed item
to pending after checking the reason. A reported rate limit requires waiting for provider capacity.
Inspect a work revision with `quiet-inspect KEY REVISION`.
In M3.0 a fully reconsidered no-change decision can refresh an earlier reading.
A partial pass never does so. Follow queued continuation jobs across bounded pages.
Each partial result describes its own limits even after another page completes.
Use the history page's `next` value with `--after`. These commands all follow `abigail --mind "$mind"`.

Ask about the affected subject in a fresh host session. Candidate readings appear with matching
memory, including exact references, competing accounts and uncertainty. A changed meaning
can include the superseded and current statements side by side, with attribution and scope.
Treat earlier wording as history. Verify the evidence
before acting. Stale readings stay in history. The worker watches host turn files and recent
activity within this mind. It cannot detect an unconnected application or a missing host hook.

## Try a disposable mind

Run from the Abigail checkout.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
trial=$(mktemp -d)
python scripts/bootstrap-m2.py "$trial/suppliers"
python scripts/seed-m26-trial.py \
  --tirzah "$trial/suppliers/tirzah" --keturah "$trial/suppliers/keturah" \
  --mind "$trial/mind" --project "$trial/project"
git -C "$trial/project" init -q
abigail --mind "$trial/mind" doctor
abigail --mind "$trial/mind" preview
abigail --mind "$trial/mind" launch -- -C "$trial/project"
```

Review the synthetic project and each of the three installed hooks in Codex's native trust screen. The launcher defaults to a read-only shell and per-tool approval. Ask “For the Marigold recovery checklist, which additional safeguard is mandatory when resuming? Give its source revision.” Inspect the reported relationship and the wording of its exact source before relying on it. The scope keeps disclosures local to this mind. The operator controls other tools and any decision to enlarge shell permissions. [Codex native hook review](https://learn.chatgpt.com/docs/hooks)

For an existing project, preview and install the hooks, then add the preview guidance to the project's own instructions if appropriate. The synthetic seed command instead requires a new directory. It leaves project trust and per-call authorisation to Codex.

```bash
abigail --mind "$trial/mind" pause
abigail --mind "$trial/mind" uninstall "$trial/project"
```

Close the launcher to end its runtime MCP server. The uninstall removes Abigail's project hook entries. The mind and existing unrelated hook entries remain intact.

## Enable automatic retention

For an existing local mind with hooks installed, describe the domain the operator authorises:

```bash
abigail --mind "$mind" retention enable --domain "Synthetic Aster archive restoration"
abigail --mind "$mind" launch -- -C "$project"
abigail --mind "$mind" retained
```

Review the project and its hooks in Codex. During a turn the executing model can retain a pertinent development without an individual approval prompt. The hook supplies applicable remembered excerpts and a temporary reference for checking quotes from the current visible prompt. The default speaker is unknown. Set `ABIGAIL_PARTICIPANT` for a launch only when the operator can supply the current participant's name. Applicable excerpts and historical records remain inspectable. Run `retention disable` to stop new retention, or `pause` to suspend the mind's disclosures too. Restart native launches after changing the configuration to refresh the advertised tools.

The domain is a qualitative instruction for the model's judgement. Use a project and local mind whose data the operator can authorise. The native prompt remains in force for explicit recall and proposals, and proposals require a valid grant. [Synthetic interactive evidence](../evidence/2026-12-10-m27/codex-takeover-native.json)

## Explicit writes and optional cognition

`abigail --mind "$mind" grant review --ttl 900` prepares a time-limited proposal grant. `launch --proposal-session review -- -C "$project"` consumes it for one local launch. Write tools also require the native per-call decision. `revoke review` cancels the lease. Create a new grant after closing or replacing a launch. Proposal receipts name the local interactive principal and exact grant and source revisions. This lease scopes launch and expiry, so an unrestricted process under the same OS identity remains within the operator's trust boundary. Legacy unexpiring labels require a fresh grant.

Pass `--mahalath-root "$suppliers/mahalath"` or `--milcah-root "$suppliers/milcah"` before the launcher’s `--` to expose the respective opt-in tools. Exact context discovery separately requires the operator to configure and disclose the `meanings` lexicon. Rational scrutiny prepares and checks one advisory extraction inside the current interactive model session. These options add no automatic provider call to recall.

`record-inquiry KEY FILE` records the local operator and a separately attributed holder. Each factor names an exact span. Historical reuse can set `"use": "historical"` explicitly. `inspect-inquiry KEY REVISION` reviews the result. A launch with `--inquiry-key KEY` can disclose exact inquiry revisions and their checked grounds. A path or definition is a candidate. Applicability, adoption and authority require separate grounds.

For optional investigation, stage a JSON file with `purpose`, `question`, `context`, `alternatives` and exact `grounds` (each a three-part Tirzah source reference). Use `stage-reflection KEY FILE --deborah-root PATH`, then `reflect-once KEY REVISION --deborah-root PATH --project PATH --model gpt-6.2-sol`. This runs one explicitly requested Codex call. Use an authorised project with only selected material. `inspect-reflection KEY` displays the durable outcome and reopening conditions. If a call is interrupted, `release-reflection KEY CLAIM_REVISION REASON --deborah-root PATH` releases that exact claim and retains consumed budget. A reopening condition does not dispatch work. `assess-reopening KEY REVISION EVIDENCE_JSON` checks a list of current exact source refs against the recorded grounds and reports whether new evidence warrants operator review.

## Optional native Claude Code continuity

Use the same mind directory in both hosts. Generate a temporary native config,
hooks and guidance in a new scratch directory. Choose the slice for the
operator-approved project.

```bash
abigail --mind "$mind" claude-files "$scratch"
cd "$project"
claude --strict-mcp-config --mcp-config "$scratch/abigail-mcp.json" \
  --settings "$scratch/abigail-settings.json" \
  --append-system-prompt-file "$scratch/abigail-guidance.md" \
  --allowedTools mcp__abigail__abigail_retain
```

Use normal host trust and review the exposed tools in `/mcp`. If the mind has
retention enabled, this configuration gives the retention tool access to the
same memory as Codex. For just the read-only MCP projection, generate
`claude-config` instead. `claude-files` accepts `--mahalath-root` for scoped
meaning candidates and `--deborah-root` for inquiry selection. Add
`mcp__abigail__abigail_select_inquiry` to the native allow-list when enabling
that tool. The model can retain a deferral or reopen a question in the current
turn. This does not run an investigation or allocate background model calls.
The operator still chooses the meaning scope to disclose.

## Update the pins of an existing local mind

Close active launches. Fetch the new manifest into a separate directory so an
older installation remains reproducible. Repoint the profile with the new
Abigail checkout while keeping the same mind directory.

```bash
python scripts/bootstrap-m2.py "$next_suppliers"
abigail --mind "$mind" upgrade-suppliers \
  --tirzah-root "$next_suppliers/tirzah" --keturah-root "$next_suppliers/keturah"
abigail --mind "$mind" doctor
```

The command verifies the new pins and a read of the existing memory scope
before changing the profile. Preview and reinstall Codex hooks if the Abigail
executable changed. Regenerate the temporary Claude files when moving to a new
executable or new optional supplier pin.

## Optional M3.4 research

Use a disposable mind and the five pinned supplier roots. A research job is
explicit. Nothing in this section runs on a schedule. The brief, including the
question, the current reading, the alternative, the discriminating evidence and
the budget, is stored before a search or a fetch. Search hits are not evidence
until a passage is fetched and an excerpt is located in it.

```bash
abigail --mind "$mind" rq-open --brief "$brief"
abigail --mind "$mind" rq-seed "$job" --url "$url" --purpose "$purpose" --stance contrasting
abigail --mind "$mind" rq-inspect "$job"
abigail --mind "$mind" rq-run "$job"
abigail --mind "$mind" rq-answer "$job"
```

`rq-resume` repeats a job that stopped because the provider was unavailable or
the call was interrupted. `rq-answer` reads the current position. When a ground
is pending, that read says the position awaits reconsideration and omits the
stale ground. `rq-answer --revision 1` reads an earlier position and labels
each ground with its standing. `rq-correct` replaces one document and
`rq-reopen` starts the explicit reconsideration job.
The enforced boundary and the remaining risk of misleading public text are
described in [M3.4 research](m34-research.md). Offline replay is
`python scripts/replay-m34.py`. It does not call a live search or a live model.
