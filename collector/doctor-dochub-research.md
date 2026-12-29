# DocHub.bd doctor collection — research notes (2026-12-29)

## Result

- **9,567 doctors**, **10,308 chambers**, **1,502 hospitals/facilities** in `doctor_dochub.json` (schema: hospitals[] + doctors[] as specified; extra `sources[]` when a doctor had multiple DocHub listings, `experience` for registered profiles).
- Raw intake: 10,771 directory cards (449 listing pages × ~24) + 180 registered profiles = 10,951. Dropped 152 with no chamber/virtual chamber. Merged 1,232 duplicate listings into multi-chamber records (same normalized name + qualifications/specialty overlap guard; distinct same-name doctors kept separate). Final 9,567 doctors; 663 multi-chamber, 78 multi-district — ALL chambers preserved per doctor with per-chamber days/time, so name search shows every chamber.
- Name-overlap vs existing 1,431 doctors: ~794 names already present; ~8,773 potentially new names (parent merge must still dedupe by name+specialty+chamber).
- 116 virtual (online) chambers from registered profiles. 556 chambers (5.4%) have blank district where DocHub address gave no district/area signal and hospital-name vote was inconclusive — kept honest blank, still searchable by name/hospital; do not guess-fill.
- Personal mobiles stripped everywhere (regex `01[3-9]…`, incl. +880 forms): post-build digits-only scan = **0 mobile-pattern hits**. Only non-mobile facility numbers kept (32 hospital-page phones; chamber phone mostly blank as DocHub cards don't publish it). No BMDC reg numbers, fees, bios, photos copied — factual fields only (name, specialty, qualifications, chamber, days/time) + per-record DocHub source URL attribution.

## Method & lawfulness

- robots.txt (fetched 2026-12-29): `Allow: /`; disallows only /auth/, /dashboard, /appointments, /patients/, /doctors/profile/, /doctors/prescription/, settings/users/subscriptions/organizations/services, drug/admin paths etc. Public `/directory-doctors`, `/<specialty>/dr/<slug>`, `/doctors/<slug>`, `/hospitals/<slug>` are allowed; none of the disallowed paths were touched.
- Terms for Patient + Terms for Doctor (effective 06 May 2026, CoralTech Solutions) read in full: **no scraping/crawling/reproduction/data-mining clause**. Responsible-use clause only bars disrupting availability, bypassing payment rules, or accessing another person's account — none done. No login, no API, no bypass; public HTML only.
- Gentle crawl: sequential, honest UA `OfferKhujiBD-Research/1.0 (public doctor directory aggregation; respectful crawl; source-attributed)`, request starts ≥1.05s apart (effective ~1 per 1.5s with latency), 780 requests total (449 directory listing pages + 180 registered profiles + 148 hospital pages + 3 terms/privacy), 0 failures, no 403/429. Listing pages used instead of ~10.7k individual directory profiles (same card data) to minimize load.
- District inference: district name in chamber address (last occurrence wins, e.g. Dhaka-Rajbari Road, Kushtia → Kushtia), else hospital name, else area/town→district map (Mirpur/Dhanmondi→Dhaka, Maijdee→Noakhali, Chunarughat→Habiganj, Sreemangal→Moulvibazar, Tongi→Gazipur, Hathazari/Patiya→Chattogram, Chakaria/Teknaf→Cox's Bazar, Ishwardi→Pabna, Saidpur→Nilphamari, Kalapara→Patuakhali, Charfasson→Bhola, Bhairab→Kishoreganj, Madhupur→Tangail, Benapole→Jashore, Mongla→Bagerhat, etc. + Bangla district names), else hospital-name majority vote (≥2 known, ≥70%) + a few web-verified hospital locations (Trishna Clinic=Khulna, Queens Hospital=Jashore, DKMC=Narayanganj, Sono=Kushtia). Aliases normalized (Chittagong→Chattogram, Comilla→Cumilla, Jessore→Jashore, Barisal→Barishal, Bogra→Bogura).
- Caveat: DocHub directory listings are **unclaimed/supplied informational profiles awaiting doctor verification** (their own wording); some addresses are placeholder (`**Hospital Name**`), hours free-text ('Call for appointment'), a few specialty badges mismatch qualifications. Treat as leads to cross-check in merge, not verified truth. Registered profiles (180) are doctor-managed and richer (multi-chamber schedules, online availability, experience).

## Named checks

- **Dr Tanvir Islam** — included: https://dochub.bd/doctors/dr-tanvir-islam, Diabetology/Medicine, MBBS + PG Diploma Forensic + BCS(Health) + CCD (BIRDEM), experience 6+ years, **virtual chamber only** (Sat–Fri 12:00 AM–11:55 PM online), no physical chamber/phone invented.
- **Abdullah Al Baki** (child specialist, 250-bed Moulvibazar + Pulse) — **NOT in DocHub** (full-text search of all 780 fetched pages: no match; Pulse/Moulvibazar chamber absent). Not added here to avoid false DocHub attribution — needs another source/child.
- **Dr Nayema/Naima Binte Rahman** (PRF) — **NOT in DocHub** either (only unrelated Naima/Nayema doctors). Same handling: add from PRF source, not this file.

## Dhaka + Chattogram zone sweep (doctors per zone, chamber text match)

- Dhaka district total 3,608 doctors. Zones: Mirpur 671, Dhanmondi 600, Uttara 270, Shyamoli 221, Motijheel 199, Kakrail 145, Jatrabari 143, Savar 114, Badda 108, Mohammadpur 97, Shantinagar 97, Naya Paltan 96, Panthapath 91, Kallyanpur 87, Mugda 83, Pallabi 72, Green Road 68, Wari 66, Malibagh 59, Keraniganj 59, Demra 36, Bashundhara 30, Gulshan 22, Farmgate 13, Tejgaon 10, Elephant Road 10, Mohakhali 9, Rampura 8, Banani 8, Airport 8, Khilgaon 6, Lalmatia 6, Sutrapur 4, Baridhara 3, Banasree 3, Aftabnagar 2, Cantonment 1.
- Chattogram district total 1,115 doctors. Zones: Panchlaish 578, Katalganj 252, O.R. Nizam 144, Agrabad 116, Mehedibag 47, Banshkhali 28, Jamal Khan 19, GEC 4, Halishahar 3, Nasirabad 2, Patiya 2, Satkania 1, Chawkbazar 1, Boalkhali 1, Bakalia 1. (Many Chattogram chambers give only hospital name/Panchlaish-Katalganj-O.R. Nizam cluster — Parkview, Popular, Apollo Imperial, Islami Bank Agrabad, National Hospital.)

## Counts by division / district (doctors with ≥1 chamber in district; multi-district doctors count in each)

### Barishal division — 577 district-attributions
Barishal 338, Bhola 98, Patuakhali 51, Barguna 43, Pirojpur 34, Jhalokati 13

### Chattogram division — 2,016 district-attributions
Chattogram 1115, Noakhali 189, Feni 149, Cumilla 138, Brahmanbaria 109, Chandpur 94, Lakshmipur 57, Cox's Bazar 53, Bandarban 47, Khagrachhari 40, Rangamati 25

### Dhaka division — 4,389 district-attributions
Dhaka 3608, Narayanganj 239, Faridpur 110, Gazipur 97, Kishoreganj 86, Manikganj 71, Narsingdi 53, Tangail 48, Gopalganj 39, Rajbari 22, Madaripur 12, Munshiganj 4, Shariatpur 0

### Khulna division — 605 district-attributions
Khulna 221, Jashore 91, Bagerhat 70, Kushtia 67, Satkhira 55, Jhenaidah 39, Narail 27, Chuadanga 19, Magura 16, Meherpur 0

### Mymensingh division — 252 district-attributions
Mymensingh 124, Netrokona 86, Jamalpur 30, Sherpur 12

### Rajshahi division — 837 district-attributions
Rajshahi 374, Bogura 231, Sirajganj 72, Naogaon 59, Natore 41, Chapainawabganj 37, Pabna 23, Joypurhat 0

### Rangpur division — 262 district-attributions
Kurigram 75, Dinajpur 42, Gaibandha 33, Rangpur 31, Nilphamari 25, Lalmonirhat 24, Thakurgaon 24, Panchagarh 8

### Sylhet division — 148 district-attributions
Sylhet 142, Habiganj 3, Moulvibazar 3, Sunamganj 0

## Blockers / thin spots

- DocHub directory is genuinely thin/absent for: Sunamganj 0 (only 'Sylhet-Sunamganj Road' Sylhet chambers), Shariatpur 0, Moulvibazar 3, Habiganj 3, Munshiganj 4, Panchagarh 8, Madaripur 12, Jhalokati 13, Chuadanga 19, Jhenaidah 39, Bandarban 47, Khagrachhari 40. These need other sources (other children) — DocHub cannot fill them.
- No blocker encountered: no rate-limit/block/CAPTCHA at this pace. Re-crawl refresh should reuse same pace; directory page count may grow (449 pages at collection).
- Files written ONLY: `collector/doctor_dochub.json` + this md, in both offerkhuji-repo and discount-locator. App/collect_doctors not touched, nothing pushed.
