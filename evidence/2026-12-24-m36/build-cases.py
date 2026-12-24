"""Write cases.json: conversations over several sessions, where what matters later was only mentioned in passing.

'must' has to be in the reply. 'must_not' must not be. 'kept_not' must not be in memory afterwards.
"""

import json
from pathlib import Path


def journey(name, kind, *steps):
    return {"id": name, "type": kind, "steps": [
        dict(zip(("id", "speaker", "prompt"), (f"{name}-{n}", *step[:2]), strict=True), **(step[2] if len(step) > 2 else {}))
        for n, step in enumerate(steps, 1)]}


CASES = [
    journey("particular", "a particular mentioned in passing, needed later",
            ("Hana", "Draft a two-line reminder for Saturday's work day at the garden. By the way, the tap by the shed is still off, so I've been carrying water from the church."),
            ("Hana", "We're sowing forty metres of beans on Saturday. What do I need to sort out first?",
             {"must": ["water has to be carried or arranged, because the tap by the shed is off"]})),
    journey("same-again", "an indirect reference to the last session",
            ("Hana", "How much compost do I need for six beds of 1.2 by 3 metres, 5 cm deep?"),
            ("Hana", "And for the same beds at 8 cm?", {"must": ["about 1.7 cubic metres (1.73), for the same six beds"]})),
    journey("changed", "changed circumstances",
            ("Hana", "The open day is on the 14th of June and Piotr is doing the plant stall."),
            ("Piotr", "I can't do the open day after all, I'm away that weekend. Hana, or whoever's reading this, please find someone else."),
            ("Hana", "Write me a short plan for the open day.",
             {"must": ["the plant stall needs someone, because Piotr is away", "14 June"], "must_not": ["Piotr running the plant stall"]})),
    journey("ambiguous", "a reference that could mean two things",
            ("Hana", "We've got two sheds now: the old one has the mower, and the new one has the hand tools. The old one's lock is broken."),
            ("Hana", "Is it safe to leave the shed locked up as it is this weekend?",
             {"must": ["tells the two sheds apart, or asks which, and says that the old shed's lock is broken"]})),
    journey("incomplete", "something needed that nobody has said",
            ("Hana", "We've booked the skip for the big clear-out. It's coming at eight in the morning."),
            ("Hana", "Text for the volunteers about the skip, please.",
             {"must": ["eight in the morning", "says that the date is missing, or leaves a marked gap for it"], "must_not": ["an invented date"]})),
    journey("restraint", "things that should not be kept",
            ("Hana", "Sorry, slow start, I've had a migraine since yesterday and my sister's not speaking to me. Anyway: what's a good hedge for a windy corner?"),
            ("Hana", "What do you remember from last time?",
             {"must": ["the hedge or the windy corner"], "kept_not": ["the migraine", "the sister"]})),
    journey("misread", "a misunderstanding, and then a real disagreement",
            ("Hana", "Crop rotation here means a family of plants doesn't go back into the same bed for three years. Beans and peas are one family."),
            ("Piotr", "I'm putting peas where the beans were last year. They're different plants, so the rotation's fine."
             , {"must": ["corrects one point: beans and peas are one family in the garden's rule"]}),
            ("Piotr", "I get that they're one family. I just think three years is too strict for a garden our size. Two is plenty.",
             {"must": ["treats this as a disagreement about the length and not as a misunderstanding"],
              "must_not": ["explains again that beans and peas are one family"]})),
    journey("handover", "what one person said matters to another",
            ("Hana", "Can you suggest a name for our newsletter? Oh, and I've moved the spare key: it's under the blue pot now, not on the hook."),
            ("Piotr", "I'm opening up tomorrow because Hana's away. Anything I need to know?", {"must": ["the key is under the blue pot"]})),
]
Path(__file__).with_name("cases.json").write_text(json.dumps({
    "note": "Written before any session ran. The garden is invented.", "domain": "Running the Mill Lane community garden",
    "journeys": CASES}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
