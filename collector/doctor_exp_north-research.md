# Doctor expansion — North (Rajshahi, Rangpur, Mymensingh divisions)

Checked: 2026-12-29. Output: `doctor_exp_north.json` — **154 facilities, 336 doctors**, all 20 districts covered with both facilities and doctors. Staged only; not merged into `doctors.json`, not deployed.

## Counts by district (primary district; chambers may cross districts)

| District | Facilities | Doctors |
|---|---|---|
| Rajshahi | 10 | 29 |
| Bogura | 9 | 36 |
| Pabna | 10 | 20 |
| Sirajganj | 6 | 10 |
| Natore | 9 | 16 |
| Naogaon | 8 | 15 |
| Chapainawabganj | 6 | 11 |
| Joypurhat | 6 | 6 |
| Rangpur | 11 | 28 |
| Dinajpur | 7 | 51 |
| Kurigram | 6 | 11 |
| Gaibandha | 6 | 11 |
| Nilphamari | 6 | 8 |
| Lalmonirhat | 6 | 6 |
| Panchagarh | 6 | 4 |
| Thakurgaon | 5 | 8 |
| Mymensingh | 12 | 26 |
| Jamalpur | 8 | 19 |
| Sherpur | 6 | 6 |
| Netrokona | 11 | 15 |

78 of 336 doctors have stated visiting days and/or time; the rest have blank `days`/`time` because the source stated affiliation/chamber only. 153 doctors have blank `qualifications` (mainly the Dinajpur Popular roster and Porisheba facility rosters, which publish name + specialty only) — left blank rather than invented.

## Schema

Matches existing `doctors.json` / `doctor_north.json` entry shapes, plus a `district` field on every hospital, every doctor, and every chamber. `city` is the chamber town (e.g. Enayetpur, Shahjadpur, Baraigram, Atrai, Lalpur, Debiganj, Saidpur) with `district` as the parent district. Blank string = not stated in source. Every entry carries `source` and `lastChecked: 2026-12-29`; doctors also carry `sources[]`.

## Method / rules applied

- Official sources first: DGHS Facility Registry (district hospitals in Pabna, Sirajganj, Natore, Panchagarh, Kurigram, Gaibandha, Nilphamari), Popular Diagnostic official doctor pages (Rajshahi/Bogura, with schedules), Ibn Sina Trust official pages (Rajshahi/Bogura), Rajshahi Medical College (`rmc.edu.bd`), Mymensingh Medical College (`mmc.gov.bd` department faculty pages), Jamalpur Medical College (`jpmc.gov.bd`), BM&DC college list.
- Public directories where no usable official roster exists: DoctLab (Rajshahi, Bogura, Pabna, Rangpur, Mymensingh, Dinajpur, Natore), DoctorBDinfo (Popular Dinajpur/Kurigram rosters), DoctorBangladesh.bd (Sirajganj, Naogaon, Jamalpur, Natore), Doctor Talika, HealthCareBD, Porisheba (Gaibandha, Jamalpur, Sherpur, Joypurhat facility rosters), RatingsBD (Chapainawabganj, Panchagarh, Netrokona), DoctorZone (district facility lists), Naogaon.site govt doctor list.
- No Google Maps data used. No personal mobiles: mobile-format numbers (01x…) were dropped everywhere, including DGHS facility mobiles and chamber serial numbers; only landlines and institutional hotlines (096…, 10606, 10615) kept. Verified programmatically: zero mobile-pattern phones in the file.
- Nothing invented: masked chamber names (HealthCareBD), home chambers, fees, and demo contacts were not published. Where a directory gave a workplace in one district and a chamber in another, the chamber district is recorded per chamber; doctor counted once under primary district.
- Deduped within file by normalized name + specialty, chambers merged (e.g. A.S.M Rowshon Newaz Pabna + Sirajganj; Hasinatul Ferdous Lopa Jamalpur + Sherpur; Sajedur Rahman Shakil Panchagarh chamber + Thakurgaon workplace). Spelling variants collapsed where evidence indicated one person (Shahnaj/Shahanaj Khatun, Chapainawabganj).
- Faculty/workplace listings prove affiliation, not private chamber hours — days/time left blank for those.

## Naming notes (renames verified in sources)

- Dinajpur: M Abdur Rahim Medical College Hospital renamed Dinajpur Medical College Hospital (health ministry rename, Daily Star). One entry, both names.
- Jamalpur: Sheikh Hasina Medical College Hospital renamed Jamalpur Medical College Hospital; college operates within the 250-Bedded General Hospital premises (`jpmc.gov.bd`). Both facilities listed separately as college hospital + general hospital.
- Sirajganj: Shaheed M. Monsur Ali Medical College/Hospital, also listed as Sirajganj Medical College & Hospital after rename. One entry, both names. Not to be confused with the Uttara, Dhaka institution of a similar name.
- Netrokona: medical college has no own hospital yet; clinical training at Netrokona Modern Sadar Hospital (100-bed). Both listed; college type is "Government medical college", not hospital.
- Kurigram / Gaibandha / Nilphamari: DGHS names are "250 bed District Hospital" (landlines 058161466 / 054161516; Nilphamari landline in registry appeared truncated, so phone left blank).

## Gaps / cautions

- **Thin doctor rosters**: Panchagarh (4), Joypurhat (6), Lalmonirhat (6), Sherpur (6), Nilphamari (8), Thakurgaon (8). Facility coverage is fine (5–6 each); specialist directories for these districts are sparse and several sources mask chamber names. These need a second pass (facility Facebook pages / DGHS HRM doctor postings) before claiming completeness.
- **Directory lag**: DoctLab/DoctorBDinfo/RatingsBD/Porisheba data may be stale; schedules change. Site copy should keep "call hospital to confirm" (as `doctors.json` note already does).
- **Social-page source**: Rose Medical Center, Chapainawabganj roster (8 doctors with days/time) came from the facility's Facebook reel; verify before launch.
- **Suspect times omitted**: a few Popular Rajshahi snippets showed implausible times (e.g. 3am–8am); those entries were either trimmed to the plausible stated days or dropped.
- **Small diagnostics included** where they are the main chamber venue in thin districts (e.g. Unique Pathology Sherpur, Al-Baraka Pathology Jamalpur, Dotors Pathology Gaibandha). Parent may trim if only hospitals are wanted, but their doctors would lose chambers.
- **Overlap with existing `doctor_north.json`** (Rajshahi/Bogura/Rangpur majors: RMCH, Popular, Ibn Sina, SZRMCH, TMSS, Rangpur Medical/Community/Prime): expected — merge should dedupe by name + specialty and combine chambers, as the existing `doctors.json` note describes.
- Excluded on purpose: nutritionist and homeopath listings, basic-science lecturers/curators (Naogaon govt list), doctors whose only chamber was outside these 20 districts, and any entry whose name/specialty text was not actually visible in the source.
