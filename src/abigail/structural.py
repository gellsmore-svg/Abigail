"""Deterministic structural reasoner: proves plumbing, not cognition.

It applies three generic heuristics with no knowledge of the fixture's
targets, and its output must never be reported as evidence of understanding:

1. consult every unread authorised document;
2. when a code-like term (e.g. ``Q7``) used in one document is defined in
   another, record the relation, pose an internal enquiry about its bearing,
   and reopen contributions that rest on the use but not on the definition;
3. when a participant's attributed statement overlaps materially with a
   held or provisional contribution it is not yet part of, reopen that
   contribution with the statement as a new ground.
"""

from __future__ import annotations

import re

_CODE = re.compile(r"\b[A-Z][0-9]+\b")
_DEFINES = r"^\W*{t}\b|\b{t}\b\s+(records|means|denotes|indicates|signifies)\b"
_STOP = {"which", "their", "there", "these", "those", "about", "would", "could", "should", "where", "after"}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{5,}", text.lower()) if w not in _STOP}


class StructuralReasoner:
    name = "structural-stub"

    def reflect(self, material: dict) -> dict:
        statements = material["statements"]
        contributions = material["contributions"]
        proposal = {
            "consult": [u["handle"] for u in material["unread"]],
            "contributions": [],
            "links": [],
            "enquiries": [],
        }
        if proposal["consult"]:
            return proposal

        for use, used in statements.items():
            for term in sorted(set(_CODE.findall(used["text"]))):
                if re.search(_DEFINES.format(t=re.escape(term)), used["text"]):
                    continue
                for define, defined in statements.items():
                    if defined["document"] == used["document"]:
                        continue
                    if not re.search(_DEFINES.format(t=re.escape(term)), defined["text"]):
                        continue
                    relation = f"term-{term}-{use}-{define}"
                    proposal["contributions"].append(
                        {
                            "handle": relation,
                            "statement": f'{term} in {use} is defined by {define}: "{defined["text"]}"',
                            "role": "relation",
                            "adoption": "held",
                            "grounds": [use, define],
                            "reason": "The same code is used in one document and defined in another.",
                        }
                    )
                    dependants = [k for k, c in contributions.items() if use in c["support"]]
                    proposal["enquiries"].append(
                        {
                            "question": f"How does the definition of {term} in {define} bear on understanding resting on {use}?",
                            "about": [use, define],
                            "resolution_value": {
                                "judgement": "high" if dependants else "low",
                                "reason": f"{len(dependants)} contribution(s) rest on {use}.",
                            },
                            "ask_participant": {
                                "whom": None,
                                "warranted": False,
                                "reason": "Answerable from authorised evidence already held; no participant is needed.",
                            },
                        }
                    )
                    for key in dependants:
                        if define in contributions[key]["support"]:
                            continue
                        proposal["contributions"].append(
                            {
                                "revises": key,
                                "statement": contributions[key]["statement"],
                                "adoption": "unresolved",
                                "grounds": [define, relation],
                                "uncertainty": f"Rests on {use}, whose term {term} is defined in {define}; "
                                "the earlier reading is not established by that ground alone.",
                                "reason": "A definition bearing on a ground was found.",
                            }
                        )
                        proposal["links"].append(
                            {
                                "relation": "qualifies",
                                "subject": relation,
                                "object": key,
                                "reason": "Definition of a term in a ground.",
                            }
                        )

        for handle, said in statements.items():
            if not said["speaker"]:
                continue
            for key, contribution in contributions.items():
                if (
                    contribution["adoption"] not in ("held", "provisional")
                    or handle in contribution["support"]
                ):
                    continue
                if len(_words(said["text"]) & _words(contribution["statement"])) >= 2:
                    proposal["contributions"].append(
                        {
                            "revises": key,
                            "statement": contribution["statement"],
                            "adoption": "unresolved",
                            "grounds": [handle],
                            "uncertainty": f'{said["speaker"]} stated: "{said["text"]}". Earlier account retained.',
                            "reason": "An attributed statement bears on this contribution.",
                        }
                    )
        return proposal
