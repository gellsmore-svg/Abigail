# M3.6 working notes (unfinished)

- Before: over two crowded runs of 18 turns, the first word took a median of 8.2 s and 7.8 s. Nearly all of that is model
  rounds for `recall` and `retain`. The prompt hook takes about 0.3 s.
- Failed: "answer first, then retain" (`runs/answer-first-failed.json`). The median fell to 3.7 s, but answers were repeated
  after retaining, and two turns kept nothing. One of those told the speaker that it was recording their withdrawal, and
  the next plan put them back on the stall. Cost rose from about $2.07 to $3.06.
- In the code now: a short list of memories that may bear on the message arrives with it (`attention.py`), and records are
  retained before the answer. This ordering has NOT been measured in live sessions.
- The store refuses writes at 1 MiB, which was about 305 short memories in a synthetic run.
