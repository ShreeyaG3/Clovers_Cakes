# Clovers Cakes — Bakery Sales Analytics

A two-page React + FastAPI application for importing Square transaction CSV exports and exploring saved sales analytics.

## Features
- Two pages: **Import CSV** and **Dashboard**
- Persistent SQLite storage (`backend/data/bakery.db`)
- Upload history; each upload is saved as a separate snapshot
- Dashboard defaults to the latest import; switch between saved imports
- Sales KPIs, daily/monthly trends, product/category rankings, payment mix, peak weekday/hour and rule-based insights
- Date filtering on the dashboard
- CSV validation and preview before importing

## Requirements
- Python 3.10+
- Node.js 18+

## 1. Start the backend

Run [csv_upload_rows.sql](backend/sql/csv_upload_rows.sql) in your Supabase project's SQL Editor to create the CSV collection table. In Supabase, open **Connect** and copy the **Session pooler** connection string into a local `backend/.env` file:

```dotenv
DATABASE_URL=postgresql://...
```

Replace the password placeholder with your database password. Keep this connection string in the backend environment.

```bash
cd backend
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
uvicorn app.main:app --reload --env-file .env
```

Backend: http://localhost:8000

API docs: http://localhost:8000/docs

## 2. Start the frontend (in another terminal)

Set these values in `frontend/.env`, using your existing Supabase project URL and publishable key:

```dotenv
VITE_API_URL=http://127.0.0.1:8000
VITE_SUPABASE_URL=
VITE_SUPABASE_PUBLISHABLE_KEY=
```

The import page saves the original file to the Supabase `csv-uploads` bucket, then posts the CSV to `/api/upload` for dashboard processing. Both results are shown separately, and processing continues if the storage upload fails.

```bash
cd frontend
npm install
npm run dev
```

## Data behavior
- New uploads insert each data row into Supabase's `public.csv_upload_rows` table. Each row stores the filename, upload ID, row number, and the original headers and cell values as ordered JSON arrays. Compatible Square transaction files also populate the SQLite dashboard.
- Existing imports are not backfilled. Re-uploading a file creates a fresh group of Supabase rows with its own `import_id`.
- Each CSV upload is stored as its own snapshot. The dashboard uses the latest upload by default.
- Uploading the same file twice creates two snapshots; it does not silently merge or double-count them.
- The database is created automatically in `backend/data/`.
- Back up `backend/data/bakery.db` to preserve your imported data.

The original `/upload-csv/` endpoint remains available for testing raw CSV parsing. Both `app.main:app` and `main:app` serve the same API when started from `backend`.

## Square dashboard CSV expectations
Expected headers:
`Transaction ID, Date, Time, Product, Category, Quantity, Unit Price, Gross Sales, Discount, Net Sales, Tax, Total, Payment Method, Status`

Header matching is case-insensitive and ignores extra spaces. Currency symbols and commas in numeric fields are supported. Unknown extra columns are ignored.

**Metric definitions**
- Net revenue: sum of `Net Sales` for non-void/non-cancelled rows, excluding tax.
- Orders: unique `Transaction ID` values.
- Units: sum of `Quantity`.
- Average order value: net revenue divided by unique transaction count.
- Product/category revenue: sum of row-level `Net Sales`.
- A CSV row is treated as a line item, not necessarily an order.
- Refund handling depends on how the Square export represents refunds. This MVP excludes statuses containing `void`, `cancel`, or `failed`; inspect refund rows in your export before relying on net revenue.

## Notes
This is a local MVP. It has no authentication and is intended for local/private use. Do not expose the API publicly without adding authentication, upload limits, and deployment security.
