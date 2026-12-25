#!/usr/bin/env python3
"""
Nesine tüm bülten API'sinden başlamamış tüm futbol maçlarının standart
İY 2.5 Üst ve MS 4.5 Üst oranlarını (Maçkolik / İddaa standart ile aynı) çeker
ve SITE_PASSWORD ile AES-256-GCM + PBKDF2-SHA256 şifreleyerek data.enc.json
dosyasına yazar.

Açık (şifresiz) data.json kesinlikle üretilmez.
"""

import base64
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

TSI = dt.timezone(dt.timedelta(hours=3))
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
NESINE_URL = "https://cdnbulten.nesine.com/api/bulten/getprebultenfull"
OUT_PATH = Path(__file__).parent / "data.enc.json"
LEGACY_PLAIN_PATH = Path(__file__).parent / "data.json"
KDF_ITERATIONS = 200_000

# Standart (Kral Oran hariç) desteklenen pazarlar
MARKETS = {
    "iy25": {"mtid": 15, "sov": 2.5, "ms": 1, "n": 2},
    "ms45": {"mtid": 155, "sov": 4.5, "ms": 1, "n": 2},
}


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


def parse_default_odds(raw: str) -> list[float]:
    cleaned = re.sub(
        r"(?i)(?:İY|IY|İLK\s+YARI|ILK\s+YARI|MS|MAÇ\s+SONUCU|MAC\s+SONUCU)?\s*\d+[.,]5\s*(?:ÜST|UST|ALT)",
        "",
        raw or "",
    )
    out: list[float] = []
    for m in re.findall(r"(?<!\d)(\d{1,3}[.,]\d{1,2})(?!\d)", cleaned):
        val = round(float(m.replace(",", ".")), 2)
        if val > 1.0 and val not in out:
            out.append(val)
    return out


def extract_market_odds(ev: dict) -> dict[str, float]:
    found: dict[str, float] = {}
    for mk in ev.get("MA", []):
        mtid = mk.get("MTID")
        ms = mk.get("MS")
        try:
            sov = float(mk.get("SOV") or 0)
        except (TypeError, ValueError):
            sov = 0.0

        for key, spec in MARKETS.items():
            if key in found:
                continue
            if mtid == spec["mtid"] and ms == spec["ms"] and abs(sov - spec["sov"]) < 1e-6:
                for opt in mk.get("OCA", []):
                    if opt.get("N") == spec["n"] and opt.get("O") is not None:
                        found[key] = round(float(opt["O"]), 2)
                        break
        if len(found) == len(MARKETS):
            break
    return found


def encrypt_payload(payload_obj: dict, password: str) -> dict:
    salt = os.urandom(16)
    iv = os.urandom(12)
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=KDF_ITERATIONS,
    )
    key = kdf.derive(password.encode("utf-8"))
    plaintext = json.dumps(payload_obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ciphertext = AESGCM(key).encrypt(iv, plaintext, None)

    return {
        "v": 1,
        "kdf": "PBKDF2-SHA256",
        "iter": KDF_ITERATIONS,
        "salt": base64.b64encode(salt).decode("ascii"),
        "iv": base64.b64encode(iv).decode("ascii"),
        "ct": base64.b64encode(ciphertext).decode("ascii"),
    }


def main() -> int:
    password = os.getenv("SITE_PASSWORD", "").strip()
    if not password:
        print(
            "❌ HATA: SITE_PASSWORD ayarlanmamış! "
            "GitHub Repo → Settings → Secrets and variables → Actions bölümünden "
            "SITE_PASSWORD gizli anahtarını ekleyin.",
            file=sys.stderr,
        )
        return 1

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

        match_odds = extract_market_odds(ev)
        if not match_odds:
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
                "odds": match_odds,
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

    open_counts = {
        key: sum(1 for m in open_matches if key in m["odds"])
        for key in MARKETS
    }
    default_odds_iy25 = parse_default_odds(os.getenv("DEFAULT_ODDS", ""))
    default_odds_ms45 = parse_default_odds(os.getenv("DEFAULT_ODDS_45", ""))

    payload = {
        "v": 2,
        "fetched_at": now_tsi().strftime("%d.%m.%Y %H:%M:%S"),
        "total_football": total_football,
        "open_count": open_counts["iy25"],
        "open_counts": open_counts,
        "default_odds": default_odds_iy25,
        "default_odds_by_market": {
            "iy25": default_odds_iy25,
            "ms45": default_odds_ms45,
        },
        "matches": open_matches,
    }

    encrypted = encrypt_payload(payload, password)
    OUT_PATH.write_text(json.dumps(encrypted, ensure_ascii=False), encoding="utf-8")

    # Eski şifresiz dosya kalmışsa temizle
    if LEGACY_PLAIN_PATH.exists():
        LEGACY_PLAIN_PATH.unlink()

    print(
        f"🔒 data.enc.json AES-256-GCM ile güncellendi: "
        f"{payload['fetched_at']} TSİ | {total_football} maç | "
        f"İY 2.5 Üst: {open_counts['iy25']} | MS 4.5 Üst: {open_counts['ms45']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
