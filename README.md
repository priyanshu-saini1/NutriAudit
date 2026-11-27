# NutriAudit — Packaged Food Forensic Audit

NutriAudit audits packaged foods using a 2-layer lookup strategy (local/PostgreSQL `product_cache` + `in.openfoodfacts.org` -> `world.openfoodfacts.org` waterfall), surfacing LightGBM-assisted NOVA 1–4 ultra-processing, category-aware beverage (`100ml`) vs. solid (`100g`) thresholds, hidden sugar aliases, INS/E-number chemical additives, EU 14 + FSSAI food allergens, and front-of-pack claim verification.

## Monorepo Layout

```text
nutriaudit/
├── vercel.json     # Unified Vercel Services config (frontend SPA + FastAPI backend)
├── backend/        # FastAPI, SQLAlchemy 2.0 (async), Alembic, Pydantic v2, LightGBM, httpx
└── frontend/       # React 19, TypeScript (strict), Vite, Tailwind v4, TanStack Query, html5-qrcode
```

## Local Development (Windows)

### 1. Backend

```powershell
cd nutriaudit\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head

# Optional: Seed from your Indian products CSV (app starts cleanly without it)
python scripts\seed_india.py --csv D:\path\to\india_products.csv

uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```powershell
cd nutriaudit\frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` directly to `http://localhost:8000` in dev.

## Seeding `product_cache` with Your CSV

`backend/scripts/seed_india.py` expects case-insensitive headers matching the 13-column schema (`barcode`, `product_name`, `brands`, `ingredients_text`, `category_tag`, `image_url`, `energy_kcal_100g`, `fat_100g`, `saturated_fat_100g`, `sugars_100g`, `fiber_100g`, `proteins_100g`, `salt_100g`) and maps numeric macro columns directly to Open Food Facts keys in `nutriments`.

Resolution order: `--csv <path>` -> `INDIA_SEED_CSV_PATH` env var -> `backend/data/india_seed.csv`.

## Deployment on Vercel (All-in-One)

NutriAudit deploys as a single Vercel project using **Vercel Services** (in Beta on all plans) defined in [`vercel.json`](vercel.json):

- **`frontend` service (`frontend/`)**: Builds the Vite React SPA and rewrites deep links to `/index.html`.
- **`backend` service (`backend/`, `app.main:app`)**: Serves all `/api/(.*)` routes via FastAPI on Vercel Python Functions with Fluid Compute (`maxDuration: 60`), bundling `backend/app/ml/models/*.joblib` and `backend/data/ingredients_db.csv`.
- **Database (Required for Persistent Cache)**: Connect a free **Neon** or **Supabase** PostgreSQL database from the Vercel Storage Marketplace, then set `DATABASE_URL` in Vercel Project Settings -> Environment Variables (and optional `OFF_USER_AGENT`).
- **One-time Schema & Seed Setup (from local `backend/` after creating Neon/Supabase DB)**:

```powershell
$env:DATABASE_URL="postgresql://user:pass@host/neondb?sslmode=require"
alembic upgrade head
python scripts\seed_india.py --csv data\india_seed.csv
```
