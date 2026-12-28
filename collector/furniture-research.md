# Furniture segment research — OfferKhuji BD (2026-12-28)

Collector: `collect_furniture.py` → `furniture_offers.json`
(tech_offers.json offer schema + top-level `shops` list).
Run 2026-12-28 22:44 +06: **16 real offers from 2 of 11 attempted shops**
(cap 8/shop). Categories: Table 4, Wardrobe 4, Other 3, Sofa 2, Chair 2,
Bed 1. No app edit, no push (per task).

## Rules applied

- Official shop websites only; domains verified by web search 2026-12-28.
- robots.txt read first per shop; crawl-delay honoured; ~1 req/sec;
  max 6 pages/shop; category pages discovered from links on fetched pages.
- 403 / bot-challenge / security-check = skipped, never bypassed.
  A 404 robots.txt (Regal) = no robots file, no rules; an empty
  robots.txt (Partex) likewise. Unreachable robots (Living Room) = skip.
- Only explicit old > new price pairs with photo + deep link kept.
  A "% off" badge with one price is **not** converted into an invented
  old price (Brothers listing cards show that, but its embedded payload
  states both prices explicitly — see below).
- `validFrom`/`validTo` null unless the site states dates. Brothers
  states `fg_discount_end_date` = 2026-12-31, so its offers carry
  `validTo: 2026-12-31`. Otobi states no dates → null.
- Mattress/bedding/pillow/curtain/decor excluded. Divan → Sofa,
  almirah → Wardrobe, bedside/dressing/center table → Table,
  rack/cabinet/showcase → Other.

## Shops list (for app shop tiles)

`furniture_offers.json` → `shops`: every attempted shop with
`name` / `url` / `offerCount` / `status`, including 0-offer shops, so the
app can render tiles with an honest "currently no discount" empty state
(`offerCount: 0`). `siteReport` carries the same shops with pages,
discovered URLs, robots outcome and fetch errors.

| Shop | Official site | Offers | Status / why |
|---|---|---:|---|
| Otobi | https://otobi.com/ | 8 | Worked. WooCommerce `<del>old</del><ins>new</ins>` on homepage (11 found, 8 kept, all 20% off). Its `/offers/` page itself lists no priced products. |
| Nadia Furniture | https://www.nadiafurniture.com/ | 0 | Odoo shop; beds/sofa/chair/wardrobe category pages show a single price only (no `<del>` pair) in fetched HTML. |
| Hatil | https://hatil.com/ | 0 | Category pages show "Starts from BDT …" single prices only; no old/new pair. Some menu hrefs are truncated slugs ending in `-`. |
| Akhtar Furnishers | https://akhtar.com.bd/ | 0 | Shop + category pages show "START FROM BDT …" single prices; payload `minDiscountedPrice` was 0 on sampled cards. (Search also surfaced akhtarfurnishers.com; akhtar.com.bd is the live shop titled "Akhtar Furnishers".) |
| Partex Furniture | https://www.partexfurniture.com/ | 0 | Magento catalogue; sofa/chair/table/almirah pages show final price only, no old-price/special-price pair. robots.txt empty. |
| Regal Furniture (RFL) | https://regalfurniturebd.com/ | 0 | Verified RFL/BBML brand site, but Nuxt SPA: homepage and `/c/products`, `/c/sofa`, `/c/bed-0248` etc. render "Loading .." with no prices in fetched HTML. No robots.txt (404). Past coupon promos seen in search are not current product price pairs — not used. |
| Brothers Furniture | https://www.brothersfurniture.com.bd/ | 8 | Worked. `/all-discounted` + homepage flash-sale payload (Nuxt `__NUXT_DATA__`) states `fg_up` (old), `fg_up_final` (new), photo, slug and end date 2026-12-31 explicitly (16 found, 8 kept; 30–45% off). Robots: `Allow: /`, Content-Signal `search=yes, ai-train=no, use=reference` — this is search/reference link-out, not training. |
| Living Room | https://livingroombd.com/ | 0 | Not verified as a furniture brand: search describes livingroombd.com as a bedding/home-decor shop (bedsheets/comforters). Robots fetch failed (connection closed) and homepage probe returned a "Security Check Required" page — skipped, not bypassed. Keep tile only if Iqbal confirms this is the intended shop. |
| JMG Furniture | https://jmg.furniture/ | 0 | Verified (jmg.furniture; also jmg-bd.com on LinkedIn). WooCommerce shop/sofa/bed/chair/table pages show no old/new pair (most cards show no price in fetched HTML). |
| ISHO | https://www.isho.com/ | 0 | Verified official site (isho.com; older references to isho.com.bd). Robots readable, homepage returned HTTP 403 — skipped, not bypassed. |
| Navana Furniture | https://www.navanafurniture.com/ | 0 | Extra verified brand beyond the named list. WooCommerce shop/sofa/bed/chair/table pages show single prices only, no `<del>` pair. |

## Notes for app integration (parent agent)

- Segment key suggestion: `furniture`; offer fields match tech schema
  (`shopName`, `brand`, `category`, `title`, `oldPrice`, `newPrice`,
  `discountPercent`, `validFrom`, `validTo`, `sourceType`, `sourceUrl`,
  `imageUrl`, `conditions`, `lastChecked`, `isReal`).
- Render shop tiles from `shops` (all 11); `offerCount: 0` → honest
  "currently no discount" empty state, still link out to `url`.
- Brothers offers expire 2026-12-31 per the site; collector drops
  offers whose stated end date has passed on re-run.
- Re-run cadence: same 6-hourly collector pattern as other segments;
  expect most brands to stay 0 until they run a priced sale — that is
  honest, not a collector failure. Regal/ISHO/Living Room need a
  JS-rendered or unblocked route before they can yield offers; do not
  bypass their protections.
- Other verified BD furniture brands not attempted this round (could
  add later): Hatim Furniture (hatimfurniturebd.com), HI-TECH
  (hi-tech.com.bd), Opera Furniture (operafurniture.com.bd).
