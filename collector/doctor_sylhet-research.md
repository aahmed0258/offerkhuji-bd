# Doctor wing — Sylhet, Moulvibazar, Habiganj (research, 2026-12-29)

Output: `doctor_sylhet.json` — 27 hospitals/facilities, 48 doctors, 60 chambers.
App not edited.

## Counts
- Hospitals/facilities: Sylhet 13, Moulvibazar 7, Habiganj 7 (total 27)
- Doctors: 48
- Chambers by city: Sylhet 35, Moulvibazar 17, Habiganj 8 (total 60)
- Personal mobiles in JSON: 0 (checked by regex `01[3-9]\d{8}`). Only hotlines
  (09610…, 10607, 10616) and landlines (02…, 0821…, 0861…) kept; where a source
  listed only mobile/serial numbers, `phone` is left empty.

## Sources used (official hospital sites / public doctor directories only)
- Mount Adora Hospital official doctor pages (mountadora.com/doctors/…) — 24 doctors
  with exact Days/time, degrees, branch (Akhalia/Nayasarak). Gentle fetch: 1s delay,
  robots.txt allows /doctors/ (only /doctor_details.php and /add.php disallowed).
- DoctorBangladesh.bd public directory (robots: Allow / for `*`, ai-train=no) —
  Moulvibazar/Habiganj/Sylhet profiles with explicit Visiting Hour; used for
  Ibn Sina, Al Haramain, Labaid, Popular, Chander Hasi, Fayez, Moon, Lab Aid,
  Mother Care, Doctors/Health Aid/Pulse/Plasma diagnostics, eye/dental chambers.
  Profile "last updated" dates seen: Oct–Dec 2026.
- Medic.bd profile for Dr. Md. Ferdous Mian (Life Line Moulvibazar Friday chamber),
  cross-checked against doctors24/ratings listings showing same Fri 10:30am–5pm.
- Official hospital/government pages for hospital entries: somch.gov.bd,
  nemc.edu.bd/contact, jrrmc.edu.bd, swmc.edu.bd, pmch.edu.bd, squarehospital.com,
  lifelinecardiachospital.com, bnsbmoulvibazar.org, DGHS Facility Registry
  (hrm.dghs.gov.bd profiles 2107 Moulvibazar, 2062 Habiganj, 23247 Habiganj MC).
- No Google Maps scraping. No Facebook schedules used.

## Rules applied
- Never invent schedule: every chamber days/time copied from source; where source
  gave only time (Classic Dental Care listing), days recorded as
  "Days not stated on source listing".
- "Closed: Friday" expanded to Saturday–Thursday only where the source phrasing
  implies the other six days; original closed-day note kept in the days string.
- Mount Adora `days` keeps the official raw string (including times in brackets);
  `time` is the extracted bracketed time(s), so split-day schedules stay exact.
- Government hospitals (MAG Osmani, 250-bed Moulvibazar/Habiganj, Habiganj MC)
  listed as facilities only — no OPD doctor roster/schedule published on their
  official pages, so no doctors invented for them. Their consultants appear via
  their private chambers where directories list them.

## Gaps / cautions
- Habiganj & Moulvibazar have few official doctor rosters online; most visiting
  specialists sit Fridays only — coverage there is thinner (8 + 17 chambers)
  and relies on public directories, so re-verify before launch / by phone.
- Life Line, BNSB Eye, Chander Hasi official sites publish no doctor roster
  with schedules (Life Line/BNSB checked; Chander Hasi site not roster-bearing
  in search results) — doctors for them come from directories.
- Ibn Sina Sylhet / Al Haramain official sites: robots.txt 404 / connection
  closed on gentle fetch; not bypassed. Hospital facts + doctors taken from
  public directories; hotlines 09610009640 / 10607.
- DGHS registry direct fetch returned 403; entries taken from indexed profile
  pages (search results), landline only for Habiganj, no mobile copied.
- Directory conflict noted: As-Ad Din Mahmood Moulvibazar chamber listed as
  "2nd & 4th Friday" (DoctorBangladesh) vs every Friday elsewhere — kept the
  more specific DoctorBangladesh version.
- Schedules change; app should show "call to confirm" with hospital hotline.
