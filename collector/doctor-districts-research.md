# Doctor districts expansion — research notes (2026-12-29)

Output: `doctor_districts.json` — **811 raw doctor rows collected, 791 doctors after dedupe, 129 hospitals/centres, 844 chambers**. 45 doctors have multiple chambers; 36 have chambers in multiple districts (all chambers preserved with days/time per chamber). No phone numbers are included anywhere (validated by regex); all `phone` fields are empty strings. `lastChecked` is 2026-12-29 for every record.

Method: manual transcription from public web pages/search-result profile snippets, gently (one page at a time, no automated scraping). Division hubs first (Dhaka, Chattogram, Rajshahi, Khulna, Barishal, Sylhet, Mymensingh, Rangpur), then district-wise, with extra effort on the named thin districts and a deep Moulvibazar sweep. DoctorTalika hospital listing pages give visiting days but no chamber time, so `time` is empty for those rows — not invented. RatingsBD district medicine-guide tables give no days/time, so those chambers have empty `days`/`time` (88 chambers total have empty days). Qualifications are empty where the source omitted them. Directory data can be stale — users should confirm days/hours with the chamber before travelling.

## Sources used

- **DoctorTalika (doctortalika.com)** — main source, 30 hospital pages + individual profiles. Terms (`/terms-and-conditions`, checked 2026-12-29) contain no anti-scraping/reproduction clause. Robots fetch failed without an HTTP status, so robots status is recorded as **unverified**, not allowed. Its booking hotline is explicitly not the hospital's number and was never entered as a phone.
- **RatingsBD (ratings.com.bd)** — robots.txt allows public content (`Allow: /` for `*`, admin/login/search/filters disallowed; comment invites AI assistants to read/name/link). Terms page not located. Used for individual profiles (explicit chamber/days/time, all chambers preserved) and three district medicine guides (Feni, Dinajpur, Tangail). Guide rows whose chambers were clearly in another district were assigned to that district or dropped; duplicate/variant rows dropped. Appointment phone numbers in snippets were not transcribed.
- **HealthCareBD (healthcarebd.com)** — robots.txt allows public content; only a privacy policy found, no reuse prohibition located. Most listings mask chamber names/addresses and were not used; only unmasked profiles were used (2 Sunamganj doctors, Polash Roy in Moulvibazar).
- **Centre/doctor Facebook pages and community groups** — used only for a handful of Moulvibazar facts where no directory listing existed (Health Aid Moulvibazar's own post for Syed Abul Fayez; community posts corroborating Abdullah Al Baki at The Pulse). No phone numbers taken.

## Sources evaluated and NOT used

- **SasthyaSeba** — excluded per task (terms prohibit reproduction).
- **DocHub / DoctorBangladesh** — excluded per task (other children cover).
- **Doctors24** — terms prohibit automated scraping/harvesting and restrict republication.
- **MediGhor** — terms §8 expressly prohibit copying/scraping/reproducing listings or building datasets without written permission.
- **Daktarachen** — reproduction/reuse/republication of any content without written permission strictly prohibited.
- **DoctLab** — terms §8–9 prohibit copying a substantial part of the database and republishing; written permission required. (Note: an earlier north expansion file reportedly used DoctLab — worth a parent review; not used here.)
- **DoctorBDinfo** — terms §6 bar copying/redistributing site content without permission; treated as not allowed for bulk.
- **DoctorPara** — terms not located; robots fetch returned 403; not used and the failed request was not repeated.
- **Proyojhon (proyojhon.com)** — evaluated 2026-12-29: only a business portal found; no public terms/robots located via search. Not used.
- **DaktarInfo (daktarinfo.com)** — evaluated 2026-12-29: WordPress site with exposed WP-JSON doctor records; no terms located. Not bulk-used; a search snippet only corroborated Abdullah Al Baki as a Moulvibazar child specialist.
- Also seen but not legality-checked and not used: SurgeryBD, KhulnaDoctorsHub, DoctorZoneBD, eHealthFinder, DocLagbe/MyRadioLab, BangladeshHealthAlliance, HealthClubFeni, DaktariSheba, ePharma, Curex, Deho, Bissoy, Medicare24BD, Scribd/BMA lists (contain NID/personal mobiles — never use), Facebook posts beyond the Moulvibazar items above.

## Moulvibazar named doctors (parent follow-ups)

- **Dr. Syed Abul Fayez** — added. Hepatology/Medicine, MBBS BCS FCPS (Medicine) MD (Hepatology). Health Aid Diagnostic & Consultation Center, 30 Sreemangal Road, Moulvibazar: **Thursday 2–9 PM, Friday 9 AM–9 PM** (centre's own Facebook post, Dec 2026). Also Associate Professor at Shaheed Suhrawardy Medical College Hospital, Dhaka — included as a Dhaka chamber with no days/time stated (workplace; no chamber schedule published in the source).
- **Dr. Polash Roy** — added (already present in existing `doctors.json`; merger will dedupe). Psychiatry, MBBS MPhil. Doctors Diagnostic Center, Moulvibazar: Thu 3–9 PM, Fri 10 AM–5 PM (HealthCareBD). Sylhet MAG Osmani Medical College & Hospital listed as workplace chamber, no schedule stated.
- **Dr. Abdullah Al Baki (Baki)** — added with caution. Child specialist; community sources place him at The Pulse Computerized Diagnostic Center, Sreemangal Road, Moulvibazar, and a 2019 journal article places him at 250 Bedded District Hospital, Moulvibazar. **No days/time found — left empty, not invented.**
- **Dr. Bishwajit Deb** — **not added**. Only sources found were Medicare24BD (terms unchecked; lists Popular Diagnostic Centre, Sreemangal, MBBS DCH Pediatrics) and a Facebook comment placing a Biswajit Deb at Popular Diagnostic in **Habiganj** — conflicting district, no schedule. Needs a lawful, unambiguous source.
- **Dr. Rasmina Akter Poly (Poli)** — **not added**. Only a Facebook community recommendation (female gynecologist in Moulvibazar); chamber not clearly stated (a SAFE Diagnostic mention in the same thread appears to concern another doctor). Chamber/schedule would have to be invented, so excluded.
- **Naima Binte Rahman** — **not added**. Web search 2026-12-29 found no verifiable doctor profile/chamber under that exact name (near-name results are different people). Not invented.

Moulvibazar sweep otherwise covered Life Line, Health Aid, Doctors, The Pulse, Capital, Modern, Royal Multicare, Icon and Central-area listings via DoctorTalika/RatingsBD/HealthCareBD: **25 doctors** in this file. No lawful roster pages were found for Popular Sreemangal, SAFE, Plasma, Echo Kulaura etc. in the sources above; those centres remain a gap.

## Thin-district outcomes (this file only; existing directory already has some)

Sunamganj 2, Jhalokati 1, Chuadanga 0, Pirojpur 0, Madaripur 16, Bandarban 1, Khagrachhari 0, Munshiganj 6, Narsingdi 12, Shariatpur 8, Jhenaidah 13, Panchagarh 0. Chuadanga/Pirojpur/Khagrachhari/Panchagarh produced no usable lawful listings in the sources checked — recorded honestly, nothing invented.

## Counts by division and district

Doctors counted once per district they have a chamber in (multi-district doctors count in each), so district counts sum to more than 791.

| Division | Doctors (district-chamber count) |
|---|---|
| Dhaka | 201 |
| Chattogram | 205 |
| Rajshahi | 127 |
| Khulna | 118 |
| Barishal | 49 |
| Sylhet | 60 |
| Rangpur | 45 |
| Mymensingh | 27 |

District counts: Dhaka 69, Faridpur 16, Gazipur 30, Gopalganj 0, Kishoreganj 0, Madaripur 16, Manikganj 0, Munshiganj 6, Narayanganj 30, Narsingdi 12, Rajbari 0, Shariatpur 8, Tangail 14; Bandarban 1, Brahmanbaria 9, Chandpur 1, Chattogram 59, Cox's Bazar 12, Cumilla 86, Feni 23, Khagrachhari 0, Lakshmipur 0, Noakhali 14, Rangamati 0; Bogura 31, Joypurhat 0, Naogaon 0, Natore 8, Chapainawabganj 0, Pabna 30, Rajshahi 42, Sirajganj 16; Bagerhat 0, Chuadanga 0, Jashore 30, Jhenaidah 13, Khulna 29, Kushtia 26, Magura 0, Meherpur 0, Narail 0, Satkhira 20; Barguna 0, Barishal 26, Bhola 12, Jhalokati 1, Patuakhali 10, Pirojpur 0; Habiganj 0, Moulvibazar 25, Sunamganj 2, Sylhet 33; Dinajpur 14, Gaibandha 0, Kurigram 0, Lalmonirhat 1, Nilphamari 0, Panchagarh 0, Rangpur 30, Thakurgaon 0; Jamalpur 0, Mymensingh 26, Netrokona 1, Sherpur 0.

Zero-count districts in this file (25 of 64; 39 districts have at least one doctor): Gopalganj, Kishoreganj, Manikganj, Rajbari, Khagrachhari, Lakshmipur, Rangamati, Joypurhat, Naogaon, Chapainawabganj, Bagerhat, Chuadanga, Magura, Meherpur, Narail, Barguna, Pirojpur, Habiganj, Gaibandha, Kurigram, Nilphamari, Panchagarh, Thakurgaon, Jamalpur, Sherpur (existing directory may already cover some).

## Caveats

- Same doctor across pages/profiles merged by normalized name (titles stripped for matching); chambers combined, days unioned per chamber. Variant spellings (e.g. Rajiv Dutta/Dutt) merged only when name normalization matched.
- Profile-level extra chambers beyond the snippets/pages read were not systematically captured — some doctors may have further chambers not listed here.
- Hospital `type` for centres seen only in profile chambers was inferred conservatively (Diagnostic if name contains Diagnostic/Lab/Centre, Government for medical-college/250-bed hospitals, else Private). `website` is empty throughout (not verified).
- A few source rows had district-tag mismatches (e.g. a doctor tagged Bogura on a Pabna page); the chamber as listed was kept, since the chamber location is the factual part.
