"""Lightweight, privacy-first local SQLite persistence for saved reports."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from openads_analytics.models import AnalysisReport


@dataclass(frozen=True)
class SavedReportMeta:
    """Lightweight metadata entry for a locally stored analysis snapshot."""

    id: int
    dataset_name: str
    period: str
    total_spend: float
    currency: str
    campaign_count: int
    created_at: str


class ReportStore:
    """Local SQLite store using strictly parameterized queries."""

    def __init__(self, db_path: str | Path = "openads_local.db") -> None:
        self.db_path = Path(db_path)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with closing(self._connect()) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS saved_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dataset_name TEXT NOT NULL,
                    period TEXT NOT NULL,
                    total_spend REAL NOT NULL,
                    currency TEXT NOT NULL,
                    campaign_count INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    report_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save(self, report: AnalysisReport) -> int:
        """Persist an AnalysisReport locally and return its integer ID."""
        now = datetime.now(tz=UTC).isoformat()
        with closing(self._connect()) as conn:
            cursor = conn.execute(
                """
                INSERT INTO saved_reports (
                    dataset_name, period, total_spend, currency,
                    campaign_count, created_at, report_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.dataset_name,
                    report.period.value,
                    report.summary.spend,
                    report.summary.currency,
                    len(report.campaigns),
                    now,
                    report.model_dump_json(),
                ),
            )
            conn.commit()
            assert cursor.lastrowid is not None
            return int(cursor.lastrowid)

    def list_reports(self, limit: int = 50) -> list[SavedReportMeta]:
        """List saved local analysis snapshots newest-first."""
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT id, dataset_name, period, total_spend, currency,
                       campaign_count, created_at
                FROM saved_reports
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            SavedReportMeta(
                id=int(r["id"]),
                dataset_name=str(r["dataset_name"]),
                period=str(r["period"]),
                total_spend=float(r["total_spend"]),
                currency=str(r["currency"]),
                campaign_count=int(r["campaign_count"]),
                created_at=str(r["created_at"]),
            )
            for r in rows
        ]

    def get(self, report_id: int) -> AnalysisReport | None:
        """Retrieve a full AnalysisReport by ID."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT report_json FROM saved_reports WHERE id = ?",
                (report_id,),
            ).fetchone()
        if row is None:
            return None
        return AnalysisReport.model_validate_json(str(row["report_json"]))

    def delete(self, report_id: int) -> bool:
        """Delete a saved report snapshot. Returns True if a row was removed."""
        with closing(self._connect()) as conn:
            cursor = conn.execute("DELETE FROM saved_reports WHERE id = ?", (report_id,))
            conn.commit()
            return cursor.rowcount > 0
