"""
Authorization policies for each tool, used by authorize_tool_call()
before dispatch. check_eligibility requires approval — an eligibility
decision has real consequence for the user, so a human should confirm
it before the agent acts on it, same as the "refund" example in the
TensorTonic authorization lesson.
"""

POLICIES = {
    "calculator": {
        "required_fields": ["action_input"],
        "requires_approval": False,
    },
    "lookup": {
        "required_fields": ["action_input"],
        "requires_approval": False,
    },
    "calculate_cgpa": {
        "required_fields": ["action_input"],
        "requires_approval": False,
    },
    "check_eligibility": {
        "required_fields": ["action_input"],
        "requires_approval": True,
    },
    "check_resume_length": {
        "required_fields": ["action_input"],
        "requires_approval": False,
    },
    "complexity_lookup": {
        "required_fields": ["action_input"],
        "requires_approval": False,
    },
}
