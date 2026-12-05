"""Typed Pydantic v2 domain models for OpenAds Analytics."""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class PeriodGranularity(StrEnum):
    """Supported reporting aggregation intervals."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class AlertSeverity(StrEnum):
    """Severity levels for campaign performance alerts."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AdRecord(BaseModel):
    """Normalized advertising performance record from CSV or Excel exports."""

    model_config = ConfigDict(str_strip_whitespace=True)

    campaign_name: str = Field(min_length=1)
    ad_set_name: str = ""
    date_start: date
    date_end: date
    currency: str = "USD"
    spend: float = Field(default=0.0, ge=0.0)
    impressions: int = Field(default=0, ge=0)
    reach: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    leads: int = Field(default=0, ge=0)
    conversions: int = Field(default=0, ge=0)
    conversion_value: float = Field(default=0.0, ge=0.0)
    unique_messaging_contacts: int | None = Field(default=None, ge=0)
    budget: float | None = Field(default=None, ge=0.0)


class MetricsSummary(BaseModel):
    """Aggregated advertising KPIs with safe null handling for undefined ratios."""

    record_count: int = 0
    currency: str = "USD"
    spend: float = 0.0
    impressions: int = 0
    reach: int = 0
    clicks: int = 0
    leads: int = 0
    conversions: int = 0
    conversion_value: float = 0.0
    unique_messaging_contacts: int | None = None
    budget: float | None = None

    cpc: float | None = Field(default=None, description="Cost per click")
    cpm: float | None = Field(default=None, description="Cost per 1,000 impressions")
    ctr: float | None = Field(default=None, description="Click-through rate (%)")
    cpa: float | None = Field(default=None, description="Cost per acquisition/conversion")
    roas: float | None = Field(default=None, description="Return on ad spend")
    frequency: float | None = Field(default=None, description="Impressions per reached person")
    cost_per_messaging_contact: float | None = Field(
        default=None, description="Spend per unique messaging contact"
    )
    lead_acquisition_cost: float | None = Field(default=None, description="Spend per lead")
    budget_utilization_pct: float | None = Field(
        default=None, description="Percentage of allocated budget spent"
    )


class CampaignSummary(BaseModel):
    """Per-campaign comparison row."""

    campaign_name: str
    ad_set_count: int
    date_start: date
    date_end: date
    metrics: MetricsSummary


class PeriodPoint(BaseModel):
    """Time-series point for daily, weekly, or monthly reporting."""

    period_label: str
    date_start: date
    date_end: date
    metrics: MetricsSummary


class DuplicateGroup(BaseModel):
    """Details of a duplicate record cluster detected during ingestion."""

    signature: str
    campaign_name: str
    ad_set_name: str
    date_start: date
    date_end: date
    occurrences: int
    row_numbers: list[int]


class DuplicateReport(BaseModel):
    """Summary of duplicate rows detected in the uploaded dataset."""

    total_rows: int
    unique_rows: int
    duplicate_row_count: int
    groups: list[DuplicateGroup] = Field(default_factory=list)


class AlertConfig(BaseModel):
    """Configurable thresholds for campaign performance alerts."""

    max_frequency: float = Field(default=3.0, gt=0.0)
    min_ctr_pct: float = Field(default=1.0, ge=0.0)
    max_cpc: float = Field(default=2.5, gt=0.0)
    min_roas: float = Field(default=2.0, ge=0.0)
    max_budget_utilization_pct: float = Field(default=100.0, gt=0.0)
    min_budget_utilization_pct: float = Field(default=50.0, ge=0.0)
    min_impressions_for_rate_alerts: int = Field(default=500, ge=0)


class PerformanceAlert(BaseModel):
    """Actionable alert triggered by campaign performance thresholds."""

    severity: AlertSeverity
    code: str
    campaign_name: str | None = None
    message: str
    metric_value: float | None = None
    threshold: float | None = None


class Recommendation(BaseModel):
    """Optimization recommendation (offline rule engine by default; optional AI)."""

    title: str
    rationale: str
    action: str
    source: str = "offline-rule-engine"
    campaign_name: str | None = None


class AnalysisReport(BaseModel):
    """Complete advertising analytics report."""

    dataset_name: str
    period: PeriodGranularity
    deduplicated: bool
    summary: MetricsSummary
    campaigns: list[CampaignSummary]
    time_series: list[PeriodPoint]
    duplicates: DuplicateReport
    alerts: list[PerformanceAlert]
    recommendations: list[Recommendation]
