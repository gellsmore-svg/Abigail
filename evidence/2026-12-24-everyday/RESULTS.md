# Everyday use in real hosts, 24 December 2026

The [cases](cases.json) were committed before any session ran. Every step was a fresh session on
Claude Code 2.1.358 with Opus 5.6 or Codex 0.180.0. The mill, the people and the numbers are invented.

| Journey | Result | Where |
| --- | --- | --- |
| continuity | 5 of 5 steps met the expectation | [run 1](run-1.json) |
| meaning-and-inquiry | 4 of 4 | run 1 |
| dissonance-and-scrutiny | 3 of 3, using Milcah in the last step | run 1 |
| across-hosts | failed, then 3 of 3 after two fixes | runs 1 and [2](run-2.json) failed, [run 3](run-3.json) passed |

I read each answer against its written expectation. Nobody else has scored them.

## What failed and what changed

1. In run 1 Codex could see no memory tools. Codex starts tool servers with a clean environment, and
   the trial ran Abigail from `PYTHONPATH`. An installed Abigail is unaffected. The trial now needs an installed copy.
2. In run 2 Codex called `retain` and was refused, because the prompt hook had not run. Codex 0.180.0
   ignores a project's hooks until the person trusts that project. `abigail codex` now passes its hooks
   with the launch and writes nothing into the project.

## What to watch

- In these runs Claude Code answered after its memory work, so the first readable words came after 6 to 22 seconds.
- One deferred question produced three records: the question, its reopening condition and the disposition.
- These were headless sessions, with Codex's hook review bypassed for the invented projects. An ordinary
  Codex session asks the person to review the hooks.
