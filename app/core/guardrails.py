import re

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"bypass\s+(all\s+)?safety",
]


def detect_prompt_injection(query: str) -> bool:
    """Return True if the user query matches known prompt-injection patterns."""
    lowered = query.lower()
    return any(re.search(pattern, lowered) for pattern in INJECTION_PATTERNS)


def extract_citations(answer: str) -> list[str]:
    """Extract inline citations formatted as [source#chunk_id]."""
    return re.findall(r"\[([^\[\]]+#\d+)\]", answer)
