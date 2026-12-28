# Tourism offers BD — OTAs + tour operators (2026-12-29)

Output: `tourism.json` — schema = `transport_offers.json` offer fields exactly
(`provider, type, title, detail, route, price, discountPercent, validFrom,
validTo, conditions, sourceUrl, imageUrl, logoDomain, lastChecked, isReal`),
plus top-level `operatorTiles[]` (no-discount link-out tiles) and
`siteReport`. `type` = `Hotel` | `Tour Package` | `OTA Promo` | `OTA`;
`price` = stated BDT per person unless `conditions` says otherwise;
`price=null` + USD in `detail` for USD-priced inbound operators (no FX
conversion invented); `discountPercent=null` = page stated a special
rate/package with no %. Official operator/OTA pages only, link-out only,
no invented discounts/dates. App not edited, nothing pushed. Cost: ৳0.

## Result (checked 2026-12-29 ~01:45 +06)

**36 offers + 2 no-discount operator tiles.** 5 offers carry a stated
discount % (all GoZayaan hotel/tour), 23 carry a stated BDT price,
3 are USD-priced (price=null), the rest are stated special-rate/coupon
promos with no % on the operator's own page.
**0 exact `sourceUrl` duplicates** against all existing
`collector/*.json` (checked programmatically). One internal same-URL pair:
2 Deshghuri tours share the fixed-departure listing page.

⚠️ **Expiry cliff: 7 offers expire 31 Dec 2026** (ShareTrip CHECKIN,
BKASHSTAY, Daylong package; GoZayaan domestic-tour MFS/card, bKash hotel,
StanChart hotel) — refresh/remove on 1 Jan 2027 or the section goes stale.

### By provider

| Provider | Offers | Highlights |
|---|---|---|
| GoZayaan | 7 | Domestic tours up to 15% (MFS `id/742`, card `id/743`, till 31 Dec 26); domestic hotels up to 68% bKash (`id/737`); extra 2%/up-to-67% AMEX Ultramarine till 30 Sep 27 (`id/725`); StanChart up to 65% domestic / flat 5% intl hotels (`/campaign/sc`); ASTHA2000/1000 coupons; ILOVETRAVEL ৳500 first booking (last two: no validity stated) |
| Tour Group BD (TGB) | 5 | Sundarbans ৳11,600, Tanguar Haor ৳5,800, Nepal ৳28,900, Sikkim ৳24,500, Kashmir ৳32,000 (homepage featured prices) |
| ShareTrip | 4 | CHECKIN domestic hotels (selected cards/MFS, % not on own page), BKASHSTAY bKash hotels, FLYORANGE Orange Club holiday packages till 31 Dec 27, Daylong Nature Quest ৳3,740 pp till 31 Dec 26 |
| Avijatrik | 4 | Sikkim-Darjeeling ৳31,000, Sri Lanka ৳29,000, Langkawi-Genting ৳79,000, Cairo-Alexandria ৳47,250 — all "tentative, confirmed before you pay", airfare separate |
| Touronto | 4 | Saint Martin ৳11,500 pp departs 30 Dec, Cox's Bazar ৳8,999, Sundarbans ship cruise ৳12,500, Bandarban ৳7,500 |
| Softway Travels | 4 | Cox's Bazar from ৳7,500/1N ex-Dhaka, Saint Martin from ৳12,000 (season to 15 Mar 27), Bandarban from ৳5,500 (**Bandarban-to-Bandarban, not ex-Dhaka**), Sundarbans from ৳10,000 (listing price) |
| Travel Mate | 3 | South Bangla day tour ৳2,600, Cox's Bazar 3D/2N ৳8,000, Darjeeling group ৳16,500 — from search index of official pages, direct fetch disconnected |
| Chologhuri | 2 | Cox's Bazar 2N/3D from ৳3,500 pp (hotel pkg, Dhaka transport not included), Saint Martin 2N/3D from ৳7,500 pp |
| Deshghuri | 2 | Best of Bangladesh 6D US$700, Ganges Delta cruise 7D US$875 (USD, inbound) |
| Nijhoom Tours | 1 | Dhaka City Tour from US$80 pp (4+), US$10 pp private off-season discount Apr–Sep (USD, inbound) |
| Tiles | 2 | Triplover, The Travel Group (TTG) — see below |

## "TGV" — verification

No Bangladeshi tour operator trading as **TGV** was found. Two near-matches,
both included so Iqbal can confirm which he meant:

- **TGB = Tour Group BD** (টিজিবি, tourgroupbd.com, Panthapath, Dhaka;
  group tours since ~2009/2014, own resorts/boats). Most likely intended —
  "TGV" ≈ misheard/mistyped TGB. 5 packages collected above. Homepage said
  "No upcoming departures right now" at check time, so featured prices need
  a departure confirmation before featuring.
- **TTG = The Travel Group** (ttg.com.bd, Gulshan-1; flights/holidays/
  hotels/visa). Tile only: direct fetch disconnected and the indexed
  Sundarbans price table was truncated (Deluxe ৳8,900 snippet, basis
  unclear) — not published as an offer until verified on-page.

## Duplicates / overlap with Transport OTA (flagged, not repeated)

`transport_offers.json` already has ShareTrip ×6 and GoZayaan ×5, all
**flight** promos (bKash cashback, CBC, Robi Elite, Nagad, Meghna EMI;
GoZayaan flight campaigns 644/724/734/746, Air China). None of those URLs
or offers are repeated here; this file takes only their **hotel / tour /
holiday-package** promos. Two thematic overlaps to be aware of when merging
sections: ShareTrip FLYORANGE also covers flights, and GoZayaan
ASTHA/ILOVETRAVEL coupons also cover flights — both are filed here because
they explicitly cover tours/hotels. StanChart GoZayaan page flight lines
were deliberately not re-collected. Possible future overlap with the boat
segment: TGB Sundarbans/Tanguar (own boats), Touronto/Softway Sundarbans
cruises — check ship/operator identity before merging.

## Excluded, with reasons (real but not publishable as offers)

- **Flight Expert — CLOSED.** Ceased operations 2 Aug 2025, website
  offline, CEO left the country, fraud/money-laundering cases (TBS,
  Prothom Alo, Gulf News). Never link; no tile.
- **All Sajek packages** (TGB ৳6,500, Touronto ৳7,000, Softway ৳5,000,
  Chologhuri ৳17,000, Travel Mate Sajek event): Sajek tourist visits
  banned by Rangamati district administration since 22 Oct 2026 "until
  further notice" after road blockade/gunfire; ~3,000 tourists evacuated;
  no reopening found as of late Dec 2026 (Daily Star 23 Oct, TBS).
  Operators still listing Sajek prices does not make them bookable.
  Re-add only on an official reopening notice.
- **Avijatrik Maldives packages** (from ৳22,000–33,800): price "valid for
  stays until 23 December 2026" — expired at check date.
- **cholghuri.com** (≠ chologhuri.com): search index shows placeholder
  phones (+880 1700-000000), template-like packages; direct fetch
  disconnected. Unverified — excluded; the real operator collected is
  **chologhuri.com** (+880-1781-116699, Gulshan-1).
- **Bengal Tours (bengaltours.com)**: site contains casino-spam posts and
  lorem-ipsum template text — appears compromised/stale. Do not link
  until the operator confirms a clean official site. No tile.
- **Guide Tours**: TOAB historically lists guidetours.com, but that domain
  now serves a generic travel-guide platform, not verifiably the BD
  operator. Do not link. No tile.
- **Triplover**: official site redirects to booking.triplover.com
  partner/agent sign-in; no public promo/package price verifiable.
  Facebook posts are flight fares (expired/flight-only). Tile only.
- **Bproperty**: excluded per task (real estate, not tourism).
- Expired lines seen en route: GoZayaan StanChart 14% domestic flights
  (till 30 Nov 2026), ShareTrip/GoZayaan Black Friday (Nov 2026),
  Deshghuri listed Apr–Jul 2026 departure dates (stale; year-round claim
  kept with caveat), Travel Mate auto-recurred event dates
  (2027/2033/2037 occurrences — dates not published).

## Caveats for whoever merges this into the app

- Hotel "% off" figures are off **rack/published rates** (GoZayaan 65% +
  3% bKash; ShareTrip CHECKIN % not even stated on ShareTrip's own page —
  partner banks advertise "up to 70%", deliberately not used). Present as
  "up to", never as guaranteed savings.
- Package prices are mostly **starting/from** prices with sharing basis,
  season, visitor-cap (Saint Martin QR pass) and access-rule (hill tracts)
  conditions — each offer's `conditions` carries the specifics; keep them
  visible or behind the link-out.
- Avijatrik prices are explicitly tentative; TGB/Touronto/Softway prices
  need departure/availability confirmation; Travel Mate prices come from
  the search index of its official pages (site disconnected on direct
  fetch, not bypassed).
- Saint Martin offers assume the Nov–Mar season + government daily cap;
  Sundarbans assumes forest-open season (closed part of Jun–Aug).
