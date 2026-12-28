# Boat2 research — Saint Martin ships, Barishal launches, Kaptai/Rangamati/Kuakata boats
Checked 2026-12-29 (Asia/Dhaka). Schema copied from `transport_offers.json`
(generatedAt/note/siteReport/offers; offer fields provider/type/title/detail/route/price/
discountPercent/validFrom/validTo/conditions/sourceUrl/imageUrl/logoDomain/lastChecked/isReal).
`discountPercent=null` = no-discount operator tile. No fare/discount invented;
seller/agent sources labelled as such in the JSON detail/conditions.

## Real discount offers (old vs new stated)
- **MV Teknaf — January offer**: Main Deck round trip ৳2,500 (was ৳3,600, ৳1,100 less ≈31%),
  Ocean/Coral ৳3,000, Sky Dine/VIP Chair ৳4,000; travel 27 Dec 2026–31 Jan 2027,
  round-trip only, full advance, no cancel/refund (seller terms).
  Source: https://www.mvteknaf.bd/mv-teknaf-ticket-price (official booking partner,
  operator Parapaar Cruise Line price chart 27 Dec 2026) + seller January-offer page.
- **MV Malancha — January 2027 offer**: Economy round trip ৳2,400 (was ৳3,500 ≈31%),
  Luxury ৳2,800, Business ৳3,000, Executive ৳4,000, Private Lounge ৳4,500;
  December at regular fare. Source: https://www.shiptickets.bd/saint-martin-ship/mv-malancha
  (seller-listed, checked 26 Dec 2026; operator site mvmalancho.bd named in guides but
  no full URL returned by search, so not fetched/guessed).
- **Royal Adventure (Kaptai)**: children 4–7 years 50% off, 0–3 free, full-boat
  "special discounts" (no % stated) — kept discountPercent=null so the ৳7,500 headline
  price is not misread as 50% off. Source: https://www.royaladventurebd.com/
- Expired, NOT included as live: Keari Sindbad "up to 20% OFF 1–15 December"
  (KEARI Tours Facebook posts, 2 Dec 2026). GoZayaan 5% bKash Saint Martin cruise
  offer seen only on a deals aggregator — not verified on GoZayaan, excluded.

## Saint Martin — official pages fetched 2026-12-28
- **MV Karnafuly Express** https://karnafulyexpress.com.bd/ — Lavender/Marigold
  ৳4,200 RT / ৳2,200 single; Dec–Jan tide schedule. NOTE: page FAQ still shows old
  ৳3,500 fares; main price list used. This supersedes transport_offers.json ৳3,500.
- **MV Baro Awlia** https://www.baroawlia.com.bd/ — Main/Sun Deck ৳4,200 RT, cabins
  ৳10,000–20,000, Dec–Jan schedule, no discount.
- **MV Bay One** https://www.bayone.com.bd/ — Economy ৳3,500 RT / ৳1,800 single,
  schedule section blank. Seller (saintmartinshipticket.com) says Bay One is NOT
  operating in 2026–27 — tile carries that warning. Supersedes stale ৳5,000
  "Chattogram" fare in transport_offers.json.
- **Karnafuly Cruise Line** https://karnafulycruiseline.com/ — Saint Martin
  "starting from ৳2,200", Kuakata/Sundarban "Coming Soon", no discount.
- **Keari**: official https://www.kearitourism.com/index.php-13.html?action=product&product_id=17
  packages Silver ৳5,800/Gold ৳6,600/Diamond ৳7,500 (ship+hotel+food+guide) but
  undated and itinerary via Teknaf — flagged verify. Keari Sindbad announced
  ৳3,700 RT and Keari Cruise & Dine ৳4,200 RT are seller-listed; Cruise & Dine
  "not sailing yet", Sindbad on-request/conflicting sailing reports.
- **ST Saint Martin** sea truck: seller-listed Sun Deck ৳3,200 RT, first trip
  22 Dec 2026, operator doesn't sell online directly.
- **Atlantic Cruise**: no verified official website; only agents with old
  Teknaf-route fares (e.g. ৳1,400 RT). Tile with price=null.
- Season context from guides/sellers: 1 Nov 2026–15 Mar 2027, Cox's Bazar
  Nuniarchhara only, QR travel pass + ৳100 environmental fee.

## Barishal launches
- **MV Manami** (Salam Shipping): former mvmanami.com gone; phone/counter booking.
  No official site/discount. Route-wide Sep 2026 reported fares deck ৳350 /
  single ৳1,200 / double ৳2,400 (Daily Star) — not operator-stated, price=null.
- **Sundarban Navigation** (Sundarban 10/11/15/16): no verified official website;
  phone/counter. Same route-fare note, price=null.
- **Green Line Waterways**: official https://greenlinebd.com/ fetched — no waterway
  fare/discount in page text. BSS/news: day service resumed 21 Dec 2026 after ~4 yrs,
  Dhaka Lalkuthi 8am / Barishal 3pm; fares conflict ৳700–800 economy, ৳1,000
  business; initial run announced 21–25 Dec. Tile price=null, verify still running.

## Kaptai / Rangamati / Kuakata
- **Royal Adventure** official houseboat: 1N/2D from ৳7,500 pp, 8 AC cabins,
  food/guide, Shahid Minar Ghat; 50% advance, no refund, shift 15+ days.
- **Promodini Boat Life**: no verified official website (Facebook/agents only);
  agent prices conflict (৳9,000 pp vs ৳85,000+ group) — tile price=null.
  River Cruise Rangamati ৳4,799 (was ৳6,000) seen only via a guide citing the
  operator's Apr 2026 page, no official URL found — excluded from offers.
  General Kaptai engine boats: no official fare chart, bargained at ghat.
- **Kuakata**: Jamu Travel official package JBD200 fishing-boat day trip ৳3,600 pp,
  departures 7 Jan/25 Mar/14 Apr/14 May 2027, no discount.
  Fatrar Char local boat: Forest Dept permission, no official fare chart — price=null.

## Counts
18 tiles: 2 with discountPercent (Teknaf, Malancha January offers), 10 priced
no-discount/package tiles, 6 price=null no-official-fare tiles
(Atlantic, Manami, Sundarban, Green Line, Promodini, Fatrar Char).
