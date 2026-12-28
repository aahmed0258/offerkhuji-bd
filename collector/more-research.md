# More shops (gap-fill) — research notes (2026-12-29)

Collector: `collect_more.py` → `more_offers.json`
(schema = electronics_offers.json/offers.json offer fields PLUS `segment`
(electronics|fashion|watch), `city`, `area`; top-level `shops` lists EVERY
attempted shop with name/segment/url/area/offerCount/status for honest
"currently no discount" tiles; `siteReport` has per-shop detail).
Cap 8 offers/shop, max 5 pages/shop, ~1 req/sec, robots.txt first,
403/bot-challenge/connection-failure = skip, never bypass, never invent.
Seeds = homepage only; sale/category pages discovered from homepage links.
Only verifiable old>new pairs with photo + product deep link;
validFrom/validTo = null (no fetched page stated validity dates).
Offers already present (same sourceUrl) in another collector JSON are
excluded — this run: overlapExcluded = 0.

## Result: 69 offers, 31 shops attempted (10 worked, 21 zero)

- Electronics: 28 offers (Electra 8, Electronics Bangladesh 8,
  Dream Electronics BD 8, Digico 4)
- Fashion: 25 offers (La Mode 8 shoes, Pride Limited 8, Legacy Sneakers 5,
  Crescent Footwear 4 accessories)
- Watch: 16 offers (Time Park 8, Fastrack BD 8)
- Categories: Shoes 13, Watch 13, TV 7, Fridge 5, AC 5, Other 8,
  Accessories 7, Panjabi 3, Washing Machine 2, T-Shirt 2, Clothing 2,
  Kitchen 1, Dress 1

## Already 0-tiles — NOT re-attempted (from electronics_offers.json, 2026-12-28)

These were already attempted and are already in that file's `shops` list
with offerCount 0, so this batch did not hammer them again:
Vision (single price, compareAtPrice null), Walton (403),
**Singer BD (robots 403), Samsung BD (robots 403), RFL Best Buy (JS SPA),
Best Electronics (robots 403), Sony Rangs (JS), Marcel (single price),
Butterfly/LG (robots 403)**. Transcom/Minister/Jamuna already have offers.
Electra + Fair were the two *deferred* 0-tiles — both attempted now:
Electra worked (8), Fair still unreachable (below).

Brand-shop clarifications: **Hitachi / Hisense / TCL / Sharp have no own
priced BD shop found.** Hitachi is sold via Transcom + Electronics
Bangladesh (a Hitachi fridge offer was collected there), Hisense via Fair
Electronics + Electronics Bangladesh (Hisense AC collected), TCL via DX
Group retailers (TCL TV collected at Dream Electronics), Sharp/GENERAL
via Esquire Electronics (0 collectable, below), Haier via Electronics
Bangladesh (its official online partner; Haier washer collected) +
Daraz/Pickaboo. Do not create tiles with invented brand-shop URLs for
Hitachi/Hisense/TCL/Sharp — use the retailer tiles.

## Electronics attempted

| Shop | Site | Offers (found) | Status / why |
|---|---|---|---|
| Electra | electrabd.com | 8 (38) | Worked. `<del>old</del><span>new</span>` cards, title after price. Samsung/Whirlpool/Electra TV/fridge/AC/washing. Was deferred 0-tile — now populated. |
| Fair Electronics | fairelectronics.com.bd | 0 | Robots fetch: remote end closed connection (both runs) — skipped, not bypassed. Keep 0-tile; re-check later. |
| Esquire Electronics | esquireelectronicsltd.com | 0 | Homepage fetched (110KB), no prices in HTML (corporate/JS). Sharp/GENERAL distributor; offers are FB/showroom-led. 0-tile. |
| Electronics Bangladesh | electronicsbangladesh.com | 8 (68) | Worked. Next.js RSC product JSON (price/old_price/media/link), image resolved from real `<img>` URL. Mirpur ECB Chattar. Hitachi/Hisense/Haier/Samsung/Philips offers. |
| Digico | digico.com.bd | 4 (4) | Worked, small: trimmer + 1MORE TWS. Brand-listing cards (e.g. "LG LG" → /lg/) rejected as non-product links. One discovered URL 404'd. |
| Dream Electronics BD | drm.com.bd | 8 (29) | Worked. Sony/TCL/Xiaomi TV, Haier freezer, Midea/Xiaomi AC (+2 AC remotes in Other). Category slugs like /haiko-price-in-bd rejected. |
| Miyako | miyako.com.bd | 0 | Pages fetched incl. /large-appliances/eid-offer; no prices in HTML. Search snippet said online store temporarily unavailable, showrooms only. 0-tile. |
| Super Star (SSG) | ssgeshop.com | 0 | Homepage JSON has price/discounted_price (e.g. LED 660→296) but NO verifiable product deep link or photo URL in fetched HTML (relative thumbnail/slug only) — not constructed/invented. 0-tile until links are server-rendered. |
| Haier BD | haier.com/bd | 0 | Official brand site, single model prices, sales via partners. 0-tile (offers via Electronics Bangladesh tile). |
| Energypac Electronics | energypacelectronics.com | 0 | Corporate electrical/lighting site, no priced shop. 0-tile. |

## Shoes attempted (beyond Bata/Apex/Step/Lotto/Vibrant/ChoronJugol/SSB/Kashas)

| Shop | Site | Offers (found) | Status / why |
|---|---|---|---|
| Bay Emporium | amarbay.com | 0 | Retry (was 0 in tech_offers.json): 1.6KB SPA shell only, no products/prices server-rendered. 0-tile. |
| Orion Footwear | orionfootwearltd.com | 0 | Retry (was 0): shop page JSON single price, discount_price=0 on sampled products — no verifiable discount running in fetched HTML. 0-tile. |
| Walkar Footwear | walkarfootwear.com | 0 | Domain redirects to othoba.com/walkar-fashion (PRAN-RFL/Othoba storefront); no old>new pair extracted. Not collected as Othoba (marketplace). 0-tile, link-out to Walkar domain. |
| Leatherex | leatherex-fashion.com | 0 | Robots fetch: remote end closed connection — skipped, not bypassed. 0-tile; re-check. |
| Footloose BD | footloosebd.com | 0 | Homepage fetched, no price pairs in HTML (JS/single). 0-tile. |
| Crescent Footwear | crescentfootwear.com | 4 (4) | Worked but only Gents Wallets (Accessories) had old>new in fetched pages — no shoe discount found this run. New Elephant Road. |
| Legacy Sneakers | legacysneakersbd.com | 5 (5) | Worked. Nike/Under Armour slides, Woodland, Jordan, Clarks. Chattogram Kazir Dewri. Not Legacy Footwear PLC. |
| La Mode | lamodebd.com | 8 (36) | Worked. Shopify Price--highlight/Price--compareAt; 999-sale + heels collections. Women's footwear, Banani. |
| Pegasus Shoes | pegasusshoes.com.bd | 0 | Robots fetch: remote end closed connection — skipped. Manufacturer; 0-tile, re-check. |

## Fashion / watch popular missed

| Shop | Site | Offers (found) | Status / why |
|---|---|---|---|
| Pride Limited | pride-limited.com | 8 (25) | Worked. Magento displayed final vs displayed Regular Price (data-price-amount disagreed with display, e.g. 1400 vs Tk 2,150 — displayed text used). Some displayed pairs = 70% off. |
| Raw Nation | rawnation.net | 0 | Offers/category pages fetched; no old>new pair in HTML. 0-tile. |
| Plus Point | pluspoint.com.bd | 0 | Shopify; sampled cards sale price = regular price (empty compare-at `<s>`) — no verifiable discount on fetched pages. 0-tile. |
| Top Ten Mart | toptenmartltd.com | 0 | Shopify collections fetched; no old>new pair extracted. 0-tile. |
| HOOR | hoor.com.bd | 0 | Woo variations display_price = display_regular_price on sampled items — single price. 0-tile. |
| Fascino | fascinobd.com | 0 | Homepage + brand page fetched; no price pairs (JS). 0-tile. |
| Tangail Saree Kutir | tskbd.com | 0 | Category pages fetched; no old>new pair. 0-tile. |
| Gorur Ghash | gorurghash.com | 0 | Shop page fetched; no old>new pair. 0-tile. |
| Time Zone | timezonebd.com | 0 | Homepage only 7.3KB shell (JS) — no products/prices server-rendered despite being the big watch chain. 0-tile; FB/merchant route. |
| Time Park | timepark.com.bd | 8 (82) | Worked. Shopify; Casio/Curren/Naviforce. Dhanmondi. |
| Fastrack BD | fastrackbd.com | 8 (44) | Worked. Woo; G-Shock/Titan/Fastrack/Casio + straps (Accessories). Authorization claim not verified — shop-name label only. |
| Casio BD (Japan Timepiece) | casio.com.bd | 0 | Single ৳ prices only in fetched HTML. Seller is Japan Timepiece — do not label official Casio. 0-tile. |

## 0-discount shops for tiles (21 from this batch)

Electronics: Fair Electronics, Esquire Electronics, Miyako,
Super Star (SSG), Haier BD, Energypac Electronics.
Fashion/shoes: Bay Emporium, Orion Footwear, Walkar Footwear, Leatherex,
Footloose BD, Pegasus Shoes, Raw Nation, Plus Point, Top Ten Mart, HOOR,
Fascino, Tangail Saree Kutir, Gorur Ghash.
Watch: Time Zone, Casio BD (Japan Timepiece).
(All are in `more_offers.json` → `shops` with offerCount 0 + status.
Plus the pre-existing electronics 0-tiles listed above — do not duplicate
Singer/Samsung/RFL Best Buy/Sony Rangs/Marcel/Butterfly/Best Electronics/
Vision/Walton; Electra's old 0-tile should be replaced by its 8 offers,
Fair's 0-tile status updated to unreachable.)

## Method / honesty notes

- Domains: shoe/fashion/watch from missing-shops.csv (researched
  2026-12-28); electronics verified by web search 2026-12-29
  (Esquire = Sharp/GENERAL distributor, Electronics Bangladesh = Haier
  official online partner, Miyako online store temporarily unavailable).
- New parsers added for this batch: Electra del+span, Electronics
  Bangladesh RSC JSON, Pride Magento displayed prices, Shopify
  price-item/Price--compareAt; single-quoted hrefs; listing/brand/
  category-slug and title↔slug mismatch rejection.
- Discounts capped at 70%; percent computed from prices, not site labels.
- Prices are shops' own listed old vs new at lastChecked; validity
  dates were not stated on fetched pages (null).
- Next steps: re-check Fair/Leatherex/Pegasus (connection failures may
  clear); Bay/Time Zone/Esquire/Fascino need JS/merchant/FB-permission
  route; SSG needs server-rendered product links before collecting.
