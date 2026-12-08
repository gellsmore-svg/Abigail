"""Participant-specific presentations and dialogue evidence for a reflection cycle."""

from __future__ import annotations

from dataclasses import dataclass

from .vocabulary import LOCI


@dataclass(frozen=True)
class ParticipantContext:
    participant: str
    can_ask: bool = True
    organisational_statement: str | None = None
    authority_evidence: str | None = None
    conflicting_evidence: str | None = None

    def material(self, state: dict) -> dict:
        statements = state["statements"]
        return {
            "participant": self.participant,
            "can_ask": self.can_ask,
            "understandings": {
                item["cuv"]: {"status": item["status"], "grounds": item["grounds"]}
                for item in state["understandings"].values()
                if item["participant"] == self.participant
            },
            "declines": {
                key: item["about"]
                for key, item in state["declines"].items()
                if item["participant"] == self.participant
            },
            "organisational_statement": self.organisational_statement
            if self.organisational_statement in statements
            else None,
            "authority_evidence": self.authority_evidence if self.authority_evidence in statements else None,
            "conflicting_evidence": self.conflicting_evidence
            if self.conflicting_evidence in statements
            else None,
        }


def _handles(value) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(handle, str) for handle in value):
        return []
    return list(dict.fromkeys(value))


def record_view(mind, context: dict, item: dict, resolve, report) -> None:
    """Validate the basis and persist the presentation with exact CUV references."""
    participant = context["participant"]
    state = mind.state()
    statements, cuvs = state["statements"], state["cuvs"]
    assessment = item.get("understanding")
    if isinstance(assessment, dict):
        cuv = resolve(assessment.get("cuv"))
        status, ground = assessment.get("status"), assessment.get("ground")
        reason = assessment.get("reason")
        if any(
            decline.get("ground") == ground and decline["participant"] == participant
            for decline in state["declines"].values()
        ):
            report.rejected.append(
                {
                    "kind": "understanding",
                    "item": assessment,
                    "reason": "A decline does not show understanding.",
                }
            )
        elif (
            cuv in cuvs
            and status in ("demonstrated", "clarification-needed")
            and isinstance(ground, str)
            and statements.get(ground, {}).get("speaker") == participant
            and isinstance(reason, str)
            and reason.strip()
        ):
            if mind.update_understanding(participant, cuv, status, ground, reason):
                report.accepted.append({"kind": "understanding", "item": cuv, "participant": participant})
        else:
            report.rejected.append(
                {
                    "kind": "understanding",
                    "item": assessment,
                    "reason": "Missing participant dialogue or CUV.",
                }
            )

    focus = resolve(item.get("focus"))
    sequence = [resolve(handle) for handle in _handles(item.get("sequence"))]
    grounds = [resolve(handle) for handle in _handles(item.get("grounds"))]
    locus = item.get("locus")
    attribution = item.get("attribution")
    explanation = item.get("explanation")
    own_statement = any(statements.get(handle, {}).get("speaker") == participant for handle in grounds)
    attribution_grounds = {context["organisational_statement"], context["authority_evidence"]}
    if focus not in cuvs or not sequence or set(sequence) - cuvs.keys():
        problem = "A view must select existing CUVs for focus and presentation."
    elif not grounds or set(grounds) - (statements.keys() | cuvs.keys()):
        problem = "A view must cite available statements or CUVs."
    elif locus not in LOCI or (locus != "unknown" and not own_statement):
        problem = "A definite locus requires the participant's own expressed ground."
    elif attribution not in ("declared", "unresolved"):
        problem = "A view must distinguish declared and unresolved organisational attribution."
    elif attribution == "declared" and (
        not attribution_grounds <= set(grounds) or context["conflicting_evidence"]
    ):
        problem = "Organisational attribution lacks a declared basis or is contested."
    elif not isinstance(explanation, str) or not explanation.strip():
        problem = "A view must explain its selection and remaining qualifications."
    else:
        view = {
            "focus": focus,
            "sequence": sequence,
            "grounds": grounds,
            "locus": locus,
            "attribution": attribution,
            "explanation": explanation,
        }
        if mind.save_view(participant, view):
            report.accepted.append({"kind": "view", "item": participant, "focus": focus})
        return
    report.rejected.append({"kind": "view", "item": item, "reason": problem})
