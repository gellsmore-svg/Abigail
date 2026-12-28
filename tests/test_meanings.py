"""The graph as it is shown and sent: what may leave, what a program sees, and what an older or paused mind does with it. All invented."""

import json

import pytest
from test_bounds import closed, said
from test_exchange import LARCH, pair  # noqa: F401
from test_minds import home, pytestmark, run  # noqa: F401
from test_tasks import say

from abigail import briefing, graph, navigation, semantics_cli, view


def joined(mind, first, second, meaning="The stern post takes the strain that the keel passes on.", **more):
    """Two things with their grounds, and a relationship between them."""
    held = graph.Graph(mind)
    done = held.keep(say(mind, "Go on."), [{"as": name, "name": title, "description": f"{title} of the boat.", "because": "It came up.", "grounds": [ground]} for name, title, ground in (("a", "Keel", first), ("b", "Stern post", second))],
                     [{"as": "r", "from": "a", "to": "b", "label": "bears on", "meaning": meaning, "because": "It follows.", "carries": "to the second", "grounds": [first], **more}])
    assert done["status"] == "kept", done
    return done["keys"]


def told(mind, about="keel stern post strain"):
    made = briefing.compose(mind, about)
    return made["briefing"].get("meanings", []), made


def test_a_relationship_goes_with_what_it_rests_on_and_says_whose_meaning_it_is(pair):  # noqa: F811
    mind, _ = pair
    keel, stern = said(mind, "The keel is cracked near the stern post."), said(mind, "The stern post was replaced.")
    joined(mind, keel, stern)
    graph.Graph(mind).keep(say(mind, "x"), [], [{"from": keel, "to": stern, "label": "may explain", "meaning": "A cracked keel would work a stern post loose.", "because": "It fits.", "standing": "candidate", "grounds": [keel, stern]}])
    rows, made = told(mind)
    rows = {row["means"][0]["label"]: row for row in rows}
    assert set(rows) == {"bears on", "may explain"} and rows["may explain"]["means"][0]["standing"] == "candidate" and rows["may explain"]["means"][0]["as_understood_by"] == "Abigail"
    assert "would work a stern post loose" in briefing.written(made["briefing"]) and "says nothing about how much the mind holds" in made["briefing"]["how_to_read"]


@pytest.mark.parametrize("way", ["ground", "earlier", "end"])
def test_nothing_in_the_graph_leaves_that_rests_on_what_has_to_stay(pair, way):  # noqa: F811
    from test_exchange import keep

    mind, place = pair
    keel, stern = said(mind, "The keel is cracked near the stern post."), said(mind, "The stern post was replaced.")
    secret = keep(mind, closed(place, mind), LARCH)["reference"][1]
    held = graph.Graph(mind)
    row = {"from": keel, "to": stern, "label": "may explain", "meaning": "A cracked keel would work a stern post loose.", "because": "It fits.", "standing": "candidate", "grounds": [keel, stern]}
    if way == "ground":
        held.keep(say(mind, "x"), [], [{**row, "grounds": [keel, secret]}])
    elif way == "end":
        held.keep(say(mind, "x"), [{"as": "t", "name": "Repair plan", "description": "How it is to be mended.", "because": "x", "grounds": [secret]}], [{**row, "to": "t"}])
    else:
        key = held.keep(say(mind, "x"), [], [{"as": "r", **row, "grounds": [keel, secret]}])["keys"]["r"].split("@")[0]
        held.keep(say(mind, "y"), [], [{"key": key, **{name: row[name] for name in ("label", "because", "standing", "grounds")}, "meaning": "The crack and the loose post go together."}])
    rows, made = told(mind)
    assert rows == [] and made["left_out"]["may_not_leave"] >= 1
    assert "Repair plan" not in json.dumps(made["briefing"])


def test_a_program_sees_the_graph_the_thinking_and_the_counts(pair):  # noqa: F811
    from abigail import cognition

    mind, _ = pair
    keel, stern = said(mind, "The keel is cracked near the stern post."), said(mind, "The stern post was replaced.")
    keys = joined(mind, keel, stern)
    work = cognition.Cognition(mind).begin(say(mind, "Think."), "research", "Whether the keel can be scarfed", "It was open.", [keel])
    seen = view.View(mind)
    listed = seen.graph()["catalogue"]
    assert any(row["is"] == "Metaphysical Premises" for row in listed) and all(row["ref"] for row in listed)
    one = seen.graph(keys["a"])
    assert one["relationships"][0]["means"][0]["meaning"].startswith("The stern post takes") and one["relationships"][0]["ref"] and one["a_change_bears_on"]["items"][0]["ref"]
    assert seen.graph(find="stern post")["in_the_graph"]
    counted = seen.mind_itself()
    assert next(row for row in counted["measures"] if row["unit"] == "memories")["count"] == 2
    assert seen.mind_itself("changes", since="1")["counts"]["relationships_added"] >= 1
    doing = seen.thinking()
    assert doing["undertakings"][0]["matter"].startswith("Whether the keel") and doing["order"]["groups"][0][0]["ref"] and doing["to_go_on_with"][0]["undertaking"] == work["id"] and doing["a_day"] == 0
    for ref in (one["ref"], one["relationships"][0]["ref"], doing["undertakings"][0]["ref"], keel):
        node = navigation.Navigator(mind).look(ref)
        assert node["current"] is not None and node["links"], ref  # everything can be walked with the same steps
    near = navigation.Navigator(mind).walk(navigation.Navigator(mind)._full(keys["a"]), 2, 60)
    assert "Stern post" in json.dumps(near)


def test_a_person_can_read_it_in_a_terminal_and_export_it(pair, tmp_path, capsys):  # noqa: F811
    mind, _ = pair
    keel, stern = said(mind, "The keel is cracked near the stern post."), said(mind, "The stern post was replaced.")
    keys = joined(mind, keel, stern)
    held = graph.Graph(mind)
    held.keep(say(mind, "z"), [], [{"key": keys["r"].split("@")[0], "label": "bears on", "meaning": "Only when under way does the post take the strain of the keel.", "because": "At rest there is none.", "carries": "to the second"}])
    assert "Metaphysical Premises" in semantics_cli.told(held.look())
    text = semantics_cli.told(held.look(keys["b"], history=True, follow=True))
    assert "Only when under way" in text
    changed = semantics_cli.told(view.View(mind).mind_itself("changes", since="1"))
    assert "bears on" in changed
    assert all(semantics_cli.told(view.View(mind).mind_itself(part)) for part in ("measures", "capabilities", "sample", "recount", "literacy"))
    copy = semantics_cli.export(mind)
    assert any(len(row["history"]) == 2 for row in copy["relationships"]) and copy["description"]["measures"]
    assert "memories" in run(capsys, "semantics", "measures") and "Keel" in run(capsys, "semantics", "find", "keel")
    run(capsys, "semantics", "export", str(tmp_path / "copy.json"))
    assert json.loads((tmp_path / "copy.json").read_text(encoding="utf-8"))["kind"] == "semantic inspection"
    assert "nothing to think about" in run(capsys, "think", "--list")
