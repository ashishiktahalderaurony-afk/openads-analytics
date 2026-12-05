import { useEffect, useState, type ChangeEvent } from 'react';
import { TimeSeriesChart } from './components/TimeSeriesChart';
import type { AnalysisReport, PeriodGranularity } from './types';
import { formatCurrency, formatNumber, formatPercent, formatRoas } from './utils/format';

const API_BASE = import.meta.env.VITE_API_BASE ?? '';

export default function App() {
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [period, setPeriod] = useState<PeriodGranularity>('daily');
  const [deduplicate, setDeduplicate] = useState<boolean>(true);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  async function loadSample(nextPeriod: PeriodGranularity, nextDedupe: boolean) {
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(
        `${API_BASE}/api/sample?period=${nextPeriod}&deduplicate=${nextDedupe}`
      );
      if (!resp.ok) throw new Error(`API returned ${resp.status}`);
      const data = (await resp.json()) as AnalysisReport;
      setReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load sample dataset.');
    } finally {
      setLoading(false);
    }
  }

  async function analyzeFile(file: File, nextPeriod: PeriodGranularity, nextDedupe: boolean) {
    setLoading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append('file', file);
      const resp = await fetch(
        `${API_BASE}/api/analyze?period=${nextPeriod}&deduplicate=${nextDedupe}`,
        { method: 'POST', body: form }
      );
      if (!resp.ok) {
        const body = (await resp.json().catch(() => ({}))) as { detail?: string };
        throw new Error(body.detail ?? `Upload failed (${resp.status})`);
      }
      const data = (await resp.json()) as AnalysisReport;
      setReport(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to analyze uploaded file.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (selectedFile) {
      void analyzeFile(selectedFile, period, deduplicate);
    } else {
      void loadSample(period, deduplicate);
    }
  }, [period, deduplicate, selectedFile]);

  function handleFileChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] ?? null;
    if (file) setSelectedFile(file);
  }

  async function handleExport(fmt: 'csv' | 'xlsx' | 'pdf' | 'sheets-json') {
    if (!report) return;
    try {
      const resp = await fetch(`${API_BASE}/api/export/${fmt}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(report),
      });
      if (!resp.ok) throw new Error(`Export failed (${resp.status})`);
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      const ext = fmt === 'sheets-json' ? 'json' : fmt;
      a.href = url;
      a.download = `openads_report.${ext}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Export error');
    }
  }

  const s = report?.summary;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8">
      <header className="flex flex-col gap-4 border-b border-slate-800 pb-6 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">OpenAds Analytics</h1>
          <p className="mt-1 text-sm text-slate-400">
            Privacy-first, offline-capable advertising analytics for Meta/Facebook Ads CSV &amp; Excel reports.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="cursor-pointer rounded-lg bg-sky-500 px-3.5 py-2 text-sm font-medium text-slate-950 hover:bg-sky-400">
            Upload CSV / XLSX
            <input
              type="file"
              accept=".csv,.xlsx,.xlsm"
              onChange={handleFileChange}
              className="sr-only"
            />
          </label>
          <button
            type="button"
            onClick={() => setSelectedFile(null)}
            className="rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-sm text-slate-200 hover:bg-slate-800"
          >
            Synthetic Demo
          </button>
        </div>
      </header>

      <section className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4">
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span className="text-slate-400">Period:</span>
          {(['daily', 'weekly', 'monthly'] as const).map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setPeriod(p)}
              className={`rounded-md px-3 py-1 capitalize ${
                period === p
                  ? 'bg-sky-500/20 font-medium text-sky-300 ring-1 ring-sky-500/40'
                  : 'text-slate-400 hover:bg-slate-800'
              }`}
            >
              {p}
            </button>
          ))}

          <label className="ml-2 inline-flex items-center gap-2 text-slate-300">
            <input
              type="checkbox"
              checked={deduplicate}
              onChange={(e) => setDeduplicate(e.target.checked)}
              className="rounded border-slate-700 bg-slate-800"
            />
            Deduplicate rows
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(['csv', 'xlsx', 'pdf', 'sheets-json'] as const).map((fmt) => (
            <button
              key={fmt}
              type="button"
              disabled={!report}
              onClick={() => void handleExport(fmt)}
              className="rounded-md border border-slate-700 px-2.5 py-1 text-xs uppercase tracking-wide text-slate-200 hover:bg-slate-800 disabled:opacity-40"
            >
              Export {fmt === 'sheets-json' ? 'Sheets JSON' : fmt}
            </button>
          ))}
        </div>
      </section>

      {error && (
        <div role="alert" className="rounded-lg border border-rose-500/40 bg-rose-950/40 p-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {loading && <p className="text-sm text-slate-400">Analyzing advertising report locally…</p>}

      {report && s && (
        <>
          <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {[
              { label: 'Total Spend', value: formatCurrency(s.spend, s.currency) },
              { label: 'ROAS', value: formatRoas(s.roas) },
              { label: 'CTR', value: formatPercent(s.ctr) },
              { label: 'CPC', value: formatCurrency(s.cpc, s.currency) },
              { label: 'CPM', value: formatCurrency(s.cpm, s.currency) },
              { label: 'CPA', value: formatCurrency(s.cpa, s.currency) },
              { label: 'Frequency', value: formatNumber(s.frequency, 2) },
              { label: 'Lead Cost (CPL)', value: formatCurrency(s.lead_acquisition_cost, s.currency) },
              {
                label: 'Cost / Msg Contact',
                value: formatCurrency(s.cost_per_messaging_contact, s.currency),
              },
              { label: 'Budget Util.', value: formatPercent(s.budget_utilization_pct) },
            ].map((kpi) => (
              <div
                key={kpi.label}
                className="rounded-xl border border-slate-800 bg-slate-900/70 p-4"
              >
                <p className="text-xs uppercase tracking-wide text-slate-400">{kpi.label}</p>
                <p className="mt-1.5 text-lg font-semibold text-white">{kpi.value}</p>
              </div>
            ))}
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <h2 className="mb-4 text-base font-semibold text-white">
                Performance Trend ({report.period})
              </h2>
              <TimeSeriesChart points={report.time_series} currency={s.currency} />
            </div>

            <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/70 p-5">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-white">Alerts &amp; Duplicates</h2>
                <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-xs text-slate-300">
                  {report.duplicates.duplicate_row_count} duplicate(s)
                </span>
              </div>

              {report.alerts.length === 0 ? (
                <p className="text-sm text-emerald-300">All campaigns are within configured thresholds.</p>
              ) : (
                <ul className="space-y-2 text-sm">
                  {report.alerts.map((a, idx) => (
                    <li
                      key={`${a.code}-${idx}`}
                      className="rounded-lg border border-slate-800 bg-slate-950/60 p-3"
                    >
                      <span className="mr-2 rounded bg-amber-500/20 px-1.5 py-0.5 text-xs font-semibold uppercase text-amber-300">
                        {a.severity}
                      </span>
                      {a.campaign_name && (
                        <strong className="mr-1 text-slate-200">{a.campaign_name}:</strong>
                      )}
                      <span className="text-slate-300">{a.message}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>

          <section className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/70 p-5">
            <h2 className="mb-3 text-base font-semibold text-white">Campaign Comparison</h2>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
                <tr>
                  <th className="py-2 pr-4">Campaign</th>
                  <th className="py-2 pr-4">Spend</th>
                  <th className="py-2 pr-4">CTR</th>
                  <th className="py-2 pr-4">CPC</th>
                  <th className="py-2 pr-4">ROAS</th>
                  <th className="py-2 pr-4">Freq</th>
                  <th className="py-2 pr-4">CPL</th>
                  <th className="py-2">Budget Util</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80 text-slate-200">
                {report.campaigns.map((c) => (
                  <tr key={c.campaign_name}>
                    <td className="py-2.5 pr-4 font-medium">{c.campaign_name}</td>
                    <td className="py-2.5 pr-4">{formatCurrency(c.metrics.spend, c.metrics.currency)}</td>
                    <td className="py-2.5 pr-4">{formatPercent(c.metrics.ctr)}</td>
                    <td className="py-2.5 pr-4">{formatCurrency(c.metrics.cpc, c.metrics.currency)}</td>
                    <td className="py-2.5 pr-4">{formatRoas(c.metrics.roas)}</td>
                    <td className="py-2.5 pr-4">{formatNumber(c.metrics.frequency, 2)}</td>
                    <td className="py-2.5 pr-4">
                      {formatCurrency(c.metrics.lead_acquisition_cost, c.metrics.currency)}
                    </td>
                    <td className="py-2.5">{formatPercent(c.metrics.budget_utilization_pct)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
            <h2 className="mb-3 text-base font-semibold text-white">
              Offline Diagnostics &amp; Recommendations
            </h2>
            <div className="grid gap-3 md:grid-cols-2">
              {report.recommendations.map((rec, i) => (
                <div
                  key={`${rec.title}-${i}`}
                  className="rounded-lg border border-slate-800 bg-slate-950/60 p-4"
                >
                  <p className="font-medium text-white">{rec.title}</p>
                  {rec.campaign_name && (
                    <p className="mt-0.5 text-xs text-sky-400">{rec.campaign_name}</p>
                  )}
                  <p className="mt-1.5 text-sm text-slate-300">{rec.rationale}</p>
                  <p className="mt-2 text-xs text-emerald-300">Action: {rec.action}</p>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
