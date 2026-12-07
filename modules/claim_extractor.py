"""Factual claim extraction utilities for AI-generated responses."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

# Common abbreviations that should not trigger sentence splits.
_ABBREVIATIONS = (
    "Dr",
    "Mr",
    "Mrs",
    "Ms",
    "Prof",
    "Sr",
    "Jr",
    "St",
    "Rev",
    "Gen",
    "Col",
    "Capt",
    "Lt",
    "Sgt",
    "Sen",
    "Rep",
    "Gov",
    "Pres",
    "Fig",
    "Eq",
    "Vol",
    "No",
    "Nos",
    "Ch",
    "Sec",
    "Art",
    "Dept",
    "Est",
    "Inc",
    "Ltd",
    "Corp",
    "Co",
    "vs",
    "etc",
    "al",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Sept",
    "Oct",
    "Nov",
    "Dec",
)

_ABBR_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(a) for a in _ABBREVIATIONS) + r")\.$"
)
_INITIALISM_PATTERN = re.compile(r"(?:\b[A-Za-z]\.){2,}$")
_URL_PATTERN = re.compile(r"https?://[^\s)\]>]+")
_BULLET_PREFIX_PATTERN = re.compile(r"^\s*(?:[-*•]+|\d+[.)])\s+")
_QUANT_OR_CITATION_CUE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*%|\b(?:19|20)\d{2}\b|\baccording to\b|\bstudy\b|"
    r"\bsurvey\b|\breport\b|\bresearch\b|\bdata\b|\bmillion\b|\bbillion\b|\bpercent\b)",
    re.IGNORECASE,
)


def count_words(text: str) -> int:
    """Return the number of whitespace-separated words in the text."""
    if not text or not text.strip():
        return 0
    return len(text.split())


def validate_input(text: str) -> tuple[bool, str]:
    """Validate that user-submitted AI response text is non-empty."""
    if not isinstance(text, str) or not text.strip():
        return (
            False,
            "Please paste an AI-generated response before extracting claims.",
        )
    if count_words(text) < 2:
        return (
            False,
            "Please enter at least a complete sentence so claims can be extracted.",
        )
    return True, ""


def has_verification_cue(claim_text: str) -> bool:
    """Return True if a claim includes numbers, dates, percentages, or citation cues.

    This is an informational prompt for students—not an indicator of truth or accuracy.
    """
    return bool(_QUANT_OR_CITATION_CUE.search(claim_text))


def _protect_tokens(text: str) -> tuple[str, dict[str, str]]:
    """Temporarily replace URLs and decimal numbers so periods inside them do not split."""
    placeholders: dict[str, str] = {}
    counter = 0

    def _store(match: re.Match[str]) -> str:
        nonlocal counter
        key = f"__TOKEN_{counter}__"
        counter += 1
        placeholders[key] = match.group(0)
        return key

    protected = _URL_PATTERN.sub(_store, text)
    protected = re.sub(r"\b\d+\.\d+\b", _store, protected)
    protected = re.sub(r"\b(?:e\.g\.|i\.e\.|et al\.)", _store, protected, flags=re.I)
    protected = re.sub(r"\b(?:[A-Za-z]\.){2,}", _store, protected)
    return protected, placeholders


def _restore_tokens(text: str, placeholders: dict[str, str]) -> str:
    """Restore protected tokens back into a sentence."""
    restored = text
    for key, value in placeholders.items():
        restored = restored.replace(key, value)
    return restored


def _split_paragraph_into_sentences(paragraph: str) -> list[str]:
    """Split a paragraph into clean sentences while respecting abbreviations and URLs."""
    cleaned = _BULLET_PREFIX_PATTERN.sub("", paragraph.strip())
    if not cleaned:
        return []

    protected, placeholders = _protect_tokens(cleaned)
    raw_parts = re.split(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])", protected)

    merged: list[str] = []
    for part in raw_parts:
        candidate = part.strip()
        if not candidate:
            continue
        if merged and (
            _ABBR_PATTERN.search(merged[-1])
            or _INITIALISM_PATTERN.search(merged[-1])
        ):
            merged[-1] = f"{merged[-1]} {candidate}"
        else:
            merged.append(candidate)

    sentences: list[str] = []
    for item in merged:
        restored = _restore_tokens(item, placeholders).strip()
        restored = re.sub(r"\s+", " ", restored)
        if restored and any(ch.isalnum() for ch in restored):
            sentences.append(restored)
    return sentences


def format_claim_id(index: int) -> str:
    """Return a formatted unique identifier such as C-001."""
    return f"C-{index:03d}"


def next_claim_id(existing_claims: list[dict[str, Any]]) -> str:
    """Generate the next sequential unique claim ID beyond any existing IDs."""
    max_num = 0
    for claim in existing_claims:
        cid = str(claim.get("id", ""))
        match = re.search(r"(\d+)$", cid)
        if match:
            max_num = max(max_num, int(match.group(1)))
    return format_claim_id(max_num + 1)


def extract_claims_rule_based(text: str) -> list[dict[str, Any]]:
    """Extract individual sentence-level claims from multi-paragraph text."""
    is_valid, _ = validate_input(text)
    if not is_valid:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n+", text.strip()) if p.strip()]
    claims: list[dict[str, Any]] = []
    claim_counter = 1

    for para_idx, paragraph in enumerate(paragraphs, start=1):
        # Skip markdown headings that carry no factual assertion if short standalone header
        if paragraph.startswith("#"):
            paragraph = paragraph.lstrip("#").strip()
            if not paragraph:
                continue

        sentences = _split_paragraph_into_sentences(paragraph)
        for sentence in sentences:
            claims.append(
                {
                    "id": format_claim_id(claim_counter),
                    "text": sentence,
                    "paragraph_index": para_idx,
                    "has_verification_cue": has_verification_cue(sentence),
                    "extraction_method": "sentence_parser",
                }
            )
            claim_counter += 1

    return claims


def extract_claims_with_llm(
    text: str,
    api_key: str,
    model: str = "gpt-4o-mini",
    endpoint: str = "https://api.openai.com/v1/chat/completions",
    timeout: int = 20,
) -> list[dict[str, Any]]:
    """Optionally extract atomic factual claims using an OpenAI-compatible LLM API.

    The API key is provided transiently by the user at runtime and never persisted.
    Raises ValueError or RuntimeError if the request cannot be completed.
    """
    if not api_key or not api_key.strip():
        raise ValueError("An API key is required for LLM-assisted claim extraction.")

    system_prompt = (
        "You are an educational assistant that breaks AI-generated text into clear, "
        "atomic factual claims so students can verify them independently. "
        "Do NOT evaluate whether claims are true or false. "
        "Return strictly a JSON object with a single key 'claims' containing a list of strings."
    )
    payload = {
        "model": model,
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key.strip()}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"LLM API returned HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach LLM API: {exc.reason}") from exc

    try:
        raw_content = body["choices"][0]["message"]["content"]
        parsed = json.loads(raw_content)
        raw_claims = parsed.get("claims", [])
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Unexpected response format from LLM API.") from exc

    claims: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_claims, start=1):
        claim_text = str(item).strip()
        if not claim_text:
            continue
        claims.append(
            {
                "id": format_claim_id(idx),
                "text": claim_text,
                "paragraph_index": None,
                "has_verification_cue": has_verification_cue(claim_text),
                "extraction_method": "llm_assisted",
            }
        )
    return claims


def extract_claims(
    text: str,
    use_llm: bool = False,
    api_key: str | None = None,
    model: str = "gpt-4o-mini",
) -> list[dict[str, Any]]:
    """Extract factual claims from text using sentence parsing or optional LLM API."""
    if use_llm and api_key:
        return extract_claims_with_llm(text=text, api_key=api_key, model=model)
    return extract_claims_rule_based(text)
