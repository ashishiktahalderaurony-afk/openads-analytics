"""Offline rule-based recommendations with optional pluggable AI provider interface.

Core analytics and recommendations work 100% offline with zero paid API keys.
Users may optionally supply an AIRecommendationProvider implementation if desired.
"""

from __future__ import annotations

from typing import Protocol

from openads_analytics.models import (
    CampaignSummary,
    DuplicateReport,
    MetricsSummary,
    PerformanceAlert,
    Recommendation,
)


class AIRecommendationProvider(Protocol):
    """Optional interface for external/local LLM recommendation providers."""

    def generate(
        self,
        summary: MetricsSummary,
        campaigns: list[CampaignSummary],
        alerts: list[PerformanceAlert],
    ) -> list[Recommendation]:
        """Return additional recommendations for an analyzed campaign set."""
        ...


def build_offline_recommendations(
    summary: MetricsSummary,
    campaigns: list[CampaignSummary],
    alerts: list[PerformanceAlert],
    duplicates: DuplicateReport,
) -> list[Recommendation]:
    """Generate transparent, deterministic optimization recommendations offline."""
    recs: list[Recommendation] = []

    if duplicates.duplicate_row_count > 0:
        recs.append(
            Recommendation(
                title="Clean overlapping date exports before reporting",
                rationale=(
                    f"Detected {duplicates.duplicate_row_count} duplicate row(s) across "
                    f"{len(duplicates.groups)} campaign/date group(s). Overlapping exports "
                    "inflate spend and conversion totals if left uncleaned."
                ),
                action="Use deduplicated mode and standardize export date windows.",
            )
        )

    for camp in campaigns:
        m = camp.metrics
        if m.frequency is not None and m.frequency > 3.0:
            recs.append(
                Recommendation(
                    title="Refresh creative to counter ad fatigue",
                    campaign_name=camp.campaign_name,
                    rationale=(
                        f"Average frequency reached {m.frequency:.2f}, above the 3.0 benchmark "
                        "where audience fatigue typically lowers CTR."
                    ),
                    action="Rotate new creative hooks or expand audience exclusions.",
                )
            )

        if m.roas is not None and m.roas >= 3.0 and (m.budget_utilization_pct or 0.0) >= 85.0:
            recs.append(
                Recommendation(
                    title="Evaluate gradual budget scaling for top ROAS campaign",
                    campaign_name=camp.campaign_name,
                    rationale=(
                        f"ROAS is {m.roas:.2f}x with {m.budget_utilization_pct:.1f}% budget "
                        "utilization, indicating strong return near budget cap."
                    ),
                    action="Test a conservative 15–20% budget increase while monitoring CPA.",
                )
            )

        if m.roas is not None and m.roas < 1.5 and m.spend > 0:
            recs.append(
                Recommendation(
                    title="Audit targeting and landing page conversion funnel",
                    campaign_name=camp.campaign_name,
                    rationale=(
                        f"ROAS is {m.roas:.2f}x on {m.currency} {m.spend:,.2f} spend, below "
                        "sustainable return thresholds."
                    ),
                    action=(
                        "Inspect ad-set breakdown, pause lowest-converting placements, "
                        "and verify pixel events."
                    ),
                )
            )

        if m.ctr is not None and m.ctr < 1.0 and m.impressions >= 500:
            recs.append(
                Recommendation(
                    title="Improve hook and call-to-action relevance",
                    campaign_name=camp.campaign_name,
                    rationale=(
                        f"CTR is {m.ctr:.2f}% across {m.impressions:,} impressions, suggesting "
                        "creative or audience mismatch."
                    ),
                    action="A/B test thumbnail/opening frame and tighten value proposition copy.",
                )
            )

    if not recs and summary.record_count > 0:
        recs.append(
            Recommendation(
                title="Campaign metrics are within configured thresholds",
                rationale=(
                    "No critical anomalies or fatigue warnings triggered across active campaigns."
                ),
                action=(
                    "Continue monitoring weekly trends and test incremental creative variations."
                ),
            )
        )

    return recs
