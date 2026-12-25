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

### Access to the private parts

Tasks need [Jethro](https://github.com/gellsmore-svg/Jethro), and the browser window is [Noah](https://github.com/gellsmore-svg/Noah). Both
repositories are private. If your GitHub account can read them, let Git use it, once:

```bash
gh auth login && gh auth setup-git
~/.abigail/venv/bin/abigail setup
~/.abigail/venv/bin/pip install "git+https://github.com/gellsmore-svg/Noah.git"
```

If you use SSH keys, `git config --global url."git@github.com:".insteadOf https://github.com/` does the same. Without access, `setup` says so
and everything but tasks works. You can add them later.

Check it, then start a session in any project directory:

```bash
~/.abigail/venv/bin/abigail doctor
~/.abigail/venv/bin/abigail claude        # or: abigail codex
~/.abigail/venv/bin/noah                  # see the mind and its work in your browser
```

To leave out the long path, add `export PATH="$HOME/.abigail/venv/bin:$PATH"` to your shell's profile.

[Everyday use](docs/everyday.md) covers the rest.

## Update

```bash
~/.abigail/venv/bin/abigail backup ~/abigail-$(date +%F).tgz
~/.abigail/venv/bin/pip install --upgrade --force-reinstall "git+https://github.com/gellsmore-svg/Abigail" "git+https://github.com/gellsmore-svg/Noah.git"
~/.abigail/venv/bin/abigail setup
~/.abigail/venv/bin/abigail doctor
```

Close open sessions first. Memory, history, tasks, domain and name are kept, and older minds are carried over. `setup` fetches the exact suppliers
that this version was tested with, beside the earlier ones. If it cannot fetch the one that keeps your tasks, it changes nothing and says why.

**To go back,** move `~/.abigail/mind` aside, install the earlier version, run `abigail restore FILE`, and then `abigail setup`. `restore` works the
same on another machine. It never writes over a mind.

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
