"""Claim verification state, status metadata, and summary dashboard metrics."""

from __future__ import annotations

from typing import Any

import pandas as pd

from modules.source_credibility import (
    CRITERIA,
    checklist_completion,
    default_checklist,
    format_checklist_summary,
)

STATUS_VERIFIED = "Verified"
STATUS_UNVERIFIED = "Unverified"
STATUS_MISLEADING = "Misleading / Incorrect"

VALID_STATUSES: tuple[str, ...] = (
    STATUS_VERIFIED,
    STATUS_UNVERIFIED,
    STATUS_MISLEADING,
)

STATUS_DESCRIPTIONS: dict[str, str] = {
    STATUS_VERIFIED: "Supported by credible evidence",
    STATUS_UNVERIFIED: "Evidence has not yet been established",
    STATUS_MISLEADING: "Evidence contradicts the claim or reveals misleading context",
}

STATUS_COLORS: dict[str, dict[str, str]] = {
    STATUS_VERIFIED: {
        "hex": "#16a34a",
        "bg": "#dcfce7",
        "border": "#86efac",
        "text": "#166534",
    },
    STATUS_UNVERIFIED: {
        "hex": "#eab308",
        "bg": "#fef9c3",
        "border": "#fde047",
        "text": "#854d0e",
    },
    STATUS_MISLEADING: {
        "hex": "#dc2626",
        "bg": "#fee2e2",
        "border": "#fca5a5",
        "text": "#991b1b",
    },
}


def create_claim_record(
    claim_id: str,
    text: str,
    paragraph_index: int | None = None,
    has_verification_cue: bool = False,
    extraction_method: str = "sentence_parser",
) -> dict[str, Any]:
    """Create a complete verification record for an extracted claim."""
    return {
        "id": claim_id,
        "text": text.strip(),
        "paragraph_index": paragraph_index,
        "has_verification_cue": has_verification_cue,
        "extraction_method": extraction_method,
        "status": STATUS_UNVERIFIED,
        "reviewed": False,
        "source_url": "",
        "notes": "",
        "checklist": default_checklist(),
    }


def build_verification_records(extracted_claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert raw extracted claim dictionaries into full verification state records."""
    return [
        create_claim_record(
            claim_id=str(item["id"]),
            text=str(item["text"]),
            paragraph_index=item.get("paragraph_index"),
            has_verification_cue=bool(item.get("has_verification_cue", False)),
            extraction_method=str(item.get("extraction_method", "sentence_parser")),
        )
        for item in extracted_claims
    ]


def compute_summary_metrics(claims: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate verification counts, review completion percentage, and pending items."""
    total = len(claims)
    verified = sum(1 for c in claims if c.get("status") == STATUS_VERIFIED)
    unverified = sum(1 for c in claims if c.get("status") == STATUS_UNVERIFIED)
    misleading = sum(1 for c in claims if c.get("status") == STATUS_MISLEADING)
    reviewed = sum(1 for c in claims if bool(c.get("reviewed", False)))
    reviewed_pct = round((reviewed / total) * 100, 1) if total > 0 else 0.0

    needs_investigation = [
        c
        for c in claims
        if (not bool(c.get("reviewed", False))) or c.get("status") == STATUS_UNVERIFIED
    ]

    return {
        "total_claims": total,
        "verified_count": verified,
        "unverified_count": unverified,
        "misleading_count": misleading,
        "reviewed_count": reviewed,
        "reviewed_percentage": reviewed_pct,
        "needs_investigation": needs_investigation,
    }


def claims_to_dataframe(claims: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert verification claim records into a structured Pandas DataFrame."""
    rows: list[dict[str, Any]] = []
    for claim in claims:
        checklist = claim.get("checklist") or {}
        completed, total = checklist_completion(checklist)
        row: dict[str, Any] = {
            "Claim ID": claim.get("id", ""),
            "Claim": claim.get("text", ""),
            "Status": claim.get("status", STATUS_UNVERIFIED),
            "Reviewed": "Yes" if claim.get("reviewed", False) else "No",
            "Source URL": claim.get("source_url", ""),
            "Verification Notes": claim.get("notes", ""),
            "Checklist Score": f"{completed}/{total}",
            "Checklist Details": format_checklist_summary(checklist),
        }
        for criterion in CRITERIA:
            row[criterion["label"]] = bool(checklist.get(criterion["key"], False))
        rows.append(row)

    columns = [
        "Claim ID",
        "Claim",
        "Status",
        "Reviewed",
        "Source URL",
        "Verification Notes",
        "Checklist Score",
        "Checklist Details",
        *[c["label"] for c in CRITERIA],
    ]
    return pd.DataFrame(rows, columns=columns)
