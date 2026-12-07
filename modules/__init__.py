"""Core modules for the AI Literacy & Fact-Checking Toolkit."""

from modules.claim_extractor import (
    count_words,
    extract_claims,
    extract_claims_rule_based,
    validate_input,
)
from modules.report_generator import generate_csv_report, generate_txt_report
from modules.source_credibility import (
    CREDIBILITY_DISCLAIMER,
    CRITERIA,
    checklist_completion,
    default_checklist,
    format_checklist_summary,
    validate_url,
)
from modules.verification import (
    STATUS_COLORS,
    STATUS_DESCRIPTIONS,
    STATUS_MISLEADING,
    STATUS_UNVERIFIED,
    STATUS_VERIFIED,
    VALID_STATUSES,
    claims_to_dataframe,
    compute_summary_metrics,
    create_claim_record,
)

__all__ = [
    "CREDIBILITY_DISCLAIMER",
    "CRITERIA",
    "STATUS_COLORS",
    "STATUS_DESCRIPTIONS",
    "STATUS_MISLEADING",
    "STATUS_UNVERIFIED",
    "STATUS_VERIFIED",
    "VALID_STATUSES",
    "checklist_completion",
    "claims_to_dataframe",
    "compute_summary_metrics",
    "count_words",
    "create_claim_record",
    "default_checklist",
    "extract_claims",
    "extract_claims_rule_based",
    "format_checklist_summary",
    "generate_csv_report",
    "generate_txt_report",
    "validate_input",
    "validate_url",
]
