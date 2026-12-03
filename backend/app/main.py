import csv
import json
import os
import sqlite3
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
import psycopg2
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from .db import get_connection, init_db
from .services.csv_service import load_square_csv, read_csv_rows
from .services.analytics import generate_dashboard
from .services.supabase_rows import save_csv_rows

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(title="Clovers Cakes Bakery Analytics API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def read_root():
    return {"message": "Hello! Your Python backend is running successfully."}

@app.post("/upload-csv/")
async def upload_raw_csv(file: UploadFile = File(...)):
    contents = await file.read()
    data = list(csv.reader(StringIO(contents.decode("utf-8"))))
    return {"message": "CSV file uploaded successfully.", "data": data}

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/imports")
def list_imports():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, filename, uploaded_at, row_count FROM imports ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]

@app.post("/api/upload")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Please upload a .csv file.")
    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(413, "CSV is too large. Maximum upload size is 20 MB.")
    return await run_in_threadpool(import_csv, file.filename, content)


def import_csv(filename: str, content: bytes):
    try:
        headers, rows = read_csv_rows(content)
    except UnicodeDecodeError as exc:
        raise HTTPException(400, "Save the CSV with UTF-8 encoding and try again.") from exc
    except (ValueError, csv.Error) as exc:
        raise HTTPException(400, str(exc)) from exc

    if not os.getenv("DATABASE_URL"):
        raise HTTPException(503, "Configure DATABASE_URL in the backend to save CSV rows.")

    uploaded_at = datetime.now(timezone.utc).isoformat()
    try:
        csv_import_id = save_csv_rows(filename, uploaded_at, headers, rows)
    except psycopg2.Error as exc:
        raise HTTPException(
            502, "Could not save CSV rows to Supabase. Check the database connection and csv_upload_rows table."
        ) from exc

    result = {
        "id": None, "csv_import_id": csv_import_id, "filename": filename,
        "uploaded_at": uploaded_at, "row_count": len(rows),
        "headers": headers, "preview": rows[:8]
    }
    try:
        records = load_square_csv(content).to_dict(orient="records")
    except ValueError:
        return result

    try:
        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO imports (filename, uploaded_at, row_count, data_json) VALUES (?, ?, ?, ?)",
                (filename, uploaded_at, len(records), json.dumps(records, default=str))
            )
        result["id"] = cursor.lastrowid
    except sqlite3.Error:
        result["dashboard_error"] = "The rows were saved to Supabase. The local dashboard import failed."
    return result


@app.get("/api/dashboard")
def dashboard(
    import_id: int | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None)
):
    with get_connection() as conn:
        if import_id is None:
            row = conn.execute("SELECT * FROM imports ORDER BY id DESC LIMIT 1").fetchone()
        else:
            row = conn.execute("SELECT * FROM imports WHERE id = ?", (import_id,)).fetchone()
    if row is None:
        return {"has_data": False, "imports": []}
    data = generate_dashboard(json.loads(row["data_json"]), start_date, end_date)
    return {
        "has_data": True,
        "import_info": {
            "id": row["id"], "filename": row["filename"],
            "uploaded_at": row["uploaded_at"], "row_count": row["row_count"]
        },
        **data
    }
