# Use Abigail on WSL

Install Abigail in a local virtual environment. The tested environment is Linux on WSL with Python 3.11/3.12, Codex 0.174.0 and the exact [supplier manifest](../design-work/initial-product-iomr/m2-supplier-pins.json). Keep the mind in an operator-controlled directory outside the project. Use existing Codex sign-in.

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
