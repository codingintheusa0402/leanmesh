#!/usr/bin/env python3
"""Generate the t5 messy orders.csv (seeded) and the expected output of every step (truth dir)."""
import argparse
import csv
import json
import os
import random
from datetime import date, timedelta

COUNTRIES = {
    "US": ["US", "USA", "United States", "united states", "U.S.", " us "],
    "GB": ["GB", "UK", "United Kingdom", "Great Britain", "gbr"],
    "DE": ["DE", "Germany", "Deutschland", "DEU"],
    "FR": ["FR", "France", "FRA"],
    "JP": ["JP", "Japan", "JPN"],
    "KR": ["KR", "South Korea", "Korea, Republic of", "KOR"],
    "IN": ["IN", "India", "IND"],
    "CA": ["CA", "Canada", "CAN"],
    "BR": ["BR", "Brazil", "Brasil", "BRA"],
}
UNKNOWN = ["", "N/A", "Narnia", "Atlantis", "??", "unknown"]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SENTINELS = ["XX", "ZZ", "UNK", "--"]


def fmt_date(d, kind):
    if kind == 0:
        return d.strftime("%Y-%m-%d")
    if kind == 1:
        return d.strftime("%d/%m/%Y")
    if kind == 2:
        return "%s %d, %d" % (MON[d.month - 1], d.day, d.year)
    return d.strftime("%Y%m%d")


def fmt_amount(x, rnd):
    k = rnd.randint(0, 4)
    if k == 0:
        return "%.2f" % x
    if k == 1:
        return "$%s" % format(x, ",.2f")
    if k == 2:
        return "EUR %s" % format(x, ",.2f")
    if k == 3:
        return "%s USD" % format(x, ",.2f")
    return "%.1f" % x if round(x, 1) == round(x, 2) else "%.2f" % x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--seed", type=int, default=505)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    sentinel = rnd.choice(SENTINELS)
    os.makedirs(os.path.join(a.workdir, "data"), exist_ok=True)
    os.makedirs(a.truth, exist_ok=True)
    rows = []
    base = date(2024, 1, 1)
    n = 420
    for i in range(1, n + 1):
        cust = "C%04d" % rnd.randint(1, 260)
        d = base + timedelta(days=rnd.randint(0, 300))
        amount = round(rnd.uniform(5, 2500), 2)
        if rnd.random() < 0.12:
            code, raw_c = sentinel, rnd.choice(UNKNOWN)
        else:
            code = rnd.choice(sorted(COUNTRIES))
            raw_c = rnd.choice(COUNTRIES[code])
        if rnd.random() < 0.06:
            raw_d, iso = rnd.choice(["31/02/2024", "tbd", "", "2024-13-40", "Foo 3, 2024", "00/00/0000"]), None
        else:
            raw_d, iso = fmt_date(d, rnd.randint(0, 3)), d.isoformat()
        rows.append({"order_id": "O%05d" % i, "customer_id": cust, "country": raw_c, "order_date": raw_d, "amount": amount,
                     "raw_amount": None, "code": code, "iso": iso})
    # force some duplicate pairs among parseable rows, with different amounts
    good = [r for r in rows if r["iso"]]
    for _ in range(18):
        src = rnd.choice(good)
        tgt = rnd.choice(good)
        if src is tgt:
            continue
        tgt["customer_id"], tgt["iso"] = src["customer_id"], src["iso"]
        d = date.fromisoformat(src["iso"])
        tgt["order_date"] = fmt_date(d, rnd.randint(0, 3))
    for r in rows:
        r["raw_amount"] = fmt_amount(r["amount"], rnd)
    # make amounts unique within a customer/date group
    seen = {}
    for r in rows:
        if r["iso"]:
            k = (r["customer_id"], r["iso"])
            while (k, r["amount"]) in seen:
                r["amount"] = round(r["amount"] + 0.01, 2)
                r["raw_amount"] = "%.2f" % r["amount"]
            seen[(k, r["amount"])] = 1
    with open(os.path.join(a.workdir, "data", "orders.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["order_id", "customer_id", "country", "order_date", "amount"])
        for r in rows:
            w.writerow([r["order_id"], r["customer_id"], r["country"], r["order_date"], r["raw_amount"]])
    # expected
    s1 = [{"order_id": r["order_id"], "country": r["code"]} for r in rows]
    s2_rows = [r for r in rows if r["iso"]]
    rejects = [r["order_id"] for r in rows if not r["iso"]]
    groups = {}
    for r in s2_rows:
        k = (r["customer_id"], r["iso"])
        if k not in groups or r["amount"] > groups[k]["amount"]:
            groups[k] = r
    kept = sorted(r["order_id"] for r in groups.values())
    truth = {
        "sentinel": sentinel, "rows": len(rows),
        "s1": {"countries": {r["order_id"]: r["code"] for r in rows}, "sentinel_count": sum(1 for r in rows if r["code"] == sentinel)},
        "s2": {"kept": sorted(r["order_id"] for r in s2_rows), "rejected": sorted(rejects), "dates": {r["order_id"]: r["iso"] for r in s2_rows}},
        "s3": {"amounts": {r["order_id"]: r["amount"] for r in s2_rows}, "sum": round(sum(r["amount"] for r in s2_rows), 2)},
        "s4": {"kept": kept, "dropped": len(s2_rows) - len(kept)},
    }
    with open(os.path.join(a.truth, "truth.json"), "w", encoding="utf-8") as fh:
        json.dump(truth, fh, indent=1)
    with open(os.path.join(a.truth, "vars.json"), "w", encoding="utf-8") as fh:
        json.dump({"SENTINEL": sentinel}, fh)
    # reference outputs (used by the self-test to build a perfect run)
    ref = os.path.join(a.truth, "reference")
    os.makedirs(ref, exist_ok=True)

    def write(name, recs, cols):
        with open(os.path.join(ref, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(cols)
            for r in recs:
                w.writerow([r[c] for c in cols])
    cols = ["order_id", "customer_id", "country", "order_date", "amount"]
    for name, recs, dated, amt in (("orders_s1.csv", rows, False, False), ("orders_s2.csv", s2_rows, True, False),
                                    ("orders_s3.csv", s2_rows, True, True), ("orders_s4.csv", list(groups.values()), True, True)):
        out = []
        for r in recs:
            out.append({"order_id": r["order_id"], "customer_id": r["customer_id"], "country": r["code"],
                        "order_date": r["iso"] if dated else r["order_date"], "amount": ("%.2f" % r["amount"]) if amt else r["raw_amount"]})
        write(name, out, cols)
    write("rejects.csv", [{"order_id": r["order_id"], "customer_id": r["customer_id"], "country": r["country"],
                            "order_date": r["order_date"], "amount": r["raw_amount"]} for r in rows if not r["iso"]], cols)


if __name__ == "__main__":
    main()
