# Doctor expansion worker D — Sylhet + Dhaka divisions (excl. Dhaka metro)

Date checked: 2026-12-29. Output: `doctor_exp_east.json` — **67 facilities, 270 doctors**, all 16 districts covered.
Schema follows existing regional files (`hospitals[]`, `doctors[]` with `chambers[]`), plus a `district` field on every hospital and every chamber. `lastChecked: 2026-12-29` on every record; `source` URL on every record.

## Counts per district (facilities / doctors by first chamber)

| District | Facilities | Doctors |
|---|---|---|
| Sylhet | 11 | 91 |
| Moulvibazar | 4 | 3 |
| Habiganj | 3 | 4 |
| Sunamganj | 2 | 1 |
| Gazipur | 7 | 28 |
| Narayanganj | 5 | 36 |
| Tangail | 3 | 18 |
| Kishoreganj | 3 | 36 |
| Manikganj | 3 | 9 |
| Munshiganj | 4 | 4 |
| Narsingdi | 5 | 4 |
| Faridpur | 3 | 19 |
| Gopalganj | 3 | 5 |
| Madaripur | 4 | 3 |
| Rajbari | 3 | 5 |
| Shariatpur | 4 | 4 |
| **Total** | **67** | **270** |

Targets met: 50+ facilities, 150+ doctors, every district has at least one facility (and at least one doctor).

## Method / rules applied

- Official sources first: hospital/medical-college websites (Mount Adora, Al Haramain, North East MC academic council, Popular Diagnostic branch profiles, Jahurul Islam MC department pages, Care Specialized Kishoreganj, Spandan Faridpur, Tairunnessa MC faculty, Monno MC, US-Bangla MC, Life Line Moulvibazar) and the DGHS Facility Registry / DGHS district-hospital list for government sadar/medical-college facilities.
- Public directories used only where no official doctor list exists (doctorbangladesh.bd, doctorbdinfo.com, healthcarebd.com, ratings.com.bd, doctordirectory.bd, sylhetdirectory.com, bddoctorsdirectory.com, healtha.io). These entries are name + specialty (+ qualifications/days only where the directory stated them) and are the weakest records in the file — re-verify before treating as confirmed chambers.
- Rejected sources: porisheba.org (demo/fabricated-looking data), Facebook community recommendations, any Google Maps/place_id scraping. No Maps data was scraped; place_id strings appearing in search snippets were not copied.
- **No personal mobiles.** Appointment mobiles printed on official pages (Mount Adora, Care Kishoreganj, Spandan, Monno, Medinova) and DGHS "facility mobile" numbers were omitted. Only hospital hotlines (096…/10607) and landlines are recorded. Validated: zero phone fields match the personal-mobile pattern `01[3-9]xxxxxxxx`.
- Days/time recorded only where the source stated them; faculty/department-head lists have blank days/time. Nothing invented — unknown qualifications/areas/phones left empty.
- Doctors deduped by name + specialty; multi-chamber doctors combined (Ajoy Kumar Dutta and Soumitra Roy: Mount Adora + Al Haramain; Shaha Paran: Jahurul Islam + Care Kishoreganj; Md. Ashraf Uddin: Popular Gazipur + Kumudini Mirzapur; Md. Sirajur Rahman (Sarwar): Mount Adora + Chander Hasi Habiganj Friday chamber).
- Renamed institutions recorded under current names with former name noted in `type`: Faridpur Medical College Hospital, Tangail Medical College Hospital, Gopalganj Medical College Hospital (ex-Sheikh Sayera Khatun), Manikganj Medical College (ex-Colonel Maleque).

## Gaps and caveats

- **Sunamganj is thinnest** (2 facilities, 1 doctor). Sunamganj Medical College is included as a facility, but a Dec 2026 news report said its 500-bed hospital had not yet opened (interns training at the sadar hospital) — flagged in the facility `type`; do not present it as a fully operating hospital. No reliable private doctor list found for Sunamganj; the single ENT entry is directory-sourced.
- **Moulvibazar, Habiganj, Madaripur, Munshiganj, Narsingdi, Shariatpur, Gopalganj** have only 3–5 doctors each, mostly directory-sourced. Their government sadar/medical-college facilities are listed but publish no usable doctor roster online.
- **Rajbari** doctors are all directory-sourced (Rajbari Medical Center visiting specialists); no official list exists.
- **Kumudini Hospital (Mirzapur)** doctor names come from a secondary summary (shifamate.com) because the official Find-a-Doctor page's text extraction stripped names; qualifications left blank rather than risk mispairing.
- **Mount Adora** branch (Akhalia vs Nayasarak) is not specified per doctor on the official page; chambers default to Akhalia (main listing). Both branches are listed as facilities.
- Popular Diagnostic Tangail/Gazipur profiles contain apparent time typos (e.g. "8:30 am" evening end); recorded conservatively as ranges, Friday anomalies omitted where unclear.
- Same-name doctors in different districts/specialties kept separate (e.g. Nasir Uddin Ahmed — Pathology, Faridpur vs Medicine, Shariatpur; Ariful Islam — Orthopaedics, Kishoreganj vs Medicine, Munshiganj). They are most likely different people; merge step should not collapse them on name alone.
- Some directory-sourced records cite the directory root/listing page rather than a deep profile URL where the exact profile URL was not captured; treat those sources as pointers, not proof.
- Overlap with existing `doctor_sylhet.json` (Sylhet/Moulvibazar/Habiganj facilities) is expected; the existing merge dedupes hospitals by name+city and doctors by name+specialty. Note this file uses slightly fuller facility names in places (e.g. "Mount Adora Hospital (Akhalia)"), so name+city dedupe may leave near-duplicates to reconcile at merge time.
- `collect_doctors.py` was **not** edited (task: write only these two files), so the new file is not yet wired into the merge that produces `doctors.json`.

## Validation done

- JSON parses; 67 hospitals / 270 doctors; 16/16 districts present.
- No duplicate doctor name+specialty; every chamber hospital exists in the facilities list.
- No personal-mobile-pattern phone numbers anywhere in the file.
