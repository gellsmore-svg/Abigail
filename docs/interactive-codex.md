# Abigail in interactive Codex

Start with the [current WSL quickstart](m26-quickstart.md) for the M2.6 recall and scrutiny paths.

Abigail uses one data directory per local mind. The tested route is Codex CLI 0.174.0 on Linux/WSL and Python 3.11. The installer uses POSIX file locks. Windows-native execution is unverified.

Use a dedicated, trusted project and the [exact supplier revisions](../design-work/initial-product-iomr/m2-supplier-pins.json). Install Abigail in a virtual environment so the native hook and MCP subprocesses can load it through the interpreter. Store the mind outside the model's project. Treat that directory and the operator shell as host authority.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
abigail --mind "$mind" init --tirzah-root "$tirzah" --keturah-root "$keturah"
abigail --mind "$mind" preview
abigail --mind "$mind" install "$project"
abigail --mind "$mind" capture calibration "$sourcefile"
abigail --mind "$mind" launch -- -C "$project" -s read-only -a on-request
```

Add the `project_guidance` text from `preview` to the project's existing `AGENTS.md` if you want ordinary questions to consult the scoped mind. Review the project and the three installed hooks through Codex's own trust UI. Trust applies to the exact command. Each MCP call uses the native approval prompt. The installer only edits Abigail’s entries in the selected project's hooks file. [Codex hook and trust reference](https://learn.chatgpt.com/docs/hooks)

The default launch offers scoped recall. A contribution requires the operator to grant a named launch, the user to request a contribution and Codex to approve its call. Each grant is consumed by a single launch. Use a new grant for a later write-enabled session.

```bash
abigail --mind "$mind" grant trial
abigail --mind "$mind" launch --proposal-session trial -- -C "$project" -s read-only -a on-request
abigail --mind "$mind" revoke trial
abigail --mind "$mind" pending
```

The proposal records exact source offsets, source hash, source revision, the local participant and grant revision. It stays pending for review. `capture --replace` records a new source revision. `inspect KEY REVISION` and `related KEY REVISION` show historical source text and exact authorised relationship paths respectively. Lifecycle records contain only event, session and turn identifiers. `status` displays a bounded view. `record-inquiry` and `inspect-inquiry` retain reasoning history in a separate operator-controlled scope.

To stop the capability, use `pause` and revoke any launch grants. `uninstall "$project"` removes the owned hooks and preserves memory. Close the launched Codex process to end its runtime MCP registration. The narrow authority boundary assumes an operator-controlled host and read-only or explicitly reviewed model shell execution. An agent with unrestricted OS access under the same identity can act as that operator.

Optional semantic readings, rational consultation and bounded reflection are separate Python entry points in [optional.py](../src/abigail/optional.py). Optional supplier refs remain review branch pins. Reflection takes an explicit function supplied by the caller for one named work item. There is no background invocation on install, on deferral or on subsequent prompt submission. An interrupted claim remains available for explicit recovery through the underlying Tirzah work interface.

[Native TUI evidence](../evidence/2026-12-10-interactive-codex/observations.json) · [Scoped inquiry evidence](../evidence/2026-12-10-focused-inquiry/README.md)
