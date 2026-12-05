# OpenAds Analytics

**Privacy-first, offline-capable open-source advertising analytics and reporting toolkit for Meta/Facebook Ads.**

[বাংলা ডকুমেন্টেশন (Bengali Guide)](docs/bn/README.md) · [Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security Policy](SECURITY.md)

---

## Why OpenAds Analytics?

Small businesses, agencies, media buyers, and independent developers often export CSV or Excel reports from Meta Ads Manager and end up juggling fragile spreadsheets or uploading sensitive spend and conversion data to expensive SaaS tools.

**OpenAds Analytics** runs locally on your own machine with zero mandatory paid AI APIs and zero third-party data uploads:

- **Meta/Facebook Ads CSV & Excel (`.xlsx`) ingestion** with automatic column alias mapping and currency detection.
- **Core marketing KPIs (division-by-zero safe):** CPC, CPM, CTR, CPA, ROAS, Reach, Frequency, Lead Acquisition Cost (CPL), Cost per Unique Messaging Contact (when supported by source data), and Budget Utilization %.
- **Duplicate row detection & cleaning:** Detects overlapping export dates and duplicate rows before metrics are distorted.
- **Campaign comparison & time-series reporting:** Daily, weekly (ISO week), and monthly performance aggregations.
- **Configurable performance alerts:** Flags high frequency (ad fatigue), low CTR, high CPC, low ROAS, budget overspend/underpacing, and duplicate rows.
- **Offline diagnostics + optional AI hook:** Transparent, deterministic rule-based recommendations work 100% offline. An optional `AIRecommendationProvider` protocol lets you plug in an AI provider if desired.
- **Multi-format exports & Google Sheets helpers:** Export CSV, formatted multi-sheet Excel (`.xlsx`), executive PDF reports, and Google Sheets API v4 ValueRange JSON payloads.
- **Local SQLite snapshot storage:** Save and revisit historical reports privately on disk.

---

## Architecture

- **Backend / Core Engine (`src/openads_analytics/`):** Python 3.11+, FastAPI, Pydantic v2, OpenPyXL, ReportLab, SQLite.
- **CLI (`openads`):** Offline command-line analysis and report export.
- **Web Dashboard (`frontend/`):** TypeScript, React, Vite, Tailwind CSS.

---

## Quick Start

### 1. Backend & CLI Setup

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -e ".[dev]"
```

Analyze the included **synthetic** example dataset (contains zero real customer data):

```bash
openads analyze examples/meta_ads_sample.csv --period weekly --export-pdf report.pdf --export-xlsx report.xlsx
```

Start the local API server:

```bash
uvicorn openads_analytics.api:app --host 127.0.0.1 --port 8000
```

Interactive OpenAPI documentation is available locally at `http://127.0.0.1:8000/docs`.

### 2. Local Web Dashboard Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Click **Synthetic Demo** to inspect the included dataset, or **Upload CSV / XLSX** to analyze your own Meta Ads Manager export locally.

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health and version check |
| `GET` | `/api/sample?period=daily\|weekly\|monthly&deduplicate=true` | Analyze the synthetic example dataset |
| `POST` | `/api/analyze` | Multipart upload (`.csv` or `.xlsx`, max 10 MB) returning full `AnalysisReport` |
| `POST` | `/api/export/{csv\|xlsx\|pdf\|sheets-json}` | Generate downloadable CSV, Excel, PDF, or Google Sheets API JSON |
| `GET` | `/api/reports` | List locally saved SQLite report snapshots |
| `GET` | `/api/reports/{id}` | Retrieve a saved report snapshot |
| `DELETE` | `/api/reports/{id}` | Delete a saved report snapshot |

---

## Configuration

Copy `.env.example` to `.env` if you need custom local paths or CORS origins:

- `OPENADS_DB_PATH`: Path to local SQLite file (default: `openads_local.db`)
- `OPENADS_CORS_ORIGINS`: Comma-separated allowed origins (default: `http://localhost:5173,http://127.0.0.1:5173`)

---

## Running Tests & Quality Checks

```bash
# Python unit & API tests with coverage
pytest

# Python linting & strict type checking
ruff check src tests
mypy src tests

# Frontend typecheck, unit tests & production build
cd frontend
npm run typecheck
npm test
npm run build
```

---

## Troubleshooting & FAQ

- **Why is Cost per Messaging Contact or Budget Utilization showing `N/A`?**  
  OpenAds Analytics never fabricates numbers. If your exported CSV/Excel sheet does not include messaging contact or budget columns (or values are zero), those derived metrics cleanly display `N/A`.
- **PowerShell blocks `npm` scripts on Windows (`PSSecurityException`)?**  
  Use `npm.cmd install` / `npm.cmd run dev`, or enable local signed scripts with `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **Does OpenAds Analytics send my ad spend data to external servers?**  
  No. All parsing, metric calculations, SQLite storage, and rule-based recommendations run locally on your machine.

---

## Privacy & Security

Never commit real client ad reports, API keys, or customer PII to this repository. See [SECURITY.md](SECURITY.md) for responsible vulnerability disclosure instructions.

---

## License

Released under the [MIT License](LICENSE).
