"""FastAPI local REST API for OpenAds Analytics."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from openads_analytics import __version__
from openads_analytics.analytics import analyze_records
from openads_analytics.exporters import (
    export_report_csv,
    export_report_pdf,
    export_report_xlsx,
)
from openads_analytics.ingest import (
    MAX_UPLOAD_BYTES,
    IngestionError,
    load_records_from_bytes,
    load_records_from_file,
)
from openads_analytics.integrations.google_sheets import build_sheets_api_values_payload
from openads_analytics.models import AlertConfig, AnalysisReport, PeriodGranularity
from openads_analytics.storage import ReportStore, SavedReportMeta

SAMPLE_CSV_PATH = Path(__file__).resolve().parents[2] / "examples" / "meta_ads_sample.csv"


def _allowed_origins() -> list[str]:
    raw = os.getenv("OPENADS_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def create_app(db_path: str | Path | None = None) -> FastAPI:
    """Create and configure the OpenAds Analytics FastAPI application."""
    resolved_db = Path(db_path) if db_path is not None else Path(
        os.getenv("OPENADS_DB_PATH", "openads_local.db")
    )
    store = ReportStore(resolved_db)

    app = FastAPI(
        title="OpenAds Analytics API",
        version=__version__,
        description=(
            "Privacy-first, offline-capable advertising analytics API for Meta/Facebook Ads "
            "CSV and Excel reports."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_allowed_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__, "mode": "offline-first"}

    @app.get("/api/sample", response_model=AnalysisReport)
    def analyze_sample(
        period: Annotated[PeriodGranularity, Query()] = PeriodGranularity.DAILY,
        deduplicate: Annotated[bool, Query()] = True,
    ) -> AnalysisReport:
        if not SAMPLE_CSV_PATH.exists():
            raise HTTPException(status_code=404, detail="Synthetic sample dataset not found.")
        records = load_records_from_file(SAMPLE_CSV_PATH)
        return analyze_records(
            records,
            dataset_name="meta_ads_sample.csv (synthetic)",
            period=period,
            deduplicate=deduplicate,
        )

    @app.post("/api/analyze", response_model=AnalysisReport)
    async def analyze_upload(
        file: Annotated[UploadFile, File(...)],
        period: Annotated[PeriodGranularity, Query()] = PeriodGranularity.DAILY,
        deduplicate: Annotated[bool, Query()] = True,
        save_snapshot: Annotated[bool, Query()] = False,
        max_frequency: Annotated[float, Query(gt=0.0)] = 3.0,
        min_ctr_pct: Annotated[float, Query(ge=0.0)] = 1.0,
        max_cpc: Annotated[float, Query(gt=0.0)] = 2.5,
        min_roas: Annotated[float, Query(ge=0.0)] = 2.0,
    ) -> AnalysisReport:
        filename = file.filename or "upload.csv"
        raw = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(raw) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Uploaded file exceeds 10 MB limit.")

        try:
            records = load_records_from_bytes(raw, filename)
        except IngestionError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        report = analyze_records(
            records,
            dataset_name=Path(filename).name,
            period=period,
            deduplicate=deduplicate,
            alert_config=AlertConfig(
                max_frequency=max_frequency,
                min_ctr_pct=min_ctr_pct,
                max_cpc=max_cpc,
                min_roas=min_roas,
            ),
        )
        if save_snapshot:
            store.save(report)
        return report

    @app.post("/api/export/{fmt}")
    def export_report(
        fmt: Literal["csv", "xlsx", "pdf", "sheets-json"],
        report: AnalysisReport,
    ) -> Response:
        safe_stem = "".join(
            ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in Path(report.dataset_name).stem
        ) or "openads_report"

        if fmt == "csv":
            data = export_report_csv(report)
            return Response(
                content=data,
                media_type="text/csv; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{safe_stem}.csv"'},
            )
        if fmt == "xlsx":
            data = export_report_xlsx(report)
            return Response(
                content=data,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename="{safe_stem}.xlsx"'},
            )
        if fmt == "pdf":
            data = export_report_pdf(report)
            return Response(
                content=data,
                media_type="application/pdf",
                headers={"Content-Disposition": f'attachment; filename="{safe_stem}.pdf"'},
            )
        import json

        payload = build_sheets_api_values_payload(report)
        return Response(
            content=json.dumps(payload, indent=2).encode("utf-8"),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{safe_stem}_sheets.json"'},
        )

    @app.get("/api/reports")
    def list_saved_reports() -> list[dict[str, object]]:
        items: list[SavedReportMeta] = store.list_reports()
        return [
            {
                "id": item.id,
                "dataset_name": item.dataset_name,
                "period": item.period,
                "total_spend": item.total_spend,
                "currency": item.currency,
                "campaign_count": item.campaign_count,
                "created_at": item.created_at,
            }
            for item in items
        ]

    @app.get("/api/reports/{report_id}", response_model=AnalysisReport)
    def get_saved_report(report_id: int) -> AnalysisReport:
        report = store.get(report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Saved report not found.")
        return report

    @app.delete("/api/reports/{report_id}")
    def delete_saved_report(report_id: int) -> dict[str, bool]:
        deleted = store.delete(report_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Saved report not found.")
        return {"deleted": True}

    return app


app = create_app()
