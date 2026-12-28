# Digital Mind M5.0: relationships with meaning, and thinking that goes on

28 December 2026. Work by Claude Opus 5.6. Abigail 0.7.0, Noah 0.5.0 and the Digital Mind package 0.7.0, which [Noa](https://github.com/gellsmore-svg/Noa/tree/main/distribution) builds. **The package was built and tested, and is not released.**

**In short:** Abigail now holds relationships as things with their own meaning and history, examines what every side of a disagreement takes for granted, carries a matter on over sessions and models, and asks a person only after
doing her own work. This was done with the real Claude Code and the real Codex on an invented mind. **Whether her thinking is good over weeks, on a mind of real size, has not been shown.** No personal mind was read, changed or upgraded for this.

[How it works and how to use it](../../docs/meaning-and-thinking.md)

## Kinds of evidence

| Kind | What it covers |
| --- | --- |
| Live, WSL | Eight sessions, six with Claude Code and two with Codex, on one invented mind. [What was said](runs/live-trial.md), [the journal](runs/live-sessions.txt), [the graph that came of it](runs/live-graph.json) |
| Tests without a model | Linux: 409 pass, 1 is skipped. [Native Windows](runs/tests-windows.txt): 403 pass, 7 are skipped. Noah: 9, one in a real browser |
| Tests of the suppliers | Each on its own branch: Tirzah 1279, Mahalath 591, and the suites of Milcah, Deborah and Jethro |
| Rehearsal of the real package, no model | From the released 0.6.1 to 0.7.0, back, and forth again, on both systems. See [Bringing a mind to this version](#bringing-a-mind-to-this-version) |
| Size | A made-up mind of 3,000 things and 6,000 relationships, on WSL |

Ines, Teo, Hana, Omar and what they talk about are invented.

## The live trial

Ines holds that a melody is a form that performances share, there to be found before anybody played it. A colleague, Teo, is said to hold that it is nothing over and above performances and marks, because only what can be measured exists.

| Session | What happened |
| --- | --- |
| 1. Ines tells Claude Code about it (87 s) | Both sides are examined alike, and so is the model's usual answer. Teo's rule is applied to itself, and Ines's view is found to claim more than its reasons carry. Sharing a form is told apart from existing beforehand. The premises go into the graph as inferred, and none as anybody's belief |
| 2. Codex thinks about what was left open, without Ines (104 s) | It goes on from Abigail's own question. It finds that a pattern can occur by accident before anyone adopts it, which dates the standard and not the pattern. The rest stays open |
| 3. Ines corrects what was understood, from an older note (25 s) | The memory is revised, the earlier wording stays, and what may be touched by it is listed |
| 4. Claude Code follows the change through, without Ines (90 s) | The view is no longer ascribed to Ines in the graph, and the support for a shared form is found to be untouched. The finished question is marked to be looked at again. **One question is put to Ines, with what was found first, what turns on it and why only they can tell** |
| 5. A friend asks the settled question again (18 s) | It is answered from what was worked out and is not opened again, and Abigail says what would open it. Asked for its units of value, it says none, "keeping something doesn't make it a unit of value", and gives 76 relationships among 42 things, which the records confirm |
| 6. Ines answers (36 s) | No stated disagreement about what a melody is remains. What does remain is named: what counts as enough of a match, and Teo's reason, which is a far larger claim |
| 7. Codex sorts the eight things that have no kind, and its process and tools are killed after two of four steps. Claude Code goes on (85 s) | Both steps were there with their maker. Claude finished the other two and kept the sorting that Codex had chosen |

## What the mandate asked to see

| Asked | Shown by |
| --- | --- |
| Recursive, symmetrical scrutiny of metaphysical premises | Live 1 and 2. `test_an_uneven_or_presumptuous_examination_is_refused_and_leaves_nothing`. **Each live examination ended after one round.** Several rounds were shown in tests only, with prepared answers |
| Hidden assumptions within a challenge | Live 1: "only what can be measured exists" fails its own standard as put |
| Conflated concepts told apart | Live 1 and 7: shared form and prior existence; before every performance, before every mark and before every thought |
| Own investigation before a question to a person | Live 4. `test_a_person_is_asked_only_after_the_work_was_done_and_sees_what_it_found` |
| Meanings of a relationship that evolve and depend on context | Live 4. `test_two_things_can_be_related_in_ways_that_each_have_a_meaning_and_a_history`, and Tirzah's `test_a_meaning_evolves_in_one_context_and_stays_in_the_others` |
| Earlier resolutions kept and found | Live 5. `test_a_question_that_was_answered_is_found_and_not_asked_again` |
| Changing priority | `test_what_goes_first_follows_changed_understanding_and_not_repetition`. In the live trial the correction moved to the front by itself |
| Thinking that outlasts sessions and models | Live 2, 4 and 7. `test_partial_thinking_survives_an_interruption_and_a_change_of_model` |
| True self-description, and changes that can be inspected | Live 5. `test_the_mind_counts_what_it_holds_and_says_what_changed`. [Counts](runs/live-measures.txt) and [changes](runs/live-changes.txt) |

![The page Meaning in Noah](runs/noah-meaning.png)

## Bringing a mind to this version

The package's rehearsal did this with invented minds, on Ubuntu in a container without a network and on Windows 11:

- 0.6.1 with two minds goes up to 0.7.0. The minds are saved and copies are tried first.
- Things are related, a matter is thought through in part and tasks are put in an order.
- It goes back to 0.6.1, **with everything learned since.** 0.6.1 goes on remembering and listing tasks, and leaves alone what it does not know.
- It goes up again, and the relationships, the thinking and the order are as they were.
- A copy made by 0.6.1 after that holds them too.

An older mind needs no conversion. The new records are added when they are first needed, and nothing older is rewritten. The rehearsal also covers failures during an upgrade, portable use, removal and the exchange. All of it passed: [58 checks on Linux](runs/rehearsal-linux.txt) and [58 on Windows](runs/rehearsal-windows.txt).

For a mind that is in use:

1. Copy the mind with `abigail backup FILE`, and keep the copy outside `~/.abigail`.
2. `digital-mind upgrade FILE` with the package 0.7.0. It stops what goes by itself, saves each mind, and tries copies first.
3. `digital-mind status`, `abigail semantics measures` and `abigail think --list`. None of these uses a model.
4. Thinking by itself is off until it is allowed, with `abigail exchange automatic --think-a-day 1`.
5. `digital-mind rollback` goes back.

To try it on a copy first, unpack the package into a folder of its own, run `digital-mind portable` there, and restore the backup into it.

## Size

With 3,000 things and 6,000 relationships: the first message of a session waited 1.8 s and later ones 0.04 s. Finding by words took 0.06 s, one thing with its history and consequences 0.1 s, a new relationship 0.01 s, counting everything 1 s, and working out what
to think about 1.9 s. The words were random, so this says nothing about whether the right things are found.

## What it cost

The three sessions of thinking that were counted used 250,000, 406,000 and 274,000 tokens as the hosts count them, most of them read from a cache. That is why thinking by itself is off unless a person allows a number of sessions a day.

## What was not shown, and what is weak

- **The form of reasoning is checked and its quality is not.** Milcah refuses uneven work, borrowed beliefs, scores and appeals to consensus. A shallow examination in the right form passes.
- **Models name the same thing twice.** The trial ended with two entries for nearly the same position of Teo's, from two sessions. A name that is held already is noticed, and a similar meaning in other words is not.
- **The graph grows quickly.** Eight sessions left 61 things and 114 relationships, many of them listings such as "this is a premise".
- **Codex does not say which model it used**, and in an ordinary conversation Claude Code's is known only when the answer is complete. Such entries say "model not named".
- Not tried live: Kiro, Windows with a real host in this version, thinking by itself over several days, and a conversation taken in from ChatGPT with this version. The clock of sessions a day was tested with a stand-in.
- Global coherence was worked on from one change, over what was near it. Nothing here claims that a whole mind was made coherent.
- What may leave by itself is held back if it does not say what it rests on. That is cautious, and leaves out some harmless things.

## Decisions that are open

They are in the [open questions](../../meta/open-questions.md): whether similar things should be brought together and who may do that, how much of an examination to keep, when premises that were inferred for one dispute should count for
another, and how many sessions of thinking a day are worth their cost.
