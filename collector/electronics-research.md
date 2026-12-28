# Electronics segment — research notes (2026-12-28)

Collector: `collect_electronics.py` → `electronics_offers.json`
(schema = tech_offers.json offers + top-level `shops` list with EVERY
attempted/verified shop: name, url, area, offerCount, status — so the app
can render shop tiles with an honest "currently no discount" empty state).
Cap 8 offers/shop, max 6 pages/shop, ~1 req/sec, robots.txt first,
403/bot-challenge = skip, never bypass, never invent. Only verifiable
old>new pairs with photo + deep link; stock-out items excluded where marked;
validFrom/validTo = null (no site stated validity dates in fetched HTML).

## Result of 2026-12-28 run: 24 offers, 14 shops listed (12 attempted + 2 verified/deferred)

| Shop | Official site | Offers | Status / why |
|---|---|---|---|
| Vision | vision.com.bd | 0 | Fetched offer/TV/fridge/AC/washing/kitchen pages. Next.js RSC data has price + compareAtPrice, but compareAtPrice was null on every product seen — single price only, no verifiable discount right now. Parser ready for when compareAtPrice appears. |
| Walton | waltonplaza.com.bd | 0 | Walton's own B2C shop (waltonbd.com is corporate). Robots allows (Content-Signal search=yes, use=reference) but homepage fetch returned 403 — skipped, not bypassed. Search snippets show old>new prices exist there; needs a route that isn't blocked. |
| Singer BD | singerbd.com | 0 | robots.txt fetch 403 — shop skipped, not bypassed. |
| Samsung BD | samsung.com/bd | 0 | Official BD site; samsung.com/robots.txt fetch 403 — skipped, not bypassed. |
| RFL Best Buy | rflbestbuy.com | 0 | JS SPA shell only in fetched HTML (home + /collection/discounted), no prices server-rendered. Robots: Content-Signal search=yes, use=reference. |
| Best Electronics | bestelectronics.com.bd | 0 | robots.txt fetch 403 — skipped, not bypassed. (Older domain bestelectronicsltd.com also seen in directories; current official = bestelectronics.com.bd per LinkedIn/showroom pages.) |
| Sony Rangs | shop.rangs.com.bd | 0 | Official Sony + LG distributor shop. Category pages (/tv, /fridge, /ac from its sitemap) are JS-rendered; no product prices in fetched HTML. |
| Transcom Digital | transcomdigital.com | 8 (95 found) | Next.js __NEXT_DATA__ product objects with OldPriceValue/PriceValue, photo, deep link, stock. Best source. |
| Minister | ministerbd.com | 8 (51 found) | Magento shop: old-price vs special/offer price. ministerbd.net is corporate/Woo and links into ministerbd.com categories. |
| Marcel | marcelbd.com | 0 | OpenCart-style shop (Walton Group brand); homepage + discovered TV/fridge/AC/washing/kitchen categories all single-price (Tk. X) — no old>new pair. No robots.txt (404). |
| Jamuna Electronics | estorejamuna.com | 8 (52 found) | old-price TK vs product-price TK; "Stock Out" items excluded. Robots: Content-Signal search=yes, use=reference. Note: site's own "% OFF" label sometimes disagrees with its prices (e.g. 29,000→25,025 labelled 15%); we compute percent from the prices. |
| Butterfly (LG) | butterflygroupbd.com | 0 | LG distributor (House of Butterfly); robots.txt fetch 403 — skipped, not bypassed. |
| Electra | electrabd.com | 0 | Verified official (Samsung/Whirlpool/Philips distributor, 42 outlets). Not collected this run (12-shop attempt cap) — next batch. Robots fetch also closed connection once during probing. |
| Fair Electronics | fairelectronics.com.bd | 0 | Verified official (Samsung manufacturer in BD, Smart Plazas). Not collected this run — next batch; site looks corporate/preorder rather than a priced shop. |

Categories: TV 6, Fridge 6, AC 4, Washing Machine 2, Kitchen 3, Other 3
(round-robin diverse selection per shop, highest discount first per category).

## Identity clarifications (important for tiles/labels)

- **"Best Buy" in Bangladesh = RFL Best Buy** (rflbestbuy.com), the RFL Group
  retail chain (350+ outlets, household/kitchen/electronics/grocery).
  It is NOT US Best Buy (bestbuy.com ships US-only). A separate small site
  bestbuy.bd ("operated under BESTCO", Middle Badda pickup) also exists —
  not the RFL chain and not included. **Best Electronics**
  (bestelectronics.com.bd, Zaman Group, ~100+ showrooms, multi-brand) is yet
  another distinct company.
- **Vision** is PRAN-RFL's electronics brand (vision.com.bd; older
  othoba.com storefront references exist). Vision Emporium = its showrooms.
- **LG in BD** has two official channels: Butterfly Group
  (butterflygroupbd.com, LG distributor since 1995) and Rangs Electronics
  (shop.rangs.com.bd, also Sony's official distributor — "Sony Rangs").
  Both are listed; both currently yield 0 collectable offers (403 / JS).
- **Samsung in BD**: samsung.com/bd (official), Fair Electronics
  (manufacturer), Electra + Butterfly + Transcom (distributors/retailers).
  Samsung offers currently come through Transcom Digital listings.
- **Walton**: waltonplaza.com.bd is the online shop; waltonbd.com corporate.
  **Marcel** is a Walton Group brand with its own shop.
- **Minister**: ministerbd.com = shop; ministerbd.net = corporate.

## Next steps / free routes for 0-offer shops

1. Electra + Fair: collect next batch (same collector, move from DEFERRED to SITES).
2. Walton Plaza / Singer / Samsung / Best Electronics / Butterfly (403):
   do not bypass. Options: merchant/affiliate partnership, Facebook page
   offers with permission, or re-check periodically (blocks change).
3. RFL Best Buy / Sony Rangs (JS-rendered): re-check for server-rendered
   pages; otherwise same partnership/Facebook route. No private-API hunting.
4. Vision / Marcel: parsers already handle their price fields; they'll
   populate automatically when a real compare-at/old price appears.
