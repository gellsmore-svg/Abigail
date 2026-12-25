# Memory and privacy

What Abigail keeps, who can see it, and how to change that.

## Seven different things

| Thing | In Abigail | What it is not |
| --- | --- | --- |
| Mind | One directory, `~/.abigail/mind` unless you name another | Not tied to a host. Claude Code and Codex can share it |
| Participant | A name you give in the launch, with `--participant` or `ABIGAIL_PARTICIPANT` | Not a login. Nobody checks that the name is true |
| Session | An identifier from the host | Not a person |
| Attribution | Each memory says whose words it holds, or that Abigail concluded it | Not proof of who was typing |
| Access | Whoever can read the directory can read all of it | Not divided by participant |
| Domain | What you allow it to remember | Not a wall. The model judges what falls inside it |
| Authority to act | None. Keeping, correcting or withdrawing a memory permits nothing outside the mind | |

So **everyone who uses a mind shares everything in it**. A name keeps positions apart. It does not hide them.

## Keeping things apart

Use one mind for each audience. A mind never reads another.

```bash
abigail --mind ~/.abigail/family setup --domain "Family plans" --participant "Your name"
abigail --mind ~/.abigail/family claude
```

Setting `ABIGAIL_MIND` does the same for a whole shell. If you want one thing kept out of an open session, run `abigail pause` first.
Every session on that mind then stops remembering and recalling, on either host, until `abigail resume`.

### Why one mind cannot yet show different people different things

A memory records who said it, and not who may see it. Recall, tasks and Noah therefore treat a mind as having one audience. To divide it, each
memory would need an audience, and so would everything drawn from it: an inference from a private remark gives the remark away. Nothing in the
way things are stored prevents this. Who is asking is already settled by the launch and passed to every view, and Tirzah already refuses
readers by scope. But a name is not a login, so on a shared account it would be a courtesy and not a protection. Until that is built, use two minds.

## Changing what is kept

| You want to | Do this | What remains |
| --- | --- | --- |
| See what is kept | `abigail journal`, then `abigail show KEY` | |
| Put something right | Say so, or `abigail correct KEY "…"` | The earlier wording, in its history |
| Have it forgotten | Say so, or `abigail withdraw KEY` | It is no longer used. Its words stay in the history, in the file |
| Remove its words altogether | Not possible for one memory. Delete the mind | Any backup you made |

Correcting or withdrawing lists the memories that rested on that one. Look at those too: Abigail does not withdraw them for you.

In conversation, a person can withdraw their own words and Abigail's conclusions. At the command line, whoever holds the mind can
withdraw anything. That follows from access to the file.

**Withdrawing is not erasing.** A withdrawn memory is no longer recalled or offered to a model, but its words can still be read by anyone who
opens the files, `abigail show KEY@1` or Noah. The records are written once and never rewritten. Tirzah has no way yet to remove one for good,
and Abigail does not pretend otherwise. If something must be gone, delete the mind and its backups, and start again from what may stay.

A task that quotes your words keeps them too, in the tasks' own history. Withdrawing a memory does not remove them from there.

## Where it goes

- **To the model provider.** The memories shown to a session are sent to the provider of the host you use, under your account's
  terms with them. With Claude Code that is Anthropic, and with Codex it is OpenAI. Using both hosts on one mind sends to both.
- **Nowhere else.** Abigail has no server and sends no usage data. `setup` fetches code from GitHub.
- **On your disk, unencrypted.** Backups too. Keep a backup where you would keep the mind.
- **Host transcripts.** The host keeps its own record of a session. Withdrawing a memory does not change it.
