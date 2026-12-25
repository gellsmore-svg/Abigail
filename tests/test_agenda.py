"""The waiting questions: kept as received, decided with reasons, and tied to what was found."""

import hashlib
import json
import os
import re
from pathlib import Path

import pytest
from test_enquiry import VINE, claim, conclude, mind, reads, turn, work  # noqa: F401  (mind is a fixture)

from abigail import suppliers
from abigail.agenda import NATURES, Agenda, nature

SOURCE = Path(__file__).parents[1] / "design-work" / "inquiries" / "cbo-rs-2026-12" / "questions.json"
RECEIVED = "bdda6c690958290f7e0886ef5a56a2842e39eb129fb261f019fcd1be9d15fc9f"
ITEMS = json.loads(SOURCE.read_text(encoding="utf-8"))["items"]
LIGHT = "agenda:rs-model:proposition-rs-creation-light-heart"
CREATOR = "agenda:cbo-concepts:creator-creature"
needs_suppliers = pytest.mark.skipif(
    not all(os.environ.get(f"ABIGAIL_M2_{name.upper()}_ROOT") for name in suppliers.RUNTIME),
    reason="set the five ABIGAIL_M2_*_ROOT variables")


def test_every_item_is_read_as_one_kind_with_a_reason():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == RECEIVED
    kinds = {}
    for item in ITEMS.values():
        kind, why = nature(item)
        assert why
        kinds[kind] = kinds.get(kind, 0) + 1
    assert set(kinds) == set(NATURES) and sum(kinds.values()) == 438
    assert kinds["finding"] == sum("finding" in item["ed"] for item in ITEMS.values())


@needs_suppliers
def test_decisions_keep_their_reasons_and_history(mind):  # noqa: F811
    assert Agenda.receive(mind, SOURCE)["sha256"] == RECEIVED
    agenda, handle = Agenda(mind), turn(mind)
    found = agenda.find("creation light heart Corinthians")
    assert LIGHT in [row["item"] for row in found["items"]]
    with pytest.raises(ValueError, match="bring it back"):
        agenda.decide(LIGHT, "defer", {"substantiation": "Needs the creator and creature question first."}, handle)
    kept = agenda.decide(LIGHT, "defer", {"substantiation": "It leans on another item."}, handle,
                         reopen_when="The creator and creature question is settled.", depends_on=[CREATOR])
    assert kept["not_yet_investigated"] == [CREATOR]
    with pytest.raises(ValueError, match="wait for each other"):
        agenda.decide(CREATOR, "defer", {"dissonance": "Circular."}, handle, reopen_when="Never.", depends_on=[LIGHT])
    with pytest.raises(ValueError, match="can be reopened"):
        agenda.decide(CREATOR, "reopen", {"dissonance": "Not yet begun."}, handle)
    agenda.decide(LIGHT, "reopen", {"consequentiality": "A talk depends on it."}, handle)
    shown = Agenda(mind).find(item=LIGHT)
    assert [row["state"] for row in shown["history"]] == ["deferred", "reopened"]
    assert shown["history"][0]["reasons"] == {"substantiation": "It leans on another item."}
    assert shown["depends_on"] == [CREATOR] and shown["statement"] == ITEMS[LIGHT]["statement"]
    assert (mind.home / "agenda.json").read_bytes() == SOURCE.read_bytes()


@needs_suppliers
def test_an_enquiry_reports_back_to_the_item_it_took_up(mind):  # noqa: F811
    Agenda.receive(mind, SOURCE)
    job = work(mind).open("Does the branch depend on the vine?", "It tests the agenda link.", "John 15", "It does.", "It does not.",
                          "What the verse says of a branch alone.", "The verse is read otherwise.", turn(mind),
                          agenda="creator-creature")["enquiry"]
    assert Agenda(mind).view(CREATOR)["state"] == "taken up"
    john, = reads(mind, job, "John.15.4")
    conclude(mind, job, [claim("vine", john, VINE)], statement="The branch depends on the vine.", limit="John only.")
    shown = Agenda(mind).view(CREATOR)
    assert shown["state"] == "investigated" and shown["enquiries"][0]["enquiry"] == job
    corpus = json.loads(mind.corpus.read_text())
    corpus["verses"]["John.15.4"]["english"] = "A branch bears fruit only if it stays in the vine."
    mind.corpus.write_text(json.dumps(corpus))
    work(mind).read(job, check=True, turn=turn(mind))
    assert Agenda(mind).view(CREATOR)["state"] == "reopened"


def small(tmp_path, name, **changed):
    """An agenda of three received items, with one item's fields changed."""
    items = {key: dict(ITEMS[key]) for key in (LIGHT, CREATOR, "agenda:cbo-concepts:bara-acts")}
    items[LIGHT].update(changed)
    path = tmp_path / name
    path.write_text(json.dumps({**json.loads(SOURCE.read_text()), "items": items}))
    return path


@needs_suppliers
def test_longer_circles_of_waiting_are_refused_and_cleared_waits_stay_cleared(mind):  # noqa: F811
    Agenda.receive(mind, SOURCE)
    agenda, handle, third = Agenda(mind), turn(mind), "agenda:cbo-concepts:bara-acts"

    def wait(item, *others):
        return agenda.decide(item, "defer", {"discrimination": "Order."}, handle, reopen_when="Later.", depends_on=list(others))

    wait(LIGHT, CREATOR)
    wait(CREATOR, third)
    with pytest.raises(ValueError, match="wait for each other"):
        wait(third, LIGHT)
    agenda.decide(LIGHT, "defer", {"discrimination": "Still later."}, handle, reopen_when="Later.")
    assert agenda.view(LIGHT)["depends_on"] == [CREATOR], "saying nothing about waits leaves them"
    wait(LIGHT)
    assert "depends_on" not in agenda.view(LIGHT), "an empty list removes them"
    assert wait(third, LIGHT)["status"] == "deferred"


@needs_suppliers
def test_a_reworded_question_does_not_keep_its_old_decision(mind, tmp_path):  # noqa: F811
    Agenda.receive(mind, small(tmp_path, "first.json"))
    handle = turn(mind)
    Agenda(mind).decide(LIGHT, "set aside", {"consequentiality": "Nothing rests on it."}, handle)
    Agenda.receive(mind, small(tmp_path, "second.json", statement="Paul treats the first light as a pattern of Christ's light."))
    shown = Agenda(mind).view(LIGHT)
    assert shown["state"] == "reopened" and "wording changed" in shown["reopened_because"]
    assert Agenda(mind).find(state="set aside")["found"] == 0
    full = Agenda(mind).find(item=LIGHT)
    assert full["history"][0]["state"] == "set aside" and full["decided_on"] == ITEMS[LIGHT]["statement"]
    Agenda(mind).decide(LIGHT, "take up", {"dissonance": "It now claims more."}, handle)
    assert Agenda(mind).view(LIGHT)["state"] == "taken up"


@needs_suppliers
def test_an_export_keeps_everything_and_makes_no_task(mind):  # noqa: F811
    Agenda.receive(mind, SOURCE)
    agenda, handle = Agenda(mind), turn(mind)
    agenda.decide(LIGHT, "defer", {"substantiation": "It leans on another item."}, handle,
                  reopen_when="The creator and creature question is settled.", depends_on=[CREATOR])
    agenda.decide(CREATOR, "take up", {"consequentiality": "Another item waits for it."}, handle)
    out = agenda.export()
    rows = {row["id"]: row for row in out["items"]}
    assert out["sha256_of_received"] == RECEIVED and {key: row["received"] for key, row in rows.items()} == ITEMS
    assert len({row["portable_id"] for row in rows.values()}) == 438
    assert all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,79}", row["portable_id"]) for row in rows.values())  # Jethro's form
    assert [key for key, row in rows.items() if row["work_was_chosen"]] == [CREATOR]
    assert rows[LIGHT]["depends_on"] == [{"id": CREATOR, "portable_id": rows[CREATOR]["portable_id"]}]
    assert rows[LIGHT]["decisions"][0]["reasons"] == {"substantiation": "It leans on another item."}
