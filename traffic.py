import json, random, time, urllib.request

URL = "http://localhost:8080/pay"

def pay():
    body = json.dumps({"user_id": random.randint(1, 1000),
                       "amount": random.randint(10, 5000)}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            ok = r.status == 200
    except OSError:
        ok = False
    return ok, (time.perf_counter() - start) * 1000

try:
    while True:
        results = []
        end = time.time() + 5
        while time.time() < end:
            results.append(pay())
            time.sleep(0.1)
        times = sorted(ms for _, ms in results)
        errors = sum(not ok for ok, _ in results)
        p95 = times[int(len(times) * 0.95)]
        print(f"requests={len(results)} errors={errors} "
              f"avg={sum(times)/len(times):.0f}ms p95={p95:.0f}ms", flush=True)
except KeyboardInterrupt:
    print("stopped")
