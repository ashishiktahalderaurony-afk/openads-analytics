# Changelog

All notable changes to **OpenAds Analytics** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-05

### Added
- Meta/Facebook Ads CSV and Excel (`.xlsx`) ingestion with column alias normalization and currency detection.
- Division-by-zero-safe KPI engine: CPC, CPM, CTR, CPA, ROAS, Reach, Frequency, Lead Acquisition Cost (CPL), Cost per Unique Messaging Contact, and Budget Utilization %.
- Composite-key duplicate row detection and deduplication audit report.
- Daily, weekly, and monthly time-series aggregation and campaign comparison tables.
- Configurable campaign performance alert thresholds (ad fatigue, low CTR, high CPC, low ROAS, budget pacing, duplicates).
- Offline rule-based recommendations engine with optional pluggable `AIRecommendationProvider` interface.
- Multi-format report exports: CSV, formatted multi-sheet Excel (`.xlsx`), executive PDF, and Google Sheets API v4 ValueRange JSON.
- Local SQLite report snapshot storage and FastAPI REST API.
- Offline CLI (`openads analyze ...`).
- TypeScript + React + Tailwind CSS local web dashboard.
- English and Bengali (`docs/bn/README.md`) documentation and synthetic sample datasets.
