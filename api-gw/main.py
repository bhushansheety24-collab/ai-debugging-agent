import os
import httpx
from fastapi import FastAPI, HTTPException, Response

PAYMENT_URL = os.environ["PAYMENT_URL"]
app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/pay")
def pay(body: dict):
    try:
        r = httpx.post(f"{PAYMENT_URL}/pay", json=body, timeout=10)
    except httpx.TimeoutException:
        raise HTTPException(504, "payment-svc timed out")
    except httpx.RequestError:
        raise HTTPException(502, "payment-svc unreachable")
    return Response(r.content, r.status_code, media_type=r.headers.get("content-type"))
