"""Source credibility checklist definitions and URL validation helpers."""

from __future__ import annotations

from urllib.parse import urlparse

CRITERIA: tuple[dict[str, str], ...] = (
    {
        "key": "authority",
        "label": "Authority",
        "question": "Is the author or organization credible?",
        "guidance": (
            "Check who published the source, their academic or institutional credentials, "
            "and whether they have recognized expertise on this subject."
        ),
    },
    {
        "key": "accuracy",
        "label": "Accuracy",
        "question": "Is the information supported by evidence?",
        "guidance": (
            "Look for primary data, citations to peer-reviewed research or official records, "
            "and whether other independent sources corroborate the claim."
        ),
    },
    {
        "key": "currency",
        "label": "Currency",
        "question": "Is the information up to date?",
        "guidance": (
            "Verify the publication or last-updated date and consider whether newer findings "
            "or policy changes may have superseded it."
        ),
    },
    {
        "key": "relevance",
        "label": "Relevance",
        "question": "Does the source directly support the claim?",
        "guidance": (
            "Confirm that the source actually addresses the exact statistic, event, or "
            "concept stated in the claim rather than a loosely related topic."
        ),
    },
    {
        "key": "purpose",
        "label": "Purpose",
        "question": "Is the source educational, commercial, persuasive, or potentially biased?",
        "guidance": (
            "Consider why the source exists—to inform, sell a product, advocate a policy, "
            "or entertain—and note any conflicts of interest."
        ),
    },
)

CREDIBILITY_DISCLAIMER = (
    "Completing this checklist helps structure your critical review, but checking boxes "
    "does not automatically prove that a source is credible or that a claim is accurate."
)


def default_checklist() -> dict[str, bool]:
    """Return a fresh checklist dictionary with all five criteria unchecked."""
    return {item["key"]: False for item in CRITERIA}


def checklist_completion(checklist: dict[str, bool] | None) -> tuple[int, int]:
    """Return (completed_count, total_criteria) for a claim's credibility checklist."""
    total = len(CRITERIA)
    if not checklist:
        return 0, total
    completed = sum(1 for item in CRITERIA if bool(checklist.get(item["key"], False)))
    return completed, total


def format_checklist_summary(checklist: dict[str, bool] | None) -> str:
    """Return a readable summary such as '3/5 (Authority, Accuracy, Currency)'."""
    completed, total = checklist_completion(checklist)
    if not checklist or completed == 0:
        return f"0/{total} reviewed"
    checked_labels = [
        item["label"] for item in CRITERIA if bool(checklist.get(item["key"], False))
    ]
    return f"{completed}/{total} ({', '.join(checked_labels)})"


def validate_url(url: str | None) -> tuple[bool, str]:
    """Validate an optional supporting source URL gracefully.

    Empty strings are valid because a claim may be unverified or pending a source.
    Non-empty URLs must use http/https and include a valid network host.
    """
    if url is None or not url.strip():
        return True, ""

    cleaned = url.strip()
    if any(ch.isspace() for ch in cleaned):
        return False, "URL should not contain spaces."

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in {"http", "https"}:
        return False, "URL must start with http:// or https://."
    if not parsed.netloc or "." not in parsed.netloc:
        return False, "URL must include a valid domain name (e.g., https://example.edu)."
    return True, ""
