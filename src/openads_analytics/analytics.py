"""Core analytics pipeline: campaign comparison, time-series aggregation, and alerts."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from openads_analytics.dedupe import detect_duplicates
from openads_analytics.metrics import compute_metrics
from openads_analytics.models import (
    AdRecord,
    AlertConfig,
    AlertSeverity,
    AnalysisReport,
    CampaignSummary,
    DuplicateReport,
    PerformanceAlert,
    PeriodGranularity,
    PeriodPoint,
)
from openads_analytics.recommendations import (
    AIRecommendationProvider,
    build_offline_recommendations,
)


def _period_key(record: AdRecord, granularity: PeriodGranularity) -> str:
    d = record.date_start
    if granularity == PeriodGranularity.DAILY:
        return d.isoformat()
    if granularity == PeriodGranularity.WEEKLY:
        iso_year, iso_week, _ = d.isocalendar()
        return f"{iso_year}-W{iso_week:02d}"
    return f"{d.year}-{d.month:02d}"


def build_campaign_summaries(records: Sequence[AdRecord]) -> list[CampaignSummary]:
    """Group records by campaign and sort by total spend descending."""
    grouped: dict[str, list[AdRecord]] = defaultdict(list)
    for rec in records:
        grouped[rec.campaign_name].append(rec)

    summaries: list[CampaignSummary] = []
    for name, items in grouped.items():
        ad_sets = {r.ad_set_name for r in items if r.ad_set_name}
        summaries.append(
            CampaignSummary(
                campaign_name=name,
                ad_set_count=len(ad_sets),
                date_start=min(r.date_start for r in items),
                date_end=max(r.date_end for r in items),
                metrics=compute_metrics(items),
            )
        )
    summaries.sort(key=lambda c: c.metrics.spend, reverse=True)
    return summaries


def build_time_series(
    records: Sequence[AdRecord],
    granularity: PeriodGranularity = PeriodGranularity.DAILY,
) -> list[PeriodPoint]:
    """Aggregate records into daily, weekly, or monthly reporting intervals."""
    buckets: dict[str, list[AdRecord]] = defaultdict(list)
    for rec in records:
        buckets[_period_key(rec, granularity)].append(rec)

    points: list[PeriodPoint] = []
    for label in sorted(buckets.keys()):
        items = buckets[label]
        points.append(
            PeriodPoint(
                period_label=label,
                date_start=min(r.date_start for r in items),
                date_end=max(r.date_end for r in items),
                metrics=compute_metrics(items),
            )
        )
    return points


def evaluate_alerts(
    campaigns: Sequence[CampaignSummary],
    duplicates: DuplicateReport,
    config: AlertConfig,
) -> list[PerformanceAlert]:
    """Evaluate threshold-based alerts across campaigns and ingestion integrity."""
    alerts: list[PerformanceAlert] = []

    if duplicates.duplicate_row_count > 0:
        alerts.append(
            PerformanceAlert(
                severity=AlertSeverity.WARNING,
                code="DUPLICATE_ROWS",
                message=(
                    f"Detected {duplicates.duplicate_row_count} duplicate row(s) in uploaded "
                    "advertising data."
                ),
                metric_value=float(duplicates.duplicate_row_count),
                threshold=0.0,
            )
        )

    for camp in campaigns:
        m = camp.metrics
        if m.frequency is not None and m.frequency > config.max_frequency:
            alerts.append(
                PerformanceAlert(
                    severity=AlertSeverity.WARNING,
                    code="HIGH_FREQUENCY",
                    campaign_name=camp.campaign_name,
                    message=(
                        f"Frequency {m.frequency:.2f} exceeds {config.max_frequency:.2f} "
                        "(potential audience fatigue)."
                    ),
                    metric_value=m.frequency,
                    threshold=config.max_frequency,
                )
            )

        if (
            m.ctr is not None
            and m.impressions >= config.min_impressions_for_rate_alerts
            and m.ctr < config.min_ctr_pct
        ):
            alerts.append(
                PerformanceAlert(
                    severity=AlertSeverity.WARNING,
                    code="LOW_CTR",
                    campaign_name=camp.campaign_name,
                    message=f"CTR {m.ctr:.2f}% is below threshold {config.min_ctr_pct:.2f}%.",
                    metric_value=m.ctr,
                    threshold=config.min_ctr_pct,
                )
            )

        if m.cpc is not None and m.cpc > config.max_cpc:
            alerts.append(
                PerformanceAlert(
                    severity=AlertSeverity.WARNING,
                    code="HIGH_CPC",
                    campaign_name=camp.campaign_name,
                    message=(
                        f"CPC {m.currency} {m.cpc:.2f} exceeds "
                        f"{m.currency} {config.max_cpc:.2f}."
                    ),
                    metric_value=m.cpc,
                    threshold=config.max_cpc,
                )
            )

        if m.roas is not None and m.spend > 0 and m.roas < config.min_roas:
            severity = AlertSeverity.CRITICAL if m.roas < 1.0 else AlertSeverity.WARNING
            alerts.append(
                PerformanceAlert(
                    severity=severity,
                    code="LOW_ROAS",
                    campaign_name=camp.campaign_name,
                    message=f"ROAS {m.roas:.2f}x is below target {config.min_roas:.2f}x.",
                    metric_value=m.roas,
                    threshold=config.min_roas,
                )
            )

        if m.budget_utilization_pct is not None:
            if m.budget_utilization_pct > config.max_budget_utilization_pct:
                alerts.append(
                    PerformanceAlert(
                        severity=AlertSeverity.CRITICAL,
                        code="BUDGET_OVERSPEND",
                        campaign_name=camp.campaign_name,
                        message=(
                            f"Budget utilization at {m.budget_utilization_pct:.1f}% "
                            f"(above {config.max_budget_utilization_pct:.1f}%)."
                        ),
                        metric_value=m.budget_utilization_pct,
                        threshold=config.max_budget_utilization_pct,
                    )
                )
            elif m.budget_utilization_pct < config.min_budget_utilization_pct:
                alerts.append(
                    PerformanceAlert(
                        severity=AlertSeverity.INFO,
                        code="BUDGET_UNDERPACING",
                        campaign_name=camp.campaign_name,
                        message=(
                            f"Budget utilization at {m.budget_utilization_pct:.1f}% "
                            f"(below {config.min_budget_utilization_pct:.1f}%)."
                        ),
                        metric_value=m.budget_utilization_pct,
                        threshold=config.min_budget_utilization_pct,
                    )
                )

    return alerts


def analyze_records(
    records: Sequence[AdRecord],
    *,
    dataset_name: str = "uploaded_report",
    period: PeriodGranularity = PeriodGranularity.DAILY,
    deduplicate: bool = True,
    alert_config: AlertConfig | None = None,
    ai_provider: AIRecommendationProvider | None = None,
) -> AnalysisReport:
    """Run the full offline advertising analytics pipeline on normalized records."""
    config = alert_config or AlertConfig()
    unique_records, duplicate_report = detect_duplicates(records)
    working_records = unique_records if deduplicate else list(records)

    summary = compute_metrics(working_records)
    campaigns = build_campaign_summaries(working_records)
    time_series = build_time_series(working_records, granularity=period)
    alerts = evaluate_alerts(campaigns, duplicate_report, config)
    recommendations = build_offline_recommendations(
        summary=summary,
        campaigns=campaigns,
        alerts=alerts,
        duplicates=duplicate_report,
    )

    if ai_provider is not None:
        recommendations.extend(ai_provider.generate(summary, campaigns, alerts))

    return AnalysisReport(
        dataset_name=dataset_name,
        period=period,
        deduplicated=deduplicate,
        summary=summary,
        campaigns=campaigns,
        time_series=time_series,
        duplicates=duplicate_report,
        alerts=alerts,
        recommendations=recommendations,
    )
