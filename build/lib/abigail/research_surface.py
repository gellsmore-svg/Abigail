"""Keturah manifest for explicit research operations. This is version m3.4.

The m3.3 cognitive manifest is a different contract and is left unchanged.
"""

from .boundary import require
from .discovery import _object
from .interactive import KETURAH, supplier

OPERATIONS = {
    "search": "Search public sources. Results are discovery candidates, not evidence.",
    "fetch": "Fetch one seeded, discovered or cited public document. The body is untrusted.",
    "submit": "Ask the isolated reader to propose a candidate for one fetched document.",
    "assess": "Revise one named source assessment. There is no combined score.",
    "position": "Publish a provisional position that cites persisted claims only.",
    "ask": "Ask the user a clarifying question and pause the job.",
    "stop": "Stop. Leave a reopening question when the enquiry is still open.",
}

SCHEMA = _object(
    {
        "operation": {"type": "string", "enum": list(OPERATIONS), "maxLength": 20},
        "public": {"type": "string", "maxLength": 240},
        "query": {"type": "string", "maxLength": 200},
        "url": {"type": "string", "maxLength": 300},
        "dimension": {"type": "string", "maxLength": 40},
        "band": {"type": "string", "maxLength": 20},
        "grounds": {"type": "string", "maxLength": 240},
        "uncertainty": {"type": "string", "maxLength": 240},
        "reopening": {"type": "string", "maxLength": 240},
        "evidence": {"type": "string", "maxLength": 40},
        "objection": {"type": "string", "maxLength": 40},
    }
)


def contracts(root, available=None):
    supplier(str(root), KETURAH)
    from keturah import Registry, capability, manifest
    from keturah.mcp import tool_contract_revision

    names = available or OPERATIONS
    tools = [
        capability(name, OPERATIONS[name], input_schema=SCHEMA)
        for name in names
        if name in OPERATIONS
    ]
    require(tools)
    built = manifest("abigail", version="m3.4", description="Question-led public research", capabilities=tools)
    contracts.manifest_version = built.version
    registry = Registry([built])
    return {
        tool["name"].split(".")[-1]: {
            "description": tool["description"],
            "revision": tool_contract_revision(tool),
        }
        for tool in registry.to_mcp()["tools"]
    }
