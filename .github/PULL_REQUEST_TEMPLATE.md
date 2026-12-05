## Summary

Describe the change and why it is needed.

## Checklist

- [ ] Uses Conventional Commit messages (`feat:`, `fix:`, `docs:`, `test:`, etc.)
- [ ] `pytest` passes with >=85% coverage on core logic
- [ ] `ruff check src tests` and `mypy src tests` pass cleanly
- [ ] Frontend `npm run typecheck`, `npm test`, and `npm run build` pass (if frontend modified)
- [ ] No secrets, API keys, or real client data included
