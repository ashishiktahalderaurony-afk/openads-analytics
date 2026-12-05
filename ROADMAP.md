# Roadmap

## v0.1.0 — Privacy-First Offline Foundation (Current)
- [x] Meta/Facebook Ads CSV & Excel (`.xlsx`) ingestion with alias normalization
- [x] Core KPI calculation engine (CPC, CPM, CTR, CPA, ROAS, Frequency, CPL, Messaging Contact Cost, Budget Utilization)
- [x] Duplicate row detection and safe deduplication
- [x] Daily, weekly, and monthly aggregation + campaign comparison
- [x] Offline rule-based recommendations & optional AI provider protocol
- [x] CSV, formatted Excel, PDF, and Google Sheets payload exports
- [x] Local SQLite snapshot storage, FastAPI API, CLI, and React web dashboard
- [x] English & Bengali quick-start documentation

## v0.2.0 — Multi-Platform Parsers & Reusable SDK
- [ ] Extract pure metrics & validation engine for standalone PyPI and npm packages
- [ ] Add Google Ads and TikTok Ads CSV/Excel column alias presets
- [ ] Add custom alert threshold editor in the web dashboard
- [ ] Add saved-report comparison view (period-over-period delta)

## v0.3.0 — Official API Connectors & Self-Hosting
- [ ] Optional read-only Meta Marketing API connector (OAuth / user-supplied token)
- [ ] Direct authorized Google Sheets sync via official Sheets API v4
- [ ] Optional PostgreSQL storage backend for agency self-hosting
- [ ] Containerized deployment guide (`Dockerfile` + `docker-compose.yml`)
