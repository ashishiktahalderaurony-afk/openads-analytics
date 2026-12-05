# Contributing to OpenAds Analytics

Thank you for your interest in contributing to **OpenAds Analytics**! We welcome bug reports, documentation improvements, translations, tests, accessibility fixes, and well-scoped feature pull requests.

## Development Setup

1. Fork the repository and clone your fork locally.
2. Create and activate a Python 3.11+ virtual environment:
   ```bash
   python -m venv .venv
   pip install -e ".[dev]"
   ```
3. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   ```

## Quality Checklist Before Opening a PR

- Run `pytest` and maintain at least **85% test coverage** on core business logic.
- Run `ruff check src tests` and `mypy src tests` with zero errors.
- Run `npm run typecheck`, `npm test`, and `npm run build` inside `frontend/`.
- Use **Conventional Commits** (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `perf:`, `chore:`, `ci:`, `security:`).
- Use **synthetic datasets only** in tests and examples — never commit real customer or client advertising reports, API keys, or credentials.

## Finding Good First Issues

Look for issues labeled `good first issue`, `help wanted`, `documentation`, or `localization`. Comment on an issue before starting large changes so we can align on scope early.
