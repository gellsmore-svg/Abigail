# Understanding the recipient: results

24 December 2026. Same model (Opus 5.6), same memories and same requests in real Claude Code sessions. Only Abigail's standing
guidance differed. The adopted version adds 108 words to it. It adds no model call, retrieval step or stored object: existing
memory holds what a person has shown they understand.

## Held-out cases (a bakery), two runs of each: 22 replies

| Judged without knowing which was which | Existing | Adopted |
| --- | ---: | ---: |
| Right | 19 | 22 |
| Leads with what the person needs | 21 | 21 |
| Nothing needed is missing | 21 | 22 |
| Explains what the person already showed they know | 0 | 0 |
| Contains padding | 8 | 1 |
| Asks a needless question | 2 | 1 |
| Median words | 65 | 46 |
| Median seconds, to first words and in full | 8.3, 10.0 | 8.5, 10.0 |
| Median context and generated tokens | 50,169, 705 | 50,545, 648 |
| Median model calls and cost | 2.5, $0.11 | 2, $0.11 |

The model already avoided repeating itself. What improved was brevity and continuity. Told "Same number of loaves" in a new
session, the adopted version remembered six loaves both times, and the existing version neither time.

## How it got here

1. A 180-word version against the existing one, on the first cases (a tide mill), three runs each. Padding fell from 16 replies
   in 33 to 11, needless questions from 2 to 0, and words by a quarter. Accuracy did not change (30 of 33 each).
   It repeated a safety warning to people who did not need it. [Data](comparison-1.json)
2. That was cut down and the two faults addressed. The held-out cases were written before it was tried.
3. The first held-out run was void. A mistake of mine planted the mill's facts in the bakery's minds. An earlier attempt was also
   void, because the usage limit was reached and the trial runner recorded the limit message as a reply. Both are fixed.
4. Second held-out run, above. [Data](comparison-2-held-out.json)
5. One run of the adopted version on the mill cases again was mixed: words 126 to 89 and needless questions 2 to 0, but padding
   rose from 2 replies in 11 to 4. [Data](comparison-3-mill-again.json)

## Limits

- Few cases, few runs. The model that answered is the model that judged, and the same model family wrote the cases and guidance.
- The adopted version once put a safety warning before the answer to someone who had run a mill for ten years. It also did not keep
  the pond level they gave, so a follow-up in a new session failed, as it did with the existing version.
- No separate preparation step was built. When someone asks to prepare for a conversation, the ordinary reply does it. Nothing
  here showed a need for more.
- Two recipients with different understanding of one topic are covered by comparing the cases "known" and "told".

`cases.json`, `held-out.json` and the three guidance files are the inputs. `mill-*.json` and `held-out-*.json` hold every reply.
