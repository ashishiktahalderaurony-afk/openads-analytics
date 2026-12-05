"""Tests for CSV/Excel ingestion and duplicate row detection."""

import io
from pathlib import Path

import pytest
from openpyxl import Workbook

from openads_analytics.dedupe import detect_duplicates
from openads_analytics.ingest import (
    IngestionError,
    load_records_from_bytes,
    load_records_from_file,
)


def test_csv_ingestion_with_meta_headers_and_currency() -> None:
    csv_text = (
        "Campaign name,Ad set name,Reporting starts,Reporting ends,Amount spent (EUR),"
        "Impressions,Reach,Link clicks,Leads,Purchases,Purchases conversion value,"
        "Messaging conversations started,Budget\n"
        "Alpha,Set 1,2026-03-01,2026-03-01,\"1,250.50\",50000,40000,1000,50,20,3750.00,40,1500\n"
        "Total,,2026-03-01,2026-03-01,1250.50,50000,40000,1000,50,20,3750.00,40,1500\n"
    )
    records = load_records_from_bytes(csv_text.encode("utf-8"), "meta_export.csv")
    assert len(records) == 1
    assert records[0].currency == "EUR"
    assert records[0].spend == 1250.5
    assert records[0].unique_messaging_contacts == 40
    assert records[0].budget == 1500.0


def test_xlsx_ingestion_roundtrip() -> None:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(
        [
            "Campaign name",
            "Reporting starts",
            "Amount spent (USD)",
            "Impressions",
            "Reach",
            "Clicks",
            "Conversions",
            "Revenue",
        ]
    )
    ws.append(["Beta Launch", "03/15/2026", "$95.25", 12000, 9000, 300, 12, "$480.00"])
    buf = io.BytesIO()
    wb.save(buf)

    records = load_records_from_bytes(buf.getvalue(), "beta.xlsx")
    assert len(records) == 1
    assert records[0].campaign_name == "Beta Launch"
    assert records[0].spend == 95.25
    assert records[0].conversion_value == 480.0


def test_ingestion_rejects_invalid_extension_and_missing_columns() -> None:
    with pytest.raises(IngestionError, match="Unsupported file type"):
        load_records_from_bytes(b"hello", "notes.txt")

    with pytest.raises(IngestionError, match="Missing required campaign name"):
        load_records_from_bytes(b"Date,Spend\n2026-03-01,10\n", "bad.csv")

    with pytest.raises(IngestionError, match="Missing required date"):
        load_records_from_bytes(b"Campaign name,Spend\nAlpha,10\n", "bad.csv")


def test_sample_csv_duplicate_detection() -> None:
    sample_path = Path(__file__).resolve().parents[1] / "examples" / "meta_ads_sample.csv"
    records = load_records_from_file(sample_path)
    unique_records, dup_report = detect_duplicates(records)

    assert dup_report.total_rows == 11
    assert dup_report.unique_rows == 9
    assert dup_report.duplicate_row_count == 2
    assert len(unique_records) == 9
    assert len(dup_report.groups) == 2
