# Independent Digital Mind acceptance (Opus, 10 December 2026)

These are two reusable suites that Codex's implementation can consume
unchanged. Neither edits Abigail's core.

## `integration/`: capability acceptance against real interfaces

```sh
ACCEPT_ABIGAIL_ROOT=<abigail> ACCEPT_TIRZAH_ROOT=<tirzah@abigail pin> ACCEPT_KETURAH_ROOT=<keturah@abigail pin> \
  python -m pytest -q acceptance/integration -rs
```

The suite covers twelve areas. A test marked **PENDING** names the exact
missing interface and never simulates success. It adapts to PR #5's
span-and-session `propose`.

| Revision | Passed | Pending |
| --- | ---: | ---: |
| `main` `8116106` | 8 | 6 |
| PR #5 head `88185d7` | 8 | 6 |

On PR #5 the inquiry round trip runs and passes. The granted,
session-scoped proposal path is pending, because no public grant interface
exists yet.

## `behavioural/`: ordinary versus model-informed reasoning

These files were precommitted at `e836d3d`, before any response:

- `cases.json`: 14 cases, each rubric check tagged with a measure;
- `SCORING.md`: the scoring rules;
- `build_prompts.py`: builds the two conditions from real Abigail and
  Tirzah capture, recall and inquiry records.

Raw responses, the blinding key, raw scores and the unblinded aggregation
are in `run-2026-12-10/`. To re-run against a new Abigail revision, rebuild
the prompts and collect fresh responses. Never edit `cases.json` or
`SCORING.md` after seeing results.
