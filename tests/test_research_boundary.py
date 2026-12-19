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
    validate_assessment,
    validate_candidate,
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
