# Doctor Round 3 — Child B research (2026-12-29)

Output: `collector/doctor_round3_b.json` — **159 verified new records** (array).
Target was 80–200. No app/`doctors.json` edits, no push.

## Method / rules followed
- DoctorBangladesh.bd: **discovery only, zero data copied** (its terms forbid bulk
  scrape/republish). No record below cites it. Other restrictive directories
  (SasthyaSeba, Doctors24, MediGhor, Daktarachen, DoctLab, DoctorBDinfo) also not used.
- Every record manually transcribed from an independent official source cited in
  `source`/`sources`. Factual fields only (name, specialty/department, designation,
  workplace). **No personal mobile numbers or personal emails anywhere** — official
  rosters publish them; they were deliberately omitted. Only office/hospital
  landlines are in chamber `phone`.
- Qualifications/days/time left empty where the official source does not state them.
  No invented schedules. Bangla alias: transcribed from the official page for
  govt rosters; transliterated search alias for English-only faculty pages.
- Dedupe: strict normalized-name match (titles/punctuation stripped, Latin aliases
  included) against all 10,561 doctors in `collector/doctors.json`, plus internal
  dedupe. 289 candidates → 130 dropped as already present → **159 new**.
  Strict name dedupe also drops some likely *different* people who share a common
  name with an existing doctor elsewhere (e.g. Joypurhat Civil Surgeon
  Dr. Md. Al Mamun; Meherpur/Panchagarh Dr. Md. Abul Kashem; Jannatul Ferdous in
  two districts). Parent merge may re-add those with district disambiguation if desired.

## Counts (new records)
| District | New | Main sources |
|---|---|---|
| Joypurhat (was 6) | 28 | 250-bedded General Hospital officers roster (17), Akkelpur UHC roster (11) |
| Meherpur (was 9) | 20 | 250-bedded General Hospital roster (10), Gangni UHC roster (8), Civil Surgeon office (2) |
| Panchagarh (was 12) | 11 | Tetulia UHC (4), Boda UHC (3), Adhunik Sadar Hospital (2), Atwari UHC (2) |
| Mymensingh | 60 | Mymensingh Medical College faculty page (Professor/Associate Professor, clinical + dept heads) |
| Naogaon | 19 | Naogaon Medical College faculty page (Assistant Professor and above) |
| Dhaka | 21 | BIRDEM (5), BMRC executive committee (7), NIPSOM (6), icddr,b (3) |
| **Total** | **159** | |

Thin-district subtotal: **59**. Faculty/research subtotal: **100**.
BIRDEM/BMRC/NIPSOM/icddr,b senior names were mostly already in the directory
(e.g. only 5 of 30 BIRDEM consultants were new) — dedupe did its job.

## Sources (all checked 2026-12-29)
Thin districts (gov.bd officer rosters):
- https://hospital.joypurhat.gov.bd/pages/officers
- https://cs.joypurhat.gov.bd/pages/officers (Civil Surgeon dropped as name-duplicate)
- https://health.akkelpur.joypurhat.gov.bd/pages/officers
- https://hospital.meherpur.gov.bd/pages/officers
- https://cs.meherpur.gov.bd/pages/officers
- https://health.gangni.meherpur.gov.bd/pages/officers/ (page: updated 2026-12-21)
- https://hospital.panchagarh.gov.bd/pages/officers
- https://health.tetulia.panchagarh.gov.bd/pages/officers (updated 2026-11-03)
- https://health.boda.panchagarh.gov.bd/pages/officers (updated 2026-11-17)
- https://hfwc.atwari.panchagarh.gov.bd/pages/officers

Faculty / research:
- https://www.mmc.gov.bd/Administration/FacultyMembers (Mymensingh Medical College)
- https://naogaonmc.gov.bd/faculty-members/ (Naogaon Medical College)
- https://birdembd.org/ (BIRDEM "Meet Our Doctors"; academy: https://www.birdembd.org/birdem-academy)
- https://bmrcbd.org/committee_popup/executive_committee.php (BMRC)
- NIPSOM: no clean current official faculty roster exists; 6 records individually
  sourced from journal affiliation lines (JOPSOM / SWMC journal PDFs, URLs in records).
- icddr,b: https://www.icddrb.org/people/ profile + official news/press pages (URLs in records).

## Terms / robots checks (2026-12-29, search-based)
- `*.gov.bd` district/hospital portals: public official rosters; no anti-scraping
  terms located. Manual one-page transcription, factual fields, attribution by URL.
- mmc.gov.bd: copyright + Privacy/Terms links in footer; no anti-reproduction
  clause located in search snippets. Robots status unverified via search.
- naogaonmc.gov.bd: no robots/terms prohibition located; robots unverified.
- birdembd.org: no reuse prohibition located (a third-party index said robots
  allow major crawlers — not the site's own terms). Factual list fields + attribution.
- bmrcbd.org: no prohibition located; robots unverified. Public committee listing.
- NIPSOM: no official roster/terms page located — limited individually sourced records.
- icddr,b: related icddr,b terms restrict republishing/reproducing material and
  commercial exploitation without consent → **no bulk harvest, no copied prose**;
  only 3 factual leadership/scientist name+designation records with attribution.
  Parent may drop these 3 for a stricter reading without affecting coverage.

## Blockers / caveats
- Thin-district hospitals publish rosters, not chamber schedules: days/time and
  qualifications are mostly unpublished officially, so those fields are empty.
  Private diagnostic-centre listings that do show schedules are third-party
  directories with restrictive/unknown terms and personal mobiles — not used.
- Govt rosters can lag transfers (e.g. Meherpur superintendent differs in a
  June 2026 local-news item vs the official roster crawled 2026-11-10; official
  roster trusted). Users should confirm chamber/day before travelling.
- Same doctor at two facilities (e.g. Dr. Md. Abul Kashem, Meherpur General +
  Gangni UHC) kept as one record/one chamber; second workplace noted here for merge.
- Panchagarh Debiganj roster was ambiguous/mixed with non-doctor staff — skipped.
  Joypurhat Panchbibi/Kalai/Khetlal and Meherpur Mujibnagar rosters exist but
  were not needed to reach target; good next-round depth.
- MMC/Naogaon pages contain duplicate/mismatched entries; ambiguous ones skipped.
  One BIRDEM consultant listed by first name only ("Prof. Samiron") was excluded.
- Validation: JSON parses as array of 159; schema keys exact; `lastChecked`
  2026-12-29 on all; Bangla alias on all; regex scan finds zero personal-mobile
  patterns (Latin or Bangla digits); zero DoctorBangladesh source URLs.
