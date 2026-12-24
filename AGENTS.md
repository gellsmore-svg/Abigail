# Working on Abigail

**Installing or updating for someone?** Follow [INSTALL.md](INSTALL.md). It is not a development task.

**Developing?** Read [BUILD-NEXT.md](BUILD-NEXT.md) for the current direction. It is the only one.
[`docs/history/`](docs/history) holds earlier directions. They explain decisions and give no instructions.

## Principles

- Abigail is one mind. Distinguish evidence, inference, interpretation, dissonance and uncertainty, and who said what.
- Ordinary cognitive development needs no approval of each item. Remembering something gives no authority to act.
- Suppliers stay independently useful. Ed supplies evidence and draws no theological or ontological conclusions.
- Prefer the simplest thing that is shown to help. Add no service, extra model call or unattended work without being asked.

## Working

- Start from the latest `main` and open a pull request. Graham decides merges to `main`. Do not force-push or reset others' work.
  Use merge commits, because evidence and supplier pins name exact commits.
- Supplier revisions live only in [`src/abigail/data/suppliers.json`](src/abigail/data/suppliers.json).
- Set up with `python scripts/bootstrap-m2.py DIR --tools --env`, then run `python scripts/check.py`. It runs every test, replay
  and lint check in parallel, in about half a minute. `--quick` leaves out the slow tests.
- Change the product model only through SCL's model service. Never edit `knowledge/` by hand or claim an approval nobody gave.
- When a change affects installing or using Abigail, update `INSTALL.md` and `docs/everyday.md` with it.
- Say what was really run. A simulated hook is not a host, and one good run is not a rate. Keep failed attempts.
- Contributors have equal standing, whoever or whatever they are.
