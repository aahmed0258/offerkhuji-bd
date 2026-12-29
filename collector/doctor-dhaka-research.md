# Doctor wing — Dhaka (big hospitals) research notes

Date checked: 2026-12-29 (`lastChecked` on every record)
Output: `doctor_dhaka.json` — **11 hospitals, 91 doctors, 18 with a stated chamber schedule**

## Rules followed
- Sources: hospital official websites / public doctor directories on those sites ONLY.
  No Google Maps scraping, no third-party doctor-listing sites as data sources
  (they only appeared in search results and were not used for records).
- No personal mobiles. Only public hospital / appointment / hotline numbers
  (e.g. 10678, 10616, 10666, 10606, 10602, 10653, 10647, 09610009630,
  Popular branch appointment numbers 09666787803/806/809 as printed on the
  official doctor pages, Delta hotline 09606711722, BIRDEM landline).
  Mobile-looking numbers seen in official footers (Green Life, BIRDEM, Delta,
  Square emergency mobile) were deliberately NOT copied.
- Schedule (`days`/`time`) only where the official page states it; otherwise
  `null`. Never invented. Where days have different times, the full
  day-by-day text is in `days` and `time` is `"see days"`.
- Qualifications `null` where the official listing checked did not state them
  (14 doctors), rather than filling from other sites.
- Gentle fetching: robots.txt checked first where reachable; direct fetch
  mostly failed with TLS handshake timeouts / incomplete reads from this VM
  (Evercare, Square, Popular, Ibn Sina, Labaid, Asgar Ali, Green Life, BRB,
  BIRDEM, Delta, akmmch.com). Continental robots.txt allowed `/`
  (disallows /api/, /admin/, /dashboard/, query/search params — none used).
  Records were then read via `browser.search` / `browser.open` text of the
  same official pages, a few pages per hospital. No bypass of any block;
  one Delta page fetch failed in browser.open and was not retried — Delta
  records come from official delta-hospital.com search-result text instead.

## Hospitals (11)
| Hospital | Area | Type | Phone | Doctors | Schedule stated? |
|---|---|---|---|---|---|
| Evercare Hospital Dhaka | Bashundhara R/A | Hospital | 10678 | 10 | No — directory lists name/qualifications/department only; generic Sun–Thu 09:00–17:00 schema hours on profile pages were NOT treated as chamber time |
| Square Hospitals Ltd | Panthapath | Hospital | 10616 | 5 | No — department pages (Nephrology, Clinical Hematology) |
| Continental Hospital PLC (formerly United Hospital) | Gulshan | Hospital | 10666 | 10 | Yes for 2 profile pages checked (Momenuzzaman, Anjuman Ara Beauty); rest from Find a Doctor list, null |
| Popular Diagnostic Centre Ltd | Dhanmondi (head office; chambers in Shantinagar/Mirpur/Badda/Shyamoli) | Diagnostic | +8809613787801 | 8 | Yes — all 8, day-by-day on official doctor pages |
| Ibn Sina Specialized Hospital | Dhanmondi | Hospital | 09610009630 | 8 | Yes — all 8 (Cardiology department page), incl. off-days in source text |
| LABAID Specialized Hospital | null (official hospital page checked did not state area/address) | Hospital | 10606 | 10 | No |
| Asgar Ali Hospital | null (official pages checked did not state area/address) | Hospital | 10602 | 7 | No |
| Green Life Hospital Ltd | Dhanmondi (Green Road) | Hospital | 10653 | 10 | No — Paediatric Medicine + Orthopedic department pages |
| BRB Hospitals Limited | Panthapath | Hospital | 10647 | 8 | No — Obstetric & Gynaecology department page |
| BIRDEM General Hospital | Shahbagh | Hospital | +02 41060501-24 | 7 | No — Endocrinology & Diabetology department page (OPD hours on page are department-level, not per-doctor, so not assigned) |
| Delta Hospital | Mirpur-1 | Hospital | 09606711722 | 8 | No — Medicine/Surgery/Cardiology/ENT/Surgical Oncology specialty pages |

## Notes / caveats
- Continental = former United Hospital, Gulshan (official site continental.health;
  name kept with "(formerly United Hospital)" so users searching the old name find it).
- Popular is a diagnostic centre with consultant chambers — typed `Diagnostic`;
  chamber `area`/`phone` are branch-specific where the official page gave them.
- Ibn Sina chamber text is copied as stated, including quirks (e.g. one doctor
  "Sat - Friday (Evening)" with off-day Friday & Govt. Holiday on same page) —
  confirm by phone before visiting; site itself says contact centre confirms timing.
- Labaid/Asgar Ali `area: null` is intentional (not verified on the official
  pages checked) — fill only from an official address page in a later pass.
- Anwer Khan Modern Medical College Hospital was considered (akmmch.com) but
  no official doctor page could be verified in search/fetch, so it was left
  out rather than using third-party listings. Good candidate for next pass,
  along with Dhaka Medical College Hospital, BSMMU/BMU, National Heart
  Foundation, Islami Bank Central Hospital, Central Hospital, Uttara/Mirpur
  branches — each needs its official directory verified first.
- This is a seed set (5–10 doctors/hospital), not full rosters: Evercare,
  Continental, Square, Labaid, BRB etc. list far more consultants on their
  official directories. Expand department-by-department, keeping the same
  rules; schedules are mainly available on Popular, Ibn Sina and Continental
  profile pages.
- Doctors change chambers/schedules often — UI should show `lastChecked`
  and "call hospital to confirm" with the hospital phone.
- App was NOT edited, per task.
