"""CSV, formatted Excel (.xlsx), and PDF report exporters."""

from __future__ import annotations

import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from openads_analytics.models import AnalysisReport


def _fmt(val: float | int | None, suffix: str = "", decimals: int = 2) -> str:
    if val is None:
        return "N/A"
    if isinstance(val, int):
        return f"{val:,}{suffix}"
    return f"{val:,.{decimals}f}{suffix}"


def export_report_csv(report: AnalysisReport) -> bytes:
    """Export campaign comparison metrics to UTF-8 CSV bytes."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "Campaign Name",
            "Ad Sets",
            "Date Start",
            "Date End",
            "Currency",
            "Spend",
            "Impressions",
            "Reach",
            "Frequency",
            "Clicks",
            "CTR (%)",
            "CPC",
            "CPM",
            "Leads",
            "Lead Cost",
            "Conversions",
            "CPA",
            "Conversion Value",
            "ROAS",
            "Unique Messaging Contacts",
            "Cost / Messaging Contact",
            "Budget",
            "Budget Utilization (%)",
        ]
    )
    for camp in report.campaigns:
        m = camp.metrics
        writer.writerow(
            [
                camp.campaign_name,
                camp.ad_set_count,
                camp.date_start.isoformat(),
                camp.date_end.isoformat(),
                m.currency,
                m.spend,
                m.impressions,
                m.reach,
                m.frequency if m.frequency is not None else "",
                m.clicks,
                m.ctr if m.ctr is not None else "",
                m.cpc if m.cpc is not None else "",
                m.cpm if m.cpm is not None else "",
                m.leads,
                m.lead_acquisition_cost if m.lead_acquisition_cost is not None else "",
                m.conversions,
                m.cpa if m.cpa is not None else "",
                m.conversion_value,
                m.roas if m.roas is not None else "",
                m.unique_messaging_contacts if m.unique_messaging_contacts is not None else "",
                m.cost_per_messaging_contact if m.cost_per_messaging_contact is not None else "",
                m.budget if m.budget is not None else "",
                m.budget_utilization_pct if m.budget_utilization_pct is not None else "",
            ]
        )
    return buffer.getvalue().encode("utf-8")


def export_report_xlsx(report: AnalysisReport) -> bytes:
    """Export a multi-sheet formatted Excel workbook (.xlsx)."""
    wb = Workbook()
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # Sheet 1: Executive Summary
    ws_summary = wb.active
    assert ws_summary is not None
    ws_summary.title = "Summary"
    s = report.summary
    ws_summary.append(["Metric", "Value"])
    for cell in ws_summary[1]:
        cell.fill = header_fill
        cell.font = header_font

    summary_rows = [
        ("Dataset", report.dataset_name),
        ("Reporting Period", report.period.value),
        ("Deduplicated", "Yes" if report.deduplicated else "No"),
        ("Records Analyzed", s.record_count),
        ("Currency", s.currency),
        ("Total Spend", s.spend),
        ("Impressions", s.impressions),
        ("Reach", s.reach),
        ("Frequency", s.frequency),
        ("Clicks", s.clicks),
        ("CTR (%)", s.ctr),
        ("CPC", s.cpc),
        ("CPM", s.cpm),
        ("Leads", s.leads),
        ("Lead Acquisition Cost", s.lead_acquisition_cost),
        ("Conversions", s.conversions),
        ("CPA", s.cpa),
        ("Conversion Value", s.conversion_value),
        ("ROAS", s.roas),
        ("Unique Messaging Contacts", s.unique_messaging_contacts),
        ("Cost / Unique Messaging Contact", s.cost_per_messaging_contact),
        ("Allocated Budget", s.budget),
        ("Budget Utilization (%)", s.budget_utilization_pct),
    ]
    for label, value in summary_rows:
        ws_summary.append([label, "N/A" if value is None else value])

    # Sheet 2: Campaign Comparison
    ws_camp = wb.create_sheet(title="Campaigns")
    camp_headers = [
        "Campaign",
        "Spend",
        "Impressions",
        "Reach",
        "Freq",
        "Clicks",
        "CTR %",
        "CPC",
        "CPM",
        "Leads",
        "CPL",
        "Conv",
        "CPA",
        "Revenue",
        "ROAS",
        "Msg Contacts",
        "Cost/Msg",
        "Budget Util %",
    ]
    ws_camp.append(camp_headers)
    for cell in ws_camp[1]:
        cell.fill = header_fill
        cell.font = header_font

    for camp in report.campaigns:
        m = camp.metrics
        ws_camp.append(
            [
                camp.campaign_name,
                m.spend,
                m.impressions,
                m.reach,
                m.frequency,
                m.clicks,
                m.ctr,
                m.cpc,
                m.cpm,
                m.leads,
                m.lead_acquisition_cost,
                m.conversions,
                m.cpa,
                m.conversion_value,
                m.roas,
                m.unique_messaging_contacts,
                m.cost_per_messaging_contact,
                m.budget_utilization_pct,
            ]
        )

    # Sheet 3: Time Series
    ws_ts = wb.create_sheet(title="TimeSeries")
    ws_ts.append(["Period", "Start", "End", "Spend", "Impressions", "Clicks", "CTR %", "ROAS"])
    for cell in ws_ts[1]:
        cell.fill = header_fill
        cell.font = header_font
    for pt in report.time_series:
        ws_ts.append(
            [
                pt.period_label,
                pt.date_start.isoformat(),
                pt.date_end.isoformat(),
                pt.metrics.spend,
                pt.metrics.impressions,
                pt.metrics.clicks,
                pt.metrics.ctr,
                pt.metrics.roas,
            ]
        )

    # Sheet 4: Alerts & Duplicates
    ws_alerts = wb.create_sheet(title="Alerts")
    ws_alerts.append(["Severity", "Code", "Campaign", "Message"])
    for cell in ws_alerts[1]:
        cell.fill = header_fill
        cell.font = header_font
    for alert in report.alerts:
        ws_alerts.append(
            [alert.severity.value, alert.code, alert.campaign_name or "All", alert.message]
        )

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_report_pdf(report: AnalysisReport) -> bytes:
    """Export an executive PDF summary report using ReportLab."""
    out = io.BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=letter,
        title=f"OpenAds Analytics - {report.dataset_name}",
    )
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("OpenAds Analytics — Campaign Performance Report", styles["Title"]))
    elements.append(
        Paragraph(
            f"Dataset: <b>{report.dataset_name}</b> | Granularity: <b>{report.period.value}</b> | "
            f"Deduplicated: <b>{'Yes' if report.deduplicated else 'No'}</b>",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 12))

    s = report.summary
    kpi_data = [
        ["KPI", "Value", "KPI", "Value"],
        ["Total Spend", f"{s.currency} {_fmt(s.spend)}", "ROAS", _fmt(s.roas, "x")],
        ["Impressions", _fmt(s.impressions), "Reach", _fmt(s.reach)],
        ["Clicks", _fmt(s.clicks), "CTR", _fmt(s.ctr, "%")],
        ["CPC", f"{s.currency} {_fmt(s.cpc)}", "CPM", f"{s.currency} {_fmt(s.cpm)}"],
        ["Conversions", _fmt(s.conversions), "CPA", f"{s.currency} {_fmt(s.cpa)}"],
        ["Leads", _fmt(s.leads), "Lead Cost", f"{s.currency} {_fmt(s.lead_acquisition_cost)}"],
        ["Frequency", _fmt(s.frequency), "Budget Util.", _fmt(s.budget_utilization_pct, "%")],
        [
            "Msg Contacts",
            _fmt(s.unique_messaging_contacts),
            "Cost / Msg",
            f"{s.currency} {_fmt(s.cost_per_messaging_contact)}",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[110, 125, 110, 125])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("Campaign Comparison", styles["Heading2"]))
    camp_rows = [["Campaign", "Spend", "CTR", "CPC", "ROAS", "Freq"]]
    for camp in report.campaigns[:15]:
        m = camp.metrics
        camp_rows.append(
            [
                camp.campaign_name[:34],
                f"{m.currency} {_fmt(m.spend)}",
                _fmt(m.ctr, "%"),
                _fmt(m.cpc),
                _fmt(m.roas, "x"),
                _fmt(m.frequency),
            ]
        )
    camp_table = Table(camp_rows, colWidths=[175, 85, 55, 55, 55, 45])
    camp_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(camp_table)
    elements.append(Spacer(1, 14))

    elements.append(Paragraph("Alerts & Recommendations", styles["Heading2"]))
    if report.alerts:
        for alert in report.alerts[:10]:
            prefix = f"[{alert.severity.value.upper()}]"
            scope = f" ({alert.campaign_name})" if alert.campaign_name else ""
            elements.append(Paragraph(f"{prefix}{scope} {alert.message}", styles["Normal"]))
    else:
        elements.append(Paragraph("No performance alerts triggered.", styles["Normal"]))

    doc.build(elements)
    return out.getvalue()
