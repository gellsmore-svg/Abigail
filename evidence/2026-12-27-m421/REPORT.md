# Digital Mind M4.2.1: a correction, and one command to begin

27 December 2026. Work by Claude Opus 5.6. Abigail 0.6.1, Noah 0.4.0 and the Digital Mind package 0.6.1. Nothing of [M4.2](../2026-12-27-m42/REPORT.md) was taken away.

## What could leave and should not have

Abigail keeps back what was marked as not to leave, and what rests on it. As a safety net she also keeps back her own words when they are much like something that was marked. **If A rested on B, and B was only recognised by its likeness, then
A was let go when it was asked about first.** This was reported by someone else, and reproduced here with real memories before anything was changed.

Likeness is now looked at in the same walk as the links, so both count alike and the order makes no difference. Two gaps beside it were found while testing, and closed:

| Gap | Now |
| --- | --- |
| Only the latest wording of a memory was compared | Every wording it ever had |
| A task was kept back for what it rests on, and not for its own words | Its wordings, reasons and results are compared as well |

[The tests](../../tests/test_bounds.py) cover links and likeness mixed in 600 random graphs, asked in random order, and compared with a plain search; and with real memories: long chains, a circle, both kinds behind one memory, an earlier wording, tasks that rest on or follow
such a memory, a briefing and an answer. They read **the files that are written to the Outbox**, and not only the decision.

**This is not a guarantee of secrecy.** Words are compared and not meaning. Something private in quite other words, without a recorded link, is not found. Likeness is compared with what was marked, and not with everything that rests on it,
since otherwise nothing could be worded anew so that it may be told. In the usual setting, memories that were only never exchanged through the folder are held back by links alone.

## One command

`irm https://github.com/gellsmore-svg/Noah/releases/latest/download/update.ps1 | iex` in PowerShell upgrades, turns the exchange on, answers what was taken in before, starts, and has it start at sign-in.

Tried on native Windows 11 with Windows PowerShell 5.1, in a folder of its own that was put in the state of a person who used 0.5.0: the released package, two minds, an invented conversation taken in by the real Claude Code, and a briefing sent by hand.

| What was done | What happened |
| --- | --- |
| The download is damaged | Refused by its checksum. 0.5.0 stays as it was |
| [The command](runs/update-first-run.txt) | 51 seconds, from 0.5.0 to a process that runs. The mind keeps its 11 memories and its folder. The conversation from before is answered, without a model, and the file in Inbox is the same |
| A limit is changed, and [the command is run again](runs/update-second-run.txt) | The limit stays, nothing is sent twice |
| A new conversation arrives | Taken in by Claude Code and answered, with nobody at the computer |

A trial begins with 6 sessions and 1,000,000 tokens a day, 15 minutes for a session and two attempts. The runs above were made with 600,000 tokens. The last conversation took 199,902, most of them from the cache, so that would have ended a day after three or four.

`abigail exchange check` says whether everything is in place, and `abigail exchange answer` answers what was taken in before. Neither uses a model.

## The failing check in Noa

`public-install-smoke` had failed since 15 November. Newer versions of pipx refuse a Python in a folder that everybody can write to, and the Python that GitHub's machines are given lies in one. The installer hid that message. The check now uses the
system's own Python, and the installer shows the reason. **It passes.**

## Tests

| | |
| --- | --- |
| Abigail, Linux | 380 pass, 1 is skipped |
| Abigail, Windows 11 | 374 pass, 7 are skipped. Lint passes |
| Rehearsal of the real package | 54 checks on [Linux](runs/rehearsal-linux.txt), and as many on [Windows](runs/rehearsal-windows.txt) |
| Noah, in a real browser | 9 pass |
| The package's manager | 21 pass |

## Not shown

A genuine conversation with ChatGPT and a folder that Google Drive keeps in step, in the automatic way. Neither was touched. A restart of Windows, a real usage limit and a real loss of the network were not lived through.
Two ways remain in which an answer can be poorer than it could be: it does not say that something was left out, and suggestions that later news has settled stay open until a person says so.
