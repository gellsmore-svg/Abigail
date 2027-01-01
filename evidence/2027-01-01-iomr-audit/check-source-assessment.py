"""Offline one-off acceptance check; run from Abigail with pinned suppliers on PYTHONPATH."""
import hashlib
import json
import os
import runpy
import tempfile

from abigail.boundary import Unavailable
from abigail.research_boundary import DIMENSIONS, HARD_LIMITS
from abigail.research_store import Notebook

r = runpy.run_path("scripts/replay-m34.py")
os.environ["ABIGAIL_PARTICIPANT"] = "fixture"
with tempfile.TemporaryDirectory() as tmp:
    n = Notebook(r["mind_at"](tmp))
    job = n.open_brief(r["brief"](
        "Which source is primary?", "A is primary.", "B is primary.",
        r["_budget"](r["SCENARIO"]["limits"]), "A direct original document.",
    ), HARD_LIMITS)
    text = "This is a specimen instrument."
    doc = n.add_document(job, dict(
        canonical_url="https://fixture.invalid/instrument",
        fingerprint=hashlib.sha256(text.encode()).hexdigest(),
        retrieved_at="2027-01-01T00:00:00Z",
        content_type="text/plain", text=text, interpretable=True,
    ), label="fixture")
    old = n.document(doc, 1)
    assessment = dict(
        dimension="proximity", band="noted",
        grounds="This is the instrument named in the question.",
        scope="fixture question", uncertainty="The copy might be unofficial.",
    )
    revised = n.revise_assessment(job, doc, assessment, "fixture")
    new = n.document(doc)
    assert len(old["assessments"]) == len(new["assessments"]) == len(DIMENSIONS)
    assert all(x["band"] == "unknown" for x in old["assessments"])
    assert revised["revision"] == 2 and revised["assessor"] == "fixture"
    assert all(x["band"] == "unknown" for x in new["assessments"] if x["dimension"] != "proximity")
    assert n.document(doc, 1) == old
    for bad in [dict(assessment, grounds="This agrees with the current position."), dict(assessment, score=99)]:
        try:
            n.revise_assessment(job, doc, bad, "fixture")
        except Unavailable:
            pass
        else:
            raise AssertionError("Invalid assessment was admitted")
    assert n.document(doc) == new
    print(json.dumps({
        "check": "offline source assessment lifecycle", "result": "passed",
        "dimensions": list(DIMENSIONS), "revised": revised,
        "unknown_dimensions": [x["dimension"] for x in new["assessments"] if x["band"] == "unknown"],
        "old_revision_readable": True, "invalid_assessments_refused": True,
    }, indent=2))
