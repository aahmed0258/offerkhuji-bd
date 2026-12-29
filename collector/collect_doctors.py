#!/usr/bin/env python3
"""
OfferKhuji BD — doctor/hospital directory collector (free, stdlib only).

Merges the regional doctor files collected from official hospital /
diagnostic-centre pages:

    doctor_dhaka.json       doctor_chattogram.json
    doctor_sylhet.json      doctor_north.json

into one collector/doctors.json:

- hospitals deduped by name + city
- doctors deduped by normalized name + specialty; when the same doctor
  appears in more than one regional file, all chambers are combined
  (chambers deduped by hospital + city + area + days + time), the
  longest qualifications string wins, and every source URL is kept.
- then each unique official source URL is re-fetched gently
  (robots.txt checked first and respected, ~1 request/second, honest
  user-agent, no login/captcha/bot-challenge bypass) purely to refresh
  `lastChecked` for the hospitals/doctors that cite it. A source that
  is robots-disallowed, blocked, or unreachable keeps its previous
  lastChecked — the date is never invented or bumped without a
  successful fetch of that exact URL.

Doctors are a directory, NOT offers: they are never counted in the
offer total. Schedules/phones come only from the cited official page;
the UI tells users to call the hospital to confirm before going.

Run:  python3 collect_doctors.py            # merge + refresh lastChecked
      python3 collect_doctors.py --no-fetch # merge only (offline)
Wired into collect.py's main loop so the existing free GitHub Actions
cron refreshes doctors.json alongside the offer JSONs.
"""
import json
import re
import sys
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGION_FILES = [
    "doctor_dhaka.json",
    "doctor_chattogram.json",
    "doctor_sylhet.json",
    "doctor_north.json",
]
OUT = HERE / "doctors.json"
DHAKA = timezone(timedelta(hours=6))
DELAY_SECONDS = 1.0  # gentle rate, same as collect.py


def norm(value):
    """Normalized dedupe key fragment: lowercase alphanumerics only."""
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def merge_regions():
    hospitals, hospital_order = {}, []
    doctors, doctor_order = {}, []
    for filename in REGION_FILES:
        path = HERE / filename
        if not path.exists():
            print(f"doctor collector: {filename} missing, skipped")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for hospital in data.get("hospitals", []):
            key = (norm(hospital.get("name")), norm(hospital.get("city")))
            if key not in hospitals:
                hospitals[key] = dict(hospital)
                hospital_order.append(key)
            else:
                # Fill blanks from the later copy; never overwrite facts.
                for field, value in hospital.items():
                    if value and not hospitals[key].get(field):
                        hospitals[key][field] = value
        for doctor in data.get("doctors", []):
            key = (norm(doctor.get("name")), norm(doctor.get("specialty")))
            if key not in doctors:
                merged = dict(doctor)
                merged["chambers"] = []
                merged["sources"] = []
                doctors[key] = merged
                doctor_order.append(key)
            merged = doctors[key]
            if len(str(doctor.get("qualifications") or "")) > len(
                    str(merged.get("qualifications") or "")):
                merged["qualifications"] = doctor.get("qualifications")
            source = doctor.get("source")
            if source and source not in merged["sources"]:
                merged["sources"].append(source)
            if not merged.get("source") and source:
                merged["source"] = source
            seen_chambers = {
                (norm(c.get("hospital")), norm(c.get("city")),
                 norm(c.get("area")), norm(c.get("days")),
                 norm(c.get("time")))
                for c in merged["chambers"]
            }
            for chamber in doctor.get("chambers", []):
                chamber_key = (norm(chamber.get("hospital")),
                               norm(chamber.get("city")),
                               norm(chamber.get("area")),
                               norm(chamber.get("days")),
                               norm(chamber.get("time")))
                if chamber_key not in seen_chambers:
                    merged["chambers"].append(dict(chamber))
                    seen_chambers.add(chamber_key)
    return ([hospitals[k] for k in hospital_order],
            [doctors[k] for k in doctor_order])


def refresh_last_checked(hospitals, doctors):
    """Re-fetch each unique official source URL (robots-respecting).

    Only a successful fetch bumps lastChecked to today (Asia/Dhaka) for
    the records citing that URL. Returns a small report dict.
    """
    # Reuse collect.py's robots handling + fetcher (same honest UA).
    sys.path.insert(0, str(HERE))
    from collect import Robots, fetch  # noqa: E402

    urls = []
    for record in hospitals + doctors:
        for url in [record.get("source")] + list(record.get("sources", [])):
            if url and url not in urls:
                urls.append(url)
    today = datetime.now(DHAKA).date().isoformat()
    robots_by_host = {}
    report = {"checked": 0, "refreshed": 0, "robotsDisallowed": 0,
              "unreachable": 0}
    refreshed = set()
    for url in urls:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            continue
        host = parsed.netloc.lower()
        if host not in robots_by_host:
            robots_by_host[host] = Robots(f"{parsed.scheme}://{host}/")
            time.sleep(DELAY_SECONDS)
        if robots_by_host[host].allows(url) is False:
            report["robotsDisallowed"] += 1
            continue  # never fetch a disallowed path
        report["checked"] += 1
        try:
            fetch(url)
        except Exception:
            report["unreachable"] += 1
            continue  # keep previous lastChecked; never invent a date
        refreshed.add(url)
        report["refreshed"] += 1
        time.sleep(DELAY_SECONDS)
    for record in hospitals + doctors:
        cited = [record.get("source")] + list(record.get("sources", []))
        if any(url in refreshed for url in cited if url):
            record["lastChecked"] = today
    return report


def collect_doctors(fetch_sources=True):
    hospitals, doctors = merge_regions()
    report = {}
    if fetch_sources:
        try:
            report = refresh_last_checked(hospitals, doctors)
        except Exception as exc:  # merge result must survive fetch issues
            report = {"error": f"{type(exc).__name__}: {exc}"}
    cities = sorted({h.get("city") for h in hospitals if h.get("city")})
    payload = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Doctor/hospital directory merged from official hospital "
                 "and diagnostic-centre pages (regional files: "
                 + ", ".join(REGION_FILES) + "). Doctors deduped by "
                 "name+specialty with chambers combined. Directory only "
                 "— not offers, never counted in the offer total. "
                 "Schedules/phones are as published by the cited source; "
                 "call the hospital to confirm before going."),
        "totals": {"hospitals": len(hospitals), "doctors": len(doctors),
                   "cities": cities},
        "sourceRefresh": report,
        "hospitals": hospitals,
        "doctors": doctors,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = collect_doctors(fetch_sources="--no-fetch" not in sys.argv)
    print(f"Total doctors: {result['totals']['doctors']} doctors, "
          f"{result['totals']['hospitals']} hospitals, "
          f"cities: {', '.join(result['totals']['cities'])} -> {OUT}")
    if result["sourceRefresh"]:
        print(f"Source refresh: {result['sourceRefresh']}")
