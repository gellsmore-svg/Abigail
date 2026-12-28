# Platforms and hosts

What the Digital Mind 0.5.0 has been run on, on 27 December 2026, and what is only written down. The reports on [installing](../evidence/2026-12-25-m40/REPORT.md) and on [the exchange](../evidence/2026-12-27-m41/REPORT.md) have the results.

## Platforms

| Platform | State |
| --- | --- |
| Linux, 64-bit Intel or AMD | Installed in an Ubuntu container without Python, Git or a network. The whole life of an installation was rehearsed there |
| WSL 2 | Developed and tested here, with live sessions |
| Windows 11, without WSL | The same rehearsal, and Abigail's own tests, ran on a real machine. **No AI host was installed there, so no conversation has taken place on it** |
| Windows on ARM, macOS, Linux on ARM | No package |

**What was changed for Windows.** Linux and Windows lock files differently, and Tirzah and Jethro use the Linux way. Abigail supplies the same promise from Windows' own `LockFileEx`:
shared and exclusive locks between processes, let go by the system when a process dies. No guarantee was given up. Competing writers, killed writers, readers during a
replacement and a damaged index that another session has open are all tested on both systems. Two habits of Tirzah are adapted in `src/abigail/windows.py`, for the
pinned revision only. They would be better placed in Tirzah.

**On a machine that an employer manages.** Everything goes in your own user folder and nothing is installed for the whole machine. Some organisations let programs run only
from approved places. Then it will not start, and the answer is to ask, not to go round it. The package is not signed.

## Hosts

"Remembers by itself" means that you need not ask, and "after the answer" that you do not wait for it.

| | Claude Code | Codex | Kiro |
| --- | --- | --- | --- |
| Explicit access to memory, through MCP | Yes | Yes | Configured |
| What bears on a message comes with it | Yes | Yes | Configured. Kiro CLI takes 3,000 characters |
| Remembers by itself | Yes, after the answer | Yes, before the answer | Configured. Before the answer, or after it with `--ask-afterwards` in Kiro CLI |
| End of each turn is handled | Yes | Its turn is closed. Nothing is asked | Configured. The IDE cannot be asked to go on |
| One mind across sessions and hosts | Yes | Yes | The same mind is opened |
| Tasks shown, suggested and followed | Yes | Yes | The same tools are offered |
| Work carried out by itself | No. It works only in a session with you | No | No |
| **Exercised** | **Live, on Linux and WSL** | **Live, on Linux and WSL** | **Not in a conversation** |

**The order for work that goes by itself** is the one you name, and otherwise Claude Code and then Codex. Grok can be named after them. A session is given to Grok when it can be given to Grok alone: Abigail's tools, and no shell, no web, and none of the other connectors on the machine. Until then Grok is skipped and the next host does the work. The receipt says so. A host that is missing, signed out, out of its allowance, or that had started and then neither spoke nor wrote, is left until its wait is over, and the next named host goes on from what was already kept. Nothing waiting is not one of those. No further model is asked to watch whether a host is there. The preferred host is tried again at the next session, once that wait is over.

**Kiro.** `abigail kiro` writes the three files that Kiro documents for a project: [hooks](https://kiro.dev/docs/hooks/), [MCP servers](https://kiro.dev/docs/mcp/configuration/) and
[steering](https://kiro.dev/docs/steering/). The commands in them were run as Kiro is documented to run them, and answered as it is documented to read them. Kiro CLI 3.14.0 does nothing
without signing in, which is for its user to do, so nobody has yet seen it work with Kiro itself. Kiro gives turns no name, so Abigail names them. It does not hand over the text of
its answer, so what is kept from that comes through the tools. The first thing to look for is whether the overview in Noah shows a "usual wait": that means the hook was called.

**Codex on Windows** runs hooks through a shell, which has not been tried there. Claude Code starts the program directly. If Claude Code or Codex was installed on Windows as a `.cmd` file,
Abigail refuses to start it, because Windows cannot pass the settings on unchanged. Use the host's own `.exe`.

**`claude -p`** prints one answer and ends, so there Abigail keeps things before it answers.

What a mind holds belongs to no host and no model. Any of them can open it, and none is needed to read it in Noah.
