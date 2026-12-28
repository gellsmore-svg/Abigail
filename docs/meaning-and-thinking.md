# Meaning and thinking

How Abigail holds what things mean to each other, thinks matters through over several sessions, and asks a person only for what they alone can tell.

## The web of meaning

Beside memories, a mind holds **things** and **relationships**. A relationship is something in its own right:

- It has a meaning of its own, said in full for these two things. The label is only a short name for it.
- Two things can have several relationships that mean different things, and one relationship can be about another.
- It can be understood differently in different contexts and by different participants or models. Each account says whose it is, how settled, and what it rests on.
- Revising it keeps what was held before. A change can be followed to what it may bear on.

There is no fixed list of kinds of relationship. Kinds, taxonomies and domains are things in the same web, with their own history. Mahalath keeps the defined senses of terms, and a
relationship can name the sense that it relies on. That classifies it, and is not its meaning.

The **catalogue** is a handful of stable places to begin, such as *Domains*, *Metaphysical Premises*, *Epistemological Standards* and *Dissonances*. They are doors, and set no bounds:
whatever hangs from none of them is still found by its words and by what it is related to.

```bash
abigail semantics                     # the catalogue
abigail semantics find "shared form"  # by words, wherever it belongs
abigail semantics look KEY --history --follow
abigail semantics changes --since 2026-12-20      # what changed, before and after, and what that may bear on
abigail semantics measures            # how much of what the mind holds, each unit with its meaning and where it was counted
abigail semantics recount             # the same from the records alone, to check the index
abigail semantics export FILE         # all of it, for inspection
```

The length of an export or a briefing says nothing about the mind. `measures` does, and what it says is a count and no judgement of quality. A memory is not called a conceptual unit of
value (CUV) by being kept: only what was expressly judged to be one is counted as one.

## What each side takes for granted

When something material does not fit, Abigail examines every side alike: the objection, the claim it objects to, and the answer that the model would usually give. For each she looks for what has
to be so for it to hold, about what there is, what can be reached or observed, what may be concluded, and what a method can show. The standard by which one side judges another is
applied to itself. [Milcah](https://github.com/gellsmore-svg/Milcah) refuses an examination that is uneven, that puts an inferred premise down to somebody as their belief, or that settles anything
by how many hold it.

The premises go into the web, joined to what depends on them, so a premise that two disputes share is one premise. An examination can take several sessions. It never shows that a side is true,
and what remains open is part of the result. How well the reasoning was done is still the model's work, and the check sees its form and not its quality.

## Thinking matters through

Seven [processes](../src/abigail/data/processes) say how Abigail works: semantic integration, scrutiny of assumptions, dynamic ontology, dynamic taxonomy, global coherence, research, and projecting tasks.
They are [Deborah](https://github.com/gellsmore-svg/Deborah) documents. A mind can revise one for itself, and what was found under the earlier one stays.

An **undertaking** applies one of them to one matter. Each finding is saved as it is made, with the model that made it, so another session or another model can go on after an interruption.
It can rest until something named happens. It cannot be called finished while a step is open, or while something it is about has changed and nobody looked at that.
What was worked out before is not taken up again without new grounds and what they change.

What comes first is worked out from what was recorded: an undertaking that something woke, what more rests on, what has waited longest, and judgements such as "this before that, because …", kept in
[Jethro](https://github.com/gellsmore-svg/Jethro) with the tier they belong to (foundational, domain, intentional or situational). That something was said often, or is new, is not enough on its own.
A judgement is looked at again when what it rested on has changed.

```bash
abigail think --list             # what there is to think about, and why. No model is used
abigail think                    # one session for the first of these, now
abigail think --about KEY --host codex
abigail exchange automatic --think-a-day 2 && abigail exchange start    # by itself, at most twice a day. Usually 0
abigail exchange automatic --no-limits   # whenever something is open, with no limit a day
```

A session on one matter took one and a half to two minutes in trials, and 250,000 to 410,000 tokens as the hosts count them, most of them read from a cache. Start with a small number, or set no limit if you want her to go on.

Without limits she goes on until each open matter was worked on and nothing about it has changed. What your AI host allows still holds: when it is used up she waits, and tries again within the hour. That is the
same allowance that you use yourself. What goes next, among a conversation that has arrived, an answer that is owed, a task she undertook and thinking of her own, is taken from what the records already say matters, and from how often a kind that was ready has been passed over. The kind of work does not decide that. A session still ends after `--minutes`. After three failures of her own work she waits longer each time, and a conversation that arrives is not held up by that.

## Before a person is asked

A question or challenge that Abigail puts to a person needs what she did about it first: what was looked up, worked out and weighed, what turns on it, exactly what is open, and why that person can tell.
Without this it is not recorded, and she is told to do the work. It is also refused if the matter was answered before. The person sees all of it with the question. The outer form is checked. Whether
the work was good shows only in reading it, so say so with `abigail report` if it was not.

## Three ways of speaking

In conversation she keeps to what matters now. A briefing gives what is at issue, what was worked out, what follows and what is open. An inspection shows the records themselves. All three read the
same web, and [Noah](https://github.com/gellsmore-svg/Noah) shows it on the pages *Meaning* and *Thinking*.

## For a model that reads a mind

`abigail semantics literacy` prints the [semantic literacy skill](../src/abigail/data/semantic-literacy.md): what each term means here and how to work with it. Sessions with Abigail can ask for it
with `mind_describe`. To give it to another assistant as a skill, save it as `SKILL.md`.
