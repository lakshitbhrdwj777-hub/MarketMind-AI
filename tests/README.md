# MarketMind AI – Automated Testing Guide

All tests are organized under `tests/` and use isolated test databases/mocks so production data and paid Gemini API quotas are never affected.

## Test Structure
- `tests/backend/` — FastAPI REST API tests (Auth, RBAC, Catalog, Dashboard, Analytics, Reports PDF/CSV, CSV Upload)
- `tests/database/` — SQLAlchemy ORM CRUD, uniqueness/duplicate constraints, check constraints, cascading deletes, append-only price history
- `tests/analytics/` — Deterministic Pandas & NumPy calculation tests with exact known expected values
- `tests/agents/` — Separate test modules for all five AI agents + orchestrator/advisor using mocked Gemini responses
- `tests/security/` — Auth failures, expired/tampered JWTs, RBAC enforcement, invalid uploads, input validation, security headers
- `tests/frontend/` — Vitest + React Testing Library UI component and page tests
- `tests/e2e/` — Playwright end-to-end user journey tests (desktop + mobile Chrome)

## Commands

### Backend, Database, Analytics, AI Agents & Security (Pytest)
Run everything:
```bash
pytest
```
Run individual suites:
```bash
pytest tests/backend
pytest tests/database
pytest tests/analytics
pytest tests/agents
pytest tests/security
```
Run against an isolated PostgreSQL test database:
```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/marketmind_test"
pytest tests/database tests/backend
```

### Frontend Unit & Component Tests (Vitest + RTL)
```bash
cd frontend
npm install
npm test
```

### End-to-End Tests (Playwright)
With backend (`localhost:8000`) and frontend (`localhost:5173`) running:
```bash
cd frontend
npx playwright install chromium
npm run test:e2e
```

> Never put real API keys or production passwords inside test files. Use `.env` / environment variables.
