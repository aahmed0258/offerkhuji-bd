# Doctor expansion A — Dhaka metro + national lab chains

Date checked: 2026-12-29 (`lastChecked` on every record)
Output: `doctor_exp_dhaka.json` — **139 facilities, 439 doctors**
(89 doctors with stated chamber days, 89 with stated time; rest `null`, never invented).
Schema matches `doctors.json` plus a `district` field on every hospital and chamber.
Approx. overlap with existing `doctors.json` by exact name: 9 facilities, 44 doctors
(main hospitals re-included so chambers resolve; parent merge should dedupe) —
so roughly **130 new facilities / 395 new doctors**.

## Rules followed
- Official / public lawful sources only (hospital & chain own websites, DGHS
  Facility Registry for NICVD). No Google Maps scraping, no third-party doctor
  directories as data sources (they only surfaced in search and were not used).
- Robots respected: Popular `Allow: /` (disallow /myadmin only); Labaid,
  Labaid Diagnostics, Epic, BIRDEM `Disallow:` (empty = allow); Evercare
  disallows appointment/query params (none used); Continental disallows
  /api/, /admin/, /dashboard/, query/search (none used); Chevron disallows
  WooCommerce/admin paths (none used); DMCH disallows /wp-admin/ (not used);
  Green Life `Crawl-Delay: 50` — not bulk-fetched, records read via search-index
  text of its official department pages; BRB / Asgar Ali / Medinova returned
  404 for robots.txt (no restrictions stated); Ibn Sina direct fetch hit a bot
  reload page, so its official contact/department pages were read via
  browser.open / search-index text of ibnsinatrust.com instead — no bypass.
- **No personal mobiles.** Only public hotlines / appointment / landline numbers
  (106xx, 096xx, 02-…, district landlines). Mobile-looking numbers were dropped
  even where official pages print them: Popular API doctor `mobile` field,
  Chevron/Epic/Ibn Sina/Medinova serial & branch mobiles, Mitford help-desk /
  casualty mobiles, Green Life / Delta / Asgar footer mobiles. Where only a
  mobile was published (Medinova Tangail & Narsingdi, Chevron outstation
  branches, BMU Super Specialized), `phone: null`.
- Schedule only where the official source states it. Evercare generic schema
  hours and BIRDEM day-filter chips were NOT treated as chamber schedules.
  Where days have different times, full day-by-day text is in `days` and
  `time: "see days"`.

## Facilities (139)
| Group | Count | Source |
|---|---|---|
| Dhaka government: DMCH, Mitford (SSMC), Shaheed Suhrawardy, NITOR, NICVD, BMU (ex-BSMMU) + BMU Super Specialized, Mugda, Kurmitola | 9 | dmch.gov.bd, ssmcmh.gov.bd, shsmch.gov.bd/about-us, nitor.gov.bd, DGHS registry (NICVD landline 02-41024144), bmu.ac.bd, mumc.gov.bd, kgh.gov.bd/contact-us |
| Popular Diagnostic branches (24 API branches + Kurigram) | 25 | populardiagnostic.com/our-branches + its public `/api/branches` (same data the site renders); Kurigram from official doctor page |
| Ibn Sina units (Dhanmondi diagnostic/specialized/cancer, Zigatola, Kallyanpur, Doyagonj, Badda, Uttara, Lalbagh, Malibagh, Mirpur, Savar, Jatrabari, Keraniganj ×2, Chattogram, Cumilla, Rajshahi, Bogura ×2, Jashore, Noakhali) | 22 | ibnsinatrust.com/contact.php |
| Labaid hospitals (Specialized, Cardiac, Cancer, Chattogram) + Labaid Diagnostic branches nationwide | 4 + 36 | labaid.com.bd/en/hospitals, /en/diagnostics; labaiddiagnostics.com location list (Chattogram, Keraniganj, Brahmanbaria, Rangpur Unit-2) |
| Square main + Gulshan/Uttara/Mirpur/Sylhet consultation & diagnostic centres | 5 | squarehospital.com (official footer/appointment page text via search) |
| Medinova branches (Dhanmondi, English Road, Malibagh, Uttara, Narayanganj, Cumilla, Sylhet, Tangail, Barishal, Narsingdi) | 10 | medinovamedicalbd.com/contact.html |
| Chevron head quarter Panchlaish + 12 branches (Halishahar, EPZ/Bandartila, Anowara, Patiya, Boalkhali, Chakoria, Cox's Bazar, Hathazari, Nazirhat, Rangamati, Feni, Shantirhat) | 13 | chevronlab.com/our-branches, /contact |
| Epic Health Care (Main Gate, East Gate, Andorkilla, Halishahar, Dental) | 5 | epichcl.com/doctors |
| Thyrocare Bangladesh central laboratory, Gulshan | 1 | thyrocarebd.com/company (hotline 10659) |
| Evercare Dhaka, Continental (ex-United), BRB, Asgar Ali, BIRDEM General + Women & Children, Green Life, Delta Mirpur + Uttara | 9 | each hospital's official site |

Districts covered: Dhaka 65, Chattogram 18, Barishal/Bogura/Cumilla 4 each,
Narayanganj/Noakhali/Rajshahi/Rangpur/Sylhet/Tangail 3 each, Cox's Bazar/
Dinajpur/Feni/Jashore/Khulna/Mymensingh/Narsingdi 2 each, and Bhola,
Brahmanbaria, Chandpur, Faridpur, Gazipur, Kurigram, Kushtia, Magura,
Munshiganj, Naogaon, Pabna, Rangamati 1 each. Types: Diagnostic 110,
Hospital 20, Government Hospital 9.

## Doctors (439)
| Source | Doctors | Schedule? |
|---|---|---|
| Popular Diagnostic — 3–4 per branch across 24 branches (diverse specialties), via official public `/api/doctors?branches=…` + `/api/doctor/{id}` detail; source URL is the doctor's canonical page from the official sitemap | 73 | Yes — days + time for all 73 (incl. Kurigram) |
| Labaid — labaid.com.bd/en/doctors specialist list + Chattogram leading consultants (specialty = official descriptor, shortened where it ran into designation text; qualifications only where printed, i.e. Chattogram page) | 83 | No |
| Epic Health Care — epichcl.com/doctors pages 1–3 (name, department, branch) | 59 | No (only "available today" flag, not a schedule) |
| Evercare Dhaka — doctors/all, sampled every 3rd for breadth | 40 | No |
| Continental — find-doctor list, sampled every 4th; Momenuzzaman schedule from his profile page | 37 | 1 |
| Chevron — chevronlab.com/doctors, first 2 per specialty; qualifications stripped of room/serial-mobile text | 36 | No |
| BRB — brbhospital.com/doctors, first per department | 25 | No |
| Asgar Ali — homepage consultant list, first per specialty (area corrected to Gandaria from official contact page) | 25 | No |
| BIRDEM — homepage specialist list (department, qualifications where printed) | 22 | No |
| Ibn Sina — cardiology department pages for Dhanmondi Specialized/Imaging, Uttara, Badda, Mirpur, Kallyanpur, Malibagh, Doyagonj | 18 | Yes — chamber time as printed, incl. off-day quirks; confirm by phone |
| Green Life — Paediatric Medicine + Orthopedic department pages | 9 | No |
| Delta — Medicine/ENT/Orthopaedics/Surgical Oncology/Surgery/Haematology/Cardiology specialty pages (Mirpur branch) | 12 | No |

Qualifications `null` for 259 doctors where the listing checked did not state
them (mainly Continental, Epic, BRB, Asgar Ali, Labaid Dhaka list) rather than
filling from third-party sites. Specialty `null` for 2 Labaid Chattogram
consultants whose descriptor was not printed. One chamber per doctor in this
file; cross-branch chambers will appear when merged with other workers' files.

## Gaps / caveats
- **Government hospitals: facilities only, no doctors.** DMCH/BMU/NICVD/
  Suhrawardy/Kurmitola publish no usable chamber-wise doctor directory on
  their official sites (several gov.bd sites also failed direct TLS fetch from
  this VM; details verified via official pages in search/browser text).
  Mitford's doctors-profile page lists staff in Bangla with personal
  emails/mobiles and unit mapping unclear in text order — deliberately not
  copied. NITOR unit pages checked did not expose a clean doctor roster.
  Next pass: DGHS e-appointment / department-head pages, Bangla roster parsing.
- Popular branch API lists 24 branches; Kurigram appears in the doctor-branch
  list and on doctor pages but not yet in `/api/branches` — included with its
  official doctor-page address/phone. Popular doctors are a sample
  (3–4/branch of 3,506 listed); the same API can expand this massively.
- Labaid Diagnostic branch areas for outstation branches are city-level only
  (official diagnostics page lists branch names, not street addresses);
  street addresses need the labaiddiagnostics.com branch pages.
- Square satellite doctors not collected (official centre physician list found
  only on new.squarehospital.com via search; verify before use). Square
  Chattogram/other centres not verified — only the 4 satellites above.
- Medinova Mymensingh branch excluded: official contact page itself says
  "contact the main office to confirm branch details". Medinova Mirpur
  (seen on third-party listings) not on the official contact page — excluded.
- Chevron outstation branch phones on the official site are placeholder
  (+1 US number / lorem ipsum) — set `null`; main lab landline 02-41355691
  from official contact page. Chevron Specialized/Eye/IVF units exist on the
  site menu but were not verified as separate facilities — next pass.
- Thyrocare: only the central lab is a verifiable own facility; its
  "service providers" are third-party collection points, not included.
- Epic Halishahar/Dental published numbers are mobile-looking — hotline
  09610800111 used for all Epic branches instead.
- Doctors change chambers/schedules often — UI should show `lastChecked`
  and "call to confirm" with the chamber phone. App was NOT edited, per task.
