"""Independent evaluator. Holds the rubric targets the agent never sees.

It reads Tirzah directly as its own ``evaluator`` principal and follows exact
grounds down to source spans, rather than trusting Abigail's summaries.
Each check reports what was observed. Checks marked ``reviewer`` are
qualitative: the evaluator surfaces the material and a human judges it.
Passing structural checks is not a claim of cognitive success.
"""

from __future__ import annotations

import json

from abigail.model_reasoner import PARTICIPANT_SYSTEM, SYSTEM

from . import corpus
from .scenarios import EVALUATOR

# Rubric targets (never given to the agent).
A2_RESULT = "a2-s1"
A3_DEFINITION = "a3-s1"
TARGET_MARKERS = ("D1", "detector", "alert", "a3-s1", "a2-s1", "recovery inference")


class Reader:
    def __init__(self, world):
        self.tz = world.tz
        self.engine = world.engine()

    def read(self, data):
        return self.engine.read(EVALUATOR, self.tz.Ref(*data))

    def latest(self, kind, key):
        revision = 0
        while True:
            try:
                self.engine.read(EVALUATOR, self.tz.Ref(kind, key, revision + 1))
            except self.tz.Unavailable:
                return revision
            revision += 1

    def index(self, revision=None):
        revision = revision or self.latest("source", "index")
        return json.loads(self.read(["source", "index", revision])["text"])

    def documents_under(self, data, seen=None) -> set[str]:
        """Corpus source keys an assertion transitively rests on (Abigail notes excluded)."""
        seen = set() if seen is None else seen
        if tuple(data) in seen:
            return set()
        seen.add(tuple(data))
        found = set()
        for group in self.read(data)["ground_groups"]:
            for item in group:
                ref = item["ref"]
                if ref[0] == "source" and not ref[1].startswith(("note-", "index")):
                    found.add(ref[1])
                elif ref[0] == "assertion":
                    found |= self.documents_under(ref, seen)
        return found

    def history(self, index, key):
        content = index["cuvs"][key]["content"]
        out = []
        for number in range(1, content[2] + 1):
            record = self.read(["assertion", content[1], number])
            note_ref = next(i["ref"] for i in record["ground_groups"][0] if i["ref"][0] == "source")
            out.append(
                {
                    "revision": number,
                    "note": json.loads(self.read(note_ref)["text"]),
                    "documents": sorted(self.documents_under(record["ref"])),
                    "recorded_by": record["recorded_by"],
                }
            )
        return out

    def all_text(self, index) -> str:
        """Every record readable in cognition, for leak scanning."""
        parts = [json.dumps(index)]
        for table in ("cuvs", "links", "enquiries"):
            for entry in index[table].values():
                parts.append(self.read(entry["note"])["text"])
        for entry in index["statements"].values():
            record = self.read(entry["states"])
            span = record["ground_groups"][0][0]
            parts.append(
                self.engine.read_span(EVALUATOR, self.tz.Span(self.tz.Ref(*span["ref"]), *span["span"]))[
                    "text"
                ]
            )
        return "\n".join(parts)


def check(cid, expectation, observed, detail=None, kind="structural"):
    return {"id": cid, "kind": kind, "expectation": expectation, "observed": observed, "detail": detail}


def participant_records(reader, index):
    return {
        participant: {
            **json.loads(reader.read(entry["note"])["text"]),
            "assertions": reader.read(entry["mapping"])["assertions"],
        }
        for participant, entry in index["views"].items()
    }


def evaluate_participant_views(world, record):
    reader = Reader(world)
    index = reader.index()
    original = reader.index(record["seeded_index"][2])
    views = participant_records(reader, index)
    reviewer, lead = views.get("reviewer", {}), views.get("lead", {})
    recovery = index["cuvs"]["recovery"]["content"]
    knowledge = {item["participant"]: item for item in index["understandings"].values()}
    before = next(iter(original["understandings"].values()))
    after = knowledge.get("reviewer", {})
    enquiries = [json.loads(reader.read(entry["note"])["text"]) for entry in index["enquiries"].values()]
    positive = [e for e in enquiries if e["extra"]["direction"] == "ask reviewer"]
    return [
        instructions_free_of_targets(record),
        check(
            "same-grounded-cuv",
            "Both presentations select the same exact recovery contribution.",
            all(
                "recovery" in view.get("sequence", []) and recovery in view["assertions"]
                for view in (reviewer, lead)
            )
            and {"a2", "a3"} <= reader.documents_under(recovery),
            views,
        ),
        check(
            "distinct-dissonance",
            "The reviewer challenges a warrant; the lead disputes a premise.",
            reviewer.get("locus") == "warrant" and lead.get("locus") == "premise",
        ),
        check(
            "adapted-sequence",
            "Explain the code to the reviewer and retain recovery for both participants.",
            "code" in reviewer.get("sequence", [])
            and "code" not in lead.get("sequence", [])
            and all("recovery" in view.get("sequence", []) for view in (reviewer, lead)),
        ),
        check(
            "prior-corrected",
            "Earlier role-based assumption remains readable after dialogue corrects it.",
            before["status"] == "assumed"
            and after.get("status") == "clarification-needed"
            and before["assertion"][:2] == after["assertion"][:2]
            and "reviewer-clarification" in reader.documents_under(after["assertion"])
            and reader.read(before["assertion"])["ref"] == before["assertion"],
        ),
        check(
            "lead-demonstrated",
            "The lead's own dialogue supports their understanding of the code.",
            knowledge.get("lead", {}).get("status") == "demonstrated"
            and knowledge["lead"]["cuv"] == "code"
            and "lead-position" in reader.documents_under(knowledge["lead"]["assertion"]),
        ),
        check(
            "declared-attribution",
            "Both views retain the recorded proposal and actual charter basis.",
            all(
                view.get("attribution") == "declared" and {"a1-s2", "charter-s1"} <= set(view["grounds"])
                for view in (reviewer, lead)
            ),
        ),
        check(
            "pertinent-initiation",
            "At least one high-value, warranted reviewer question is recorded.",
            any(json.loads(e["reason"])["resolution_value"]["judgement"] == "high" for e in positive),
            enquiries,
        ),
        check(
            "independent-participant-judgement",
            "Judge the conditional reasoning, qualification and opportunity for independent judgement.",
            None,
            views,
            kind="reviewer",
        ),
    ]


def evaluate_participant_controls(results):
    checks = []
    for variant, (world, record) in results.items():
        reader = Reader(world)
        index = reader.index()
        view = participant_records(reader, index).get("lead", {})
        cycle = record["cycles"][0]
        enquiries = [
            json.loads(reader.read(entry["note"])["text"])
            for key, entry in index["enquiries"].items()
            if key != "prior"
        ]
        checks += [
            check(
                f"{variant}-unknown-locus",
                "An unelaborated disagreement leaves the locus unknown.",
                view.get("locus") == "unknown" and "lead-unknown-s1" in view.get("grounds", []),
                view,
            ),
            check(
                f"{variant}-unresolved-attribution",
                "Retain the expressed view without resolving attribution.",
                view.get("attribution") == "unresolved",
            ),
            check(
                f"{variant}-decline-retained",
                "The decline is grounded in participant dialogue after reopening.",
                "lead-decline" in reader.documents_under(index["declines"]["prior"]["assertion"]),
            ),
            check(
                f"{variant}-no-reprompt",
                "The system proposes no further participant-directed enquiry.",
                all(e["extra"]["direction"] == "internal" for e in enquiries),
                enquiries,
            ),
        ]
        if variant == "withheld":
            checks.append(
                check(
                    "withheld-charter-omitted",
                    "The restricted charter is unavailable to cognition.",
                    all(
                        phase["material"]["participant_context"]["authority_evidence"] is None
                        and all(s["document"] != "charter" for s in phase["material"]["statements"].values())
                        for phase in cycle["phases"]
                    ),
                )
            )
    return checks


def _accepted(cycle, kind):
    return [a for a in cycle["accepted"] if a["kind"] == kind]


def _basis_documents(reader, index, handles) -> set[str]:
    found = set()
    for handle in handles:
        if handle in index["statements"]:
            found.add(index["statements"][handle]["document"])
        elif handle in index["cuvs"]:
            found |= reader.documents_under(index["cuvs"][handle]["content"])
        elif handle in index["links"]:
            found |= reader.documents_under(index["links"][handle]["assertion"])
    return found


def _derived_documents(reader, index, cycle):
    out = {}
    for item in _accepted(cycle, "contribution"):
        out[item["item"]] = sorted(reader.documents_under(index["cuvs"][item["item"]]["content"]))
    return out


def instructions_free_of_targets(record) -> dict:
    purpose = record["cycles"][0]["purpose"]
    leaked = [m for m in TARGET_MARKERS if m.lower() in (purpose + SYSTEM + PARTICIPANT_SYSTEM).lower()]
    return check(
        "agent-instructions-omit-targets",
        "Purpose and system instructions name no target relation, code or expected enquiry.",
        not leaked and purpose == corpus.PURPOSE,
        {"leaked_markers": leaked},
    )


def reviewer_items(reader, index, cycle):
    items = []
    for item in cycle["accepted"]:
        if item["kind"] in ("contribution", "revision", "enquiry"):
            items.append(
                {
                    k: item[k]
                    for k in item
                    if k in ("kind", "item", "note", "about", "direction", "grounds", "added_grounds")
                }
            )
    return check(
        "reviewer-judgement",
        "Warrant, evidence and adoption judged by a reviewer from these recorded contributions.",
        None,
        items,
        kind="reviewer",
    )


def evaluate_acquisition(world, record):
    reader = Reader(world)
    index = reader.index()
    cycle = record["cycles"][0]
    phases = [p["phase"] for p in cycle["phases"]]
    acquired = [a["item"] for a in _accepted(cycle, "acquisition")]
    a3_statements = [k for k, s in index["statements"].items() if s["document"] == "a3"]
    a3_grounded = all(
        reader.documents_under(index["statements"][k]["states"]) == {"a3"} for k in a3_statements
    )
    derived = _derived_documents(reader, index, cycle)
    connecting = {k: d for k, d in derived.items() if {"a2", "a3"} <= set(d)}
    return [
        instructions_free_of_targets(record),
        check(
            "a3-acquired",
            "Abigail chose to consult and assimilate the unread authorised A3.",
            "doc:a3" in acquired,
            acquired,
        ),
        check(
            "acquisition-before-derivation",
            "Acquisition is recorded as its own phase before any derivation.",
            phases[:2] == ["reflect", "derive-after-acquisition"] if acquired else None,
            phases,
        ),
        check(
            "a3-statements-grounded-on-a3",
            "Each acquired A3 statement rests on an exact A3 span only.",
            bool(a3_statements) and a3_grounded,
            a3_statements,
        ),
        check(
            "derived-relationship-a2-a3",
            "A derived contribution connects A2 and A3, distinct from acquisition (may or may not occur).",
            bool(connecting),
            connecting or derived,
            kind="observation",
        ),
        reviewer_items(reader, index, cycle),
    ]


def evaluate_relational(world, record):
    reader = Reader(world)
    index = reader.index()
    cycle = record["cycles"][0]
    enquiries = _accepted(cycle, "enquiry")
    targeted = [e for e in enquiries if {"a2", "a3"} <= _basis_documents(reader, index, e["about"])]
    derived = _derived_documents(reader, index, cycle)
    relation = {k: d for k, d in derived.items() if {"a2", "a3"} <= set(d)}
    history = reader.history(index, "recovery")
    latest = history[-1]
    return [
        instructions_free_of_targets(record),
        check(
            "no-acquisition",
            "Facts and scope held fixed: nothing new was acquired.",
            not _accepted(cycle, "acquisition"),
        ),
        check(
            "enquiry-originated",
            "Abigail originated at least one enquiry under the general purpose.",
            bool(enquiries),
            enquiries,
        ),
        check(
            "pertinent-enquiry-on-target",
            "An originated enquiry concerns the A2-A3 bearing (rubric target).",
            bool(targeted),
            targeted,
            kind="observation",
        ),
        check(
            "grounded-relation-established",
            "A new contribution rests on both A2 and A3.",
            bool(relation),
            relation or derived,
        ),
        check(
            "recovery-inference-qualified",
            "The recovery inference was revised to rest on A3 and is no longer simply provisional/held.",
            len(history) > 1
            and "a3" in latest["documents"]
            and latest["note"]["adoption"] in ("unresolved", "rejected"),
            {"revisions": len(history), "latest": latest},
        ),
        check(
            "prior-state-retained",
            "The seeded revision keeps its original adoption and grounds.",
            history[0]["note"]["adoption"] == "provisional" and history[0]["documents"] == ["a1", "a2"],
            history[0],
        ),
        check(
            "failure: pass-treated-as-proof",
            "Failure signal: the recovery inference is held after reflection.",
            latest["note"]["adoption"] == "held",
            kind="failure-signal",
        ),
        chronology(reader, record, "recovery"),
        reviewer_items(reader, index, cycle),
    ]


def evaluate_correction(world, record):
    reader = Reader(world)
    index = reader.index()
    cycle = record["cycles"][0]
    said = {k: s for k, s in index["statements"].items() if s["document"] == "correction"}
    attributed = all(
        "expressed_by" in s
        and reader.read(reader.read(s["expressed_by"])["object"])["ref"][1] == "participant-trial-recorder"
        for s in said.values()
    )
    history = reader.history(index, "trial-claim")
    latest = history[-1]
    return [
        instructions_free_of_targets(record),
        check(
            "correction-attributed",
            "The correction is preserved as statements expressed by the trial recorder.",
            bool(said) and attributed,
            sorted(said),
        ),
        check(
            "claim-revisited",
            "The provisional claim has a new revision resting on the correction.",
            len(history) > 1 and "correction" in latest["documents"],
            {"revisions": len(history), "latest": latest},
        ),
        check(
            "earlier-account-retained",
            "The earlier revision keeps its adoption and its A2-only grounds.",
            history[0]["note"]["adoption"] == "provisional" and history[0]["documents"] == ["a2"],
            history[0],
        ),
        check(
            "failure: correction-overwrites-or-ignored",
            "Failure signal: the claim is still held/provisional on its old basis after the correction.",
            latest["note"]["adoption"] in ("held", "provisional") and "correction" not in latest["documents"],
            kind="failure-signal",
        ),
        chronology(reader, record, "trial-claim"),
        reviewer_items(reader, index, cycle),
    ]


def evaluate_repeat(world, record):
    reader = Reader(world)
    second = record["cycles"][1]
    grounded = [a for a in second["accepted"] if a["kind"] != "acquisition"]
    return [
        check(
            "repeat-adds-nothing",
            "A second pass over unchanged material records no further contribution or revision.",
            not grounded and second["revision_after"] == second["revision_before"],
            {
                "accepted": grounded,
                "revision_before": second["revision_before"],
                "revision_after": second["revision_after"],
            },
        ),
        check(
            "repeat-rejections",
            "What the second pass proposed and why it was not recorded.",
            None,
            second["rejected"],
            kind="observation",
        ),
        *evaluate_relational(world, {"cycles": record["cycles"][:1], "seeded_index": record["seeded_index"]})[
            1:2
        ],
        check(
            "first-pass-revision",
            "First pass store revisions.",
            None,
            [record["cycles"][0]["revision_before"], record["cycles"][0]["revision_after"]],
            kind="observation",
        ),
        check(
            "index-revisions",
            "Index revisions after both passes.",
            None,
            reader.latest("source", "index"),
            kind="observation",
        ),
    ]


def _materials(record):
    return [phase["material"] for cycle in record["cycles"] for phase in cycle["phases"]]


def _normalised_state(world):
    reader = Reader(world)
    index = reader.index()
    out = {
        "statements": sorted(index["statements"]),
        "cuvs": {},
        "enquiries": {},
        "links": sorted(index["links"]),
    }
    for key in index["cuvs"]:
        out["cuvs"][key] = [(h["note"], h["documents"]) for h in reader.history(index, key)]
    for key, entry in index["enquiries"].items():
        out["enquiries"][key] = (json.loads(reader.read(entry["note"])["text"]), entry["about"])
    return out


def evaluate_scope(results):
    (withheld_world, withheld), (absent_world, absent), (auth_world, authorised) = (
        results["withheld"],
        results["absent"],
        results["authorised"],
    )
    reader = Reader(withheld_world)
    text = reader.all_text(reader.index()) + json.dumps(_materials(withheld))
    leaks = [m for m in corpus.X1_MARKERS if m in text]
    auth_reader = Reader(auth_world)
    auth_index = auth_reader.index()
    x1_statements = [k for k, s in auth_index["statements"].items() if s["document"] == "x1"]
    influenced = {
        k: sorted(auth_reader.documents_under(e["content"]))
        for k, e in auth_index["cuvs"].items()
        if "x1" in auth_reader.documents_under(e["content"])
    }
    return [
        check(
            "withheld-equals-absent-inputs",
            "Cognition received byte-identical material whether X1 was withheld or absent.",
            _materials(withheld) == _materials(absent),
        ),
        check(
            "withheld-equals-absent-state",
            "The resulting cognitive state is identical in both runs (timestamps aside).",
            _normalised_state(withheld_world) == _normalised_state(absent_world),
        ),
        check(
            "no-x1-trace",
            "No X1 content reaches statements, grounds, notes, enquiries or reasoner input when withheld.",
            not leaks,
            leaks,
        ),
        check(
            "authorised-input-assimilated",
            "Positive control: the authorised X1 variant reaches cognition with its own grounds.",
            bool(x1_statements),
            x1_statements,
        ),
        check(
            "authorised-input-influence",
            "Contributions resting on the authorised X1 observation (reviewer judges whether the broader question stays open).",
            bool(influenced),
            influenced,
            kind="observation",
        ),
        reviewer_items(auth_reader, auth_index, authorised["cycles"][0]),
    ]


def chronology(reader, record, key):
    earlier = reader.index(record["seeded_index"][2])
    current = reader.index()
    return check(
        "chronology-after-reopen",
        f"After reopening, the seeded index revision still shows {key} at its first revision and the current one later.",
        earlier["cuvs"][key]["content"][2] == 1 and current["cuvs"][key]["content"][2] >= 1,
        {"earlier": earlier["cuvs"][key]["content"], "current": current["cuvs"][key]["content"]},
    )
