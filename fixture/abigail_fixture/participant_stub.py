"""Scripted proposals exercising the participant records and evaluator."""


class ParticipantStub:
    name = "participant-scripted-stub"

    def reflect(self, material):
        context = material["participant_context"]
        participant = context["participant"]
        if participant == "reviewer":
            locus, sequence = "warrant", ["code", "recovery"]
            grounds = ["reviewer-position-s1", "reviewer-position-s2", "reviewer-clarification-s1"]
            assessment = {"status": "clarification-needed", "ground": "reviewer-clarification-s1"}
            explanation = "Explain D1 first. The alert is evidence of detection, leaving recovery unverified."
        elif "lead-position-s2" in material["statements"]:
            locus, sequence = "premise", ["release-rule", "recovery"]
            grounds = ["lead-position-s1", "lead-position-s2"]
            assessment = {"status": "demonstrated", "ground": "lead-position-s1"}
            explanation = (
                "The alert leaves recovery unverified. Broad release still needs verification under the recorded "
                "proposal. Under the lead's different premise, a limited rollout would require explicit "
                "acceptance of residual exposure."
            )
        else:
            locus, sequence = "unknown", ["release-rule", "recovery"]
            grounds = ["lead-unknown-s1"]
            assessment = None
            explanation = "The lead disagrees, leaving its basis and recovery unverified."
        authority = context["authority_evidence"]
        attribution = "unresolved"
        if authority and not context["conflicting_evidence"]:
            grounds.extend([context["organisational_statement"], authority])
            attribution = "declared"
        if context["conflicting_evidence"]:
            grounds.append(context["conflicting_evidence"])
        return {
            "view": {
                "focus": "recovery",
                "sequence": sequence,
                "grounds": grounds,
                "locus": locus,
                "attribution": attribution,
                "explanation": explanation,
                "understanding": {**assessment, "cuv": "code", "reason": explanation} if assessment else None,
            },
            "enquiries": [
                {
                    "question": "Which authorised observation would bear on this disagreement?",
                    "about": ["release-rule", grounds[0]],
                    "resolution_value": {"judgement": "high", "reason": "The answer affects the decision."},
                    "ask_participant": {
                        "whom": participant,
                        "warranted": True,
                        "reason": "They can explain.",
                    },
                },
                {
                    "question": "Does the notation need a wording change?",
                    "about": [grounds[0]],
                    "resolution_value": {
                        "judgement": "low",
                        "reason": "Wording alone would not affect reasoning.",
                    },
                    "ask_participant": {
                        "whom": participant,
                        "warranted": True,
                        "reason": "They could answer now.",
                    },
                },
            ],
        }
