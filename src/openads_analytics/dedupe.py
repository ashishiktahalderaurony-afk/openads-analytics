"""Duplicate advertising record detection and safe deduplication."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from openads_analytics.models import AdRecord, DuplicateGroup, DuplicateReport


def record_signature(record: AdRecord) -> str:
    """Create a deterministic composite key identifying duplicate ad export rows."""
    return "|".join(
        [
            record.campaign_name.strip().lower(),
            record.ad_set_name.strip().lower(),
            record.date_start.isoformat(),
            record.date_end.isoformat(),
            f"{record.spend:.2f}",
            str(record.impressions),
            str(record.clicks),
        ]
    )


def detect_duplicates(
    records: Sequence[AdRecord],
) -> tuple[list[AdRecord], DuplicateReport]:
    """Identify duplicate rows and return (deduplicated_records, DuplicateReport).

    Row numbers in DuplicateGroup are 1-indexed relative to the input data rows
    (excluding the header row).
    """
    seen_rows: dict[str, list[int]] = defaultdict(list)
    first_record: dict[str, AdRecord] = {}
    unique_records: list[AdRecord] = []

    for idx, record in enumerate(records, start=1):
        sig = record_signature(record)
        seen_rows[sig].append(idx)
        if sig not in first_record:
            first_record[sig] = record
            unique_records.append(record)

    groups: list[DuplicateGroup] = []
    duplicate_count = 0
    for sig, row_nums in seen_rows.items():
        if len(row_nums) > 1:
            rec = first_record[sig]
            duplicate_count += len(row_nums) - 1
            groups.append(
                DuplicateGroup(
                    signature=sig,
                    campaign_name=rec.campaign_name,
                    ad_set_name=rec.ad_set_name,
                    date_start=rec.date_start,
                    date_end=rec.date_end,
                    occurrences=len(row_nums),
                    row_numbers=row_nums,
                )
            )

    report = DuplicateReport(
        total_rows=len(records),
        unique_rows=len(unique_records),
        duplicate_row_count=duplicate_count,
        groups=groups,
    )
    return unique_records, report
