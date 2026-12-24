#!/usr/bin/env python3
"""
Nesine tüm bülten API'sinden başlamamış futbol maçlarının standart İY 2.5 Üst
oranlarını (Maçkolik / İddaa standart ile aynı) çekip data.json dosyasına yazar.
Hiçbir gizli bilgi veya token gerektirmez.
"""

import argparse
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

TSI = dt.timezone(dt.timedelta(hours=3))
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
NESINE_URL = "https://cdnbulten.nesine.com/api/bulten/getprebultenfull"
OUT_PATH = Path(__file__).parent / "data.json"


def now_tsi() -> dt.datetime:
    return dt.datetime.now(TSI)


def http_get_json(url: str, timeout: int = 20, retries: int = 3) -> dict:
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/json",
                    "Accept-Language": "tr-TR,tr;q=0.9",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as err:
            last_err = err
            if attempt < retries:
                time.sleep(0.6 * attempt)
    raise last_err


def wait_until_tsi(target_hhmm: str) -> None:
    hh, mm = map(int, target_hhmm.split(":"))
    now = now_tsi()
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if (target - now).total_seconds() <= 0:
        return
    while True:
        remaining = (target - now_tsi()).total_seconds()
        if remaining <= 0:
            break
        if remaining > 30:
            time.sleep(min(20, remaining - 5))
        elif remaining > 1:
            time.sleep(0.5)
        else:
            time.sleep(remaining)
            break


def fetch_mackolik_leagues(dates: set[str]) -> dict[int, tuple[str, str]]:
    mapping: dict[int, tuple[str, str]] = {}
    for d in sorted(dates):
        mk_date = d.replace(".", "/")
        try:
            url = f"https://vd.mackolik.com/livedata?date={urllib.parse.quote(mk_date, safe='/')}"
            data = http_get_json(url, timeout=10, retries=2)
            for row in data.get("m", []):
                if len(row) > 36 and row[14] and isinstance(row[36], list):
                    country = str(row[36][1]) if len(row[36]) > 1 else ""
                    league = str(row[36][3]) if len(row[36]) > 3 else ""
                    mapping[int(row[14])] = (country, league)
        except Exception:
            pass
    return mapping


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait-until", default="", help="Örn: 17:57 (TSİ)")
    args = parser.parse_args()

    if args.wait_until:
        wait_until_tsi(args.wait_until)

    data = http_get_json(NESINE_URL, timeout=25, retries=3)
    sg = data.get("sg", {})
    ea = sg.get("EA", [])
    la = {int(item["LID"]): item for item in sg.get("LA", []) if "LID" in item}
    now_ms = dt.datetime.now(dt.timezone.utc).timestamp() * 1000

    total_football = 0
    open_matches = []
    dates_needed: set[str] = set()

    for ev in ea:
        if ev.get("TYPE") != 1:
            continue
        esd = ev.get("ESD") or 0
        if esd and esd < now_ms:
            continue
        total_football += 1

        iy25_odd = None
        for mk in ev.get("MA", []):
            if mk.get("MTID") == 15 and float(mk.get("SOV") or 0) == 2.5 and mk.get("MS") == 1:
                for opt in mk.get("OCA", []):
                    if opt.get("N") == 2 and opt.get("O") is not None:
                        iy25_odd = round(float(opt["O"]), 2)
                        break
            if iy25_odd is not None:
                break

        if iy25_odd is None:
            continue

        ev_date = str(ev.get("D", ""))
        dates_needed.add(ev_date)
        lc = la.get(int(ev.get("LC") or 0), {})
        open_matches.append(
            {
                "id": int(ev.get("C") or 0),
                "esd": esd,
                "d": ev_date,
                "t": str(ev.get("T", "")),
                "h": str(ev.get("HN", "")),
                "a": str(ev.get("AN", "")),
                "c": str(lc.get("CC", "")),
                "l": str(lc.get("N", "")),
                "o": iy25_odd,
            }
        )

    if dates_needed:
        mk_leagues = fetch_mackolik_leagues(dates_needed)
        for m in open_matches:
            if m["id"] in mk_leagues:
                c, l = mk_leagues[m["id"]]
                if c:
                    m["c"] = c
                if l:
                    m["l"] = l

    open_matches.sort(key=lambda x: (x["esd"], x["t"], x["h"]))
    for m in open_matches:
        m.pop("esd", None)

    payload = {
        "fetched_at": now_tsi().strftime("%d.%m.%Y %H:%M:%S"),
        "total_football": total_football,
        "open_count": len(open_matches),
        "matches": open_matches,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"data.json güncellendi: {payload['fetched_at']} TSİ | {total_football} maç | {len(open_matches)} açık İY 2.5 Üst")
    return 0


if __name__ == "__main__":
    sys.exit(main())
