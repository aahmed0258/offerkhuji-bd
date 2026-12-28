# Boat offers — Sunamganj/Tanguar Haor houseboats + Sundarbans cruises (2026-12-29)

Output: `boat1.json` — schema = `transport_offers.json` offer fields exactly
(`provider, type, title, detail, route, price, discountPercent, validFrom,
validTo, conditions, sourceUrl, imageUrl, logoDomain, lastChecked, isReal`),
plus top-level `operatorTiles[]` for no-discount link-out tiles and
`siteReport`. `type` = `Houseboat` | `Sundarbans Cruise`; `price` = cheapest
stated per-person price (BDT); null = page did not state it. Gentle fetch
(~1 req/sec, honest UA), robots.txt first; bot-checks/unreadable robots were
**not bypassed**. Official operator sites only (plus the Forest Department
eco-tourism portal, which carries operator listings). Aggregators/agents
excluded. App not edited, nothing pushed. Cost: ৳0.

## Result (checked 2026-12-29 01:37 +06)

**14 offers** (7 houseboat, 7 Sundarbans) + **5 no-discount operator tiles**.
0 overlap with existing `*_offers.json` sourceUrls. Expired / sold-out /
fully-booked sailings excluded (see below).

### Tanguar Haor / Sunamganj houseboats — 7 offers

| Operator (official site) | Offer | Price/person |
|---|---|---|
| Chondimongol Bojra (bojraboat.com/Property/444) | **20% off regular days, 10% Fri/Sat/holidays**, 2D/1N Sunamganj return, meals incl. | ৳4,800 (triple, was ৳6,000) |
| Bojra The Great Humayun (bojraboat.com/Property/443) | **30% off regular days, 20% holidays**, 2D/1N, 40 guests | ৳5,250 (8-share balcony, was ৳7,500); couple ৳8,400 |
| Jol Prasad / The Water Castle (jolprasad.com/accomodation) | 4 packages, stated −6% to −9%: Standard Tahirpur ৳5,000, Deluxe Sunamganj ৳6,000, Super Deluxe Dhaka non-AC ৳6,500, Luxury Dhaka AC ৳7,500 | as listed |
| Kuhelika (kuhelikaboat.com) | **10% off on weekdays**, 2D/1N ex-Anwarpur Ghat, food incl. | from ৳9,000 (economy 3-share) |

Caveats recorded in each offer's `conditions`: Bojra full-boat "20% discount"
figures are arithmetically only 10% off (1,25,000 → 1,12,500) so full-boat
rates were **not** used; Jol Prasad "starting from" prices conflict with its
own group-size table (e.g. Deluxe ৳6,000 vs ৳6,500 for 24 guests); Kuhelika
does not say whether cabin prices are before/after the weekday 10%. No haor
page stated validity dates — haor season is mainly monsoon, so winter
operation must be confirmed. Bojra pages run on a booking-platform template
(same hotline as BookMe/BD Ships) but are the fleet's own branded domain.

### Sundarbans cruise/tour boats — 7 offers

| Operator (official site) | Offer | Price/person |
|---|---|---|
| MV The Crown (mvcrowncruise.com) | **4–6 Jan 2027: 2% off** ৳21,560 (was ৳22,000); 8–10 Jan 2027 package ৳22,000, 3D/2N ex-Khulna | as listed |
| MV Alaska (mvalaskacruise.com/packages) | Signature Voyage package, no discount stated | from ৳28,500 |
| Sea Pearl Cruise 3 (seapearlcruises.com) | Package, no discount stated (offers page has none) | ৳12,000 non-AC / ৳15,000 AC |
| Sea Pearl Cruise 4 | Package, no discount stated | ৳16,000–18,000 AC |
| MV Utshob via Forest Dept portal (sundarbantourism.bforest.gov.bd/en/package/3519) | **15% discount stated**, sailings 31 Dec 2026–7 Feb 2027 | ৳13,000–16,000 |
| MV Arol Sea via Forest Dept portal (…/package/3507) | **15% discount stated**, 18–20 & 25–27 Jan sailings | ৳18,000–22,000 |

Notes: Crown/Alaska sites are JS-rendered (direct fetch = shell; prices
verified from the search index of the official pages, robots allow `/`).
Sea Pearl direct fetch hit a bot-check — not bypassed; prices from search
index of official pages. Portal listings' booking contact is Marian
Sundarban Tour & Travel; portal header price for Utshob (৳12,500) conflicts
with body rates (from ৳13,000) — body rate used, flagged. "15% discount
available up to 10 person" is the listings' own wording — how it applies
needs operator confirmation.

### Excluded as expired / sold out (real but not current)

- MV Alaska 28–30 Dec 2026 "Year End Offer 4% off" (৳24,000 vs ৳25,000) —
  sold out, booking closed.
- MV The Crown 28–30 Dec 2026, 12% off (৳22,000 vs ৳25,000) — fully booked.
- Hoimonti up-to-30% — Sep–Oct 2026 only.
- RB Tourism (agent) Sea Pearl 3 "November Special" ৳11,000/13,000 — November
  dates passed; also not operator-official.
- Forest Dept portal: MV Shar Khan-2.0 10% season-opening (25–27 Sep),
  MV Jol Safari discount rate (April), MV Explorer 2.0 Nov/Dec dates — past.
- NCC Bank × Ghuring Firing up-to-20% haor card offer — valid to 10 Sep 2026.

### No-discount operator tiles (5, in `operatorTiles[]`)

Batan Houseboat (tanguarhaor.com — robots.txt returned HTML challenge, nothing
extracted), Hoimonti (hoimontiboat.com — robots unreachable, offer expired),
The Bengal Tours MV Bhela (bengaltours.com — no price stated, quote-only),
Marian Sundarban Tour & Travel (mariansundarbantour.com/tours — quote-based,
no prices; robots Content-Signal search=yes/ai-train=no/use=reference),
Aral Sea Cruise (aralseacruise.com — robots unreachable; page prices conflict
৳15,000 vs ৳17,000).

### Aggregators/agents checked and excluded (not operator-official)

tourism.com.bd (BD Cruise — lists ~100 haor boats + Sundarbans ships at
৳5,500–8,500 ranges, no discounts), traveltangua.com / bdships.com (BookMe —
Hamsafar 20% off, Doheem, Fantasy etc. only exist there), insidebangla.com,
takeaboat.com, istytion.com, rbtourism.com (Ruposi Bangla Tourism),
sundarban.online / sundarbantraveler.com. If Iqbal later wants platform
listings, Hamsafar (20% off, from ৳5,600) is the strongest haor candidate —
but it needs a merchant/platform decision, not silent inclusion.
Guide Tours Ltd: only directory listings found (guidetoursbd.com unverified),
no current official price — no tile emitted.

## Integration notes (parent agent)

- Merge `offers` into Transport/Boat section by `type`; render
  `operatorTiles` as link-out tiles, never in offer counts.
- Dated Sundarbans offers expire fast (first sailing 31 Dec 2026; Crown
  4–6 Jan) — recheck or auto-hide after `validTo`.
- Haor offers are undated and season-dependent; consider a "confirm season"
  label in UI. Do not display Bojra full-boat or Jol Prasad starting prices
  without the conditions text.
