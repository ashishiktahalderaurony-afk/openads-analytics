"""Google Sheets integration helpers (offline-safe & official API compatible).

Supports:
1. Converting a Google Sheets URL into its official CSV export URL for read-only import.
2. Formatting an AnalysisReport into Google Sheets API v4 `values.update` payloads
   so users with authorized OAuth/service-account credentials can sync reports cleanly.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from openads_analytics.models import AnalysisReport

SHEET_ID_RE = re.compile(r"/spreadsheets/d/([a-zA-Z0-9-_]+)")
GID_RE = re.compile(r"gid=(\d+)")


def build_google_sheets_csv_export_url(sheet_url: str) -> str:
    """Validate a Google Sheets URL and return its official CSV export URL.

    Raises ValueError for non-Google-Docs hosts to prevent SSRF misuse.
    """
    parsed = urlparse(sheet_url.strip())
    if parsed.scheme != "https" or parsed.hostname != "docs.google.com":
        raise ValueError("Only https://docs.google.com Google Sheets URLs are permitted.")

    match = SHEET_ID_RE.search(parsed.path)
    if not match:
        raise ValueError("Could not extract a valid Google Spreadsheet ID from URL.")
    sheet_id = match.group(1)

    gid_match = GID_RE.search(parsed.fragment or "") or GID_RE.search(parsed.query or "")
    gid_param = f"&gid={gid_match.group(1)}" if gid_match else ""
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv{gid_param}"


def build_sheets_api_values_payload(report: AnalysisReport) -> dict[str, object]:
    """Build a Google Sheets API v4 ValueRange payload from an AnalysisReport."""
    rows: list[list[str | int | float]] = [
        [
            "Campaign Name",
            "Currency",
            "Spend",
            "Impressions",
            "Reach",
            "Frequency",
            "Clicks",
            "CTR (%)",
            "CPC",
            "CPM",
            "Leads",
            "Lead Cost",
            "Conversions",
            "CPA",
            "Revenue",
            "ROAS",
            "Messaging Contacts",
            "Cost / Msg",
            "Budget Util (%)",
        ]
    ]

    for camp in report.campaigns:
        m = camp.metrics
        rows.append(
            [
                camp.campaign_name,
                m.currency,
                m.spend,
                m.impressions,
                m.reach,
                m.frequency if m.frequency is not None else "",
                m.clicks,
                m.ctr if m.ctr is not None else "",
                m.cpc if m.cpc is not None else "",
                m.cpm if m.cpm is not None else "",
                m.leads,
                m.lead_acquisition_cost if m.lead_acquisition_cost is not None else "",
                m.conversions,
                m.cpa if m.cpa is not None else "",
                m.conversion_value,
                m.roas if m.roas is not None else "",
                m.unique_messaging_contacts if m.unique_messaging_contacts is not None else "",
                m.cost_per_messaging_contact if m.cost_per_messaging_contact is not None else "",
                m.budget_utilization_pct if m.budget_utilization_pct is not None else "",
            ]
        )

    return {
        "majorDimension": "ROWS",
        "values": rows,
    }
