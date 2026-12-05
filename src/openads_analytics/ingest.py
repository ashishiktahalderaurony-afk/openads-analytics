"""CSV and Excel ingestion for Meta/Facebook Ads Manager and generic ad reports."""

from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from openads_analytics.models import AdRecord

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB safety limit

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "campaign_name": (
        "campaign_name",
        "campaign name",
        "campaign",
    ),
    "ad_set_name": (
        "ad_set_name",
        "ad set name",
        "adset name",
        "ad set",
        "adset",
    ),
    "date_start": (
        "reporting starts",
        "date_start",
        "start date",
        "date",
        "day",
    ),
    "date_end": (
        "reporting ends",
        "date_end",
        "end date",
    ),
    "currency": (
        "currency",
        "account currency",
    ),
    "spend": (
        "amount spent",
        "spend",
        "cost",
        "ad spend",
    ),
    "impressions": ("impressions",),
    "reach": ("reach",),
    "clicks": (
        "link clicks",
        "clicks (all)",
        "clicks",
        "outbound clicks",
    ),
    "leads": (
        "leads",
        "on-facebook leads",
        "website leads",
        "meta leads",
    ),
    "conversions": (
        "purchases",
        "conversions",
        "results",
        "website purchases",
    ),
    "conversion_value": (
        "purchases conversion value",
        "purchase conversion value",
        "conversion value",
        "revenue",
        "sales",
    ),
    "unique_messaging_contacts": (
        "messaging conversations started",
        "unique messaging contacts",
        "new messaging connections",
        "messaging contacts",
    ),
    "budget": (
        "budget",
        "ad set budget",
        "campaign budget",
        "daily budget",
        "allocated budget",
    ),
}

CURRENCY_SUFFIX_RE = re.compile(r"\(([A-Z]{3})\)\s*$")


class IngestionError(ValueError):
    """Raised when an uploaded CSV/Excel file cannot be parsed into ad records."""


def _normalize_header(raw: str) -> str:
    """Normalize column header for alias matching while stripping currency tags."""
    cleaned = raw.strip().lstrip("\ufeff")
    cleaned = CURRENCY_SUFFIX_RE.sub("", cleaned).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.lower()


def _extract_currency_from_headers(headers: list[str]) -> str:
    """Detect currency code embedded in Meta headers such as 'Amount spent (USD)'."""
    for header in headers:
        match = CURRENCY_SUFFIX_RE.search(header.strip())
        if match:
            return match.group(1)
    return "USD"


def _parse_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text in {"-", "—", "N/A", "n/a", "null", "None"}:
        return default
    cleaned = re.sub(r"[^0-9.\-]", "", text.replace(",", ""))
    if not cleaned:
        return default
    return float(cleaned)


def _parse_optional_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text in {"-", "—", "N/A", "n/a", "null", "None"}:
        return None
    return _parse_float(text)


def _parse_int(value: Any, default: int = 0) -> int:
    return max(0, round(_parse_float(value, float(default))))


def _parse_optional_int(value: Any) -> int | None:
    parsed = _parse_optional_float(value)
    if parsed is None:
        return None
    return max(0, round(parsed))


def _parse_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        raise IngestionError("Encountered empty date cell in advertising report.")
    formats = (
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%dT%H:%M:%S",
    )
    for fmt in formats:
        try:
            return datetime.strptime(text[:19], fmt).date()
        except ValueError:
            continue
    raise IngestionError(f"Unsupported date format: {text!r}")


def _build_column_map(headers: list[str]) -> dict[str, str]:
    """Map canonical AdRecord field names to the original header names."""
    normalized_lookup = {_normalize_header(h): h for h in headers if h and h.strip()}
    mapped: dict[str, str] = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized_lookup:
                mapped[canonical] = normalized_lookup[alias]
                break
    return mapped


def _rows_to_records(headers: list[str], rows: list[dict[str, Any]]) -> list[AdRecord]:
    col_map = _build_column_map(headers)
    if "campaign_name" not in col_map:
        raise IngestionError(
            "Missing required campaign name column (expected e.g. 'Campaign name' or 'campaign')."
        )
    if "date_start" not in col_map:
        raise IngestionError(
            "Missing required date column (expected e.g. 'Reporting starts' or 'date')."
        )

    detected_currency = _extract_currency_from_headers(headers)
    records: list[AdRecord] = []

    for row_index, row in enumerate(rows, start=2):
        raw_campaign = row.get(col_map["campaign_name"])
        campaign_name = str(raw_campaign).strip() if raw_campaign is not None else ""
        # Skip blank summary/footer rows often appended by Ads Manager exports
        if not campaign_name or campaign_name.lower() in {"total", "all", "results summary"}:
            continue

        try:
            date_start = _parse_date(row.get(col_map["date_start"]))
            date_end_col = col_map.get("date_end")
            raw_end = row.get(date_end_col) if date_end_col else None
            date_end = _parse_date(raw_end) if raw_end not in (None, "") else date_start
            if date_end < date_start:
                date_end = date_start

            currency_col = col_map.get("currency")
            currency = (
                str(row.get(currency_col)).strip().upper()
                if currency_col and row.get(currency_col)
                else detected_currency
            )

            ad_set_col = col_map.get("ad_set_name")
            ad_set_name = (
                str(row.get(ad_set_col)).strip()
                if ad_set_col and row.get(ad_set_col) is not None
                else ""
            )

            msg_col = col_map.get("unique_messaging_contacts")
            msg_contacts = _parse_optional_int(row.get(msg_col)) if msg_col else None

            budget_col = col_map.get("budget")
            budget = _parse_optional_float(row.get(budget_col)) if budget_col else None

            record = AdRecord(
                campaign_name=campaign_name,
                ad_set_name=ad_set_name,
                date_start=date_start,
                date_end=date_end,
                currency=currency,
                spend=max(0.0, _parse_float(row.get(col_map.get("spend", "")))),
                impressions=_parse_int(row.get(col_map.get("impressions", ""))),
                reach=_parse_int(row.get(col_map.get("reach", ""))),
                clicks=_parse_int(row.get(col_map.get("clicks", ""))),
                leads=_parse_int(row.get(col_map.get("leads", ""))),
                conversions=_parse_int(row.get(col_map.get("conversions", ""))),
                conversion_value=max(
                    0.0, _parse_float(row.get(col_map.get("conversion_value", "")))
                ),
                unique_messaging_contacts=msg_contacts,
                budget=budget,
            )
            records.append(record)
        except Exception as exc:  # noqa: BLE001
            raise IngestionError(f"Invalid data on row {row_index}: {exc}") from exc

    if not records:
        raise IngestionError("No valid campaign rows were found in the uploaded file.")
    return records


def load_records_from_csv_bytes(data: bytes) -> list[AdRecord]:
    """Parse UTF-8 (with or without BOM) CSV bytes into validated AdRecord objects."""
    if len(data) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise IngestionError(f"File exceeds maximum size limit of {limit_mb} MB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise IngestionError("CSV file has no header row.")
    headers = [h for h in reader.fieldnames if h is not None]
    rows = list(reader)
    return _rows_to_records(headers, rows)


def load_records_from_xlsx_bytes(data: bytes) -> list[AdRecord]:
    """Parse an Excel (.xlsx) workbook's first sheet into validated AdRecord objects."""
    if len(data) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise IngestionError(f"File exceeds maximum size limit of {limit_mb} MB.")
    workbook = load_workbook(filename=io.BytesIO(data), read_only=True, data_only=True)
    try:
        sheet = workbook.active
        if sheet is None:
            raise IngestionError("Excel workbook contains no active worksheet.")
        row_iter = sheet.iter_rows(values_only=True)
        try:
            raw_headers = next(row_iter)
        except StopIteration as exc:
            raise IngestionError("Excel worksheet is empty.") from exc

        headers = [str(cell).strip() if cell is not None else "" for cell in raw_headers]
        rows: list[dict[str, Any]] = []
        for values in row_iter:
            if not any(v is not None and str(v).strip() != "" for v in values):
                continue
            rows.append(dict(zip(headers, values, strict=False)))
        return _rows_to_records(headers, rows)
    finally:
        workbook.close()


def load_records_from_bytes(data: bytes, filename: str) -> list[AdRecord]:
    """Dispatch ingestion by file extension (.csv or .xlsx)."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".csv":
        return load_records_from_csv_bytes(data)
    if suffix in {".xlsx", ".xlsm"}:
        return load_records_from_xlsx_bytes(data)
    raise IngestionError(f"Unsupported file type {suffix!r}. Please upload a .csv or .xlsx file.")


def load_records_from_file(path: str | Path) -> list[AdRecord]:
    """Load and parse advertising records from a local CSV or Excel file."""
    file_path = Path(path)
    if not file_path.exists():
        raise IngestionError(f"File not found: {file_path}")
    return load_records_from_bytes(file_path.read_bytes(), file_path.name)
