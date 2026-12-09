# M2 local Codex host

The Abigail CLI packages a per-mind Tirzah JSON store, opt-in Codex lifecycle hook entries,
and a stdio MCP server. An operator explicitly admits source material. During the turn the
server exposes scoped recall and can register a grounded proposal for review. The proposal
stays in its own scope. A corrected source produces a new exact revision.

## Run on WSL

Create clean supplier checkouts at these Git revisions before initialising a mind.

| Supplier | Tested commit | Role |
| --- | --- | --- |
| Tirzah | `52b86fdf769d7f9b59a78fd58a572977108ff9f8` | API v1, lexical selection and exact source references |
| Keturah | `6a6aa767912fa543105188d77902fef67257865d` | MCP stdio and exact declaration approval |

```sh
python3 -m venv .venv
.venv/bin/pip install .
.venv/bin/abigail --mind /path/to/private-mind init --tirzah-root /path/to/tirzah --keturah-root /path/to/keturah
.venv/bin/abigail --mind /path/to/private-mind doctor
.venv/bin/abigail --mind /path/to/private-mind preview
.venv/bin/abigail --mind /path/to/private-mind install /path/to/opt-in-project
.venv/bin/abigail --mind /path/to/private-mind capture runbook /path/to/selected-note.txt
.venv/bin/abigail --mind /path/to/private-mind launch -- -C /path/to/opt-in-project
```

Use Codex's project trust and `/hooks` review for the opt-in hook entries. The launcher passes
the MCP server to this process, leaving the home Codex configuration out of the installer.
`status` shows recorded lifecycle events, `inspect KEY REVISION` returns an exact visible source,
and `pending` lists proposed contributions. `pause` and `resume` control exposure. The uninstall
command takes the original project path and removes matching installer-owned hook entries.
The stored mind can be reopened after uninstall.

## Observed evidence

```sh
.venv/bin/python scripts/smoke-interactive.py --tirzah /path/to/tirzah --keturah /path/to/keturah --out /tmp/abigail-smoke.json
```

The packaged host ran on WSL through Codex CLI 0.174.0 and an existing ChatGPT login.
In two fresh headless GPT-6.2-Sol sessions, actual MCP recall returned 37 minutes at
revision 1 and, after an explicit correction, 52 minutes at revision 2. Source spans
matched the stored evidence and excluded the separate restricted source and irrelevant
canteen note. The synthetic host enabled only the recall tool and explicitly approved its
invocation in that run. Earlier trials that left the tool behind a prompt reported the
approval error. The trace is [codex-continuity.json](../../evidence/2026-12-09-m2-host/codex-continuity.json).

Codex required project and hook trust for the lifecycle experiment. Neither headless
session recorded a native hook event. Direct adapter tests cover idempotency, malformed
events, scope, stale proposals, pause and uninstall. Live interactive TUI and native
lifecycle coverage, platform parity and a during-turn contribution call remain open.

See [Codex hooks](https://learn.chatgpt.com/docs/hooks) and
[Codex MCP configuration](https://learn.chatgpt.com/docs/extend/mcp?surface=cli).

## Model review

At reviewed SCL `bb3de1ab9b259fad7b9c16d7867d82276f3087db`, the service applied the staged 225
operations to pending proposal `proposal-028ef4af4248ea7e0ab80439`. Base revision
`368fe1d43b961799cad531c0979fbfdb01bcd9eb28ecb40865365ad3c71e8357` is the live model.
The pending revision is `055fc2caef253a473eb33efa1b9e16b8bfe502964b5a7311a78fe308429b2539`
and its preview is `cf5125b568e397bc823583653511963687260468e58ebdc2d82eb58c27693365`.
Validation returned zero findings. OQ-017 covers the remaining portable adapter choices.
This implementation exercises requirements already represented in the staged amendment,
with the lifecycle and platform limitations above. The revised candidate is pending review.
