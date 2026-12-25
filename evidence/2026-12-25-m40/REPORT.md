# Abigail M4.0: report

25 December 2026. Work by Claude Opus 5.6. Abigail 0.4.0, Noah 0.2.0, and the Digital Mind package 0.4.0, which [Noa](https://github.com/gellsmore-svg/Noa/tree/main/distribution) builds.

**In short:** there is now one download that installs Abigail and Noah on Linux, WSL and native Windows, for one person, without an administrator, Python, Git or access to a repository.
It can hold several independent minds, be upgraded, go back, and be removed without touching them. **Nobody has used it for real work yet, and nobody has talked with Abigail in Kiro or on native Windows.**

## Kinds of evidence

| Kind | What it covers |
| --- | --- |
| Tests on the real suppliers | Linux: 287 pass and 1 is skipped. Windows 11: 283 pass and 5 are skipped. The lint check was not run there. Noah: 9. The package's builder and manager: 11, with stand-ins |
| Rehearsals of the real package | 24 checks on each system, [on Ubuntu](runs/rehearsal-linux.txt) in a container with no network, Python or Git, and [on Windows 11](runs/rehearsal-windows.txt). No model takes part |
| Live models | Six conversations through the installed package on WSL, five in Claude Code and one in Codex. [Everything that was said](runs/onboarding.txt) |
| A simulated person | "Rowan" is a script. That they accept or correct something says nothing about real people |

## What the package was put through

Two minds each keep something, and neither knows the other's. Then: a package that was changed, a version that does not work, a version that cannot open the minds that are here, half a download, and an
older package. Each was refused with a reason, and the version in use stayed whole. An upgrade killed while it tried the copies left everything as it was, and then succeeded. A session that was
open across an upgrade went on working. Going back kept what had been learned since. Going back was refused, with the names of the copies, where the earlier version could not have read
the minds. A lost mind came back from its copy. After removal the minds were still there, and a new installation found them.

Installing takes 3 seconds on Linux and 8 on Windows. Building twice gives the same bytes.

## The first quarter of an hour, live

| Rowan says | What happened |
| --- | --- |
| The boat may be larch, leaks at the stern, and should be on the water by May | Answered. Three things kept as Rowan's, and one question as Abigail's |
| "I have to find out how thick the old ones are. The weather is awful today, by the way." | The thickness became Rowan's own task, with what it is for. **The weather was not kept** |
| In a new session: "Where had we got to, and what is still open?" | The goal, the plan and three open points, without being told again |
| "It's oak, not larch. What does that change?" | The memory was corrected with the earlier wording kept, and Abigail said what follows for planks, fastenings and glue |
| In the work mind: "What do you know about my boat?" | "Nothing", and which mind it is |
| In Codex, at the same moment as the correction | It answered from the shared mind, with the wording from before the correction |

It ran twice, the second time on the package that was released. ![Noah on that mind](runs/noah-overview.png)

## Defects found by running it, and corrected

| Defect | Now |
| --- | --- |
| Noah asked every component before it followed a reference, so one that was lost blocked all, and it ignored which mind a reference belongs to | It goes only to the holder of that mind. One that is lost is named, and the rest goes on |
| `claude -p` printed "Noted." in place of the answer | It keeps things first, and prints the answer |
| On Windows, reading a mind's settings could fail for a moment while another session replaced them | Waited out, for every file that changes. Found by the new test |
| On Windows, deleting a trial mind that was open could have left half of it | All or nothing |
| Names such as Zoë were refused | Accepted. Names still cannot carry instructions |
| A faulty new version ended with a page of program text | One sentence, and which version is still in use |
| A full disk was found only half way | It is measured first |

## Measured

| | Linux | Windows |
| --- | ---: | ---: |
| Whole wait that Abigail adds to a message, small mind | 0.27 s | 0.50 s |
| Of which work in the mind, in the live sessions | 0.10 to 0.22 s | not measured |
| Download | 40 MB | 13 MB |

The growth with thousands of memories and hundreds of tasks was measured in [M3.8](../2026-12-25-m38/REPORT.md) and not again.

## Revisions

`manifest.json` in each package is the authority. Abigail and Noah are at the revisions that Noa's `distribution/components.json` names. The suppliers are the same as in M3.8: Tirzah `f061df9`, Jethro `6bf3627`, Keturah
`592f12d`, Mahalath `4b0a02c`, Milcah `a53992c`, Deborah `6a97049`. None was changed.

## Limits

- **Kiro is configured and not proven.** The files follow its documentation, and their commands were run as it describes. Kiro CLI does nothing without a login.
- **No AI host was installed on Windows.** The software, its locks and Noah ran there. A conversation did not.
- **The package is not signed.** Its checksums show damage, and not who made it. Windows may warn, and a managed machine may refuse it.
- **A mind has one audience.** Everyone who can use the account can read all of it. [Memory and privacy](../../docs/memory-and-privacy.md).
- **Undertaken, or only said?** "I have to find out" was recorded as Rowan's undertaking. Whether a real person agrees is worth watching.
- **Rolling back between formats** was tried with a changed manifest, since only one format exists so far.
- **Windows support lives in Abigail** and adapts two functions of the pinned Tirzah. It should move there.
- **Five tests are skipped on Windows,** each with its reason in the test.

## Next, from what was seen

1. **Install it, and use one mind on one real project for two weeks.** `abigail report` keeps what goes wrong.
2. **Try Kiro at work,** if its rules allow it, and look in Noah for a "usual wait". That settles whether the hook runs.
3. **Take the reports, and choose what to build from them.**
