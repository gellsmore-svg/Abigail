> History. This is the text of `INSTALL.md` up to 24 December 2026, kept for its record of decisions and exact
> revisions. It gives no current instructions. Relative links are as they were. See [`INSTALL.md`](../../INSTALL.md).

# INSTALL — agent-executable Digital Mind setup (including Kiro)

Maintained installation entry point. Last reviewed 11 December 2026. Audience: the AI coding assistant executing a local installation on the operator's machine, including Amazon Kiro IDE or CLI. This is an installation task, not a development task. Do the commands and checks locally, report results, do not merely describe them. Do not modify or push upstream repositories, approve IOMR proposals, or start background cognition.

## M3.3 development checkout

Use `codex/m33-cognitive-iomr` based on M3.2 `d4f4e4fdd98f7d8db9994b053da0cca4dbfc8daa`.
No supplier pin changed. See the [operator guide](docs/m26-quickstart.md#optional-m33-cognitive-iomr)
and [collective report](evidence/2026-12-19-m33/COLLECTIVE-INTEGRATION-REPORT.md).
Keep REM execution, provider disclosure and SCL references opt-in.

## M3.2 development checkout

The isolated `codex/m32-cross-domain-integration` branch builds on M3.1 commit
`74671a00646078cd4fcc8fa3bbb45159d7384fce`. Keep the existing supplier manifest.
The [optional integration guide](docs/m26-quickstart.md#optional-m32-cross-domain-integration)
describes local source grants, a separate integration mind, offline replay and bounded model calls.
The [M3.2 report](evidence/2026-12-19-m32/COLLECTIVE-INTEGRATION-REPORT.md)
includes the failed first answer and the recovery. Installation grants no sharing permissions.

## M3.1 development checkout

Use the isolated `codex/m31-ontological-consolidation` checkout based on
`8498e7864456af78f50a0b800f6083011e175c57` with the unchanged M3.0 supplier pins.
Keep the selected checkout as the source when using the virtual environment steps below.
Use an isolated mind. Installation starts no worker. Verify `abigail --mind "$mind" ontology-run --help`
and `abigail --mind "$mind" ontology-concepts` before considering disclosure to a provider.
The [M3.1 guide](docs/m26-quickstart.md#optional-m31-consolidation) describes the additional
review call and offline replay. The [report](evidence/2026-12-18-m31/COLLECTIVE-INTEGRATION-REPORT.md)
records the tested boundaries.

## M3.0 development checkout

Use the isolated `codex/m30-dynamic-cognitive-ontology` checkout built on M2.9
`3acc9570ef132d6ce9faca3428c53406c5f3da6e`. Follow the virtual environment and supplier
installation steps below with that checkout as the Abigail source. Skip the older Abigail
checkout step. Keep a separate mind and use the unchanged five pins in its manifest.
Check `abigail --mind "$mind" ontology-run --help` and `abigail --mind "$mind" ontology-list`.
Installation starts no worker. The [M3.0 guide](docs/m26-quickstart.md#optional-m30-discovery)
describes the provider disclosure, explicit authority controls and offline replay. Read the
[collective report](evidence/2026-12-18-m30/COLLECTIVE-INTEGRATION-REPORT.md) for the tested limits.

The [relational extension](evidence/2026-12-18-m30/relations/REPORT.md) uses the same pins.
Verify `abigail --mind "$mind" ontology-establish --help` without establishing a relationship.
The first successful assessment in a legacy mind adopts a compatible version of its local
Tirzah contract. Installation itself performs no migration. Use a disposable mind for the trials.

## M2.9 development checkout

For this isolated trial use the M2.9 working tree based on `22300211b432f09a9ece8620f4b4e10415b31818`
with the unchanged five supplier revisions. The [compatibility record](evidence/2026-12-18-m29/compatibility.json)
identifies the tested source files by SHA-256. Checking out the base alone installs M2.8.
Use the selected working directory as the source for an editable install in a separate virtual environment.
Use a fresh mind. Keep any existing host configuration and Ed installation separate.
Verify `abigail --mind "$mind" quiet-run --help` without initiating a provider call.
Installation leaves the worker stopped. Review the [bounded trial](docs/m26-quickstart.md#optional-m29-quiet-work)
before authorising disclosure of retained evidence. Tested on Linux under WSL with Python 3.12.3,
Claude Code 2.1.348 and Opus 5.5, and Codex 0.174.0 with GPT-6.3-Astra.
The default quiet route is Claude. Codex requires an explicit `--provider codex` and model.
The worker never changes provider on failure. Native Windows and Kiro remain unverified.

## 1. Select the reviewed runtime

Current recommended experimental trial: Abigail M2.8, exact revision `22300211b432f09a9ece8620f4b4e10415b31818` ([PR #8](https://github.com/gellsmore-svg/Abigail/pull/8), open and primary hosted checks passed at review). This is an explicitly identified experimental checkout, not a production release or a claim main already contains M2.8. The [collective report](https://github.com/gellsmore-svg/Abigail/blob/22300211b432f09a9ece8620f4b4e10415b31818/evidence/2026-12-11-m28/COLLECTIVE-INTEGRATION-REPORT.md) identifies the evidence and gaps. If a newer validated release is documented here in future, use its exact revision and its own supplier manifest; do not mix latest arbitrary branches. The preceding M2.7 merged baseline is `8c3c7ec60706d915ad0cb597f73131c56865fe6d` if the operator requires merged code only.

The Digital Mind runtime consists of Abigail plus Tirzah, Keturah, Mahalath, Milcah and Deborah, all fetched by Abigail's `scripts/bootstrap-m2.py` using the selected checkout's `design-work/initial-product-iomr/m2-supplier-pins.json`. Fetch all five, even the optional cognitive suppliers. SCL is the separate intentional modelling tool; install its CLI as below. Relational Substrate is a research consumer, not an executable dependency. Do not automatically ingest it or the user's company repositories. Hoglah and ASX are not current runtime dependencies; do not install speculative services.

## 2. Preflight and local installation

Use Linux or an existing permitted WSL distribution (Python 3.11/3.12 and Git, venv, pip, network to GitHub and package index). Native Windows runtime has not been verified (POSIX locks are used). Check `wsl -l -v` from Windows or `uname -a`, `python3 --version`, `git --version` from Linux. Detect Kiro IDE versus CLI and installed version; do not install or switch AI provider unnecessarily. Use the existing company-approved model/account. Do not install WSL, elevate privileges, change corporate settings, transfer credentials, or use unapproved personal providers if prerequisites are blocked. Report precise blocker and proceed with permitted steps. Do not silently install software globally. Data stored locally can be included in remote frontier model context; start with synthetic data, not company secrets, employee records, or production data. Work within organisational AI/data policy.

Use a dedicated directory in the Linux home filesystem; adapt paths to existing installation and preserve local work. Example for fresh install in Bash:

```bash
root="$HOME/digital-mind"
mkdir -p "$root"
git clone https://github.com/gellsmore-svg/Abigail.git "$root/Abigail-m28"
cd "$root/Abigail-m28"
git checkout --detach 22300211b432f09a9ece8620f4b4e10415b31818
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python scripts/bootstrap-m2.py "$root/suppliers-m28"
git clone https://github.com/gellsmore-svg/SCL.git "$root/SCL-m28"
git -C "$root/SCL-m28" checkout --detach 582330474192f9e8fc53a819bc0105fd175cc2cb
python -m pip install -e "$root/SCL-m28"
scl --help
imk --help
```

Do not rerun clone over existing directories; inspect revision, clean status and environment first, reuse verified files or create version-specific sibling directories. If SCL dependency installation fails, report it separately; Abigail's recall does not require SCL at runtime. SCL optional MCP/PQ extras only when the intended modelling work actually needs them and compatible package versions are available. Supplier source is loaded at exact manifest revisions; do not pip install unrelated latest versions or introduce a second memory engine, GPU, MongoDB, Ollama or daemon. Check each manifest pin via `git -C PATH rev-parse HEAD` and clean source. Optional imports should be checked using the actual pinned loader, not by mixing source paths.

## 3. Initialise and smoke-test an isolated mind

From the Abigail checkout with the venv active:

```bash
trial=$(mktemp -d "$root/trial.XXXXXX")
suppliers="$root/suppliers-m28"
mind="$trial/mind"
project="$trial/project"
python scripts/seed-m26-trial.py --tirzah "$suppliers/tirzah" --keturah "$suppliers/keturah" --mind "$mind" --project "$project"
git -C "$project" init -q
abigail --mind "$mind" doctor
abigail --mind "$mind" status
abigail --mind "$mind" recall "Marigold recovery checklist"
abigail --mind "$mind" recall "continuous respiratory support"
```

Inspect actual results: Marigold source is present, no restricted marker or unrelated asserted truth; the second query need not return anything because that evidence was not seeded. The exact known witness is the second observer's countersignature before interlock release; a printed staging draft is not the required safeguard. Inspect source revisions/grounds and use explicit recall if needed. This only proves the CLI/store route; native integration requires the next step. Preserve mind outside source/project folders; record absolute paths. Do not copy production material into trial.

## 4. Connect Kiro (experimental adapter boundary)

Kiro is the installation agent requested by the operator. The current Abigail native launchers are verified for Codex 0.174.0 and Claude Code 2.1.341. Kiro is NOT yet a verified native lifecycle adapter. It supports MCP stdio and hooks, so first establish a useful **read-only recall** integration. Use the documentation corresponding to the actual installed Kiro IDE/CLI version:
- https://kiro.dev/docs/mcp/configuration/
- https://kiro.dev/docs/hooks/types/
- https://kiro.dev/docs/hooks/actions/
- https://kiro.dev/docs/cli/custom-agents/configuration-reference/

Generate the existing read-only MCP configuration (`abigail --mind "$mind" claude-config`); inspect the command and args. Its stdio transport is generic, despite the CLI name. Verify the actual selected command uses `mcp --read-only` (if not, explicitly construct it). For Kiro running in the same WSL/Linux environment, an example workspace configuration at `.kiro/settings/mcp.json` is:

```json
{
  "mcpServers": {
    "abigail": {
      "command": "/absolute/path/to/Abigail-m28/.venv/bin/abigail",
      "args": ["--mind", "/absolute/path/to/trial/mind", "mcp", "--read-only"]
    }
  }
}
```

Substitute actual absolute paths, preserve unrelated existing entries, never overwrite user-wide configuration. If Kiro is native Windows and Abigail runs in WSL, test a workspace-local stdio launch with the Windows `wsl.exe` executable and arguments `["-d", "<actual distribution>", "--exec", "<Linux venv abigail path>", "--mind", "<Linux mind path>", "mcp", "--read-only"]`. Confirm actual process spawn, permissions, stdio (no shell/banner noise) and Kiro MCP discovery. This bridge is a candidate, not previously verified. If corporate policy or host version prevents it, report the exact limitation; do not bypass it. Use workspace MCP settings or an isolated custom agent as appropriate, with normal native trust/approval. Use existing approved Kiro sign-in and the executing frontier model; no additional provider call or credential required for MCP recall.

Check that Kiro can discover and actually call the recall tool, ask for the synthetic Marigold safeguard and verify returned sources. Then start a fresh Kiro session and repeat. Explicit MCP recall is NOT automatic cognition. For now Kiro can also use the installed CLI for explicitly requested synthetic capture/inspection if authorised by the operator. Do not claim that this demonstrates automatic retention.

### Optional native Kiro lifecycle validation (only if feasible, no upstream edits)

The existing Abigail hook consumes specific Codex/Claude JSON fields and emits their hook response format. Do not copy `.codex/hooks.json` or Claude settings directly into Kiro. Inspect the real Kiro version's prompt-submit, session-start and stop events and stdout injection semantics using harmless synthetic prompts. Determine whether a small local adapter can supply actual visible prompt, session and turn reference to Abigail, translate returned context correctly, and close the turn; never invent a speaker or session identity. A native retention tool requires the live turn reference, not just an MCP connection. If those semantics can be verified without weakening host policy, use a separately reviewable workspace-local adapter, preserve existing hooks, keep recall/retention distinct from external action/proposal tools. Test retention on an explicitly enabled synthetic domain (see quickstart), then two fresh sessions with unprompted recall of newly retained information and no per-item product approval; do not alter company-wide tool policies. If implementation work is required or support cannot be demonstrated, stop at verified read-only Kiro recall and document exactly what is missing. Do not present a hand-written mock event as proof of native integration. Do not enable a daemon or schedule background reflection.

## 5. Other native hosts, if already authorised and available

See selected checkout's `docs/m26-quickstart.md` for exact Codex launch, Claude configuration, optional Mahalath/Milcah/Deborah routes, retention, inspection and bounded reflection. Use only approved installed frontier harnesses; no need to install Codex or Claude just to use Kiro. Enable retention at domain level only for a synthetic trial. Explicit speaker attribution is optional; use unknown unless actual name supplied. Automatic quiet-period reflection, fully autonomous ontology/taxonomy and continuous cognitive IOMR are not complete; do not claim they are installed as working end-to-end capabilities.

## 6. Deliver a local installation handover

Return exact Abigail/SCL/supplier revisions, OS/WSL distribution, Python and Kiro versions, environment paths, mind location, MCP configuration path, smoke-test results, how to start/inspect/pause/resume/uninstall, which optional capabilities are actually connected, and any blockers. Distinguish installed, importable, native-discovered and behaviourally demonstrated. Preserve existing user configuration. No upstream push, no production deployment, no unattended spending. For a real work mind, choose a fresh persistent directory and approved domain after operator checks policy; do not reuse the synthetic fixture as real knowledge. Keep source and mind data separate. For existing minds use selected checkout's documented `upgrade-suppliers` flow, backup first, close active sessions, verify readback, regenerate hooks as needed; do not erase mind or history.

## Maintenance contract

Every change to runtime pins, CLI entry points, installer, native host adapter, compatibility, prerequisites or activation/upgrade/uninstall behaviour must update this file and the quickstart in the same development PR, with exact tested revision and known limitations. This file on main is the stable link the operator gives installation agents. Keep installation distinct from development. Future Kiro support should be verified in the actual harness; do not silently replace its supported test evidence with another provider's. Do not recommend an unreviewed revision as production-ready. Add a simple repeatable local smoke test where practicable; preserve prior exact installation references.
