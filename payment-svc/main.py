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
