export type PeriodGranularity = 'daily' | 'weekly' | 'monthly';
export type AlertSeverity = 'info' | 'warning' | 'critical';

export interface MetricsSummary {
  record_count: number;
  currency: string;
  spend: number;
  impressions: number;
  reach: number;
  clicks: number;
  leads: number;
  conversions: number;
  conversion_value: number;
  unique_messaging_contacts: number | null;
  budget: number | null;
  cpc: number | null;
  cpm: number | null;
  ctr: number | null;
  cpa: number | null;
  roas: number | null;
  frequency: number | null;
  cost_per_messaging_contact: number | null;
  lead_acquisition_cost: number | null;
  budget_utilization_pct: number | null;
}

export interface CampaignSummary {
  campaign_name: string;
  ad_set_count: number;
  date_start: string;
  date_end: string;
  metrics: MetricsSummary;
}

export interface PeriodPoint {
  period_label: string;
  date_start: string;
  date_end: string;
  metrics: MetricsSummary;
}

export interface DuplicateGroup {
  signature: string;
  campaign_name: string;
  ad_set_name: string;
  date_start: string;
  date_end: string;
  occurrences: number;
  row_numbers: number[];
}

export interface DuplicateReport {
  total_rows: number;
  unique_rows: number;
  duplicate_row_count: number;
  groups: DuplicateGroup[];
}

export interface PerformanceAlert {
  severity: AlertSeverity;
  code: string;
  campaign_name: string | null;
  message: string;
  metric_value: number | null;
  threshold: number | null;
}

export interface Recommendation {
  title: string;
  rationale: string;
  action: string;
  source: string;
  campaign_name: string | null;
}

export interface AnalysisReport {
  dataset_name: string;
  period: PeriodGranularity;
  deduplicated: boolean;
  summary: MetricsSummary;
  campaigns: CampaignSummary[];
  time_series: PeriodPoint[];
  duplicates: DuplicateReport;
  alerts: PerformanceAlert[];
  recommendations: Recommendation[];
}
