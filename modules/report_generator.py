"""Verification report generation in CSV and plain-text (TXT) formats."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Any

from modules.source_credibility import CRITERIA, checklist_completion, format_checklist_summary
from modules.verification import STATUS_UNVERIFIED, compute_summary_metrics

REPORT_DISCLAIMER = (
    "DISCLAIMER: These figures and statuses reflect the user's independent evaluation, "
    "not an automated assessment of factual accuracy."
)


def generate_csv_report(
    original_response: str,
    claims: list[dict[str, Any]],
    summary: dict[str, Any] | None = None,
    generated_at: datetime | None = None,
) -> str:
    """Generate a UTF-8 CSV report containing summary metrics, original text, and claims."""
    summary_data = summary if summary is not None else compute_summary_metrics(claims)
    timestamp = (generated_at or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")

    output = io.StringIO()
    writer = csv.writer(output)

    # Metadata & summary section
    writer.writerow(["AI Literacy & Fact-Checking Toolkit — Verification Report"])
    writer.writerow(["Generated At", timestamp])
    writer.writerow(["Notice", REPORT_DISCLAIMER])
    writer.writerow([])

    writer.writerow(["OVERALL VERIFICATION SUMMARY", "Value"])
    writer.writerow(["Total Claims Extracted", summary_data["total_claims"]])
    writer.writerow(["Verified", summary_data["verified_count"]])
    writer.writerow(["Unverified", summary_data["unverified_count"]])
    writer.writerow(["Misleading / Incorrect", summary_data["misleading_count"]])
    writer.writerow(["Claims Reviewed", summary_data["reviewed_count"]])
    writer.writerow(["Reviewed Percentage", f"{summary_data['reviewed_percentage']}%"])
    writer.writerow([])

    writer.writerow(["ORIGINAL AI-GENERATED RESPONSE"])
    writer.writerow([original_response.strip()])
    writer.writerow([])

    # Detailed claim-by-claim table
    writer.writerow(
        [
            "Claim ID",
            "Claim Text",
            "Verification Status",
            "Reviewed",
            "Supporting Source URL",
            "Verification Notes",
            "Checklist Score",
            *[c["label"] for c in CRITERIA],
        ]
    )

    for claim in claims:
        checklist = claim.get("checklist") or {}
        completed, total = checklist_completion(checklist)
        writer.writerow(
            [
                claim.get("id", ""),
                claim.get("text", ""),
                claim.get("status", STATUS_UNVERIFIED),
                "Yes" if claim.get("reviewed", False) else "No",
                claim.get("source_url", ""),
                claim.get("notes", ""),
                f"{completed}/{total}",
                *[
                    "Reviewed" if checklist.get(c["key"], False) else "Not Reviewed"
                    for c in CRITERIA
                ],
            ]
        )

    return output.getvalue()


def generate_txt_report(
    original_response: str,
    claims: list[dict[str, Any]],
    summary: dict[str, Any] | None = None,
    generated_at: datetime | None = None,
) -> str:
    """Generate a clean, human-readable TXT report containing all evaluation data."""
    summary_data = summary if summary is not None else compute_summary_metrics(claims)
    timestamp = (generated_at or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")

    lines: list[str] = [
        "=" * 72,
        "AI LITERACY & FACT-CHECKING TOOLKIT — VERIFICATION REPORT",
        "=" * 72,
        f"Generated At: {timestamp}",
        REPORT_DISCLAIMER,
        "",
        "-" * 72,
        "1. OVERALL VERIFICATION SUMMARY",
        "-" * 72,
        f"Total Claims Extracted : {summary_data['total_claims']}",
        f"Verified               : {summary_data['verified_count']}",
        f"Unverified             : {summary_data['unverified_count']}",
        f"Misleading / Incorrect : {summary_data['misleading_count']}",
        f"Reviewed               : {summary_data['reviewed_count']} / "
        f"{summary_data['total_claims']} ({summary_data['reviewed_percentage']}%)",
        "",
        "-" * 72,
        "2. ORIGINAL AI-GENERATED RESPONSE",
        "-" * 72,
        original_response.strip() or "(No text recorded)",
        "",
        "-" * 72,
        "3. CLAIM-BY-CLAIM EVALUATION",
        "-" * 72,
    ]

    if not claims:
        lines.append("No claims were extracted or evaluated.")
    else:
        for claim in claims:
            checklist = claim.get("checklist") or {}
            lines.extend(
                [
                    f"[{claim.get('id', '')}] {claim.get('text', '')}",
                    f"  Status          : {claim.get('status', STATUS_UNVERIFIED)}",
                    f"  Reviewed        : {'Yes' if claim.get('reviewed', False) else 'No'}",
                    f"  Source URL      : {claim.get('source_url') or '(None provided)'}",
                    f"  Notes           : {claim.get('notes') or '(None)'}",
                    f"  Source Checklist: {format_checklist_summary(checklist)}",
                ]
            )
            for criterion in CRITERIA:
                mark = "x" if checklist.get(criterion["key"], False) else " "
                lines.append(f"    [{mark}] {criterion['label']}: {criterion['question']}")
            lines.append("")

    lines.append("=" * 72)
    lines.append("End of Report")
    return "\n".join(lines)
