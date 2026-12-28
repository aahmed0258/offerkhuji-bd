#!/usr/bin/env python3
"""
OfferKhuji BD — Boat / Ship / Launch / Houseboat collector.

Curated, verified dataset (researched 2026-12-29, see boat1.json /
boat2.json + boat1-research.md / boat2-research.md): Saint Martin
ships, Dhaka-Barishal launches, Kaptai/Kuakata boats, Tanguar Haor
houseboats and Sundarbans cruise ships. Prices/discounts/dates are
exactly as stated on the official operator pages (or the Forest Dept
eco-tourism portal); null means the page did not state it — never
invented. Operators with no current stated discount/fare are kept as
no-discount link-out tiles (noDiscount=true) so users can still reach
the official page. Link-out only, no selling.

Unlike the scraping collectors this segment is curated because most
operators publish fares as images/JS or quote-only; re-verify the
CURATED list against the sourceUrls periodically and update
lastChecked. collect_boats() drops offers whose stated validTo has
passed, dedupes, sorts (Boat, Ship, Launch, Houseboat; biggest
discount first; no-discount tiles last) and writes boat_offers.json
next to this file. Wired into collect.py main() so the 6-hourly
GitHub Actions run refreshes expiry filtering.
"""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).with_name("boat_offers.json")
TYPE_ORDER = {"Boat": 0, "Ship": 1, "Launch": 2, "Houseboat": 3}

CURATED = [{'provider': 'Royal Adventure',
  'type': 'Boat',
  'title': 'Royal Adventure Kaptai Lake houseboat — 1 night/2 days from ৳7,500 per person',
  'detail': 'Official site: premium houseboat, Rangamati Shahid Minar Ghat, 8 AC cabins, '
            'food/guide included stated, starts ৳7,500 per person. Children 4–7 years 50% off '
            "(share guardian room), 0–3 free; full-boat booking 'special discounts' with no % "
            'stated.',
  'route': 'Rangamati – Kaptai Lake',
  'price': 7500,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': '50% advance to confirm; no cancellation/refund, date shift if informed 15+ days '
                'before stated.',
  'sourceUrl': 'https://www.royaladventurebd.com/',
  'imageUrl': 'https://www.royaladventurebd.com/_next/image?url=%2Fimages%2Fnew_gallery%2F480259495_614729414637947_889146426831450034_n.jpg&w=3840&q=80',
  'logoDomain': 'royaladventurebd.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Promodini Boat Life',
  'type': 'Boat',
  'title': 'Promodini Boat Life Kaptai — no verified official website / current package price',
  'detail': 'Houseboat on Kaptai Lake, Rangamati, but no verified official operator website found; '
            'agent/guide prices conflict (e.g. ৳9,000 pp 2D/1N on one agent page, group packages '
            '৳85,000+ on others), so no price shown.',
  'route': 'Rangamati – Kaptai Lake',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Book only after confirming operator identity, current package and inclusions '
                'directly.',
  'sourceUrl': 'https://takeaboat.com/news/promodini-boat-life-luxury-journey-on-kaptai-lake-rangamati',
  'imageUrl': None,
  'logoDomain': 'takeaboat.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'Jamu Travel (Kuakata boat)',
  'type': 'Boat',
  'title': 'Kuakata fishing boat day trip — ৳3,600 per person',
  'detail': 'Official Jamu Travel package JBD200: traditional boat fishing expedition at Kuakata '
            'with breakfast/dinner on board depending on morning/afternoon option, guide/transport '
            'as stated. Departures listed 7 Jan, 25 Mar, 14 Apr, 14 May 2027 at ৳3,600. No '
            'discount stated.',
  'route': 'Kuakata – Bay of Bengal',
  'price': 3600,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Booking held first and confirmed by phone before payment stated.',
  'sourceUrl': 'https://jamubd.live/tour/JBD200',
  'imageUrl': 'https://jamubd.live/assets/bd2-jbd200-1-tfm0yj57.jpg',
  'logoDomain': 'jamubd.live',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Kuakata Fatrar Char boat (local)',
  'type': 'Boat',
  'title': 'Kuakata Fatrar Char boat — no official operator website / fare chart found',
  'detail': 'Local engine-boat trip to Fatrar Char needs Forest Department permission and has no '
            'published official fare; guides report negotiated shared-boat prices, so no price '
            'shown and no discount claimed.',
  'route': 'Kuakata – Fatrar Char',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Agree price/route and life jackets before boarding; check permission.',
  'sourceUrl': 'https://ghorafera.com/kuakata-travel-guide-english',
  'imageUrl': None,
  'logoDomain': 'ghorafera.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'MV The Crown',
  'type': 'Ship',
  'title': '4–6 Jan 2027 Sundarbans cruise: 2% off, from ৳21,560/person',
  'detail': '3 days 2 nights Khulna–Sundarbans–Khulna, AC cabin. Official site lists this dated '
            'departure at ৳21,560/adult vs ৳22,000 struck through (2% off), cabins open at check.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': 21560,
  'discountPercent': 2,
  'validFrom': '2027-01-04',
  'validTo': '2027-01-06',
  'conditions': "Dated sailing; price is 'from/adult'. The 28–30 Dec 2026 sailing (12% off) was "
                'fully booked and excluded.',
  'sourceUrl': 'https://www.mvcrowncruise.com/',
  'imageUrl': 'https://www.mvcrowncruise.com/og/og-image.jpg',
  'logoDomain': 'mvcrowncruise.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV The Crown',
  'type': 'Ship',
  'title': '8–10 Jan 2027 Sundarbans cruise package from ৳22,000/person',
  'detail': '3 days 2 nights Khulna–Sundarbans–Khulna. Official site lists this dated departure '
            'from ৳22,000/adult, no discount stated for this sailing.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': 22000,
  'discountPercent': None,
  'validFrom': '2027-01-08',
  'validTo': '2027-01-10',
  'conditions': "Dated sailing; price is 'from/adult', cabins open at check.",
  'sourceUrl': 'https://www.mvcrowncruise.com/',
  'imageUrl': 'https://www.mvcrowncruise.com/og/og-image.jpg',
  'logoDomain': 'mvcrowncruise.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Alaska Cruise',
  'type': 'Ship',
  'title': 'Signature Voyage Sundarbans package from ৳28,500/person',
  'detail': '3 days 2 nights Khulna → Kotka → Jamtola, private balcony cabin, all meals + BBQ '
            'night, forest trekking, naturalist guide. Official site states from ৳28,500/person; '
            'no discount stated for this package.',
  'route': 'Khulna – Kotka – Jamtola – Khulna',
  'price': 28500,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': "Undated package price. The dated 28–30 Dec 2026 'Year End Offer 4% off' (৳24,000 "
                'vs ৳25,000) was sold out/booking closed at check and excluded.',
  'sourceUrl': 'https://www.mvalaskacruise.com/packages',
  'imageUrl': 'https://www.mvalaskacruise.com/og/og-image.jpg',
  'logoDomain': 'mvalaskacruise.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Sea Pearl Cruises',
  'type': 'Ship',
  'title': 'Sea Pearl Cruise 3 Sundarbans package from ৳12,000/person',
  'detail': '3 days 2 nights Khulna–Harbaria/Andharmanik–Kochikhali–Kotka–Koromjol–Khulna. '
            'Official price list: non-AC cabins ৳12,000/person, AC cabins ৳15,000/person, '
            'VAT/service included. No discount stated on the official offers page.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': 12000,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Undated package price; minimum 30 people to run the voyage per page. Foreigners '
                'add ৳7,500 forest permit. Direct fetch hit a bot-check; prices verified via '
                'search index of the official page, not bypassed.',
  'sourceUrl': 'https://www.seapearlcruises.com/tour-package-cuisise-3',
  'imageUrl': 'https://www.seapearlcruises.com/public/offers/LKf3vLZJ3RMTbpzuUvd2.jpg',
  'logoDomain': 'seapearlcruises.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Sea Pearl Cruises',
  'type': 'Ship',
  'title': 'Sea Pearl Cruise 4 Sundarbans package from ৳16,000/person',
  'detail': '3 days 2 nights Khulna–Harbaria/Andharmanik–Katka–Kochikhali–Koromjal–Khulna. '
            'Official price list: AC deluxe twin/triple ৳16,000/person, AC deluxe double '
            '৳18,000/person, VAT/service included. No discount stated.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': 16000,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Undated package price; minimum 30 people to run the voyage per page. Foreigners '
                'add ৳7,500 forest permit. Direct fetch hit a bot-check; prices verified via '
                'search index of the official page, not bypassed.',
  'sourceUrl': 'https://www.seapearlcruises.com/tour-package-cuisise-4',
  'imageUrl': None,
  'logoDomain': 'seapearlcruises.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Utshob (via Eco-Tourism Sundarban, Forest Dept)',
  'type': 'Ship',
  'title': '15% discount stated — Sundarbans AC cruise, sailings 31 Dec 2026–7 Feb 2027',
  'detail': '3 days 2 nights, full-AC ship (50 beds). Forest Department eco-tourism portal listing '
            "states '15% Discount Available up to 10 person' and rates ৳13,000–14,000/person "
            '(common bath) / ৳15,000–16,000 (attached bath). Sailings: 31 Dec–2 Jan, 4–6, 11–13, '
            '25–27, 29–31 Jan, 1–3, 5–7 Feb.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': 13000,
  'discountPercent': 15,
  'validFrom': '2026-12-31',
  'validTo': '2027-02-07',
  'conditions': "Portal header says 'price start ৳12,500/person' while body rates start ৳13,000 — "
                "cheapest body rate used; confirm. Wording 'up to 10 person' is the listing's own; "
                'confirm how the 15% applies. Booking contact on listing is Marian Sundarban Tour '
                "& Travel's number.",
  'sourceUrl': 'https://sundarbantourism.bforest.gov.bd/en/package/3519',
  'imageUrl': None,
  'logoDomain': 'sundarbantourism.bforest.gov.bd',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Arol Sea (via Eco-Tourism Sundarban, Forest Dept)',
  'type': 'Ship',
  'title': '15% discount stated — Sundarbans AC cruise, 18–20 & 25–27 Jan sailings',
  'detail': 'Full-AC ship (58 beds, attached bathrooms). Forest Department portal listing states '
            "'15% Discount Available up to 10 person'; rates ৳18,000/person (1st floor), ৳20,000 "
            '(2nd), ৳22,000 (3rd). Sailings 18–20 and 25–27 January.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': 18000,
  'discountPercent': 15,
  'validFrom': '2027-01-18',
  'validTo': '2027-01-27',
  'conditions': 'Listing does not print the year; January read as 2027 from Dec 2026 crawl. '
                'Confirm how the 15% applies and final price. Booking contact on listing is Marian '
                "Sundarban Tour & Travel's number. Note ship name spelled 'Arol Sea' on portal, "
                "'Aral Sea' on operator site.",
  'sourceUrl': 'https://sundarbantourism.bforest.gov.bd/en/package/3507',
  'imageUrl': None,
  'logoDomain': 'sundarbantourism.bforest.gov.bd',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Teknaf',
  'type': 'Ship',
  'title': 'MV Teknaf January offer — Main Deck round trip ৳2,500 (was ৳3,600)',
  'detail': 'Operator price chart of 27 Dec 2026 via official booking partner: Main Deck ৳2,500 '
            'round trip (৳1,100 less), Ocean/Coral ৳3,000, Sky Dine/VIP Chair ৳4,000. One-way Main '
            'Deck ৳1,900, no one-way discount. Travel Pass + ৳100 environmental fee included '
            'stated.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 2500,
  'discountPercent': 31,
  'validFrom': '2026-12-27',
  'validTo': '2027-01-31',
  'conditions': 'Round trip only; full payment in advance, no cancellation/refund stated by seller '
                'for January offer. Confirm date/seat before paying.',
  'sourceUrl': 'https://www.mvteknaf.bd/mv-teknaf-ticket-price',
  'imageUrl': None,
  'logoDomain': 'mvteknaf.bd',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Malancha',
  'type': 'Ship',
  'title': 'MV Malancha January 2027 offer — Economy round trip ৳2,400 (was ৳3,500)',
  'detail': 'Seller-listed January 2027 lower round-trip fares checked 26 Dec 2026: Economy ৳2,400 '
            '(was ৳3,500), Luxury ৳2,800, Business ৳3,000, Executive Lounge ৳4,000, Private Lounge '
            '৳4,500. December round trips at regular fare.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 2400,
  'discountPercent': 31,
  'validFrom': '2027-01-01',
  'validTo': '2027-01-31',
  'conditions': 'January 2027 round trips only as stated; one-way/Open Deck/cabins unchanged. '
                "Seller confirms fare for your date before payment — not the operator's own site.",
  'sourceUrl': 'https://www.shiptickets.bd/saint-martin-ship/mv-malancha',
  'imageUrl': None,
  'logoDomain': 'shiptickets.bd',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Keari Sindbad',
  'type': 'Ship',
  'title': 'Keari Sindbad — announced round trip from ৳3,700 (no discount stated)',
  'detail': 'Announced 2026–27 fares via sellers: Main Deck ৳3,700, Open Deck ৳4,200, Bridge Deck '
            '৳4,500 round trip. No current discount stated on a verified official page; a December '
            'up-to-20% Facebook offer (1–15 Dec) has expired.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 3700,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Tickets on request / sailing status reports conflict — confirm sailing, departure '
                'time and QR travel pass before paying.',
  'sourceUrl': 'https://www.shiptickets.bd/saint-martin-ship/keari-sindbad',
  'imageUrl': None,
  'logoDomain': 'shiptickets.bd',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Keari Cruise & Dine',
  'type': 'Ship',
  'title': 'Keari Cruise & Dine — announced round trip from ৳4,200 (no discount stated)',
  'detail': 'Announced fares from ৳4,200 round trip via seller; seller states not sailing yet in '
            '2026–27. No discount stated.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 4200,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Not sailing yet per seller checked Dec 2026 — do not pay until operator confirms '
                'sailing.',
  'sourceUrl': 'https://saintmartinshipticket.com/ships/keari-cruise-and-dine/',
  'imageUrl': None,
  'logoDomain': 'saintmartinshipticket.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'KEARI Tours & Services Ltd.',
  'type': 'Ship',
  'title': 'Keari Saint Martin tour packages — Silver ৳5,800 / Gold ৳6,600 / Diamond ৳7,500',
  'detail': 'Official Keari page stated packages including ship ticket (Sindbad Open/Bridge Deck '
            'or Cruise Pearl Lounge), twin-share accommodation, breakfast/lunch/dinner and guide. '
            'No discount or validity date stated.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 5800,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Official page itinerary is via Teknaf and undated, which conflicts with 2026–27 '
                "Cox's Bazar-only sailings — confirm current route, fare and inclusions before "
                'paying.',
  'sourceUrl': 'https://www.kearitourism.com/index.php-13.html?action=product&product_id=17',
  'imageUrl': None,
  'logoDomain': 'kearitourism.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Bay One',
  'type': 'Ship',
  'title': 'MV Bay One — official page round trip from ৳3,500 (no discount stated)',
  'detail': 'Official bayone.com.bd lists Economy ৳3,500 round trip / ৳1,800 single, Business '
            '৳4,000, Open Deck ৳4,500, Bunker Bed ৳5,000. No discount stated. Upcoming-schedule '
            'section on the page is blank.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 3500,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Seller reports Bay One not operating in 2026–27 and official schedule is blank — '
                'confirm it is actually sailing before paying. Replaces stale ৳5,000 Chattogram '
                'fare in transport_offers.json.',
  'sourceUrl': 'https://www.bayone.com.bd/',
  'imageUrl': 'https://www.bayone.com.bd/img/cruise/bo-02.jpg',
  'logoDomain': 'bayone.com.bd',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Karnafuly Express',
  'type': 'Ship',
  'title': 'MV Karnafuly Express — round trip from ৳4,200 (no discount stated)',
  'detail': 'Official page: Lavender/Marigold ৳4,200 round trip / ৳2,200 single, Open Deck ৳4,400, '
            'Gladiolus ৳5,000, lounges ৳5,500–5,800, cabins ৳7,000–19,000. Dec 2026–Jan 2027 tide '
            'schedule listed. No discount stated.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 4200,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Schedule changes with tide; check-in 1 hour earlier stated. Note FAQ section on '
                'same page still shows older ৳3,500 fares — use main price list and confirm.',
  'sourceUrl': 'https://karnafulyexpress.com.bd/',
  'imageUrl': 'https://karnafulyexpress.com.bd/img/cruise/home-page-ship-01.jpg',
  'logoDomain': 'karnafulyexpress.com.bd',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'MV Baro Awlia',
  'type': 'Ship',
  'title': 'MV Baro Awlia — round trip from ৳4,200 (no discount stated)',
  'detail': 'Official page: Main/Sun Deck ৳4,200 round trip / ৳2,200 single, Riviera/Panorama '
            '৳4,500, Mozarat ৳4,800, cabins ৳10,000–20,000. Dec 2026–Jan 2027 tide schedule '
            'listed. No discount stated.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 4200,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Schedule may change with tidal state; check-in 1 hour earlier stated.',
  'sourceUrl': 'https://www.baroawlia.com.bd/',
  'imageUrl': 'https://www.baroawlia.com.bd/img/cruise/home-page-cruise.jpg',
  'logoDomain': 'baroawlia.com.bd',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Karnafuly Cruise Line',
  'type': 'Ship',
  'title': 'Karnafuly Cruise Line — Saint Martin starting from ৳2,200 (no discount stated)',
  'detail': "Official homepage: 'Perfect Day at Saint Martin' and Cox's Bazar to Saint Martin "
            'starting from ৳2,200; booking via kcltickets.com link on page. Ship/class for the '
            '৳2,200 starting fare not stated on homepage. Kuakata/Sundarban routes shown as '
            "'Coming Soon'.",
  'route': "Cox's Bazar – Saint Martin",
  'price': 2200,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Confirm which ship/class the starting fare covers before paying.',
  'sourceUrl': 'https://karnafulycruiseline.com/',
  'imageUrl': None,
  'logoDomain': 'karnafulycruiseline.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'ST Saint Martin',
  'type': 'Ship',
  'title': 'ST Saint Martin sea truck — Sun Deck round trip ৳3,200 (no discount stated)',
  'detail': 'Seller-listed 2026–27 fares: Sun Deck ৳1,600 one way / ৳3,200 round trip, AC lounges '
            '৳4,000–5,500, cabins/suites ৳10,000–18,000. First trip stated 22 Dec 2026. No '
            'discount stated; operator does not sell online directly per seller.',
  'route': "Cox's Bazar – Saint Martin",
  'price': 3200,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Confirm sailing/date and QR travel pass with seller before paying.',
  'sourceUrl': 'https://saintmartinshipticket.com/blog/st-saint-martin-sea-truck-ticket-price-2026-27-en/',
  'imageUrl': None,
  'logoDomain': 'saintmartinshipticket.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Atlantic Cruise',
  'type': 'Ship',
  'title': 'Atlantic Cruise — no verified official website / current fare found',
  'detail': 'Only ticket-agent pages found (old Teknaf–Saint Martin fares, e.g. Main Deck ৳1,400 '
            'round trip on an agent page). No verified official operator website and no 2026–27 '
            "Cox's Bazar sailing/fare confirmed, so no price is shown.",
  'route': 'Teknaf – Saint Martin (old route)',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': "Do not rely on old agent fares; tourist ships in 2026–27 sail from Cox's Bazar "
                'only per season reports.',
  'sourceUrl': 'https://porivromon.com/ship/atlantic-cruise-ship-ticket-booking/',
  'imageUrl': None,
  'logoDomain': 'porivromon.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'The Bengal Tours Ltd — MV Bhela (Sundarbans)',
  'type': 'Ship',
  'title': 'The Bengal Tours Ltd — MV Bhela (Sundarbans) — no current discount stated (operator '
           'page)',
  'detail': 'Official page describes MV Bhela (26 guests) but states no price or discount — '
            'quote-only tile.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Discount/price official operator page-এ যাচাই করুন।',
  'sourceUrl': 'https://www.bengaltours.com/forest-of-the-bengal-tiger/',
  'imageUrl': None,
  'logoDomain': 'bengaltours.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'Marian Sundarban Tour & Travel',
  'type': 'Ship',
  'title': 'Marian Sundarban Tour & Travel — no current discount stated (operator page)',
  'detail': 'Official tours page states routes/inclusions but no package price or discount '
            '(quote-based). Its dated ship packages appear on the Forest Dept portal — see MV '
            'Utshob / MV Arol Sea offers.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Discount/price official operator page-এ যাচাই করুন।',
  'sourceUrl': 'https://www.mariansundarbantour.com/tours',
  'imageUrl': None,
  'logoDomain': 'mariansundarbantour.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'Aral Sea Cruise (MV Aral Sea)',
  'type': 'Ship',
  'title': 'Aral Sea Cruise (MV Aral Sea) — no current discount stated (operator page)',
  'detail': 'No discount stated; official page prices conflict (৳15,000 vs ৳17,000/person) and '
            'robots.txt was unreachable — tile only, confirm price with operator.',
  'route': 'Khulna – Sundarbans – Khulna',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Discount/price official operator page-এ যাচাই করুন।',
  'sourceUrl': 'https://www.aralseacruise.com/package/package-8',
  'imageUrl': None,
  'logoDomain': 'aralseacruise.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'MV Manami',
  'type': 'Launch',
  'title': 'MV Manami (Dhaka–Barishal launch) — no discount / no official website found',
  'detail': 'Salam Shipping Lines launch on Sadarghat–Barishal route. Former mvmanami.com booking '
            'site is gone per listings; booking by phone/counter. Route-wide fares reported Sep '
            '2026: deck ৳350, single cabin ৳1,200, double cabin ৳2,400 — not an operator-stated '
            'Manami offer, so no price shown.',
  'route': 'Dhaka (Sadarghat) – Barishal',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Confirm vessel rotation, cabin fare and departure at counter/by phone.',
  'sourceUrl': 'https://smartroutebd.com/en/launch/vessels/mv-manami',
  'imageUrl': None,
  'logoDomain': 'smartroutebd.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'Sundarban Navigation (Sundarban launches)',
  'type': 'Launch',
  'title': 'Sundarban launches (Dhaka–Barishal) — no discount / no official website found',
  'detail': 'Sundarban 10/11/15/16 rotate on Sadarghat–Barishal route; no verified official '
            'operator website found, cabin booking by phone/counter per listings. Route-wide '
            'reported fares: deck ৳350, single ৳1,200, double ৳2,400 (Sep 2026) — not '
            'operator-stated, so no price shown.',
  'route': 'Dhaka (Sadarghat) – Barishal',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Confirm which Sundarban vessel sails your night and cabin fare before paying.',
  'sourceUrl': 'https://smartroutebd.com/en/launch/vessels/mv-sundarban-16',
  'imageUrl': None,
  'logoDomain': 'smartroutebd.com',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'Green Line Waterways',
  'type': 'Launch',
  'title': 'Green Line Waterways Dhaka–Barishal — resumed 21 Dec 2026, no discount stated',
  'detail': 'Day service resumed 21 Dec 2026 after ~4 years (Dhaka Lalkuthi Ghat 8am, Barishal 3pm '
            'reported). Reported fares conflict (economy/lower deck ৳700–800, business/upper '
            '৳1,000) and initial run was announced 21–25 Dec, so no price shown. Official '
            'greenlinebd.com fetched page states no waterway fare/discount.',
  'route': 'Dhaka – Barishal',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Confirm service is still running and current fare on official site/counter before '
                'travelling.',
  'sourceUrl': 'https://www.bssnews.net/special-stories/459212',
  'imageUrl': None,
  'logoDomain': 'bssnews.net',
  'lastChecked': '2026-12-29 01:35 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'Chondimongol Bojra',
  'type': 'Houseboat',
  'title': '20% off on regular days (10% Fri/Sat/holidays) — Tanguar Haor houseboat',
  'detail': '2 days 1 night, Sunamganj–Tanguar Haor–Sunamganj. Cheapest stated: non-attached-bath '
            'triple cabin ৳6,000 regular → ৳4,800/person on regular days (৳5,400 at 10% on '
            'Fri/Sat/govt holidays). Couple cabin ৳7,500 → ৳6,000 regular day. Meals included per '
            'page.',
  'route': 'Sunamganj – Tanguar Haor – Sunamganj',
  'price': 4800,
  'discountPercent': 20,
  'validFrom': None,
  'validTo': None,
  'conditions': "No validity dates stated. Full-boat rates on page say 'Discount 20%' but the taka "
                'figures are only 10% off (e.g. 1,25,000 → 1,12,500) — not used here; confirm '
                'before booking. Haor season is mainly monsoon; confirm winter operation.',
  'sourceUrl': 'https://www.bojraboat.com/Property/444',
  'imageUrl': None,
  'logoDomain': 'bojraboat.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Bojra The Great Humayun',
  'type': 'Houseboat',
  'title': '30% off on regular days (20% Fri/Sat/holidays) — Tanguar Haor houseboat',
  'detail': '2 days 1 night, Sunamganj–Tanguar Haor–Sunamganj, 11 rooms/40 guests. Cheapest '
            'stated: attached-bath+balcony family cabin (8 sharing) ৳7,500 regular → ৳5,250/person '
            'regular day; couple cabin ৳12,000 → ৳8,400. Meals included per page.',
  'route': 'Sunamganj – Tanguar Haor – Sunamganj',
  'price': 5250,
  'discountPercent': 30,
  'validFrom': None,
  'validTo': None,
  'conditions': 'No validity dates stated. Page header text mixes 10%/20% wording but its table '
                "and cabin prices consistently show 20% holiday / 30% regular day. Full-boat '20%' "
                'figures are actually 10% off — not used. Confirm season/availability.',
  'sourceUrl': 'https://www.bojraboat.com/Property/443',
  'imageUrl': None,
  'logoDomain': 'bojraboat.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Jol Prasad — The Water Castle',
  'type': 'Houseboat',
  'title': 'Deluxe Package (Sunamganj–Sunamganj) from ৳6,000/person, stated −8%',
  'detail': '2 days 1 night Tanguar Haor houseboat. Page states starting ৳6,000/person vs ৳6,500 '
            'struck through (−8%).',
  'route': 'Sunamganj – Tanguar Haor – Sunamganj',
  'price': 6000,
  'discountPercent': 8,
  'validFrom': None,
  'validTo': None,
  'conditions': 'No validity dates stated. Group table on same page lists ৳6,500/person for 24 '
                'guests (higher for smaller groups), which conflicts with the ৳6,000 starting '
                'price — confirm which applies.',
  'sourceUrl': 'https://www.jolprasad.com/accomodation',
  'imageUrl': None,
  'logoDomain': 'jolprasad.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Jol Prasad — The Water Castle',
  'type': 'Houseboat',
  'title': 'Standard Package (Tahirpur–Tahirpur) from ৳5,000/person, stated −9%',
  'detail': '2 days 1 night Tanguar Haor houseboat. Page states starting ৳5,000/person vs ৳5,500 '
            'struck through (−9%).',
  'route': 'Tahirpur – Tanguar Haor – Tahirpur',
  'price': 5000,
  'discountPercent': 9,
  'validFrom': None,
  'validTo': None,
  'conditions': 'No validity dates stated. Group table lists ৳5,500/person for 24 guests — confirm '
                'starting-price conditions.',
  'sourceUrl': 'https://www.jolprasad.com/accomodation',
  'imageUrl': None,
  'logoDomain': 'jolprasad.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Jol Prasad — The Water Castle',
  'type': 'Houseboat',
  'title': 'Luxury Package (Dhaka–Dhaka, AC) from ৳7,500/person, stated −6%',
  'detail': '2 days 1 night, Dhaka–Dhaka AC package. Page states starting ৳7,500/person vs ৳8,000 '
            'struck through (−6%).',
  'route': 'Dhaka – Tanguar Haor – Dhaka',
  'price': 7500,
  'discountPercent': 6,
  'validFrom': None,
  'validTo': None,
  'conditions': 'No validity dates stated. Group table lists ৳8,000/person for 24 guests — confirm '
                'starting-price conditions.',
  'sourceUrl': 'https://www.jolprasad.com/accomodation',
  'imageUrl': None,
  'logoDomain': 'jolprasad.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Jol Prasad — The Water Castle',
  'type': 'Houseboat',
  'title': 'Super Deluxe Package (Dhaka–Dhaka, non-AC) from ৳6,500/person, stated −7%',
  'detail': '2 days 1 night, Dhaka–Dhaka non-AC package. Page states starting ৳6,500/person vs '
            '৳7,000 struck through (−7%).',
  'route': 'Dhaka – Tanguar Haor – Dhaka',
  'price': 6500,
  'discountPercent': 7,
  'validFrom': None,
  'validTo': None,
  'conditions': 'No validity dates stated. Group table lists ৳7,000/person for 24 guests — confirm '
                'starting-price conditions.',
  'sourceUrl': 'https://www.jolprasad.com/accomodation',
  'imageUrl': None,
  'logoDomain': 'jolprasad.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Kuhelika Houseboat',
  'type': 'Houseboat',
  'title': '10% off on weekdays — Tanguar Haor luxury houseboat',
  'detail': '2 days 1 night from Anwarpur Ghat, Sunamganj; 8 cabins/24 guests, food included. '
            'Cheapest listed cabin: Sippi/Walitong Economy ৳9,000/person (3 sharing), ৳10,000 (2 '
            "sharing); AC cabins ৳12,000–14,000/person. Page states '10% off on weekdays' on every "
            'cabin.',
  'route': 'Anwarpur Ghat, Sunamganj – Tanguar Haor',
  'price': 9000,
  'discountPercent': 10,
  'validFrom': None,
  'validTo': None,
  'conditions': 'No validity dates stated, and page does not say whether listed cabin prices are '
                "before or after the weekday 10% — confirm final price. Full-boat 'special "
                "discounts' stated without a figure.",
  'sourceUrl': 'https://www.kuhelikaboat.com/',
  'imageUrl': 'https://kuhelika.com/hero-kuhelika-houseboat.jpg',
  'logoDomain': 'kuhelikaboat.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True},
 {'provider': 'Batan Houseboat (Tanguar Haor)',
  'type': 'Houseboat',
  'title': 'Batan Houseboat (Tanguar Haor) — no current discount stated (operator page)',
  'detail': 'No discount stated (search index: package from ৳8,500). robots.txt returned an HTML '
            'challenge page, so no offer was extracted — tile only.',
  'route': 'Sunamganj – Tanguar Haor',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Discount/price official operator page-এ যাচাই করুন।',
  'sourceUrl': 'https://tanguarhaor.com/tanguar-haor-tour-package/',
  'imageUrl': None,
  'logoDomain': 'tanguarhaor.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True},
 {'provider': 'Hoimonti — The Luxury Water Villa (Tanguar Haor)',
  'type': 'Houseboat',
  'title': 'Hoimonti — The Luxury Water Villa (Tanguar Haor) — no current discount stated '
           '(operator page)',
  'detail': 'Up-to-30% offer was for Sep–Oct 2026 (expired). robots.txt unreachable at check — '
            'tile only, no current offer extracted.',
  'route': 'Sunamganj – Tanguar Haor',
  'price': None,
  'discountPercent': None,
  'validFrom': None,
  'validTo': None,
  'conditions': 'Discount/price official operator page-এ যাচাই করুন।',
  'sourceUrl': 'https://www.hoimontiboat.com/',
  'imageUrl': None,
  'logoDomain': 'hoimontiboat.com',
  'lastChecked': '2026-12-29 01:37 (Asia/Dhaka)',
  'isReal': True,
  'noDiscount': True}]


def _today_dhaka():
    return datetime.now(timezone(timedelta(hours=6))).date()


def collect_boats():
    today = _today_dhaka()
    seen, offers = set(), []
    for o in CURATED:
        if o.get("validTo"):
            try:
                if date.fromisoformat(o["validTo"]) < today:
                    continue  # stated validity has passed
            except ValueError:
                pass
        key = (o["provider"].lower(), o["title"].lower())
        if key in seen:
            continue
        seen.add(key)
        offers.append(dict(o))
    offers.sort(key=lambda o: (
        TYPE_ORDER.get(o["type"], 9),
        1 if o.get("noDiscount") else 0,
        -(o.get("discountPercent") or 0),
        o.get("price") if o.get("price") is not None else 10 ** 12,
    ))
    payload = {
        "generatedAt": datetime.now(timezone(timedelta(hours=6))).isoformat(),
        "note": "Curated verified boat/ship/launch/houseboat offers + "
                "no-discount operator tiles (boat1.json + boat2.json, "
                "researched 2026-12-29). null price/discount/dates = "
                "not stated on the official page; never invented.",
        "offers": offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


if __name__ == "__main__":
    p = collect_boats()
    from collections import Counter
    print(Counter(o["type"] for o in p["offers"]))
    print(f"Total boat offers: {len(p['offers'])} -> {OUT}")
