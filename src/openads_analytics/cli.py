"""Command-line interface for offline advertising report analysis."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from openads_analytics import __version__
from openads_analytics.analytics import analyze_records
from openads_analytics.exporters import (
    export_report_csv,
    export_report_pdf,
    export_report_xlsx,
)
from openads_analytics.ingest import IngestionError, load_records_from_file
from openads_analytics.models import PeriodGranularity


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="openads",
        description="OpenAds Analytics — Privacy-first offline advertising analytics CLI.",
    )
    parser.add_argument("--version", action="version", version=f"openads-analytics {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze_cmd = subparsers.add_parser(
        "analyze", help="Analyze a Meta/Facebook Ads CSV or Excel (.xlsx) report."
    )
    analyze_cmd.add_argument("input_file", type=Path, help="Path to CSV or XLSX report file")
    analyze_cmd.add_argument(
        "--period",
        choices=[p.value for p in PeriodGranularity],
        default=PeriodGranularity.DAILY.value,
        help="Time-series grouping granularity (default: daily)",
    )
    analyze_cmd.add_argument(
        "--keep-duplicates",
        action="store_true",
        help="Include duplicate rows instead of deduplicating automatically",
    )
    analyze_cmd.add_argument("--json", action="store_true", help="Print full JSON report to stdout")
    analyze_cmd.add_argument("--export-csv", type=Path, help="Write campaign summary CSV to path")
    analyze_cmd.add_argument("--export-xlsx", type=Path, help="Write multi-sheet Excel report")
    analyze_cmd.add_argument("--export-pdf", type=Path, help="Write executive PDF report")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "analyze":
        try:
            records = load_records_from_file(args.input_file)
        except IngestionError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        report = analyze_records(
            records,
            dataset_name=args.input_file.name,
            period=PeriodGranularity(args.period),
            deduplicate=not args.keep_duplicates,
        )

        if args.export_csv:
            args.export_csv.write_bytes(export_report_csv(report))
        if args.export_xlsx:
            args.export_xlsx.write_bytes(export_report_xlsx(report))
        if args.export_pdf:
            args.export_pdf.write_bytes(export_report_pdf(report))

        if args.json:
            print(report.model_dump_json(indent=2))
        else:
            s = report.summary
            dups = report.duplicates.duplicate_row_count
            print(f"OpenAds Analytics — {report.dataset_name}")
            print(f"  Records analyzed : {s.record_count} (duplicates found: {dups})")
            print(f"  Total spend      : {s.currency} {s.spend:,.2f}")
            print(
                f"  Impressions      : {s.impressions:,} | "
                f"Reach: {s.reach:,} | Freq: {s.frequency}"
            )
            print(
                f"  Clicks           : {s.clicks:,} | "
                f"CTR: {s.ctr}% | CPC: {s.cpc} | CPM: {s.cpm}"
            )
            print(f"  Conversions      : {s.conversions:,} | CPA: {s.cpa} | ROAS: {s.roas}x")
            print(f"  Leads            : {s.leads:,} | CPL: {s.lead_acquisition_cost}")
            print(f"  Alerts triggered : {len(report.alerts)}")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
