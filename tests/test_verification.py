"""Unit tests for modules.verification and modules.source_credibility."""

from __future__ import annotations

from modules.source_credibility import (
    CRITERIA,
    checklist_completion,
    default_checklist,
    format_checklist_summary,
    validate_url,
)
from modules.verification import (
    STATUS_MISLEADING,
    STATUS_UNVERIFIED,
    STATUS_VERIFIED,
    claims_to_dataframe,
    compute_summary_metrics,
    create_claim_record,
)


def test_create_claim_record_defaults() -> None:
    record = create_claim_record("C-001", "  AI adoption grew in 2023.  ")
    assert record["id"] == "C-001"
    assert record["text"] == "AI adoption grew in 2023."
    assert record["status"] == STATUS_UNVERIFIED
    assert record["reviewed"] is False
    assert record["source_url"] == ""
    assert record["notes"] == ""
    assert len(record["checklist"]) == len(CRITERIA)
    assert all(val is False for val in record["checklist"].values())


def test_compute_summary_metrics_prd_example() -> None:
    claims = []
    for idx in range(1, 11):
        rec = create_claim_record(f"C-{idx:03d}", f"Claim {idx}")
        rec["reviewed"] = True
        if idx <= 5:
            rec["status"] = STATUS_VERIFIED
        elif idx <= 8:
            rec["status"] = STATUS_UNVERIFIED
        else:
            rec["status"] = STATUS_MISLEADING
        claims.append(rec)

    summary = compute_summary_metrics(claims)
    assert summary["total_claims"] == 10
    assert summary["verified_count"] == 5
    assert summary["unverified_count"] == 3
    assert summary["misleading_count"] == 2
    assert summary["reviewed_count"] == 10
    assert summary["reviewed_percentage"] == 100.0
    assert len(summary["needs_investigation"]) == 3


def test_compute_summary_metrics_empty() -> None:
    summary = compute_summary_metrics([])
    assert summary["total_claims"] == 0
    assert summary["reviewed_percentage"] == 0.0
    assert summary["needs_investigation"] == []


def test_claims_to_dataframe_columns() -> None:
    rec = create_claim_record("C-001", "Sample claim")
    rec["status"] = STATUS_VERIFIED
    rec["reviewed"] = True
    rec["source_url"] = "https://example.edu/study"
    rec["checklist"]["authority"] = True

    df = claims_to_dataframe([rec])
    assert len(df) == 1
    assert df.loc[0, "Claim ID"] == "C-001"
    assert df.loc[0, "Status"] == STATUS_VERIFIED
    assert df.loc[0, "Checklist Score"] == "1/5"
    assert bool(df.loc[0, "Authority"]) is True
    assert bool(df.loc[0, "Accuracy"]) is False


def test_source_credibility_helpers() -> None:
    chk = default_checklist()
    assert checklist_completion(chk) == (0, 5)
    assert format_checklist_summary(chk) == "0/5 reviewed"

    chk["authority"] = True
    chk["currency"] = True
    assert checklist_completion(chk) == (2, 5)
    assert format_checklist_summary(chk) == "2/5 (Authority, Currency)"


def test_validate_url() -> None:
    assert validate_url("") == (True, "")
    assert validate_url("   ") == (True, "")
    assert validate_url("https://unesco.org/ai-guidance") == (True, "")
    assert validate_url("http://example.edu") == (True, "")

    ok, err = validate_url("unesco.org")
    assert not ok
    assert "http://" in err

    ok, err = validate_url("https://bad url.com")
    assert not ok

    ok, err = validate_url("https://localhost")
    assert not ok
