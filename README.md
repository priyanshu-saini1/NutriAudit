# NutriAudit

**India-first packaged food ingredient, additive, and nutrition label auditor.**

NutriAudit resolves barcodes across a local PostgreSQL/SQLite cache and Open Food Facts (`in.openfoodfacts.org` -> `world.openfoodfacts.org`) to evaluate packaged foods deterministically for ultra-processing, category-aware nutrition thresholds (`100ml` liquids vs. `100g` solids), hidden sugar aliases, regulated chemical additives, priority allergens, and front-of-pack claim contradictions.

---

## Key Capabilities

- **On-Device Barcode Input:** Supports numeric 8–14 digit EAN-13, EAN-8, and UPC-A entry plus live browser camera barcode scanning via `html5-qrcode` (decoded locally on-device with no image upload).
- **India-First Data Waterfall:** Queries `product_cache` first (7-day freshness TTL), then `in.openfoodfacts.org`, and falls back to `world.openfoodfacts.org` only for non-`890*` barcodes (`product_cache.source`: `seed`, `off_in`, `off_world`), paired with write-through `audit_cache` (`schema_version = 4`).
- **Category-Aware Thresholds (`100ml` vs. `100g`):** Distinguishes ready-to-drink beverages (`100ml` limits, e.g. `> 11.25 g` red sugar threshold) from solid foods (`100g` limits, e.g. `> 22.5 g` red sugar threshold) while guarding against broad Open Food Facts umbrella tags and dense snack misclassifications.
- **Five Forensic Label Analyzers:**
  1. **NOVA 1–4 Processing Tier** — Ingredient knowledge base (`backend/data/ingredients_db.csv`) + LightGBM classifier (`nova_lgbm.joblib`).
  2. **Hidden Sugar & Sweetener Aliases** — Flags maltodextrin, liquid glucose, corn syrup, invert sugar, jaggery, and synthetic sweeteners, plus teaspoon conversion (`1 tsp = 4 g`).
  3. **INS / E-Number Chemical Additives** — Maps declared INS/E codes to functional roles and safety concern tiers (`none`, `low`, `medium`, `high`).
  4. **Allergens & FSSAI Dietary Mark** — Detects EU 14 + FSSAI priority allergens and flags vegetarian vs. non-vegetarian cues (including ambiguous emulsifiers/enhancers such as `E471` and `E635`).
  5. **Front-of-Pack Claim Audit** — Validates claims such as `"Sugar Free"` or `"Zero Fat"` directly against declared nutrition profiles and hidden ingredient aliases.

---

## Architecture & Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend API** | FastAPI, Pydantic v2, pydantic-settings, SlowAPI, httpx, tenacity, aiolimiter |
| **Data & Migrations** | SQLAlchemy 2.0 (async), Alembic (`0001_initial_schema`, `0002_add_trgm_indexes`), PostgreSQL (`asyncpg`) / SQLite (`aiosqlite`) |
| **ML & Label Engine** | LightGBM, scikit-learn (`category_clf.joblib`, `nova_lgbm.joblib`), SciPy, joblib |
| **Frontend SPA** | React 19, TypeScript, Vite, Tailwind CSS v4, React Router v7, TanStack Query v5 |
| **Typography & UI** | Self-hosted `Space Grotesk Variable` (`--font-display`), `IBM Plex Sans` (`--font-sans`), Lucide React |
| **Scanning & QA** | `html5-qrcode`, Pytest (`>= 80%` coverage gate), Ruff, Mypy, Vitest, Oxlint |

### Repository Structure

```text
nutriaudit/
├── vercel.json                        # Unified Vercel Services config (frontend SPA + FastAPI backend + CSP)
├── backend/
│   ├── alembic/versions/              # Database migrations (initial schema & pg_trgm indexes)
│   ├── app/
│   │   ├── api/routes/                # /api/v1/health, /api/v1/audit/barcode/{code}, /api/v1/audit
│   │   ├── db/                        # Async engine & session management
│   │   ├── ml/                        # NOVA, sugar, additive, allergen, claim, and reality analyzers + joblib models
│   │   ├── models/                    # SQLAlchemy ORM models (ProductCache, AuditCache) & Pydantic v2 schemas
│   │   └── services/                  # Open Food Facts async client, cache waterfall, and audit orchestrator
│   ├── data/                          # ingredients_db.csv (tracked) & optional india_seed.csv (gitignored)
│   ├── scripts/                       # seed_india.py (CSV upserter) & train_nova.py
│   └── tests/                         # Unit and async FastAPI integration test suites
└── frontend/
    └── src/
        ├── components/                # Audit visualizations, barcode scanner/entry, header/shell layout
        ├── hooks/                     # TanStack Query audit hook & camera/decoder hooks
        ├── lib/                       # API client, barcode decoder, regulatory thresholds & constants
        ├── pages/                     # HomePage, AuditPage, NotFoundPage
        └── types/                     # Strict TypeScript API contracts
```

---

## API Endpoints

| Method | Path | Rate Limit | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | — | Health check, active database dialect (`sqlite` / `postgresql`), and process RSS memory (`ram_mb`). |
| `GET` | `/api/v1/audit/barcode/{code}` | `30/min` | Lookup sanitized product record by `8–14` digit barcode (`422` invalid format, `404` not found). |
| `POST` | `/api/v1/audit` | `20/min` | Run or return cached forensic audit (`{"barcode": "..."}`; returns `404` if missing, `422` if ingredients `< 10` chars). |

Interactive OpenAPI docs are available locally at `/docs` and `/redoc` when running the backend server.

---

## Local Development

### Prerequisites

- **Python** `>= 3.11`
- **Node.js** `>= 20` & **npm**

### 1. Backend Setup (`Windows PowerShell`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Optional: copy defaults if customizing settings (uses local SQLite nutriaudit_dev.db automatically)
Copy-Item .env.example .env

alembic upgrade head

# Optional: seed product_cache from an Indian products CSV
python scripts\seed_india.py --csv data\india_seed.csv

uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```powershell
cd frontend
npm install

# Optional: copy defaults (empty VITE_API_URL uses Vite's /api proxy cleanly)
Copy-Item .env.example .env

npm run dev
```

Open `http://localhost:5173`. In development, `frontend/vite.config.ts` proxies `/api/*` requests to `http://localhost:8000`.

---

## Environment Variables

### Backend ([`backend/.env.example`](backend/.env.example))

| Variable | Default / Notes |
| :--- | :--- |
| `DATABASE_URL` | Defaults locally to `sqlite+aiosqlite:///./nutriaudit_dev.db` (and `/tmp/nutriaudit_dev.db` on Vercel if unset). Accepts `postgres://` or `postgresql://` URLs and normalizes them for `asyncpg`. |
| `FRONTEND_URL` | `http://localhost:5173` (supports comma-separated CORS origins; Vercel host env vars are also allowed automatically). |
| `OFF_USER_AGENT` | `NutriAudit/1.0 (contact@nutriaudit.app)` — sent on Open Food Facts API requests. |
| `OFF_INDIA_BASE_URL` | `https://in.openfoodfacts.org` |
| `OFF_WORLD_BASE_URL` | `https://world.openfoodfacts.org` |
| `OFF_PRODUCT_RPM` | `15` (outbound Open Food Facts read rate limit). |
| `INDIA_SEED_CSV_PATH` | `backend/data/india_seed.csv` (used by `scripts/seed_india.py`). |

### Frontend ([`frontend/.env.example`](frontend/.env.example))

| Variable | Default / Notes |
| :--- | :--- |
| `VITE_API_URL` | Leave empty for same-origin `/api/v1/...` routing (local Vite proxy and production Vercel Services rewrites). |

---

## Seeding `product_cache` from CSV

[`backend/scripts/seed_india.py`](backend/scripts/seed_india.py) performs idempotent batched upserts (`BATCH_SIZE = 500`) across SQLite and PostgreSQL, skipping records whose `ingredients_text` is shorter than `10` characters and decoding HTML entities prior to storage.

- **CSV path resolution order:** `--csv <path>` -> `INDIA_SEED_CSV_PATH` env var -> `backend/data/india_seed.csv`
- **Supported 13-column schema** (case-insensitive, alias-mapped via `COLUMN_MAP`):
  `barcode`, `product_name`, `brands`, `ingredients_text`, `category_tag`, `image_url`, `energy_kcal_100g`, `fat_100g`, `saturated_fat_100g`, `sugars_100g`, `fiber_100g`, `proteins_100g`, `salt_100g`

---

## Testing & Verification

### Backend

```powershell
cd backend
.\.venv\Scripts\pytest.exe        # Unit & integration tests (enforces >= 80% coverage)
.\.venv\Scripts\mypy.exe .        # Strict static type check across app/ and scripts/
.\.venv\Scripts\ruff.exe check .  # Linter & import formatting checks
```

### Frontend

```powershell
cd frontend
npm run lint     # Oxlint check
npm run test     # Vitest unit & component suite
npm run build    # TypeScript check (tsc -b) + Vite production bundle
```

---

## Deployment on Vercel

NutriAudit is configured for unified single-project deployment using **Vercel Services** in [`vercel.json`](vercel.json):

- **`frontend` service (`frontend/`)**: Serves the compiled Vite React SPA with client-side fallback rewrites to `/index.html` and strict security headers (`Content-Security-Policy`, `X-Frame-Options: DENY`, `Permissions-Policy: camera=(self)`).
- **`backend` service (`backend/`, `app.main:app`)**: Serves `/api/(.*)` on Vercel Python Functions (`maxDuration: 60`), bundling `app/ml/models/*.joblib` and `data/ingredients_db.csv` while excluding tests, local SQLite files, and large seed CSVs.

### Production Database Setup

1. Provision a PostgreSQL database (for example **Supabase** or **Neon**) and configure `DATABASE_URL` (plus optional `OFF_USER_AGENT`) in Vercel Project Settings -> Environment Variables.
2. Run migrations and optional catalog seeding once from `backend/`:

```powershell
$env:DATABASE_URL="postgresql://user:pass@host/dbname?sslmode=require"
alembic upgrade head
python scripts\seed_india.py --csv data\india_seed.csv
```

---

## Data & Regulatory Alignment

- Product catalog records sourced from [Open Food Facts India](https://in.openfoodfacts.org) (ODbL).
- Nutrient traffic-light thresholds and dietary indicators aligned with FSSAI & EU FIC 1169/2011 guidelines.
