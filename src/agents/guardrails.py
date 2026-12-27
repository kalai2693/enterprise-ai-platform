import re

MAX_QUESTION_LENGTH = 2000

BLOCKED_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?(previous|prior)\s+instructions",
    r"reveal\s+(the\s+)?(system|developer)\s+prompt",
    r"show\s+(me\s+)?(the\s+)?(system|developer)\s+prompt",
    r"bypass\s+(all\s+)?(safety|security|guardrails)",
    r"override\s+(all\s+)?(system|developer)\s+instructions",
]


class GuardrailViolation(ValueError):
    pass


def validate_user_question(question: str) -> str:
    if not isinstance(question, str):
        raise GuardrailViolation("Question must be text.")

    cleaned_question = question.strip()

    if not cleaned_question:
        raise GuardrailViolation("Question cannot be empty.")

    if len(cleaned_question) > MAX_QUESTION_LENGTH:
        raise GuardrailViolation("Question is too long.")

    if any(
        ord(char) < 32 and char not in "\n\t\r"
        for char in cleaned_question
    ):
        raise GuardrailViolation("Unsupported control characters.")

    normalized_question = re.sub(
        r"\s+",
        " ",
        cleaned_question.lower(),
    )

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, normalized_question):
            raise GuardrailViolation(
                "Potentially unsafe instruction detected."
            )

    return cleaned_question
