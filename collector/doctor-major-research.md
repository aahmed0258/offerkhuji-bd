# Doctor major-hospital expansion (child B) — research notes

Checked: 2026-12-29 (Asia/Dhaka). Output: `doctor_major.json` — **19 hospitals/facilities, 972 doctors, 1,003 chambers** (29 doctors with multiple chambers preserved, incl. multi-district). Method: official hospital directories only (plus individually verified named doctors), gentle sequential fetching (~1 req/s), robots checked per source, no login/CAPTCHA/API bypass, factual fields only with source links, schedules/qualifications `null` where the source does not state them, all personal-mobile-format numbers (`01[3-9]…`, incl. Bangla-digit forms) stripped — validated zero remain. Hospital hotlines / 096xx public numbers kept.

## Counts

Chambers by division: Dhaka 631 · Chattogram 340 · Sylhet 32.
Chambers by district: Dhaka 631 · Chattogram 294 · Cox's Bazar 46 · Sylhet 26 · Moulvibazar 6.
680 doctors have qualifications; 134 chambers have days; 71 have time (CSCR Bangla schedule text is stored in `days`). Name-match overlap with existing 1,431 doctors: ~176; ~796 names not in existing data (parent merge must still dedupe same-person spelling variants and same-name different-person cases).

By hospital (chambers): Continental Hospital PLC, Gulshan 146 · Bangladesh Specialized Hospital PLC, Shyamoli 134 · Square Hospitals Ltd, Panthapath 122 · Evercare Dhaka, Bashundhara 121 · Evercare Chattogram, Oxygen-Kuwaish 100 · Max Hospital, Mehedibag Chattogram 68 (with weekday+time from official "today's doctors") · Samorita, Panthapath 67 · CSCR, Panchlaish Chattogram 66 (Bangla names/qualifications/schedules as published) · Apollo Imperial, Khulshi Chattogram 60 · Fouad Al-Khateeb, Cox's Bazar 46 · LABAID Specialized, Dhanmondi 25 · Queen's Hospital, Subidbazar Sylhet 25 · LABAID Cardiac, Dhanmondi 15 · Moulvibazar facilities 6 · Advance Hospital Banshree 1 · Unique Diagnostic Sylhet 1.

Zone coverage — Dhaka: Bashundhara (Evercare), Gulshan (Continental), Panthapath (Square, Samorita), Shyamoli/Mirpur Road (BSH), Dhanmondi (LABAID ×2), Banasree/Rampura (Advance). Chattogram: Oxygen-Kuwaish (Evercare), Khulshi (Apollo Imperial), Panchlaish/O.R. Nizam (CSCR), Mehedibag (Max). Sylhet: Subidbazar (Queen's), Rikabibazar (Unique). Plus Cox's Bazar and Moulvibazar/Sreemangal.

## Blockers (lawful-collection limits)

- **DoctorBangladesh.bd**: robots allows `/` (except `/api/ /admin/ /dashboard/`; content signals search=yes, ai-input=yes, ai-train=no), BUT its Terms (updated 24 May 2026) state scraping the directory wholesale is not permitted and republishing the directory or any substantial extract needs written permission. Therefore the planned 1,000+ bulk harvest from its sitemap/listings was **not** done. Only individually named doctors were verified with attribution, preferring non-DoctorBangladesh sources.
- **SasthyaSeba**: not bulk-collected per instructions (terms prohibit reproduce/display/distribute for public/commercial use). Not used as a source for any record here.
- Bot/CAPTCHA/verification-walled official sites were not bypassed (e.g. Japan Bangladesh Friendship Hospital, National Heart Foundation, Al Haramain Sylhet, Farazy, Oasis Sylhet, Holy Family HTTP 406). Several candidate domains were dead, wrong, or hijacked/spam (e.g. nationalhospitalctg.com, Eastern Medical College Cumilla faculty page, ibmchr.com returning a Mirpur page) — excluded rather than guessed.
- Rajshahi/Khulna/Barishal/Rangpur/Mymensingh/Bogura/Cumilla/Narayanganj/Gazipur/Feni hubs: no clean, lawful, parseable official doctor directory was confirmed in this pass; third-party directories there were not bulk-copied. This batch therefore covers Dhaka/Chattogram/Sylhet divisions deeply; other divisions remain for a follow-up official-source pass (existing data already covers them partially).

## Named doctors

- **Dr Ragib Ahsan** — added. Medicine/Diabetes, MBBS, BCS (Health), FCPS (Medicine, Final), CCD (BIRDEM); Advance Hospital Ltd. (Banshree), House-1 Block-F Main Road, Banshree, Rampura, Dhaka; Sat & Tue 9–10pm, Wed & Fri 7–9pm. Verified on DoctorPara profile (robots allows public doctor pages; no terms prohibiting a single factual record found) and corroborated by DaktarAchen. Displayed appointment number was mobile-format → excluded; no verified non-mobile hospital number found (official site unreachable), so phone is `null`. SasthyaSeba platform number not used.
- **Dr Polash Roy** — added with both chambers. Psychiatry, MBBS, MPhil (Psychiatry). Unique Diagnostic Center, Rikabibazar, Sylhet 5–9pm closed Tue/Fri; Doctors Diagnostic Center, 30 Srimangal Road, Moulvibazar Thu 3–9pm, Fri 10am–5pm. Kulaura Echo Thursday chamber **not verified** in any source found — not added.
- **Dr Bishwajit Deb** — added, Pediatrics, MBBS DCH, chambers at 250-bed Moulvibazar hospital, Pulse Diagnostic Moulvibazar, and Popular Diagnostic Centre Sreemangal (all chamber locations source-verified). Iqbal-supplied schedule (Pulse daily 4–8pm except Fri; Popular Sreemangal Fri) could **not** be verified in a public source, so days/time are `null` rather than presented as verified — parent may add Iqbal-attributed schedule if desired.
- **Dr Abdullah Al Baki** — added, Pediatrics/child specialist, 250-bed Moulvibazar hospital + Pulse Diagnostic Moulvibazar (per parent confirmation; hospital affiliation also in published journal record). Qualifications and schedule not reliably verified → `null`. Pearls Diagnostic chamber not firmly verified → not added. Distinct from Dhaka's Shah Abdullah Al Baki.
- **Dr Rasmina Akter Poly ("Poli")** — gynecology, Moulvibazar: only weak community mentions found; no reliable chamber/qualifications/schedule. **Not added** to JSON (would require inventing data); needs a verifiable source.

## Caveats

Doctors change chambers/schedules — confirm by phone before visiting. Apollo Imperial qualifications are extracted from its official prose department pages; CSCR records keep the hospital's published Bangla names/schedules. LABAID list is page 1 of its official directory only (branch assignment beyond that was not unambiguous). Continental list publishes no qualifications (null). Max schedules are the weekday pattern shown on its homepage on check date.
