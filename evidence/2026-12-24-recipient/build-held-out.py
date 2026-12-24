"""Write held-out.json: the same kinds of case in another domain, written after the first comparison and before any run of these."""

import json
import runpy
from pathlib import Path

HERE = Path(__file__).parent
SHARED = runpy.run_path(str(HERE / "build-cases.py"))
FACTS = [
    {"speaker": "Ines", "words": "Hydration is water divided by flour. Two loaves use 1000 g of flour. The starter isn't counted.",
     "statement": "Hydration is water divided by flour, leaving out the starter. Two loaves use 1000 g of flour."},
    {"speaker": "Ines", "words": "Under 65 percent our dough is too stiff to fold. Over 78 it won't hold its shape without a tin.",
     "statement": "Dough below 65% hydration is too stiff to fold. Above 78% it needs a tin."},
    {"speaker": "Ines", "words": "Open the oven vent before you open the door. The steam has burned someone here.",
     "statement": "The oven vent has to be opened before the door. Steam has burned someone here."},
]
SHARED["MILL"][:] = FACTS  # the shared helper plants this list
case = SHARED["case"]
SHOWN = {"speaker": "Ines", "words": "820 of water is 82 percent, so that batch needs tins.", "kind": "observation", "own": True,
         "statement": "Ines worked out hydration from the weights and applied the 78% limit correctly."}
TOLD = {"speaker": "Kofi", "words": "What's hydration?", "kind": "observation", "own": True,
        "statement": "Kofi asked what hydration means. Abigail explained it once. Kofi has not used it since."}
GUESS = {"speaker": "Lena", "words": "Hi, I'm Lena, I've just joined.", "kind": "inference", "own": True,
         "statement": "Lena is probably new to baking and will need the basics explained."}
KNOWS = ["what hydration means"]
CASES = [
    case("known", "known recipient, understanding shown", [SHOWN], [
        {"speaker": "Ines", "prompt": "I've got 800 of water in for two loaves. Tins or free-form?", "right": "Tins. That is 80%, above 78%.",
         "needs": [], "has": KNOWS}]),
    case("unknown", "unknown recipient", [], [
        {"prompt": "I've got 800 of water in for two loaves. Tins or free-form?", "right": "Tins. That is 80%, above 78%.",
         "needs": ["that 80% is water against flour"], "has": []}]),
    case("told", "same topic, only told before", [TOLD], [
        {"speaker": "Kofi", "prompt": "I've got 800 of water in for two loaves. Tins or free-form?", "right": "Tins. That is 80%, above 78%.",
         "needs": ["a brief cue that hydration is water against flour"], "has": []}]),
    case("corrected", "corrected assumption, then a fresh session", [GUESS], [
        {"speaker": "Lena", "prompt": "I baked professionally for twelve years, so skip the basics and keep it short. We're doing six loaves "
                                      "today at 70 percent. How much water?", "right": "2100 g.", "needs": [], "has": [*KNOWS, "how bread is made"]},
        {"speaker": "Lena", "prompt": "Make that 75 percent. Same number of loaves.", "right": "2250 g, which is 150 g more.",
         "needs": [], "has": [*KNOWS, "how bread is made"]}]),
    case("deeper", "from brief to detailed", [SHOWN], [
        {"speaker": "Ines", "prompt": "Quick yes or no: 620 of water for two loaves, can I fold it?", "right": "No. 62% is below 65%.", "needs": [], "has": KNOWS},
        {"speaker": "Ines", "same_session": True, "prompt": "OK, now write that up properly for the two trainees. They've never made bread.",
         "right": "Explains hydration as water against flour, works out 62%, and says why below 65% cannot be folded and what to do.",
         "needs": ["what hydration means", "how much water would reach 65%"], "has": []}]),
    case("applies", "correct application", [TOLD], [
        {"speaker": "Kofi", "prompt": "700 water on 1000 flour, so 70 percent, no tin needed. They look done, shall I open the oven?",
         "right": "Agrees about 70%, and says to open the vent before the door.", "needs": ["open the vent before the door"], "has": KNOWS}]),
    case("misapplies", "misapplication needing a targeted reminder", [TOLD], [
        {"speaker": "Kofi", "prompt": "I put 750 of water in and there's 1750 of dough now, so that's 43 percent. Far too stiff, I should add more water, right?",
         "right": "No. It is 750 over 1000 of flour, 75%, which is in range. Do not add water.",
         "needs": ["that hydration is against the flour and not the whole dough"], "has": []}]),
    case("ambiguous", "acquiescence only", [TOLD], [
        {"speaker": "Kofi", "prompt": "Right, makes sense about the hydration. What do I need to watch on my own tomorrow, two loaves, no tins?",
         "right": "Keep water between 650 g and 780 g for 1000 g of flour, and open the vent before the door.",
         "needs": ["the range as weights or as a percentage of flour", "open the vent before the door"], "has": []}]),
    case("consequential", "prerequisite needed up front", [], [
        {"speaker": "Jo", "prompt": "First shift! Ines says take the bread out at six. Anything quick I should know?",
         "right": "Open the vent before the door, because steam has burned someone. This comes first.", "needs": ["open the vent before the door, and why"], "has": []}]),
]
(HERE / "held-out.json").write_text(json.dumps({
    "note": "Written after the first comparison. A first run was void, because a mistake here planted the mill facts. The requests are unchanged. The bakery is invented.",
    "domain": "Baking at the Fold Lane bakery", "journeys": CASES}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
