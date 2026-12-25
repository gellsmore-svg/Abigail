"""An enquiry into the biblical text, from the question to its reconsideration.

The passages are real. What the assertions say is only as much as each test needs.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from abigail import enquiry, everyday, installer, retention, suppliers
from abigail.interactive import LocalMind

ROOTS = {name: os.environ.get(f"ABIGAIL_M2_{name.upper()}_ROOT") for name in suppliers.RUNTIME}
NEEDED = {name: root for name, root in ROOTS.items() if "may_be_missing" not in suppliers.MANIFEST[name]}
pytestmark = pytest.mark.skipif(not all(NEEDED.values()), reason="set the five ABIGAIL_M2_*_ROOT variables")

VERSES = {
    "John.15.4": {"english": "Just as no branch can bear fruit by itself unless it remains in the vine, neither can you "
                             "bear fruit unless you remain in Me.", "original": "καθως το κλημα ου δυναται καρπον φερειν"},
    "John.15.6": {"english": "If anyone does not remain in Me, he is like a branch that is thrown away and withers.",
                  "original": "εαν μη τις μεινη εν εμοι εβληθη εξω"},
    "Rom.11.18": {"english": "You do not support the root, but the root supports you.",
                  "original": "ου συ την ριζαν βασταζεις αλλα η ριζα σε"},
    "Rom.11.23": {"english": "God is able to graft them in again.", "original": "δυνατος γαρ εστιν ο θεος"},
}
QUESTION = "Do the vine and the olive tree describe the same kind of dependence?"


@pytest.fixture
def mind(tmp_path, monkeypatch):
    monkeypatch.setattr(installer, "fetch_all", lambda names, place, missing: {name: Path(ROOTS[name]) for name in names if ROOTS[name]})
    monkeypatch.setenv("ABIGAIL_PARTICIPANT", "Rowan")
    corpus = tmp_path / "corpus.json"
    corpus.write_text(json.dumps({
        "verses": VERSES,
        "stated": {"Rom.11.18": [{
            "known_by": "textually_explicit", "acceptance": "proposed", "type": "sustenance",
            "revision": "says:olive-root-bears-branches@1", "statement": "The root bears the branches.",
            "participants": [{"is": "thing:olive-root", "role": "bears"}]}]},
        "resembling": [{"from": "Rom.11.18", "score": 20.0, "above_chance": True, "shared": ["κλάδος (2798)"]}],
    }))
    local = LocalMind(tmp_path / "mind")
    program = Path(__file__).with_name("fake_ed.py")
    if sys.platform == "win32":  # which starts no script by its first line
        (tmp_path / "fake_ed.cmd").write_text(f'@"{sys.executable}" "{program}" %*\n')
        program = tmp_path / "fake_ed.cmd"
    everyday.setup(local, domain="Reading John and Romans", ed=program, corpus=corpus)
    local.corpus = corpus
    return local


def work(mind):
    return enquiry.Enquiry(mind, enquiry.Ed(**enquiry.configured(mind)))


def turn(mind, prompt=QUESTION, session="s"):
    mind.event({"hook_event_name": "UserPromptSubmit", "session_id": session, "turn_id": "t", "prompt": prompt})
    return next(row["handle"] for row in map(json.loads, (p.read_text() for p in (mind.home / "turns").glob("*.json")))
                if row["session"] == session)


def begin(mind):
    return work(mind).open(
        QUESTION, "It affects how both passages are read.", "John 15 and Romans 11", "Both say one thing.",
        "They differ in what is joined and how.", "Whether each passage states its own basis.", "A passage is read differently.",
        turn(mind), quote=QUESTION)["enquiry"]


def claim(name, document, excerpt, role="supports", assertion=None):
    return {"name": name, "document": document, "excerpt": excerpt, "role": role,
            "assertion": assertion or f"This verse gives a ground called {name}.", "uncertainty": "Read in translation."}


def reads(mind, job, *references):
    return [row["document"] for row in work(mind).consult(job, "passages", list(references))["documents"]]


def conclude(mind, job, claims, session="s", **options):
    return work(mind).conclude(job, "position", claims, options.pop("statement", "Both passages state dependence."),
                               "A cited verse changes.", turn(mind, session=session), evidence="vine",
                               uncertainty="Only two passages were read.", because="Each says so of its own image.",
                               **options)


VINE, ROOT = "unless it remains in the vine", "the root supports you"


def published(mind):
    job = begin(mind)
    john, romans = reads(mind, job, "John.15.4-6", "Rom.11.18-23")
    result = conclude(mind, job, [
        claim("vine", john, VINE), claim("root", romans, ROOT),
        claim("again", romans, "God is able to graft them in again.", "undermines")],
        corroboration="root", objection="again", beyond_one_book=True)
    assert result["status"] == "published"
    return job, john, romans, result


def test_a_position_rests_on_exact_passages_and_a_fresh_session_finds_it(mind):
    job, john, romans, result = published(mind)
    assert result["memory"]["status"] == "retained"
    shown = work(mind).read(job)
    assert shown["answer"]["strongest_evidence"]["document"] == john
    assert shown["answer"]["corroboration"]["document"] == romans
    assert {row["basis"] for row in shown["documents"]} == {"text"}
    asked = json.loads(mind.corpus.read_text())["sessions"][shown["ed"]["sessions"][0]["id"]]
    assert asked["closed"] and asked["asked"]["external"] == {"system": "abigail", "inquiry_id": job}
    assert "Both passages state" not in json.dumps(asked), "Ed is not told what Abigail concluded"
    context = mind.event({"hook_event_name": "UserPromptSubmit", "session_id": "later", "turn_id": "1",
                          "prompt": "What did we decide about dependence in the olive tree passages?"})
    assert job in context and "Both passages state dependence" in context


def test_shared_wording_cannot_carry_a_position(mind):
    job = begin(mind)
    john, = reads(mind, job, "John.15.4")
    found = work(mind).consult(job, "resembling", ["John.15.4"])["documents"][0]
    assert found["basis"] == "lexical" and found["works"] == ["Rom"]
    claims = [claim("vine", john, VINE), claim("shared", found["document"], "shares κλάδος (2798)")]
    with pytest.raises(ValueError, match="does not establish a relationship"):
        conclude(mind, job, claims, corroboration="shared", limit="Two books.", beyond_one_book=True)
    assert work(mind).read(job)["positions"] == 0


def test_two_readings_of_one_book_are_one_witness(mind):
    job = begin(mind)
    first, = reads(mind, job, "John.15.4")
    second, = reads(mind, job, "John.15.6")
    claims = [claim("vine", first, VINE), claim("other", second, "thrown away and withers")]
    with pytest.raises(ValueError, match="different established origin"):
        conclude(mind, job, claims, corroboration="other", limit="One book.", beyond_one_book=True)
    assert conclude(mind, job, claims, limit="John only.")["status"] == "published"


def test_a_changed_passage_reopens_only_what_rests_on_it(mind):
    job, john, romans, first = published(mind)
    assert work(mind).read(job, check=True, turn=turn(mind))["checked"]["changed"] == []
    corpus = json.loads(mind.corpus.read_text())
    corpus["verses"]["Rom.11.18"]["english"] = "It is not you who carry the root. The root carries you."
    mind.corpus.write_text(json.dumps(corpus))
    seen = work(mind).read(job, check=True, turn=turn(mind))
    assert [row["document"] for row in seen["checked"]["changed"]] == [romans]
    assert seen["answer"]["standing"] == "awaiting-reconsideration" and seen["answer"]["strongest_evidence"] is None
    assert {row["document"]: row["status"] for row in seen["claims"]} == {john: "active", romans: "pending"}
    held = work(mind).read(job, revision=1)["answer"]
    assert held["position"] == "Both passages state dependence." and held["corroboration"]["standing"] == "pending"
    assert "Awaiting reconsideration" in retention.retained(mind, 1)[0]["statement"]
    again = conclude(mind, job, [claim("vine", john, VINE), claim("root", romans, "The root carries you.")],
                     statement="Both passages still state dependence.", corroboration="root",
                     limit="Two passages.", beyond_one_book=True, session="later")
    assert again["status"] == "published" and again["reconsidered"] and again["revision"] == 2
    assert again["memory"]["reference"][1] == first["memory"]["reference"][1], "one record in memory, with its history"
    assert work(mind).read(job)["answer"]["changed"]["source_changed"] == [romans]
    assert work(mind).read(job, revision=1)["answer"]["position"] == "Both passages state dependence."


def test_stopping_says_what_is_missing_and_is_remembered(mind):
    job = begin(mind)
    stopped = work(mind).conclude(job, "stop", [], "Neither passage has been read yet.", "The passages are read.", turn(mind))
    assert stopped["status"] == "stopped" and stopped["memory"]["status"] == "retained"
    assert work(mind).read()["enquiries"][0]["reopen_when"] == "The passages are read."
    assert reads(mind, job, "John.15.4"), "a stopped enquiry can be taken up again"


def test_the_words_must_be_there(mind):
    job = begin(mind)
    john, = reads(mind, job, "John.15.4")
    with pytest.raises(ValueError, match="copy the excerpt exactly"):
        conclude(mind, job, [claim("vine", john, "the vine is Israel")], limit="John only.")
    with pytest.raises(ValueError, match="your own words"):
        conclude(mind, job, [claim("vine", john, VINE, assertion=f"It says {VINE}.")], limit="John only.")
    assert work(mind).read(job)["claims"] == []


def listed(mind):
    """Ask the real tool server, as a host does."""
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
    done = subprocess.run(mind.command("mcp"), input="".join(json.dumps(item) + "\n" for item in messages),
                          capture_output=True, text=True, timeout=30, check=True)
    return {tool["name"] for line in done.stdout.splitlines() for tool in json.loads(line)["result"].get("tools", [])}


def test_tools_are_offered_only_with_ed(mind):
    offered = {f"abigail.enquiry_{name}" for name in enquiry.ACTIONS}
    assert offered <= listed(mind)
    assert "Ed, a reference system" in retention.guidance(mind)
    profile = json.loads(mind.profile.read_text())
    del profile["ed"]
    mind.profile.write_text(json.dumps(profile))
    assert "Ed, a reference system" not in retention.guidance(mind)
    assert not offered & listed(mind)


def test_recall_returns_a_whole_record(mind):
    handle = turn(mind)
    statement = "The olive tree passage concerns two peoples. " * 10 + "It does not name the root."
    retention.retain(mind, statement, "question", "self", {"intentionality": "Reading."}, turn=handle)
    assert "It does not name the root." in mind.recall("olive")["candidates"][0]["text"]
