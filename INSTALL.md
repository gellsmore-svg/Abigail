# Install Abigail

For a person, or an assistant installing on their behalf. It takes a few minutes and starts no service.

You need Linux or WSL, Python 3.11 or later, Git, and Claude Code or Codex already signed in.

## Install

```bash
python3 -m venv ~/.abigail/venv
~/.abigail/venv/bin/pip install "git+https://github.com/gellsmore-svg/Abigail"
~/.abigail/venv/bin/abigail setup --domain "What this mind may remember, in a sentence" --participant "Your name"
```

`setup` creates a mind in `~/.abigail/mind` and fetches the exact version of each supplier that Abigail is tested with.
The domain is your permission: Abigail remembers what is pertinent to it, without asking each time.

Tasks need Jethro, whose repository is private. If you have no access to it, `setup` says so and everything else works.

Check it, then start a session in any project directory:

```bash
~/.abigail/venv/bin/abigail doctor
~/.abigail/venv/bin/abigail claude        # or: abigail codex
```

[Everyday use](docs/everyday.md) covers the rest.

## Update

```bash
~/.abigail/venv/bin/pip install --upgrade --force-reinstall "git+https://github.com/gellsmore-svg/Abigail"
~/.abigail/venv/bin/abigail setup
```

Memory, history, domain and name are kept. A mind from before 25 December 2026 is moved to a new store, checked against the old
one, and the old file is kept beside it. Save a copy first with `abigail backup FILE`. To bring a mind back, on this machine or
another, run `abigail restore FILE` where there is no mind yet, and then `abigail setup`.

## Biblical enquiry through Ed (optional)

[Ed](https://github.com/gellsmore-svg/Ed) is a separate program with its own corpus. If you have both:

```bash
~/.abigail/venv/bin/abigail setup --ed /path/to/ed-witness --ed-corpus /path/to/ed-corpus.sqlite
```

Ed records each search that Abigail makes in that corpus. Point to a copy if you want yours left as it is.

## Where it has been run

| Host | State |
| --- | --- |
| Claude Code 2.1.358 | Real sessions: retention, unprompted recall, correction, dissonance, scrutiny, enquiry ([results](evidence/2026-12-24-everyday/RESULTS.md)) |
| Codex 0.180.0 | Real sessions: retention, recall, continuity with Claude Code. Codex asks you to review the hooks the first time |
| Kiro | Not tested. It can start Abigail's memory server read-only, as below. Automatic memory needs an adapter that nobody has built or tested |
| Freehand | Not tested. I found no published interface to test against |
| Windows without WSL | Does not work. Abigail uses POSIX file locks |

For Kiro, `abigail claude-config` prints a server entry. Add it to the workspace's `.kiro/settings/mcp.json`, and make sure
its arguments end with `mcp --read-only`. That gives explicit recall only.

## For an assistant doing this

- Install and check locally. Do not push code, change the person's other settings, or install other services.
- Ask what the domain should be. Do not choose a work domain for them: what is remembered can be sent to the model provider
  of whichever host they use.
- Report the versions, the mind's location, what `doctor` printed, and anything that did not work.
- Do not call a host supported because its configuration loads. Show one thing remembered in one session and used in another.

Uninstall by deleting `~/.abigail`. That deletes the mind too, and not any backup you saved elsewhere.
