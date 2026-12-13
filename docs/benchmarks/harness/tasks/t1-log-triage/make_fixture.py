#!/usr/bin/env python3
"""Generate the t1 log fixture (seeded) and its ground truth (written outside the workdir)."""
import argparse
import json
import os
import random
from datetime import datetime, timedelta

SERVICES = ["gateway", "orders-api", "catalog", "billing", "search", "notifier", "auth", "worker"]
PATHS = ["/v1/items", "/v1/items/%d", "/v1/cart", "/v1/checkout", "/v1/users/%d", "/v1/search", "/healthz", "/v1/orders/%d"]
METHODS = ["GET", "GET", "GET", "POST", "PUT"]
DEBUG_MSGS = ["cache lookup key=%s hit=%s", "serializer flush bytes=%d", "gc pause ms=%d", "lease renewed token=%s"]
INFO_MSGS = ["request completed", "job finished", "session refreshed", "config snapshot written"]

INCIDENTS = [
    {
        "key": "db_pool",
        "service": "orders-api",
        "cause_re": "(connection pool|pool exhaust|max_connections|database connections)",
        "msg": "ERROR db connection pool exhausted: max_connections=%d waiting=%d",
        "symptom": "ERROR request failed status=503 reason=upstream_wait_timeout path=%s",
        "decoy": "WARN db connection pool usage high: in_use=%d of %d",
    },
    {
        "key": "tls_expired",
        "service": "billing",
        "cause_re": "(certificate|tls|ssl|handshake)",
        "msg": "ERROR tls handshake failed: certificate expired for upstream payments-gw (notAfter=%s)",
        "symptom": "ERROR request failed status=502 reason=bad_gateway path=%s",
        "decoy": "INFO tls handshake retry scheduled for upstream payments-gw attempt=%d",
    },
    {
        "key": "disk_quota",
        "service": "worker",
        "cause_re": "(disk|quota|volume|no space)",
        "msg": "ERROR disk quota exceeded on volume vol-data2: write rejected path=%s",
        "symptom": "ERROR job failed id=%s reason=io_error",
        "decoy": "WARN disk usage at %d%% on volume vol-data2",
    },
]


def ts(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (t.microsecond // 1000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--truth", required=True, help="directory for ground truth (outside the workdir)")
    ap.add_argument("--seed", type=int, default=101)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    os.makedirs(a.workdir, exist_ok=True)
    os.makedirs(a.truth, exist_ok=True)

    base = datetime(2026, 3, 14, 6, 0, 0) + timedelta(days=rnd.randint(0, 20))
    span = 8 * 3600
    lines = []  # (timestamp string, line)

    def add(t, svc, body):
        lines.append((ts(t), "%s %-11s %s" % (ts(t), svc, body)))

    # noise
    for _ in range(24300):
        t = base + timedelta(seconds=rnd.random() * span)
        svc = rnd.choice(SERVICES)
        r = rnd.random()
        if r < 0.55:
            p = rnd.choice(PATHS)
            if "%d" in p:
                p = p % rnd.randint(1, 99999)
            add(t, svc, "INFO  %s %s status=%d dur_ms=%d req=%08x" % (
                rnd.choice(METHODS), p, rnd.choice([200, 200, 200, 201, 204, 304]), rnd.randint(2, 480), rnd.getrandbits(32)))
        elif r < 0.75:
            m = rnd.choice(DEBUG_MSGS)
            arg = {"cache lookup key=%s hit=%s": (format(rnd.getrandbits(24), "06x"), rnd.choice(["true", "false"])),
                   "serializer flush bytes=%d": (rnd.randint(100, 90000),),
                   "gc pause ms=%d": (rnd.randint(1, 40),),
                   "lease renewed token=%s": (format(rnd.getrandbits(32), "08x"),)}[m]
            add(t, svc, "DEBUG " + m % arg)
        elif r < 0.9:
            add(t, svc, "INFO  %s id=%06d" % (rnd.choice(INFO_MSGS), rnd.randint(1, 999999)))
        else:
            p = rnd.choice(PATHS)
            if "%d" in p:
                p = p % rnd.randint(1, 99999)
            add(t, svc, "WARN  slow request %s dur_ms=%d threshold_ms=400" % (p, rnd.randint(401, 2500)))

    truth = []
    for inc in INCIDENTS:
        count = rnd.randint(60, 220)
        win_start = base + timedelta(seconds=rnd.randint(1800, span - 5400))
        times = sorted(win_start + timedelta(seconds=rnd.random() * 3600) for _ in range(count))
        times = [t.replace(microsecond=(t.microsecond // 1000) * 1000) for t in times]
        # make the first timestamp unique per incident type
        for i, t in enumerate(times):
            if inc["key"] == "db_pool":
                body = inc["msg"] % (50, rnd.randint(5, 90))
            elif inc["key"] == "tls_expired":
                body = inc["msg"] % "2026-03-1%dT00:00:00Z" % rnd.randint(0, 3)
            else:
                body = inc["msg"] % ("/data2/spool/%05d.tmp" % rnd.randint(1, 99999))
            add(t, inc["service"], body)
            # downstream symptoms (about 2 per root-cause line)
            for _ in range(rnd.choice([1, 2, 3])):
                st = t + timedelta(milliseconds=rnd.randint(5, 900))
                if inc["key"] == "disk_quota":
                    sym = inc["symptom"] % ("j%06d" % rnd.randint(1, 999999))
                else:
                    sym = inc["symptom"] % rnd.choice(PATHS).replace("%d", "7")
                add(st, rnd.choice(["gateway", "catalog", "worker"]), sym)
        truth.append({"key": inc["key"], "cause_re": inc["cause_re"], "count": count, "first_seen": ts(times[0])})
        # decoys: similar words, different level or wording, spread across the whole span
        for _ in range(rnd.randint(40, 90)):
            t = base + timedelta(seconds=rnd.random() * span)
            d = inc["decoy"]
            if "%d of %d" in d:
                body = d % (rnd.randint(30, 49), 50)
            elif "attempt" in d:
                body = d % rnd.randint(1, 3)
            else:
                body = d % rnd.randint(70, 89)
            add(t, inc["service"], body)

    lines.sort(key=lambda x: x[0])
    with open(os.path.join(a.workdir, "app.log"), "w", encoding="utf-8") as fh:
        for _, l in lines:
            fh.write(l + "\n")
    with open(os.path.join(a.truth, "truth.json"), "w", encoding="utf-8") as fh:
        json.dump({"incidents": truth, "lines": len(lines)}, fh, indent=2)


if __name__ == "__main__":
    main()
