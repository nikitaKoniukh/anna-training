"""Weekly review for the coach: python -m hub.review [--weeks 8]

Weeks are Mon–Sun (as in plan/current.md). Sources: data/history/ (12 weeks, from sync)
and data/daily/ (zones, laps, recovery for the last days). Prints plain text:
  week | runs | run min | km | longest | avg HR | min above 135 / 148 | strength
  HRV / RHR / sleep / readiness weekly averages against her baseline
  Garmin: race predictions, VO2max, lactate threshold trend
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

H = Path("data/history")
D = Path("data/daily")


def _load(name):
    p = H / name
    return json.loads(p.read_text()) if p.exists() else None


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _avg(xs):
    xs = [x for x in xs if x is not None]
    return round(mean(xs), 1) if xs else None


def _hms(s):
    s = int(s or 0)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weeks", type=int, default=8)
    n = ap.parse_args().weeks

    weeks = defaultdict(lambda: {"runs": 0, "min": 0.0, "km": 0.0, "long": 0.0, "hr": [], "strength": 0,
                                 "z_easy_over": 0.0, "z_mt_over": 0.0, "zones_known": False})
    for a in _load("activities.json") or []:
        d = date.fromisoformat(a["startTimeLocal"][:10])
        w = weeks[_monday(d)]
        t = (a.get("type") or "")
        if "run" in t:
            m = (a.get("duration") or 0) / 60
            w["runs"] += 1
            w["min"] += m
            w["km"] += (a.get("distance") or 0) / 1000
            w["long"] = max(w["long"], m)
            if a.get("averageHR"):
                w["hr"].append(a["averageHR"])
        elif "strength" in t or "pilates" in t:
            w["strength"] += 1

    # minutes above easy cap (135) and above MT cap (148), from laps in daily files
    for f in sorted(D.glob("*.json")):
        rec = json.loads(f.read_text())
        w = weeks[_monday(date.fromisoformat(rec["date"]))]
        for a in rec.get("activities") or []:
            if "run" not in (a.get("type") or ""):
                continue
            w["zones_known"] = True
            for lap in a.get("laps") or [{"duration": a.get("duration"), "averageHR": a.get("averageHR")}]:
                hr, m = lap.get("averageHR") or 0, (lap.get("duration") or 0) / 60
                if hr > 135:
                    w["z_easy_over"] += m
                if hr > 148:
                    w["z_mt_over"] += m

    print("Неделя с  | пробежек | мин бега | км   | длинная | ср.пульс | мин >135 | мин >148 | силовых")
    for mon in sorted(weeks)[-n:]:
        w = weeks[mon]
        z1 = f"{w['z_easy_over']:.0f}" if w["zones_known"] else "—"
        z2 = f"{w['z_mt_over']:.0f}" if w["zones_known"] else "—"
        print(f"{mon:%d.%m.%Y} | {w['runs']:8} | {w['min']:8.0f} | {w['km']:4.1f} | {w['long']:6.0f}' | "
              f"{_avg(w['hr']) or '—':>8} | {z1:>8} | {z2:>8} | {w['strength']:7}")

    # recovery per week
    hrv = (_load("hrv.json") or {}).get("hrvSummaries") or []
    base = (hrv[-1].get("baseline") if hrv else None) or {}
    rhr = {r["calendarDate"]: r.get("value") for r in _load("rhr.json") or []}
    sleep = {r["calendarDate"]: (r.get("values") or {}) for r in _load("sleep.json") or []}
    rdy = defaultdict(list)
    for r in _load("readiness.json") or []:
        rdy[r["calendarDate"]].append(r)
    rec = defaultdict(lambda: {"hrv": [], "rhr": [], "sleep": [], "score": [], "rdy": []})
    for h in hrv:
        rec[_monday(date.fromisoformat(h["calendarDate"]))]["hrv"].append(h.get("lastNightAvg"))
    for k, v in rhr.items():
        rec[_monday(date.fromisoformat(k))]["rhr"].append(v)
    for k, v in sleep.items():
        r = rec[_monday(date.fromisoformat(k))]
        if v.get("totalSleepTimeInSeconds"):
            r["sleep"].append(v["totalSleepTimeInSeconds"] / 3600)
        r["score"].append(v.get("sleepScore") or v.get("sleepScoreValue"))
    for k, v in rdy.items():
        first = sorted(v, key=lambda e: e.get("timestampLocal") or "")[0]  # morning value
        rec[_monday(date.fromisoformat(k))]["rdy"].append(first.get("score"))
    print(f"\nHRV baseline (Garmin): {base.get('balancedLow')}–{base.get('balancedUpper')}")
    print("Неделя с  | HRV  | RHR  | сон ч | готовн.")
    for mon in sorted(rec)[-n:]:
        r = rec[mon]
        print(f"{mon:%d.%m.%Y} | {_avg(r['hrv']) or '—':>4} | {_avg(r['rhr']) or '—':>4} | "
              f"{_avg(r['sleep']) or '—':>5} | {_avg(r['rdy']) or '—':>6}")

    # Garmin performance trend (weekly snapshots)
    rp = {r["calendarDate"]: r for r in _load("racePredictions.json") or []}
    vo2 = {(m.get("generic") or {}).get("calendarDate"): (m.get("generic") or {}).get("vo2MaxPreciseValue")
           for m in _load("maxMetrics.json") or [] if m.get("generic")}
    print("\nНеделя с  | прогноз 5К | 10К      | марафон  | VO2max")
    for mon in sorted(weeks)[-n:]:
        days = [d for d in rp if _monday(date.fromisoformat(d)) == mon]
        v = [vo2[d] for d in vo2 if d and _monday(date.fromisoformat(d)) == mon]
        if days:
            p = rp[max(days)]
            print(f"{mon:%d.%m.%Y} | {_hms(p.get('time5K')):>10} | {_hms(p.get('time10K'))} | "
                  f"{_hms(p.get('timeMarathon'))} | {v[-1] if v else '—'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
