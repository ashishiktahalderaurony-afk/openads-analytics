"""OpenAds Analytics — Privacy-first, offline-capable advertising analytics toolkit."""

from openads_analytics.analytics import analyze_records
from openads_analytics.dedupe import detect_duplicates
from openads_analytics.ingest import load_records_from_bytes, load_records_from_file
from openads_analytics.metrics import compute_metrics
from openads_analytics.models import (
    AdRecord,
    AlertConfig,
    AnalysisReport,
    CampaignSummary,
    DuplicateReport,
    MetricsSummary,
    PerformanceAlert,
    PeriodGranularity,
    PeriodPoint,
    Recommendation,
)

__version__ = "0.1.0"

__all__ = [
    "AdRecord",
    "AlertConfig",
    "AnalysisReport",
    "CampaignSummary",
    "DuplicateReport",
    "MetricsSummary",
    "PerformanceAlert",
    "PeriodGranularity",
    "PeriodPoint",
    "Recommendation",
    "__version__",
    "analyze_records",
    "compute_metrics",
    "detect_duplicates",
    "load_records_from_bytes",
    "load_records_from_file",
]
