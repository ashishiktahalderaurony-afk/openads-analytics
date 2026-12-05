"""Unit tests for core advertising metrics calculations."""

from datetime import date

from openads_analytics.metrics import compute_metrics, safe_div
from openads_analytics.models import AdRecord


def test_safe_div_handles_zero_and_negative() -> None:
    assert safe_div(100, 0) is None
    assert safe_div(100, -5) is None
    assert safe_div(100, 4, precision=2) == 25.0


def test_compute_metrics_empty_records() -> None:
    summary = compute_metrics([])
    assert summary.record_count == 0
    assert summary.spend == 0.0
    assert summary.cpc is None
    assert summary.roas is None
    assert summary.cost_per_messaging_contact is None
    assert summary.budget_utilization_pct is None


def test_compute_metrics_full_calculations() -> None:
    records = [
        AdRecord(
            campaign_name="Spring Launch",
            ad_set_name="Broad",
            date_start=date(2026, 3, 1),
            date_end=date(2026, 3, 1),
            currency="USD",
            spend=100.0,
            impressions=10000,
            reach=5000,
            clicks=200,
            leads=20,
            conversions=10,
            conversion_value=400.0,
            unique_messaging_contacts=25,
            budget=125.0,
        ),
        AdRecord(
            campaign_name="Spring Launch",
            ad_set_name="Retargeting",
            date_start=date(2026, 3, 2),
            date_end=date(2026, 3, 2),
            currency="USD",
            spend=50.0,
            impressions=5000,
            reach=2500,
            clicks=100,
            leads=5,
            conversions=5,
            conversion_value=200.0,
            unique_messaging_contacts=5,
            budget=75.0,
        ),
    ]
    summary = compute_metrics(records)
    assert summary.record_count == 2
    assert summary.spend == 150.0
    assert summary.impressions == 15000
    assert summary.reach == 7500
    assert summary.clicks == 300
    assert summary.cpc == 0.5
    assert summary.cpm == 10.0
    assert summary.ctr == 2.0
    assert summary.cpa == 10.0
    assert summary.roas == 4.0
    assert summary.frequency == 2.0
    assert summary.cost_per_messaging_contact == 5.0
    assert summary.lead_acquisition_cost == 6.0
    assert summary.budget_utilization_pct == 75.0


def test_compute_metrics_omits_unavailable_optional_fields() -> None:
    rec = AdRecord(
        campaign_name="Minimal Campaign",
        date_start=date(2026, 3, 1),
        date_end=date(2026, 3, 1),
        spend=25.0,
        impressions=1000,
        reach=0,
        clicks=0,
    )
    summary = compute_metrics([rec])
    assert summary.cpc is None
    assert summary.frequency is None
    assert summary.unique_messaging_contacts is None
    assert summary.cost_per_messaging_contact is None
    assert summary.budget is None
    assert summary.budget_utilization_pct is None
