# Services segments — research notes (2026-12-29, Asia/Dhaka)

File: `services.json` — **59 real offers + 18 no-discount tiles**, grouped by segment.
Schema = transport schema exactly (`provider, type, title, detail, route, price,
discountPercent, validFrom, validTo, conditions, sourceUrl, imageUrl, logoDomain,
lastChecked, isReal`). `route` = destination / location / service area. `price` = BDT;
`price: 0` only for genuinely free counselling/courses; `discountPercent: null` when the
provider stated a price/package but no %. Tiles = provider worth listing (link-out) but no
verifiable current price/discount on its official website — nothing invented.

Counts: visa 3+1 · studyAbroad 2+1 · hajjUmrah 6+2 · education 13+2 · health 7+3 ·
salonBeauty 1+2 · weddingVenues 2+1 · weddingPhotography 6+1 · homeService 3+2 ·
internetISP 9+2 · mobileOperator 7+1. No exact `sourceUrl` duplicates vs existing
`collector/*.json`; repeated sourceUrls inside the file are intentional (one official
listing page carrying several packages, e.g. Shatabdi Umrah, Link3, GP).

## Added now — highlights

- **Visa (licence/decision caution on every entry):** IVAC India ৳0 visa fee + ৳1,500
  processing (from 10 Aug 2025); VFS Germany/Schengen ৳12,700 + ৳2,686 service;
  China reduced embassy fee ৳2,400 single (৳6,930 total at Banani centre), extension to
  31 Dec 2027 reported 24 Dec 2026. IVAC/VFS/China centre never decide approval.
- **Study abroad:** IDP + PFEC free counselling ৳0 (PFEC up-to-50% partner scholarship is
  eligibility-based, kept in detail, not as discountPercent). Mentors' = tile (free initial
  counselling only press-reported, not official-page confirmed).
- **Hajj/Umrah:** Shatabdi (Hajj licence 532) 5 dated departures 12 Mar 2027 ৳140,000 →
  Ramadan 5 Feb ৳182,000; Amin (Hajj 0184 / Umrah 0288) from ৳150,000 quad.
  **Hajj 2027 registration closed (24 Sep / 10 Dec 2026)** — benchmark prices
  (505,648 / 615,263 / 513,648) are in a caution tile only, never as bookable offers.
  Hajj 2028 prices not announced. Verify every agency on hajj.gov.bd.
- **Education:** 10 Minute School 50 free courses + IELTS ৳3,500 (was 5,000), IELTS Live
  ৳8,000 (was 10,000), MS Office bundle ৳2,100 (was 3,750); Ostad 4 AI live courses
  ৳3,000 (was 5,000, 40% OFF, Jan starts); Bohubrihi Digital Marketing ৳5,000 (was 8,000,
  price corroborated from Dec-2026 listings — not in fetched page text) + free counselling;
  Mentors' IELTS Regular ৳9,660 / Crash ৳6,650, **both expire 31 Dec 2026**.
- **Health %:** the real % discounts are card-linked — Evercare Visa commercial
  25%/27%/32% (৳6,300/11,000/15,000, to 30 Sep 2027), United 20% pathology + 10% imaging,
  Labaid 15% + 10% (both to 14 Jan 2027), Praava home checkup ৳5,200 (expires 31 Dec 2026).
  Evercare's own Physical Fitness Checkup ৳6,000 also added. **Overlap warning:** these
  belong to Card & MFS too — app must not double-count. Popular/Square/Thyrocare = tiles
  (official current price unverified / Facebook-only seasonal %).
- **Salon/beauty:** only Persona membership ৳5,000 → up to 8% back in points is official-site
  verifiable. Farzana Shakil's + Total Care = tiles (no published website price list;
  social packages expired/expiring). This segment is thin until salons publish prices —
  collect via merchant-submit/Facebook with permission later.
- **Wedding venues:** Proyash Hall civilian day ৳65,000 / night ৳105,000 total (50% advance).
  RAOWA = tile (prices only on enlisted caterer's site).
- **Wedding photography (new, split from venues):** low entry packages — Marvelous
  photo-only ৳5,999 (was 8,000), combo ৳10,000 (was 12,000); Bride & Boon Bogura ৳12,500;
  PhotoSnap Chattogram Basic ৳15,000 (Economy from ৳8,000); Chitraankon Barishal ৳24,000;
  premium comparison Reels & Stories Atelier from ৳50,000. **Season finding:** peak is
  Nov–Mar and studios book 2–3 months ahead; **no official low-season % discount exists**
  on sites checked — do not invent one. App copy should say: Apr–Oct/weekday = ask studio
  for off-season quote; entry packages above are the year-round low prices.
- **Home service / online platforms:** Sheba.xyz and HelloTask publish **no static website
  price list** (app/area-based estimates) → tiles with hotline/app guidance; expired
  Monsoon/11.11/HelloTask codes excluded. Added instead: Sheba 10% via Dhaka Bank cards
  (Jan-2025 announcement, no end date — flagged verify) and HomeSheba (separate platform)
  AC jet wash from ৳799 / master servicing from ৳1,499 with 7-day warranty.
- **ISP:** Link3 official tiers ৳525/20 Mbps → ৳1,275/100 Mbps incl. VAT + OTC;
  Carnival ৳499/14, ৳525/21 (Dec-2026 listings of official site, JS table — flagged);
  Dot ৳525/890/1,260 (speeds upgraded 18 Dec 2026 — flagged confirm). Amber IT = tile
  (official fetch failed; index prices ৳500+VAT not claimed).
- **Mobile:** GP ৳798/30d (marketed 100 GB w/ bonus, official base 4.5 GB — split flagged),
  ৳899 limitless up-to-15 Mbps, ৳219/7d; Banglalink 150 GB ৳898, 75 GB ৳249;
  Robi 100 GB ৳798, 15 GB+350 min ৳599 (Robi/Banglalink flagged app-confirm, JS pages).
  All conditions: confirm in official app/USSD; FB recharge sellers excluded.

## Later / excluded (with reason)

- Visa agencies with Facebook-only prices (Journey By Air, Travel Z, Tripology, ITS combo
  ৳15,975 expired Jan 2026) — official-site + licence rule.
- Umrah agencies with missing/placeholder licence (umrah.com.bd, ITS Umrah priced but
  licence unverified → tile).
- Programming Hero ৳6,500 bootcamp — enrolment closed 24 Dec 2026 → tile for next batch.
- Shikho, Ghoori, Interactive Cares, eShikhon — official price pass later.
- Popular Diagnostic old FB ৳4,515 package (price since increased), Labaid/Square package
  lists from third parties, Thyrocare FB seasonal % — verify official first.
- Salon social packages (Persona Sep–Nov, Farzana Christmas 23–30 Dec) — expired/social-only.
- Teletalk, BTCL, Starlink BD, Dot/Amber full tables, InfoLink/DFN — official tariff pass.
- Evercare Child Checkup ৳11,000 (search-index only), SI-UK/British Council study tiles.

## Suggested more fitting segments (next)

1. **Wedding services bundle** — photography (done) + bridal makeup + venue + catering/
   decorator + car rental, sold as one "বিয়ে" hub; season calendar Nov–Mar peak.
2. **Doctor / telemedicine** — Praava, DocTime, Maya, Labaid telemedicine % (card-linked).
3. **Pharmacy / lab home collection** — Thyrocare, Praava, Arogga, MedEasy % + free delivery.
4. **Driving licence / BRTA, passport (e-passport fees), NID services** — official fee tiles,
   high search demand, anti-agent value.
5. **Coaching / admission** — BCS, university admission, cadet, spoken English (Mentors'
   pattern: dated % offers work well).
6. **Fitness / gym, driving school, car rental & rent-a-car, movers/shifting** (Sheba/HelloTask
   adjacent, price-list friendly).
7. **Utility & recharge** — bKash/Nagad cashback overlaps Card & MFS; keep there, cross-link.
8. **Hotel/venue day-use + convention** overlaps Resort; cross-link, don't duplicate.

## Expiry risks to recheck first

Mentors' IELTS + Praava (31 Dec 2026) → mobile packs (weekly) → Ostad Jan batches →
Shatabdi Umrah seats/dates (Jan–Mar 2027) → United/Labaid Visa % (14 Jan 2027).
