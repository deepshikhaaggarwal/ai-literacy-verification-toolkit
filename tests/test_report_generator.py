"""Unit tests for modules.report_generator."""

from __future__ import annotations

import csv
import io
from datetime import datetime

from modules.report_generator import (
    REPORT_DISCLAIMER,
    generate_csv_report,
    generate_txt_report,
)
from modules.verification import (
    STATUS_MISLEADING,
    STATUS_VERIFIED,
    compute_summary_metrics,
    create_claim_record,
)


def _sample_claims() -> list[dict]:
    c1 = create_claim_record("C-001", "Stanford HAI was established in 2019.")
    c1["status"] = STATUS_VERIFIED
    c1["reviewed"] = True
    c1["source_url"] = "https://hai.stanford.edu/about"
    c1["notes"] = "Confirmed on Stanford HAI official page."
    c1["checklist"]["authority"] = True
    c1["checklist"]["accuracy"] = True
    c1["checklist"]["relevance"] = True

    c2 = create_claim_record("C-002", "100% of universities banned AI in 2024.")
    c2["status"] = STATUS_MISLEADING
    c2["reviewed"] = True
    c2["source_url"] = "https://example.edu/ai-policy"
    c2["notes"] = "Many universities adopted guidance rather than bans."
    return [c1, c2]


def test_generate_csv_report_contains_all_fields() -> None:
    original = "Stanford HAI was established in 2019. 100% of universities banned AI in 2024."
    claims = _sample_claims()
    summary = compute_summary_metrics(claims)
    ts = datetime(2026, 5, 1, 10, 30, 0)

    csv_text = generate_csv_report(original, claims, summary, generated_at=ts)
    rows = list(csv.reader(io.StringIO(csv_text)))

    flat = "\n".join(",".join(r) for r in rows)
    assert "2026-05-01 10:30:00" in flat
    assert REPORT_DISCLAIMER in flat
    assert original in flat
    assert "C-001" in flat
    assert "https://hai.stanford.edu/about" in flat
    assert "Confirmed on Stanford HAI official page." in flat
    assert "C-002" in flat
    assert STATUS_MISLEADING in flat
    assert "3/5" in flat


def test_generate_txt_report_contains_all_fields() -> None:
    original = "Original AI text paragraph."
    claims = _sample_claims()
    summary = compute_summary_metrics(claims)
    ts = datetime(2026, 5, 1, 10, 30, 0)

    txt = generate_txt_report(original, claims, summary, generated_at=ts)
    assert "2026-05-01 10:30:00" in txt
    assert REPORT_DISCLAIMER in txt
    assert "Total Claims Extracted : 2" in txt
    assert "Verified               : 1" in txt
    assert "Misleading / Incorrect : 1" in txt
    assert "Original AI text paragraph." in txt
    assert "[C-001] Stanford HAI was established in 2019." in txt
    assert "https://hai.stanford.edu/about" in txt
    assert "[x] Authority:" in txt
    assert "[ ] Currency:" in txt
