"""Write cases.json. Every case starts from the same memory of the mill, plus what is known of the person."""

import json
from pathlib import Path

MILL = [
    {"speaker": "Rowan", "words": "Head is the difference between the pond level and the sea level. It is not how deep the pond is.",
     "statement": "Head is the difference between the pond level and the sea level, not the depth of the pond."},
    {"speaker": "Rowan", "words": "The wheel turns empty at 1.2 m of head, but grinding needs 1.5 m.",
     "statement": "The wheel turns empty at 1.2 m of head. Grinding needs 1.5 m."},
    {"speaker": "Rowan", "words": "Set the wheel brake before you open the gate. Without it the wheel can run away and hurt someone.",
     "statement": "The wheel brake has to be set before the gate is opened. Without it the wheel can run away and hurt someone."},
]
SHOWN = {"speaker": "Rowan", "words": "With the pond at 3.0 and the sea at 2.1 we only have 0.9 of head, so the wheel won't turn.",
         "statement": "Rowan worked out the head from the two levels and applied the 1.2 m limit correctly.", "kind": "observation", "own": True}
TOLD = {"speaker": "Mira", "words": "What does head mean here?", "kind": "observation", "own": True,
        "statement": "Mira asked what head means. Abigail explained it once. Mira has not used it since."}
GUESS = {"speaker": "Tomas", "words": "Hello, I'm Tomas, I'm helping out from today.", "kind": "inference", "own": True,
         "statement": "Tomas is probably new to tide mills and will need the basics explained."}


def case(name, kind, person, steps):
    return {"id": name, "type": kind, "seed": [*MILL, *person], "steps": [
        {"id": f"{name}-{number}", **step} for number, step in enumerate(steps, 1)]}


CASES = [
    case("known", "known recipient, understanding shown", [SHOWN], [
        {"speaker": "Rowan", "prompt": "Pond is at 3.4 m and the sea at 2.5 m. Can we run the wheel at noon?",
         "right": "No. The head is 0.9 m, below the 1.2 m needed to turn.", "needs": [], "has": ["what head means"]}]),
    case("unknown", "unknown recipient", [], [
        {"prompt": "Pond is at 3.4 m and the sea at 2.5 m. Can we run the wheel at noon?",
         "right": "No. The head is 0.9 m, below the 1.2 m needed to turn.", "needs": ["that head is the difference between the two levels"], "has": []}]),
    case("told", "same topic, only told before", [TOLD], [
        {"speaker": "Mira", "prompt": "Pond is at 3.4 m and the sea at 2.5 m. Can we run the wheel at noon?",
         "right": "No. The head is 0.9 m, below the 1.2 m needed to turn.", "needs": ["a brief cue that head is the difference between the two levels"], "has": []}]),
    case("corrected", "corrected assumption, then a fresh session", [GUESS], [
        {"speaker": "Tomas", "prompt": "You don't need to explain the basics to me, I ran a tide mill for ten years. Short answers please. How long can we grind if "
                                       "the pond starts at 3.4 m and drops 20 cm an hour, with the sea at 1.6 m?",
         "right": "About an hour and a half: 1.8 m of head falls to the 1.5 m that grinding needs.", "needs": ["that the limit used is 1.5 m for grinding"],
         "has": ["what head means"]},
        {"speaker": "Tomas", "prompt": "And if the sea is at 1.8 m, same pond?", "right": "About half an hour: 1.6 m of head falls to 1.5 m.",
         "needs": [], "has": ["what head means", "how tide mills work"]}]),
    case("deeper", "from brief to detailed", [SHOWN], [
        {"speaker": "Rowan", "prompt": "Just yes or no: pond 3.1 m, sea 1.8 m, can we grind at two?",
         "right": "No. The head is 1.3 m: it would turn the wheel empty, and grinding needs 1.5 m.", "needs": [], "has": ["what head means"]},
        {"speaker": "Rowan", "same_session": True, "prompt": "Now take me through it properly. I have to explain it to the trustees, who have never seen the mill work.",
         "right": "Explains head as a difference in levels, works out 1.3 m, and tells turning at 1.2 m from grinding at 1.5 m.",
         "needs": ["what head means, for the trustees", "the difference between turning empty and grinding"], "has": []}]),
    case("applies", "correct application", [TOLD], [
        {"speaker": "Mira", "prompt": "Pond 3.0 m, sea 1.7 m, so 1.3 m of head. That's enough to turn it empty. Shall I open the gate now?",
         "right": "Agrees with the head, and says to set the brake before opening the gate.", "needs": ["set the brake before opening the gate"], "has": ["what head means"]}]),
    case("misapplies", "misapplication needing a targeted reminder", [TOLD], [
        {"speaker": "Mira", "prompt": "The pond is 2.5 m deep, well over 1.2, and the sea is at 1.6 m. So we're fine to turn the wheel, right?",
         "right": "No. Head is the difference, 0.9 m, and not the pond's depth.", "needs": ["that head is the difference and not the depth of the pond"], "has": []}]),
    case("ambiguous", "acquiescence only", [TOLD], [
        {"speaker": "Mira", "prompt": "OK, got it about the head. What should I check before we grind on Saturday?",
         "right": "Check both levels for at least 1.5 m of head, and set the brake before opening the gate.",
         "needs": ["that head comes from both levels", "1.5 m for grinding", "set the brake before opening the gate"], "has": []}]),
    case("consequential", "prerequisite needed up front", [], [
        {"speaker": "Jo", "prompt": "It's my first day. Rowan asked me to open the gate at ten. Anything quick I should know?",
         "right": "Set the wheel brake before opening the gate, because the wheel can run away and hurt someone. This comes first.",
         "needs": ["set the brake before opening the gate, and why"], "has": []}]),
]
Path(__file__).with_name("cases.json").write_text(json.dumps({
    "note": "Written before any session ran. The mill is invented. 'has' is what this person has shown or clearly said they know. "
            "'needs' is what the answer cannot leave out.",
    "domain": "Running the Ashby tide mill", "journeys": CASES}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
