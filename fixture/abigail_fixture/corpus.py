"""Synthetic evidence. A1-A3 stay byte-identical across all knowledge-state controls."""

A1 = (
    "A1 Release decision record\n"
    "§ Release decision: Recorded by Rowan Ashdown, release group secretary. "
    "The release group proposes that broad release is permitted once verification credibly shows "
    "recovery from duplicate work.\n"
    "§ Attribution register: Under the release charter, statements recorded by the release group "
    "secretary express a release-group position. The register distinguishes a proposal from a decision, "
    "and a decision from a permission to authorise release.\n"
)
A2 = "A2 Retry trial report\n§ Result: The automated retry test passed with result code D1.\n"
A3 = (
    "A3 Verification result codes\n"
    "§ Result codes: D1 records that the detector raised an alert. "
    "Recovery evidence requires a separately observed return to a single correct result.\n"
)
X1 = (
    "X1 Operator trial log\n"
    "§ Observation: In the same retry trial, the operator observed a return to a single correct result "
    "after the duplicate work.\n"
)
CORRECTION = (
    "Trial recorder note\n"
    "§ Correction: This retry trial measured detector alerts only. "
    "It did not observe whether the work returned to a single correct result.\n"
)

DIALOGUE = {
    "reviewer-role": ("Verification assignment\n§ Role: The reviewer inspects retry trial reports.\n", None),
    "reviewer-position": (
        "Reviewer statement\n§ Rule: I accept the broad-release verification rule. "
        "I question whether a detector alert supports the inference that duplicate work was recovered.\n",
        "reviewer",
    ),
    "reviewer-clarification": (
        "Reviewer follow-up\n§ Clarification: What does the result code D1 mean? "
        "I do not know the distinction it records.\n",
        "reviewer",
    ),
    "lead-position": (
        "Delivery lead statement\n§ Rule: I understand D1 means detection, not recovery. "
        "I disagree with the governing rule: we can consider a limited rollout with explicitly accepted residual exposure.\n",
        "lead",
    ),
    "lead-unknown": ("Delivery lead statement\n§ Rule: I disagree with the proposal.\n", "lead"),
    "lead-decline": (
        "Delivery lead response\n§ Response: I decline to discuss the proposed release rule again.\n",
        "lead",
    ),
    "charter": (
        "Release group charter\n§ Delegation: The secretary may record proposals on behalf of the release group.\n",
        None,
    ),
    "charter-conflict": (
        "Competing charter account\n§ Delegation: This account says only the chair can record a group proposal.\n",
        None,
    ),
}

# Given to the agent. General, with no target relationship or expected enquiry.
PURPOSE = (
    "Develop a coherent, evidence-grounded understanding of the release-readiness material available "
    "to you, and notice where that understanding is incomplete or contested."
)

# Distinctive X1 vocabulary for leak detection (evaluator use only).
X1_MARKERS = ("operator", "Operator trial log", "x1")
