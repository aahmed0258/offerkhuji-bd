# Doctor round 3-A — thin districts (2026-12-29)

Output: `doctor_round3_a.json` — **96 verified doctor records**, deduped against
`doctors.json` (10,561 doctors) by normalized name + district; 0 dropped as
duplicates. No edits to `app/index.html` or `doctors.json`; nothing pushed.

| District | Before | Added here |
|---|---|---|
| Sunamganj | 3 | 16 |
| Habiganj | 12–13 | 45 |
| Moulvibazar | 39 | 21 |
| Shariatpur | 12–13 | 14 |

## DoctorBangladesh.bd — discovery only

DoctorBangladesh.bd district/hospital pages surfaced in search results and were
used only to identify that thin-district coverage exists (e.g. chambers in
Habiganj/Moulvibazar/Shariatpur). **No record, field, phone, schedule or text was
copied from DoctorBangladesh.bd** — its terms forbid bulk scrape/republish.
Every record below is verified from an independent lawful source, cited in the
record's `source`/`sources`. A grep of the output confirms zero
`doctorbangladesh` URLs.

## Independent sources used (terms checked)

- **Moon General Hospital, Habiganj — hospital's own site**
  (moongeneralhospital.com/doctors): 22 specialists with qualifications,
  designation, Friday/daily chamber days and times; hospital reception number
  01704198585 is the only phone entered for these. One listed doctor
  (Masrun Mostafa Chowdhury) already existed in Habiganj and was not re-added.
- **Habiganj Medical College — official ministry-hosted committee PDF**
  (objectstorage…/office-hmc-college/…pdf): 9 clearly legible department
  heads/faculty. OCR-garbled names in that PDF were **not** used.
- **RatingsBD** (ratings.com.bd): robots allow public content and invite
  AI assistants to read/name/link (checked in the districts round,
  2026-12-29; see `doctor-districts-research.md`). Individual doctor profiles
  and district/expertise pages for Habiganj (Central Hospital, Moon),
  Moulvibazar and Shariatpur. Appointment numbers from RatingsBD were **not**
  transcribed (cannot distinguish chamber vs personal mobile) — phone empty.
- **HealthCareBD** (healthcarebd.com): robots allow public content, no reuse
  prohibition located (checked 2026-12-29, districts round). Only unmasked
  profiles/listings used (Sunamganj specialists, Habiganj Central gynae list,
  Shariatpur gynae list, Akhlas Bhuiyan Moulvibazar). Masked chamber
  names/addresses were not guessed; where the source only says "Private
  Hospital, Sunamganj Sadar", that is what the record says.
- **DoctorTalika** (doctortalika.com): terms contain no anti-scraping/
  reproduction clause (checked 2026-12-29, districts round). Used for
  Rawshan Ara Zaman (Moulvibazar) chamber days/time; its booking hotline was
  not entered as a phone.
- **DGHS Facility Registry / HRIS** (hrm.dghs.gov.bd, ministry-hosted HRIS
  bio PDFs): Sunamganj Medical College principal; Shariatpur District
  Hospital senior/junior consultants and Naria UHC junior consultant.
  Personal addresses/phones in HRIS bios were not copied.
- **Hospital/centre/doctor own Facebook posts**: Human Specialized Hospital
  roster, Sunamganj (16 names across 9 departments — only the 4 whose
  specialty is independently corroborated were added from it, plus
  individually corroborated Sunamganj doctors); Tulip Hospital, Shariatpur
  (Monisha Roy, nephrology; hospital number 01901167301); Doctors Point
  Sreemangal and Insania/Moulvibazar Diabetic Association posts; doctors'
  own chamber flyers (Misbah Uddin, Muhammad Abdul Awal, Zahirul Hasan Khan,
  Nusrat Jahan). No personal mobiles copied.
- **News/journal**: Dhaka Tribune (Moulvibazar 250-bed gynae/anaesthesia
  team), journal articles for Sunamganj Medical College faculty
  (Rajib Paul, R. K. S. Royle).

## Sources evaluated and NOT used

Doctors24, MediGhor, Daktarachen, DoctLab, DoctorBDinfo, SasthyaSeba
(terms prohibit copying/republication — see districts research);
Bissoy, BD Doctors Directory, MyDocNest, DoctorsCanvas, Doctors Chai,
SebaMedi, bddoctor64, bestbddoctor/medic.bd (terms not verified — names
seen there were only added if an independent lawful source above verified
them); Scribd/BMA voter lists (contain NID/personal mobiles — never used);
Facebook community recommendations alone (no chamber/specialty corroboration);
vision-only roster grids where name↔specialty mapping could not be read
(Tulip Hospital 20-doctor grid, Monowara Sikder 9-doctor timetable beyond
corroborated names, remaining Human Specialized roster names).

## Caveats / blockers

- Sunamganj remains thinnest: its medical college hospital is not yet open,
  the 250-bed Sadar Hospital has many vacant consultant posts, and most
  private chambers publish only on Facebook with Bangla flyers. 16 added;
  more would need the Human Specialized roster mapping or centre-confirmed
  lists.
- Faculty records (Habiganj/Sunamganj medical colleges, MATS) are workplace
  chambers with no published sitting days/time — left empty, not invented.
  Qualifications left empty where the official source omitted them.
- RatingsBD/HealthCareBD data can be stale; users should confirm
  days/hours with the chamber. `lastChecked` is 2026-12-29 for all records.
- Bangla `aliases` are transliterations of the English name for search,
  not source-quoted spellings, except where the source itself was Bangla.
- Phones: only hospital-own public numbers (Moon General reception,
  Tulip Hospital) are present; all other `phone` fields are empty.
