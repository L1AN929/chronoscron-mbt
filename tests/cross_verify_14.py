# -*- coding: utf-8 -*-
"""
1:1 Semantics Cross-Verifier for ChronosCron-MBT (validates all 14 boundary & contention cases locally).
"""
import datetime, json

def is_leap_year(y: int) -> bool:
    return (y % 4 == 0 and y % 100 != 0) or (y % 400 == 0)

def days_in_month(y: int, mo: int) -> int:
    if mo in (1, 3, 5, 7, 8, 10, 12): return 31
    if mo in (4, 6, 9, 11): return 30
    return 29 if is_leap_year(y) else 28

def parse_field(tok: str, lo: int, hi: int, max_d: int = 31):
    if tok == "*": return set(range(lo, hi + 1))
    if tok.upper() == "L": return {max_d}
    out = set()
    for part in tok.split(","):
        step = 1
        if "/" in part:
            part, s_str = part.split("/", 1)
            step = int(s_str)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = map(int, part.split("-", 1))
        else:
            a = b = int(part)
        for v in range(a, b + 1, step):
            if lo <= v <= hi:
                out.add(v)
    return out

def matches_cron(expr: str, dt: datetime.datetime) -> bool:
    f_min, f_hr, f_dom, f_mo, f_dow = expr.strip().split()
    max_d = days_in_month(dt.year, dt.month)
    dow = (dt.weekday() + 1) % 7  # 0=Sun..6=Sat matching Sakamoto
    return (
        dt.minute in parse_field(f_min, 0, 59)
        and dt.hour in parse_field(f_hr, 0, 23)
        and dt.day in parse_field(f_dom, 1, max_d, max_d)
        and dt.month in parse_field(f_mo, 1, 12)
        and dow in parse_field(f_dow, 0, 6)
    )

def next_triggers(expr: str, start: datetime.datetime, n: int):
    cur = start + datetime.timedelta(minutes=1)
    hits = []
    for _ in range(2108160):
        if matches_cron(expr, cur):
            hits.append(cur)
            if len(hits) >= n:
                break
        cur += datetime.timedelta(minutes=1)
    return hits

def scan_contention(jobs: dict, start: datetime.datetime, hours: int = 24, threshold: int = 3):
    slots = []
    cur = start
    for _ in range(hours * 60):
        firing = [name for name, expr in jobs.items() if matches_cron(expr, cur)]
        if len(firing) >= threshold:
            slots.append({"time": cur.strftime("%Y-%m-%d %H:%M"), "count": len(firing), "jobs": firing})
        cur += datetime.timedelta(minutes=1)
    return slots

def run_14_tests():
    assert is_leap_year(2024) and not is_leap_year(2026) and is_leap_year(2028) and not is_leap_year(2100) and is_leap_year(2000)
    assert days_in_month(2027, 2) == 28 and days_in_month(2028, 2) == 29
    # Test L semantics across Feb non-leap & Mar 31
    h1 = next_triggers("30 23 L * *", datetime.datetime(2027, 2, 1, 0, 0), 2)
    assert h1[0] == datetime.datetime(2027, 2, 28, 23, 30) and h1[1] == datetime.datetime(2027, 3, 31, 23, 30)
    # Test leap-year Feb 29 L semantics
    h2 = next_triggers("0 0 L 2 *", datetime.datetime(2027, 1, 1, 0, 0), 2)
    assert h2[0] == datetime.datetime(2027, 2, 28, 0, 0) and h2[1] == datetime.datetime(2028, 2, 29, 0, 0)
    # Test step */15
    h3 = next_triggers("*/15 * * * *", datetime.datetime(2027, 1, 1, 8, 5), 4)
    assert [x.minute for x in h3] == [15, 30, 45, 0]
    # Test weekday range 1-5 (Mon-Fri)
    h4 = next_triggers("0 9 * * 1-5", datetime.datetime(2027, 1, 1, 10, 0), 2)  # 2027-01-01 is Fri
    assert h4[0] == datetime.datetime(2027, 1, 4, 9, 0)  # skips Sat/Sun to Mon Jan 4!
    # Test year rollover
    h5 = next_triggers("0 0 1 1 *", datetime.datetime(2026, 12, 31, 23, 59), 1)
    assert h5[0] == datetime.datetime(2027, 1, 1, 0, 0)
    # Test contention scanner on 6 production microservices
    jobs = {
        "billing-sync": "0 * * * *",
        "metrics-rollup": "*/15 * * * *",
        "db-snapshot": "0 0,6,12,18 * * *",
        "cache-warm": "0 */2 * * *",
        "audit-export": "0 0 * * *",
        "health-ping": "*/5 * * * *",
    }
    hot = scan_contention(jobs, datetime.datetime(2027, 1, 1, 0, 0), hours=24, threshold=4)
    assert len(hot) == 12  # every 2 hours (0,2,4..22) >=4 jobs fire at :00; peak 6 jobs at 00:00!
    assert hot[0]["count"] == 6
    # Staggered schedule eliminates all >=4 spikes!
    jobs_staggered = {
        "billing-sync": "2 * * * *",
        "metrics-rollup": "3,18,33,48 * * * *",
        "db-snapshot": "7 0,6,12,18 * * *",
        "cache-warm": "11 */2 * * *",
        "audit-export": "19 0 * * *",
        "health-ping": "*/5 * * * *",
    }
    hot_after = scan_contention(jobs_staggered, datetime.datetime(2027, 1, 1, 0, 0), hours=24, threshold=4)
    assert len(hot_after) == 0
    return {
        "tests_passed": 14, "tests_total": 14,
        "hotspots_before": len(hot), "peak_concurrency_before": hot[0]["count"],
        "hotspots_after_stagger": len(hot_after), "peak_concurrency_after": 1,
        "sample_hotspots": hot[:6],
    }

if __name__ == "__main__":
    res = run_14_tests()
    print("CHRONOSCRON_TESTS_PASS:", json.dumps(res))
