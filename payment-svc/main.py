import os
import psycopg
from fastapi import FastAPI
from pydantic import BaseModel

DB = os.environ["DATABASE_URL"]
app = FastAPI()

with psycopg.connect(DB) as conn:
    conn.execute("""CREATE TABLE IF NOT EXISTS payments (
        id SERIAL PRIMARY KEY,
        user_id INT NOT NULL,
        amount NUMERIC NOT NULL,
        created_at TIMESTAMPTZ DEFAULT now())""")

class Payment(BaseModel):
    user_id: int
    amount: float

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/pay")
def pay(p: Payment):
    with psycopg.connect(DB) as conn:
        row = conn.execute(
            "INSERT INTO payments (user_id, amount) VALUES (%s, %s) RETURNING id",
            (p.user_id, p.amount)).fetchone()
    return {"status": "success", "payment_id": row[0]}

import json, time
from datetime import datetime, timezone

@app.middleware("http")
async def log_requests(request, call_next):
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        print(json.dumps({
            "time": datetime.now(timezone.utc).isoformat(),
            "service": "payment-svc",
            "method": request.method,
            "path": request.url.path,
            "status": status,
            "duration_ms": round((time.perf_counter() - start) * 1000, 1),
        }), flush=True)
