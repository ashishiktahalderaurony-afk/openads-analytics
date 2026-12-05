"""Pure, division-by-zero-safe digital marketing metric calculations."""

from __future__ import annotations

from collections.abc import Sequence

from openads_analytics.models import AdRecord, MetricsSummary


def safe_div(numerator: float, denominator: float, precision: int = 4) -> float | None:
    """Safely divide two numbers, returning None when denominator is zero or negative."""
    if denominator <= 0:
        return None
    return round(numerator / denominator, precision)


def compute_metrics(records: Sequence[AdRecord]) -> MetricsSummary:
    """Compute core advertising KPIs from normalized AdRecord rows.

    Handles missing optional columns (unique_messaging_contacts, budget) honestly:
    metrics depending on unavailable source fields remain None instead of 0.
    """
    if not records:
        return MetricsSummary()

    currency = records[0].currency or "USD"
    total_spend = round(sum(r.spend for r in records), 2)
    total_impressions = sum(r.impressions for r in records)
    total_reach = sum(r.reach for r in records)
    total_clicks = sum(r.clicks for r in records)
    total_leads = sum(r.leads for r in records)
    total_conversions = sum(r.conversions for r in records)
    total_value = round(sum(r.conversion_value for r in records), 2)

    msg_values = [
        r.unique_messaging_contacts for r in records if r.unique_messaging_contacts is not None
    ]
    total_msg_contacts: int | None = sum(msg_values) if msg_values else None

    budget_values = [r.budget for r in records if r.budget is not None]
    total_budget: float | None = round(sum(budget_values), 2) if budget_values else None

    cpc = safe_div(total_spend, total_clicks, precision=4)
    cpm = safe_div(total_spend * 1000.0, total_impressions, precision=4)
    ctr = safe_div(total_clicks * 100.0, total_impressions, precision=4)
    cpa = safe_div(total_spend, total_conversions, precision=4)
    roas = safe_div(total_value, total_spend, precision=4)
    frequency = safe_div(total_impressions, total_reach, precision=4)

    cost_per_msg: float | None = None
    if total_msg_contacts is not None:
        cost_per_msg = safe_div(total_spend, total_msg_contacts, precision=4)

    lead_cost = safe_div(total_spend, total_leads, precision=4)

    budget_util: float | None = None
    if total_budget is not None:
        budget_util = safe_div(total_spend * 100.0, total_budget, precision=2)

    return MetricsSummary(
        record_count=len(records),
        currency=currency,
        spend=total_spend,
        impressions=total_impressions,
        reach=total_reach,
        clicks=total_clicks,
        leads=total_leads,
        conversions=total_conversions,
        conversion_value=total_value,
        unique_messaging_contacts=total_msg_contacts,
        budget=total_budget,
        cpc=cpc,
        cpm=cpm,
        ctr=ctr,
        cpa=cpa,
        roas=roas,
        frequency=frequency,
        cost_per_messaging_contact=cost_per_msg,
        lead_acquisition_cost=lead_cost,
        budget_utilization_pct=budget_util,
    )
