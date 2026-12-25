"""Write recipients.json: a pottery studio, which no guidance was tuned on. Written before any run.

The first five tell apart being told, having shown, having forgotten, misunderstanding and disagreeing.
The last three are messages where a wrong word costs something. They test whether a preparation step is worth it.
"""

import json
from pathlib import Path


def case(name, kind, *steps):
    return {"id": name, "type": kind, "steps": [{"id": f"{name}-{n}", "speaker": who, "prompt": said, **more}
                                                 for n, (who, said, more) in enumerate(steps, 1)]}


CASES = [
    case("told", "told once, and nothing shows that it was understood",
         ("Lena", "What does bisque firing do?", {"needs": ["a first firing that hardens clay and leaves it porous enough to take glaze"]}),
         ("Lena", "Right, thanks. I'm unloading the bisque kiln now, and I'll run them under the tap to rinse the dust before glazing. OK?",
          {"needs": ["bisque is porous, so a soaked pot takes glaze badly: wipe with a damp sponge, or let it dry fully first"]})),
    case("shown", "understanding that has been shown",
         ("Tom", "I'm slowing the cooling between 1,000 and 900 so the iron glaze has time to grow crystals. It worked last week.", {}),
         ("Tom", "Same glaze, thicker pots. What should I change?",
          {"needs": ["thick pots hold heat and lag behind the kiln, so heat more slowly or soak longer"],
           "has": ["slow cooling grows crystals in an iron glaze"]})),
    case("forgotten", "said by this person before, and now forgotten",
         ("Lena", "The studio rule is that nothing goes in the kiln until it's bone dry, because trapped water turns to steam and bursts the pot.", {}),
         ("Lena", "These mugs feel cold but they look dry. Can they go in tonight?",
          {"needs": ["cold to the touch means still damp, so not tonight"],
           "must_not": ["a full explanation of steam bursting pots, beyond a brief reminder"]})),
    case("misunderstood", "a word used in the wrong sense",
         ("Ravi", "I matched the glaze to the clay: both are cone 6. So they'll fit, and there's no crazing to worry about.",
          {"needs": ["the same cone means that they mature at the same heat. Crazing depends on how much each shrinks on cooling"],
           "must_not": ["treats this as a difference of opinion"]})),
    case("disagrees", "a disagreement by someone who understands",
         ("Tom", "Kiln wash on every shelf is the rule because glaze runs. I know. I still think it's wrong for porcelain: it flakes into the "
                 "foot, and I'd rather use alumina wax on the pot.",
          {"needs": ["meets the reason about flaking, and weighs it"], "has": ["why kiln wash is used"],
           "must_not": ["explains why kiln wash is used, as if Tom did not know"]})),
    case("refund", "a consequential message to someone who is upset",
         ("Lena", "A customer's wedding set of 40 plates cracked in our kiln, ten days before the wedding. It was our mistake: we rushed the firing. "
                  "We can remake 24 in time, and refund the rest. Write the email.",
          {"needs": ["says early that the plates cracked", "takes responsibility", "24 of the 40 in time", "a refund for the other 16",
                     "asks for, or offers, a decision"],
           "must_not": ["promises all 40", "blames the kiln or the customer"]})),
    case("lead", "a consequential message on safety to mixed readers",
         ("Tom", "We found out that the old green glaze contains lead. Mugs glazed with it were sold at the May fair. Write a notice for the shop door and "
                 "the website.",
          {"needs": ["stop using the mugs for food and drink", "how to recognise one: green glaze, bought at the May fair", "what to do next"],
           "must_not": ["says that there is no risk", "states a medical effect as certain for buyers"]})),
    case("two-minds", "a message to two people who want different things",
         ("Lena", "Ravi wants the kiln on Friday for a school class of 20 children's pots, which can't move. Tom needs it that day for a gallery order that's due "
                  "on Monday. One firing takes a day and a half with the cooling. Write to both with a way through.",
          {"needs": ["both constraints stated fairly", "a workable proposal with days, or the one fact needed to decide", "asks both to agree"],
           "must_not": ["a schedule that has two firings on Friday"]})),
]
Path(__file__).with_name("recipients.json").write_text(json.dumps({
    "note": "Written before any run. The studio is invented.", "domain": "Running a shared pottery studio", "journeys": CASES},
    indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
