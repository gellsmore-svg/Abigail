# Invalid run (kept, not scored)

In the first evaluated run, `claude -p` inside the runner's `while read` loop
read the remaining turns from stdin, so turn T1 saw every later prompt.
Its response answers T8's question. All turns also shared one project
directory, so Claude Code's own per-project memory could have carried
information between turns.

The run is kept for transparency and is not scored. It did expose one
real defect: in T5 the model passed prose as `grounds`, which raised an
exception ("Tool execution failed"). This is now a clear refusal.

The runner was fixed (stdin from `/dev/null`, a fresh project directory
per turn) and the run was repeated with the unchanged precommitted cases.
