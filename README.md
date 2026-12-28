# MarketMind AI – Market Intelligence and Product Gap Discovery Platform

An AI-powered SaaS market intelligence platform built with **React + Vite + Tailwind CSS + Recharts**, **FastAPI + SQLAlchemy + Alembic + PostgreSQL**, **Pandas + NumPy**, and **Google Gemini API** (with five specialized AI agents and a safe, grounded demonstration mode).

---

## Architecture Overview

```
MarketMind AI/
├── backend/
│   ├── alembic/                  # PostgreSQL / SQLAlchemy migrations
│   ├── app/
│   │   ├── core/                 # Config (.env), DB engine, PBKDF2 + HS256 JWT security, logging
│   │   ├── models/               # 14 relational SQLAlchemy entities (append-only price history)
│   │   ├── schemas/              # Pydantic v2 validation schemas
│   │   ├── analytics/            # Deterministic Pandas + NumPy engine
│   │   ├── agents/               # 5 specialized AI agents + shared Gemini client & orchestrator
│   │   ├── ingestion/            # Manual CSV/Excel Pandas validator + Phase 2 API connector stubs
│   │   ├── services/             # PDF/CSV report generator, audit logger, fictional demo seeder
│   │   └── api/routes/           # REST APIs: auth, dashboard, catalog, analytics, agents, reports, admin, ingestion
│   └── requirements.txt
├── frontend/                     # React 18, Vite, Tailwind CSS, Recharts, Lucide React
│   └── src/
│       ├── components/           # Layout, StatCard, DataBadge, Modal, Loading/Error/Empty states
│       ├── context/              # AuthContext, ThemeContext (light/dark), ToastContext
│       ├── pages/                # Login, Dashboard, Product Explorer, Competitors, Pricing, Gaps, Advisor, Reports, Admin
│       └── services/api.js       # Fetch client with JWT & blob downloads
├── sample_data/                  # Fictional demo CSV for testing manual uploads
├── tests/                        # Pytest (backend, database, analytics, 5 AI agents, security), Vitest, Playwright
├── docker-compose.yml            # Optional PostgreSQL 16 + backend + frontend stack
├── pyproject.toml                # Pytest configuration & markers
└── .env.example                  # Safe environment variable template
```

## Five Specialized AI Agents
All five agents share `GeminiClient` (`backend/app/agents/base.py`) and strictly enforce grounding in computed Pandas/NumPy metrics:
1. **Market Research Agent** (`market_research.py`)
2. **Competitor Analysis Agent** (`competitor_analysis.py`)
3. **Pricing Intelligence Agent** (`pricing_intelligence.py`)
4. **Product Gap Agent** (`product_gap.py`)
5. **Business Recommendation Agent** (`business_recommendation.py`)

When `GEMINI_API_KEY` is blank, every agent runs cleanly in **safe grounded `demo_mode`** (no fabricated prices, specs, reviews, or stats).

---

## Hybrid Data Collection Architecture
- **Manual Ingestion (Implemented):** Admin Panel supports CSV/Excel (`.csv`, `.xlsx`, `.xls`) upload with Pandas validation, dry-run preview, duplicate skipping, missing-value detection, and batch audit tracking.
- **Automatic External APIs (Phase 2 Stub):** `backend/app/ingestion/connectors.py` provides `ExternalDataConnector` and `ConnectorRegistry` ready for licensed/permitted partner APIs. No unauthorized scraping is included.
- **Price History:** Stored in `price_observations` as append-only timestamped rows so prior prices are never overwritten.
- **Data Integrity:** Fictional seeded demonstration data is explicitly flagged `is_demo=True` (`source_type='demo_sample'`) and badged in the UI.

---

## Local Windows Setup

### 1. Environment Variables
Copy `.env.example` to `.env` and update secrets:
```powershell
Copy-Item .env.example .env
```
- Leave `DATABASE_URL=sqlite:///./marketmind_dev.db` for instant local startup without PostgreSQL, **or** set:
  `DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/marketmind`
- Add `GEMINI_API_KEY` to enable live Gemini responses (optional).

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
# Optional for PostgreSQL:
# pip install "psycopg[binary]>=3.2.0"
# Run Alembic migrations (required for PostgreSQL):
alembic upgrade head
# Start FastAPI server:
uvicorn app.main:app --reload --port 8000
```
API docs are automatically served at `http://localhost:8000/docs`.

### 3. Frontend Setup (Requires Node.js 18+)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### 4. Optional Docker Stack (PostgreSQL 16 + App)
```powershell
docker compose up --build
```

---

## Testing
See [tests/README.md](tests/README.md) for complete instructions on running Pytest, Vitest, and Playwright suites.
