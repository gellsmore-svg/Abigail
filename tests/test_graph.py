"""The web of meaning over real Tirzah records. The matter is invented: whether a river is anything besides its water."""

import pytest
from test_tasks import ROOTS, keep, say
from test_tasks import mind as mind  # the same ordinary mind

from abigail import controls, graph, refs

pytestmark = pytest.mark.skipif(not all(ROOTS.values()), reason="set the ABIGAIL_M2_*_ROOT variables")


@pytest.fixture
def web(mind):
    """Two memories, two positions, and one relationship between them."""
    said = keep(mind, "A river is the pattern that the water keeps, and not the water.")
    turn = say(mind, "Go on.")
    made = graph.Graph(mind).keep(turn, [
        {"as": "pattern", "name": "River as pattern", "description": "The river is a lasting form that different water takes on.", "because": "Hana said so.", "grounds": [said]},
        {"as": "water", "name": "River as water", "description": "The river is the water that is in the bed at a time.", "because": "It is the usual objection.", "grounds": [said]}], [
        {"as": "tension", "from": "pattern", "to": "water", "label": "denies that it is the same as", "meaning": "If the river is a pattern, it stays while all of its water is exchanged.",
         "because": "Only one of them survives a change of water.", "carries": "both ways", "grounds": [said]}])
    assert made["status"] == "kept", made
    return mind, said, made["keys"]


def test_two_things_can_be_related_in_ways_that_each_have_a_meaning_and_a_history(web):
    mind, said, keys = web
    held = graph.Graph(mind)
    turn = say(mind, "In hydrology a river is measured by its discharge.")
    second = held.keep(turn, [], [{"as": "measured", "from": keys["pattern"], "to": keys["water"], "label": "is measured by", "meaning": "The form is known by how much water passes, which does not make it that water.",
                                   "because": "Hana named the practice.", "holder": "speaker", "quote": "a river is measured by its discharge"}])
    assert second["beside"][0]["relationship"] == keys["tension"]
    revised = held.keep(turn, [], [{"key": keys["tension"], "label": "is another description than", "meaning": "For a flow gauge both name the same thing, one as form and one as content.",
                                    "because": "In measuring, nothing turns on the difference.", "context": "hydrological measurement"}])
    assert revised["status"] == "kept"
    shown = held.look(keys["pattern"])
    assert len(shown["relationships"]) == 2
    tension = held.look(revised["keys"][keys["tension"].split("@")[0]], history=True)
    assert [row.get("in_context") for row in tension["means"]] == [None, "hydrological measurement"]  # the first meaning still holds elsewhere
    assert tension["history"][0]["because"].startswith("In measuring") and tension["history"][0]["unchanged"] == 1
    measured = held.look(second["keys"]["measured"])["means"][0]
    assert measured["as_understood_by"] == "Hana" and measured["standing"] == "stated"
    earlier = held.look(keys["tension"])
    assert earlier["current"] is False and len(earlier["means"]) == 1  # what was held before can still be read


def test_a_relationship_can_be_about_a_relationship_and_a_change_is_followed_through_both(web):
    mind, said, keys = web
    held, turn = graph.Graph(mind), say(mind, "Why does it matter?")
    made = held.keep(turn, [{"as": "law", "name": "River rights", "description": "A river can be wronged as a river.", "because": "It rests on the river lasting."}], [
        {"as": "rests", "from": keys["tension"], "to": "law", "label": "is presupposed by", "meaning": "Only if the river is not its water can taking the water wrong the river.",
         "because": "Otherwise there would be nothing left to wrong.", "carries": "to the second"}])
    reached = held.bears_on([held.ref(said)])
    assert {row["is"] for row in reached["items"]} >= {"River as pattern", "River rights"} or any("River rights" in row["is"] for row in reached["items"])
    assert reached["complete"] and all(row["way"] for row in reached["items"])
    assert held.look(made["keys"]["rests"])["from"]["is"].startswith("“River as pattern”")


def test_a_memory_that_a_relationship_points_at_is_still_found(web):
    """The search goes on from what it finds to what is tied to it. Relationships refer to memories too, and are no step of that search."""
    mind, said, keys = web
    other = keep(mind, "The gauge at the bridge counts water, and not rivers.")
    held, turn = graph.Graph(mind), say(mind, "What does the remark bear on?")
    made = held.keep(turn, [], [{"as": "on", "from": keys["pattern"], "to": said, "label": "puts in general what is said in", "meaning": "The remark is one case of the position.", "because": "It names a river."},
                                {"as": "beside", "from": said, "to": other, "label": "explains", "meaning": "What keeps its pattern cannot be counted by the litre.", "because": "Both speak of water."}])
    assert made["status"] == "kept", made
    assert {said, other} <= {row["source"][1] for row in mind.recall("river pattern water gauge")["candidates"]}
    assert mind.related(said, 1)["status"] == "available"


def test_what_somebody_takes_for_granted_is_not_recorded_as_their_statement(web):
    mind, said, keys = web
    held, turn = graph.Graph(mind), say(mind, "The river is still there in winter.")
    claim = {"from": "speaker", "to": keys["pattern"], "label": "takes for granted", "because": "It fits the remark."}
    for wrong, why in (({"holder": "speaker", "meaning": "Hana believes that forms exist."}, "exact words"), ({"meaning": "Hana believes that forms exist."}, "how_sure"),
                       ({"meaning": "Hana believes that forms exist.", "holder": "Omar"}, "exact words in quote"),
                       ({"meaning": "Hana believes that forms exist.", "standing": "held", "how_sure": "Very."}, "how_sure"), ({"meaning": "Hana believes it.", "standing": "stated"}, "somebody else")):
        with pytest.raises(ValueError, match=why):
            held.keep(turn, [], [{**claim, **wrong}])
    made = held.keep(turn, [], [{**claim, "as": "guess", "meaning": "The remark needs something that lasts while the water changes.", "standing": "candidate",
                                 "how_sure": "Not very. They may only mean the river bed. Asking what would be left in a drought would show it."}])
    row, = held.look(made["keys"]["guess"])["means"]
    assert row["as_understood_by"] == "Abigail" and row["standing"] == "candidate" and "How sure" in row["meaning"]
    assert held.engine.revision("host", graph.SCOPE) and held.look(find="winter")["memories"] == []  # and nothing was attributed to Hana


def test_the_catalogue_is_a_way_in_and_not_a_fence(mind):
    held = graph.Graph(mind)
    assert {row["key"] for row in held.look()["catalogue"]} == set(graph.CATALOGUE) - {"s-catalogue"} and not held.begun()  # looking changes nothing
    said = keep(mind, "Whether tides count as weather depends on what forecasting is for.")
    made = held.keep(say(mind, "x"), [
        {"as": "sea", "name": "Seafaring", "description": "Knowing and using the sea.", "because": "It came up."}, {"as": "sky", "name": "Meteorology", "description": "The study of weather.", "because": "It came up."},
        {"as": "tide", "name": "Tide", "description": "The rise and fall of the sea.", "because": "It came up.", "grounds": [said]}], [
        *({"from": field, "to": "s-domains", "label": "is one of", "meaning": "It is a field of practice with its own questions.", "because": "People work in it."} for field in ("sea", "sky")),
        {"from": "tide", "to": "sea", "label": "belongs to", "meaning": "Seafarers plan by it.", "because": "It decides when one can leave."},
        {"from": "tide", "to": "sky", "label": "is borderline in", "meaning": "It is foretold like weather, and is not caused by it.", "because": "The moon causes it."}])
    assert {row["to"]["is"] for row in held.look(made["keys"]["tide"])["relationships"]} == {"Seafaring", "Meteorology"}  # in two fields, and in neither alone
    loose = held.keep(say(mind, "y"), [{"as": "eddy", "name": "Eddy", "description": "A turning of water against the current.", "because": "It came up."}])
    assert loose["status"] == "kept" and held.look(find="eddy current")["in_the_graph"][0]["is"] == "Eddy"  # found without hanging from anything
    assert next(row for row in held.look()["catalogue"] if row["key"].startswith("s-domains"))["directly_related"] == 4


def test_a_name_that_is_held_already_is_asked_about_and_nothing_is_kept_in_part(web):
    mind, said, keys = web
    held, turn = graph.Graph(mind), say(mind, "z")
    before = held.engine.store.revision()
    asked = held.keep(turn, [{"name": "river as Pattern", "description": "Something else entirely.", "because": "Again."}])
    assert asked["status"] == "which?" and asked["resembles"][0]["key"] == keys["pattern"]
    with pytest.raises(ValueError, match="nothing that this mind holds"):
        held.keep(turn, [{"name": "Delta", "description": "Where a river ends.", "because": "New."}], [{"from": "Delta", "to": "s-none", "label": "a", "meaning": "b", "because": "c"}])
    assert held.engine.store.revision() == before
    again = held.keep(turn, [{"name": "River as pattern", "description": "The river is a lasting form that different water takes on.", "because": "Said twice."}])
    assert again["status"] == "unchanged" and held.engine.store.revision() == before
    other = held.keep(turn, [{"name": "River as pattern", "description": "A knitting design.", "because": "Another thing.", "distinct_because": "It is a textile."}])
    assert other["status"] == "kept" and list(other["keys"].values())[0].split("@")[0] != keys["pattern"].split("@")[0]


def test_a_corrected_memory_shows_which_relationships_were_said_of_it_as_it_was(web):
    mind, said, keys = web
    held, turn = graph.Graph(mind), say(mind, "q")
    made = held.keep(turn, [], [{"as": "on", "from": keys["pattern"], "to": said, "label": "puts in general what is said in", "meaning": "The remark is one case of the position.", "because": "It names a river."}])
    controls.correct(mind, said, "A river is the course that the water keeps to.")
    held = graph.Graph(mind)
    row, = (row for row in held.look(said)["relationships"] if row["relationship"] == made["keys"]["on"])
    assert row["changed_since"] == [f"{said}@1"] and row["to"]["is"].startswith("A river is the pattern")
    assert held.look(refs.of(mind, "memory", said))["is"] == "A river is the course that the water keeps to."


def test_things_are_retired_and_withdrawn_without_erasing_anybodys_view(web):
    mind, said, keys = web
    held, turn = graph.Graph(mind), say(mind, "The pattern outlives its water.")
    other = held.keep(turn, [], [{"key": keys["tension"], "label": "outlives", "meaning": "The pattern is what remains.", "because": "Hana said so.", "holder": "speaker", "quote": "The pattern outlives its water."}])
    now = list(other["keys"].values())[0]
    with pytest.raises(ValueError, match="Somebody else still"):
        held.keep(turn, [], [{"key": now, "do": "retire", "because": "I no longer hold it."}])
    held.keep(turn, [], [{"key": now, "do": "withdraw", "because": "I no longer hold it."}])
    shown = held.look(now.split("@")[0])
    assert [(row["as_understood_by"], row["standing"]) for row in shown["means"]] == [("Abigail", "withdrawn"), ("Hana", "stated")]


def test_the_index_is_only_derived(web):
    mind, _, keys = web
    held = graph.Graph(mind)
    before = held.look(find="river water")
    assert held.engine.store.check()["index_matches_log"] and held.look(find="river water") == before


def test_a_model_cannot_speak_for_the_code(web):
    from keturah import capability

    mind, _, keys = web
    _, handlers = graph.tools(capability, mind)
    for given in ({"_visible": {"session": "x", "turn": "y", "handle": "z"}, "things": [{"name": "a"}]}, {"turn": "t", "things": [{"_key": "s-premises", "name": "a"}]}):
        assert "There is no _" in handlers["abigail.graph_keep"](**given)["reason"]
