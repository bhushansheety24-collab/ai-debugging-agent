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
            "service": "api-gw",
            "method": request.method,
            "path": request.url.path,
            "status": status,
            "duration_ms": round((time.perf_counter() - start) * 1000, 1),
        }), flush=True)
