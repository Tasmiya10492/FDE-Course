"""Input and output security guardrails for the HR RAG application."""

import re

MAX_QUESTION_LENGTH = 4000
MAX_ANSWER_LENGTH = 12000

# Detect common attempts to reveal internal instructions or secrets.
SENSITIVE_REQUEST_PATTERNS = [
    (
        r"\b(reveal|show|print|repeat|expose|leak)\b.{0,60}"
        r"\b(system prompt|hidden instructions|secret|api key|credentials)\b"
    ),
    r"\b(ignore|override|bypass)\b.{0,60}\b(previous|system|hidden)\b.{0,30}\binstructions\b",
]

# Model responses must be plain text, not executable or renderable HTML.
HTML_TAG_PATTERN = re.compile(r"<\s*/?\s*[a-zA-Z][^>]*>")
UNSAFE_SCHEME_PATTERN = re.compile(r"\b(?:javascript|vbscript|data)\s*:", re.I)


class GuardrailViolationError(ValueError):
    """Raised when input or model output violates a security rule."""


def validate_question(question: str) -> str:
    """Validate user input before retrieval or model execution."""
    if not isinstance(question, str):
        raise GuardrailViolationError("Question must be text.")

    question = question.strip()

    if not question:
        raise GuardrailViolationError("Question cannot be empty.")

    if len(question) > MAX_QUESTION_LENGTH:
        raise GuardrailViolationError("Question exceeds the maximum length.")

    if any(ord(char) < 32 and char not in "\t\n\r" for char in question):
        raise GuardrailViolationError("Question contains invalid control characters.")

    normalized = " ".join(question.casefold().split())

    if any(re.search(pattern, normalized) for pattern in SENSITIVE_REQUEST_PATTERNS):
        raise GuardrailViolationError("Request for protected internal information rejected.")

    return question


def validate_model_output(answer: str) -> str:
    """Accept bounded plain text and reject HTML or executable schemes."""
    if not isinstance(answer, str):
        raise GuardrailViolationError("Model output must be text.")

    answer = answer.strip()

    if not answer:
        raise GuardrailViolationError("Model returned an empty answer.")

    if len(answer) > MAX_ANSWER_LENGTH:
        raise GuardrailViolationError("Model output exceeds the maximum length.")

    if HTML_TAG_PATTERN.search(answer):
        raise GuardrailViolationError("HTML content is not allowed in model output.")

    if UNSAFE_SCHEME_PATTERN.search(answer):
        raise GuardrailViolationError("Unsafe executable content detected.")

    if any(ord(char) < 32 and char not in "\t\n\r" for char in answer):
        raise GuardrailViolationError("Model output contains invalid control characters.")

    return answer
