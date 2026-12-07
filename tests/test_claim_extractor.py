"""Unit tests for modules.claim_extractor."""

from __future__ import annotations

import json
from io import BytesIO
from unittest.mock import patch

import pytest

from modules.claim_extractor import (
    count_words,
    extract_claims,
    extract_claims_rule_based,
    has_verification_cue,
    next_claim_id,
    validate_input,
)


def test_count_words() -> None:
    assert count_words("") == 0
    assert count_words("   \n\t  ") == 0
    assert count_words("One two three.") == 3
    assert count_words("First paragraph.\n\nSecond paragraph has four.") == 6


def test_validate_input_rejects_empty_and_single_word() -> None:
    ok, msg = validate_input("")
    assert not ok
    assert "paste" in msg.lower()

    ok, msg = validate_input("   \n ")
    assert not ok

    ok, msg = validate_input("Hello")
    assert not ok

    ok, msg = validate_input("AI tools are widely used in universities.")
    assert ok
    assert msg == ""


def test_extract_claims_prd_example() -> None:
    sample = (
        "Artificial Intelligence is transforming higher education. "
        "According to a 2023 study, 75% of university students use AI tools regularly."
    )
    claims = extract_claims_rule_based(sample)
    assert len(claims) == 2
    assert claims[0]["id"] == "C-001"
    assert claims[0]["text"] == "Artificial Intelligence is transforming higher education."
    assert claims[1]["id"] == "C-002"
    assert "75% of university students" in claims[1]["text"]
    assert claims[1]["has_verification_cue"] is True


def test_extract_claims_preserves_abbreviations_decimals_and_urls() -> None:
    text = (
        "Dr. Smith reported a 75.5% adoption rate in the U.S. during 2024.\n\n"
        "- For details, see https://example.edu/reports/ai.2024.pdf for the full dataset. "
        "Universities e.g. MIT updated guidelines."
    )
    claims = extract_claims_rule_based(text)
    assert len(claims) == 3
    assert claims[0]["text"].startswith("Dr. Smith reported a 75.5%")
    assert "https://example.edu/reports/ai.2024.pdf" in claims[1]["text"]
    assert "e.g. MIT" in claims[2]["text"]
    assert [c["id"] for c in claims] == ["C-001", "C-002", "C-003"]


def test_next_claim_id() -> None:
    assert next_claim_id([]) == "C-001"
    assert next_claim_id([{"id": "C-001"}, {"id": "C-004"}]) == "C-005"


def test_has_verification_cue() -> None:
    assert has_verification_cue("75% of respondents agreed.") is True
    assert has_verification_cue("According to a 2023 report, usage rose.") is True
    assert has_verification_cue("Critical thinking helps students evaluate claims.") is False


def test_extract_claims_with_mocked_llm() -> None:
    fake_payload = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "claims": [
                                "Stanford HAI was founded in 2019.",
                                "The EU AI Act entered into force in 2024.",
                            ]
                        }
                    )
                }
            }
        ]
    }

    class _FakeResponse:
        def __init__(self, data: bytes) -> None:
            self._stream = BytesIO(data)

        def read(self) -> bytes:
            return self._stream.read()

        def __enter__(self) -> _FakeResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    encoded = json.dumps(fake_payload).encode("utf-8")
    with patch("urllib.request.urlopen", return_value=_FakeResponse(encoded)):
        claims = extract_claims("Dummy text.", use_llm=True, api_key="test-key")

    assert len(claims) == 2
    assert claims[0]["id"] == "C-001"
    assert claims[0]["extraction_method"] == "llm_assisted"
    assert claims[1]["text"] == "The EU AI Act entered into force in 2024."


def test_extract_claims_llm_requires_non_empty_key() -> None:
    from modules.claim_extractor import extract_claims_with_llm

    with pytest.raises(ValueError):
        extract_claims_with_llm("Some text.", api_key="   ")
