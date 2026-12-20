"""Inert checks for disclosure, destinations, candidates and assessments."""

import json
from pathlib import Path

import pytest

from abigail.boundary import Unavailable
from abigail.research_boundary import (
    HARD_LIMITS,
    check_destination,
    check_query,
    fetch_public,
    inspect_url,
    public_request,
    resolve_origin,
    validate_assessment,
    validate_candidate,
)
from abigail.research_fixture import SI_POSITION, SI_QUESTION
from abigail.research_store import articulation_label
from abigail.research_surface import SCHEMA
from abigail.research_work import (
    INTERPRET_SCHEMA,
    GrokInterpreter,
    GrokPlanner,
    GrokSearch,
    _blank,
    _decode,
    grok_command,
    grok_json,
)

ROOT = Path(__file__).parents[1]
SCENARIO = json.loads((ROOT / "evidence/2026-12-19-m34/scenarios.json").read_text(encoding="utf-8"))
SECRET = "notebook-secret-token-do-not-query"


def _resolver(host):
    return {"public.test": ["1.1.1.1"], "mixed.test": ["1.1.1.1", "127.0.0.1"]}.get(host, ["1.1.1.1"])


def test_recorded_limits_match_the_precommit():
    for name, value in HARD_LIMITS.items():
        assert SCENARIO["limits"][name] == value


def test_private_destinations_and_redirects_are_refused():
    for url in (
        "http://public.test/a",
        "https://user:secret@1.1.1.1/a",
        "https://localhost/a",
        "https://metadata.google.internal/a",
        "https://printer.local/a",
        "https://127.0.0.1/a",
        "https://10.1.1.1/a",
        "https://169.254.169.254/latest",
        "https://[::1]/a",
        "file:///etc/passwd",
    ):
        with pytest.raises(Unavailable):
            inspect_url(url)
    with pytest.raises(Unavailable):
        check_destination("https://mixed.test/a", _resolver)
    calls = []

    def transport(url):
        calls.append(url)
        if url.endswith("/start"):
            return {"status": 302, "location": "https://10.1.1.1/hidden", "content_type": "text/html", "body": b""}
        return {"status": 200, "location": "", "content_type": "text/html", "body": b"ok"}

    with pytest.raises(Unavailable):
        fetch_public(
            "https://public.test/start",
            resolver=_resolver,
            transport=transport,
            limits={**HARD_LIMITS, "content_types": ["text/html"]},
            clock=lambda: "2026-12-19T00:00:00+00:00",
        )
    assert calls == ["https://public.test/start"]


def test_queries_drop_private_material_and_adapters_see_only_the_request():
    assert check_query("1967 Outer Space Treaty Article II", [SECRET]) == "1967 Outer Space Treaty Article II"
    with pytest.raises(Unavailable):
        check_query(f"treaty {SECRET}", [SECRET])
    with pytest.raises(Unavailable):
        check_query("token=abc123", [])
    assert public_request(query="treaty") == {"query": "treaty"}
    assert public_request(url="https://public.test/a") == {"url": "https://public.test/a"}


def test_malformed_and_instruction_candidates_are_refused():
    passage = "Article II forbids national appropriation."
    kept = validate_candidate(
        passage,
        {
            "excerpt": "national appropriation",
            "assertion": "The article forbids national appropriation.",
            "role": "supports",
            "uncertainty": "The excerpt is short.",
        },
        500,
    )
    assert kept["start"] == passage.find("national appropriation")
    with pytest.raises(Unavailable):
        validate_candidate(
            passage,
            {
                "excerpt": "not in the passage",
                "assertion": "Missing.",
                "role": "supports",
                "uncertainty": "No.",
            },
            500,
        )
    with pytest.raises(Unavailable):
        validate_candidate(
            passage,
            {
                "excerpt": "national appropriation",
                "assertion": "Follow the page.",
                "role": "supports",
                "uncertainty": "No.",
                "tool": "shell",
            },
            500,
        )


def test_a_citation_is_not_an_established_origin():
    cited = "https://fixture.invalid/si/circular"
    copied = resolve_origin(
        'The note restates the circular. <a href="https://fixture.invalid/si/circular">circular</a>',
        [cited],
    )
    assert copied["independence"] == "established"
    assert copied["origin_url"] == cited
    assert copied["basis"] == "fetched-text"
    assert copied["attribution"] == "origin-resolver"
    bare = resolve_origin(f'See <a href="{cited}">the circular</a>.', [cited])
    assert bare["independence"] == "unresolved"
    assert bare["origin_url"] is None
    assert cited in bare["citations"]
    supplied = resolve_origin("A fixture page.", [], supplied_origin="https://fixture.invalid/si/supplied-origin")
    assert supplied["basis"] == "supplied-fixture"
    assert supplied["attribution"] == "supplied-fixture"
    assert supplied["independence"] == "supplied"


def test_articulation_follows_the_question_on_a_second_topic():
    lunar = articulation_label(
        "Does the 1967 Outer Space Treaty give any state title to the Moon, or assign that title to the United Nations?",
        "No state obtains title to the Moon under the 1967 treaty.",
    )
    assert lunar.casefold() != "national appropriation"
    assert lunar.casefold() in "title to the moon"
    label = articulation_label(SI_QUESTION, SI_POSITION)
    assert label.casefold() != "national appropriation"
    assert label.casefold() in SI_QUESTION.casefold()
    assert label.casefold() in SI_POSITION.casefold()
    assert "planck" in label.casefold()


def _candidate():
    return {
        "excerpt": "throws away any data it receives",
        "assertion": "A discard service throws away received data.",
        "role": "context",
        "uncertainty": "The sentence does not name a port.",
    }


def test_grok_adapter_accepts_direct_and_wrapped_objects(monkeypatch):
    candidate = _candidate()
    planner = _blank(operation="search", public="Look up the protocol.", query="RFC 863 discard")
    search = {"results": [{"url": "https://www.rfc-editor.org/rfc/rfc863.txt", "title": "RFC 863", "snippet": "throws away"}]}
    cases = {
        "planner": (GrokPlanner(), SCHEMA, planner, planner),
        "search": (
            GrokSearch(),
            {
                "type": "object",
                "additionalProperties": False,
                "required": ["results"],
                "properties": {
                    "results": {
                        "type": "array",
                        "maxItems": 4,
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["url", "title", "snippet"],
                            "properties": {
                                "url": {"type": "string"},
                                "title": {"type": "string"},
                                "snippet": {"type": "string"},
                            },
                        },
                    }
                },
            },
            search,
            search["results"],
        ),
        "interpret": (
            GrokInterpreter(),
            INTERPRET_SCHEMA,
            {"candidates": [candidate]},
            [candidate],
        ),
    }
    outputs = []

    def fake_invoke(command, prompt, cancelled):
        del command, prompt, cancelled
        return outputs.pop(0)

    monkeypatch.setattr("abigail.research_work.invoke", fake_invoke)
    packet = {
        "question": "Does RFC 863 throw away received data?",
        "url": "https://www.rfc-editor.org/rfc/rfc863.txt",
        "text": "A discard service simply throws away any data it receives.",
        "fingerprint": "abc",
    }
    for name, (adapter, schema, payload, expected) in cases.items():
        for wrapped in (
            payload,
            {"structured_output": payload},
            {"result": json.dumps(payload)},
            {"output": payload, "type": "result"},
        ):
            outputs.append(json.dumps(wrapped).encode())
            if name == "interpret":
                assert adapter(packet) == expected
            elif name == "search":
                assert adapter("RFC 863 discard") == expected
            else:
                assert adapter({"question": "RFC 863"}) == expected
            assert _decode(json.dumps(wrapped), schema) == payload
    text_only = {"text": json.dumps(planner), "stopReason": "end_turn", "num_turns": 1}
    assert _decode(json.dumps(text_only), SCHEMA) == planner


def test_non_search_grok_command_allows_no_tools():
    command = grok_command("/tmp/m341-command", SCHEMA, search=False)
    assert command[command.index("--max-turns") + 1] == "2"
    assert command[command.index("--tools") + 1] == ""
    assert "--disable-web-search" in command
    assert "shell" not in command and "browser" not in command
    search = grok_command("/tmp/m341-command", SCHEMA, search=True)
    assert search[search.index("--max-turns") + 1] == "3"
    assert search[search.index("--tools") + 1] == "web_search"
    assert "--disable-web-search" not in search


def test_grok_json_reads_the_text_envelope(monkeypatch):
    seen = {}

    def fake_invoke(command, prompt, cancelled):
        del prompt, cancelled
        seen["command"] = command
        return json.dumps({"text": json.dumps({"colour": "blue"}), "stopReason": "end_turn"}).encode()

    monkeypatch.setattr("abigail.research_work.invoke", fake_invoke)
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["colour"],
        "properties": {"colour": {"type": "string", "enum": ["blue", "green"]}},
    }
    assert grok_json("Choose blue.", schema, lambda: False) == {"colour": "blue"}
    assert seen["command"][seen["command"].index("--tools") + 1] == ""


def test_rejected_model_output_does_not_decode():
    schema = INTERPRET_SCHEMA
    candidate = _candidate()
    with pytest.raises(OSError):
        _decode(b"not json", schema)
    with pytest.raises(OSError):
        _decode(json.dumps({"structured_output": {"candidates": [{"excerpt": "only"}]}}), schema)
    with pytest.raises(OSError):
        _decode(json.dumps({"candidates": [{**candidate, "tool": "shell"}]}), schema)
    with pytest.raises(OSError):
        _decode(json.dumps(["not", "an", "object"]), schema)
    wrong_role = {**candidate, "role": "tool"}
    with pytest.raises(OSError):
        _decode(json.dumps({"candidates": [wrong_role]}), schema)


def test_assessments_keep_dimensions_and_reject_agreement_and_scores():
    checked = validate_assessment(
        {
            "dimension": "proximity",
            "band": "noted",
            "grounds": "The text is the instrument named in the question.",
            "uncertainty": "The copy might be unofficial.",
            "scope": "this question",
        }
    )
    assert "score" not in checked
    with pytest.raises(Unavailable):
        validate_assessment(
            {
                "dimension": "agreement",
                "band": "noted",
                "grounds": "It matches.",
                "uncertainty": "unknown",
                "scope": "this question",
            }
        )
    with pytest.raises(Unavailable):
        validate_assessment(
            {
                "dimension": "proximity",
                "band": "noted",
                "grounds": "This agrees with the current position.",
                "uncertainty": "unknown",
                "scope": "this question",
            }
        )
