"""Tests for analytics pipeline, time-series periods, alerts, exporters, and integrations."""

from pathlib import Path

import pytest

from openads_analytics.analytics import analyze_records
from openads_analytics.exporters import (
    export_report_csv,
    export_report_pdf,
    export_report_xlsx,
)
from openads_analytics.ingest import load_records_from_file
from openads_analytics.integrations.google_sheets import (
    build_google_sheets_csv_export_url,
    build_sheets_api_values_payload,
)
from openads_analytics.models import (
    AlertConfig,
    CampaignSummary,
    MetricsSummary,
    PerformanceAlert,
    PeriodGranularity,
    Recommendation,
)

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "examples" / "meta_ads_sample.csv"


class _StubAIProvider:
    def generate(
        self,
        summary: MetricsSummary,
        campaigns: list[CampaignSummary],
        alerts: list[PerformanceAlert],
    ) -> list[Recommendation]:
        return [
            Recommendation(
                title="Optional AI insight",
                rationale=f"Reviewed {len(campaigns)} campaigns with {len(alerts)} alerts.",
                action="Test a fresh headline variation.",
                source="stub-ai-provider",
            )
        ]


@pytest.mark.parametrize(
    ("period", "expected_points"),
    [
        (PeriodGranularity.DAILY, 9),
        (PeriodGranularity.WEEKLY, 4),
        (PeriodGranularity.MONTHLY, 2),
    ],
)
def test_analyze_sample_across_periods(period: PeriodGranularity, expected_points: int) -> None:
    records = load_records_from_file(SAMPLE_CSV)
    report = analyze_records(records, dataset_name="sample", period=period, deduplicate=True)
    assert report.summary.record_count == 9
    assert len(report.campaigns) == 3
    assert len(report.time_series) == expected_points
    assert report.duplicates.duplicate_row_count == 2
    codes = {a.code for a in report.alerts}
    assert "DUPLICATE_ROWS" in codes
    assert "LOW_ROAS" in codes
    assert "BUDGET_OVERSPEND" in codes
    assert any(r.source == "offline-rule-engine" for r in report.recommendations)


def test_optional_ai_provider_appends_recommendations() -> None:
    records = load_records_from_file(SAMPLE_CSV)
    report = analyze_records(
        records,
        alert_config=AlertConfig(max_frequency=2.5),
        ai_provider=_StubAIProvider(),
    )
    assert any(r.source == "stub-ai-provider" for r in report.recommendations)


def test_exporters_produce_valid_csv_xlsx_and_pdf() -> None:
    records = load_records_from_file(SAMPLE_CSV)
    report = analyze_records(records, dataset_name="sample.csv")

    csv_bytes = export_report_csv(report)
    assert b"Campaign Name" in csv_bytes
    assert b"Aurora Coffee - Spring Launch" in csv_bytes

    xlsx_bytes = export_report_xlsx(report)
    assert xlsx_bytes[:2] == b"PK"  # ZIP-based XLSX signature

    pdf_bytes = export_report_pdf(report)
    assert pdf_bytes[:4] == b"%PDF"


def test_google_sheets_helpers() -> None:
    url = "https://docs.google.com/spreadsheets/d/1AbC_DeFgHiJkLmN/edit#gid=12345"
    export_url = build_google_sheets_csv_export_url(url)
    assert (
        export_url
        == "https://docs.google.com/spreadsheets/d/1AbC_DeFgHiJkLmN/export?format=csv&gid=12345"
    )

    with pytest.raises(ValueError, match="Only https://docs.google.com"):
        build_google_sheets_csv_export_url("http://evil.example.com/spreadsheets/d/123")

    records = load_records_from_file(SAMPLE_CSV)
    report = analyze_records(records)
    payload = build_sheets_api_values_payload(report)
    assert payload["majorDimension"] == "ROWS"
    values = payload["values"]
    assert isinstance(values, list)
    assert len(values) == 4  # header + 3 campaigns
