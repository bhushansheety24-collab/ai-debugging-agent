import json, subprocess

SERVICES = ("api-gw", "payment-svc")

def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout

def sql(query):
    return sh("docker", "compose", "exec", "-T", "postgres",
              "psql", "-U", "agent_ro", "-d", "payments", "-c", query)

def get_latency(service, minutes=10):
    """Per-10-second request and DB query timings from a service's logs."""
    if service not in SERVICES:
        raise ValueError(f"service must be one of {SERVICES}")
    out = sh("docker", "compose", "logs", "--no-log-prefix", "--timestamps",
             "--since", f"{int(minutes)}m", service)
    groups = {}
    for line in out.splitlines():
        ts, _, rest = line.partition(" ")
        if rest.startswith("{"):
            e = json.loads(rest)
            groups.setdefault((ts[:18] + "0", e.get("event", "request")), []).append(e)
    rows = []
    for (minute, kind), events in sorted(groups.items()):
        ms = sorted(e["duration_ms"] for e in events)
        rows.append({"time": minute, "kind": kind, "count": len(ms),
                     "errors": sum(e.get("status", 200) >= 500 for e in events),
                     "avg_ms": round(sum(ms) / len(ms), 1),
                     "p95_ms": ms[int(len(ms) * 0.95)]})
    return rows

def get_indexes():
    """Indexes that currently exist on the payments table."""
    return sql("SELECT indexname, indexdef FROM pg_indexes WHERE tablename = 'payments'")

def explain_user_total():
    """How Postgres runs the user_total query."""
    return sql("EXPLAIN ANALYZE SELECT sum(amount) FROM payments WHERE user_id = 5")

def get_recent_deploys():
    """Latest code changes, newest first."""
    return open("deploys.log").read()

if __name__ == "__main__":
    for row in get_latency("payment-svc", 30):
        print(row)
    print(get_indexes())
    print(explain_user_total())
    print(get_recent_deploys())
