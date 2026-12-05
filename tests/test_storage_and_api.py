"""Tests for SQLite persistence, CLI, and FastAPI REST API endpoints."""

from pathlib import Path

from fastapi.testclient import TestClient

from openads_analytics.analytics import analyze_records
from openads_analytics.api import create_app
from openads_analytics.cli import main as cli_main
from openads_analytics.ingest import load_records_from_file
from openads_analytics.storage import ReportStore

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "examples" / "meta_ads_sample.csv"


def test_sqlite_report_store_crud(tmp_path: Path) -> None:
    store = ReportStore(tmp_path / "test.db")
    records = load_records_from_file(SAMPLE_CSV)
    report = analyze_records(records, dataset_name="sample.csv")

    report_id = store.save(report)
    items = store.list_reports()
    assert len(items) == 1
    assert items[0].id == report_id
    assert items[0].campaign_count == 3

    loaded = store.get(report_id)
    assert loaded is not None
    assert loaded.summary.spend == report.summary.spend

    assert store.delete(report_id) is True
    assert store.get(report_id) is None
    assert store.delete(report_id) is False


def test_api_endpoints_end_to_end(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "api.db")
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    sample = client.get("/api/sample?period=weekly")
    assert sample.status_code == 200
    sample_json = sample.json()
    assert sample_json["period"] == "weekly"
    assert len(sample_json["campaigns"]) == 3

    upload = client.post(
        "/api/analyze?period=monthly&save_snapshot=true",
        files={"file": ("meta_ads_sample.csv", SAMPLE_CSV.read_bytes(), "text/csv")},
    )
    assert upload.status_code == 200
    report_payload = upload.json()
    assert report_payload["period"] == "monthly"

    # Verify export endpoints
    for fmt, prefix in (("csv", b"Campaign Name"), ("xlsx", b"PK"), ("pdf", b"%PDF")):
        resp = client.post(f"/api/export/{fmt}", json=report_payload)
        assert resp.status_code == 200
        assert resp.content.startswith(prefix)

    sheets_resp = client.post("/api/export/sheets-json", json=report_payload)
    assert sheets_resp.status_code == 200
    assert sheets_resp.json()["majorDimension"] == "ROWS"

    # Verify saved snapshots endpoints
    listed = client.get("/api/reports")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    rid = listed.json()[0]["id"]

    fetched = client.get(f"/api/reports/{rid}")
    assert fetched.status_code == 200
    assert fetched.json()["dataset_name"] == "meta_ads_sample.csv"

    deleted = client.delete(f"/api/reports/{rid}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    assert client.get(f"/api/reports/{rid}").status_code == 404


def test_api_rejects_bad_upload(tmp_path: Path) -> None:
    client = TestClient(create_app(db_path=tmp_path / "err.db"))
    resp = client.post(
        "/api/analyze",
        files={"file": ("bad.txt", b"not a csv", "text/plain")},
    )
    assert resp.status_code == 400


def test_cli_analyze_and_exports(tmp_path: Path) -> None:
    csv_out = tmp_path / "out.csv"
    xlsx_out = tmp_path / "out.xlsx"
    pdf_out = tmp_path / "out.pdf"
    rc = cli_main(
        [
            "analyze",
            str(SAMPLE_CSV),
            "--period",
            "weekly",
            "--export-csv",
            str(csv_out),
            "--export-xlsx",
            str(xlsx_out),
            "--export-pdf",
            str(pdf_out),
        ]
    )
    assert rc == 0
    assert csv_out.exists() and csv_out.stat().st_size > 0
    assert xlsx_out.exists() and xlsx_out.read_bytes().startswith(b"PK")
    assert pdf_out.exists() and pdf_out.read_bytes().startswith(b"%PDF")

    assert cli_main(["analyze", str(tmp_path / "missing.csv")]) == 1
