# E-commerce + gadget shops — research & collection (2026-12-29)

Collector: `collect_ecom_gadget.py` → `ecom_gadget_offers.json`
Schema = `gadgetshops_offers.json` offer fields **plus `segment`**
(`"gadget"` | `"ecommerce"`) on every offer, plus a top-level
`platformTiles[]` for link-out-only platforms. Cap 8/shop, max 5 pages/shop,
robots.txt first (403/unreachable = skip, never bypassed; 404 = no rules),
~1 req/sec, honest UA. Only verifiable old>new pairs with photo + product
deep link; `validFrom/validTo = null` (no page stated dates). Duplicates vs
**all** existing `*_offers.json` / `offers.json` sourceUrls excluded.
App not edited, nothing pushed (per task). Cost: ৳0.

## Result (run 2026-12-29 00:17 +06)

**66 new offers** (gadget 50, ecommerce 16), 0 duplicates in file,
0 overlap with existing files, all validated (old>new, % recomputes,
photo + deep link present). Plus **7 link-out platform tiles**.

| Shop | Segment | Found | Output |
|---|---|---|---|
| Othoba | ecommerce | 25 | 8 |
| Shajgoj (makeup/hair/skin-care; perfume already collected) | ecommerce | 72 | 8 |
| Alpha Gadget | gadget | 6 | 6 |
| Phone Sell BD | gadget | 18 | 8 |
| GadgetHubz | gadget | 14 | 8 |
| Gadget Hub One | gadget | 104 | 8 |
| Cell Tech BD | gadget | 12 | 8 |
| Pochondo Shop | gadget | 4 | 4 |
| RSM International | gadget | 31 | 8 |

Categories: Audio 13, Gadget 10, Accessories 10, Watch 9, Smartphone 8,
Beauty & Personal Care 7, E-commerce 6, Home & Kitchen 2,
Electronics & Gadget 1.

## A) E-commerce platforms — affiliate / robots / terms / lawful route

Offers were **NOT scraped** from marketplaces with affiliate programmes
and/or terms restricting commercial reproduction. They are emitted as
`platformTiles` (name, homepage URL, affiliate status/URL, lawful route,
robots summary, `collectOffers: false`) for the app to render as link-out
tiles; product offers should only be added with approved affiliate links.

| Platform | Affiliate | Robots (2026-12-29) | Terms / lawful route |
|---|---|---|---|
| **Daraz** (daraz.com.bd) | Programme exists; Iqbal's application **pending** (verification code never arrived, postponed 2026-12-28). Official page: daraz.com.bd/wow/i/bd/help-pages/daraz-affiliate-program | Allows `/` except checkout/customer/cart/catalog/wow-camp etc. | Affiliate agreement bars quoting prices/deals/offers unless Daraz approves in writing → **affiliate links only after approval, no scraped offers** |
| **Pickaboo** (pickaboo.com — Iqbal's "Bikabo") | Affiliate Partner Programme exists (unique code/link; commission rate not public). Apply via footer "Pickaboo Affiliate" link | Allows `/` for `*` except catalog/customer/checkout etc.; `meta-externalagent` disallowed | Terms bar reproducing/duplicating/copying/exploiting site content → **affiliate code/link only** |
| **Cartup** (cartup.com) | Programme on Affise (cartup.affise.com) + footer "Join the Cartup Affiliate Program"; category rates 3.40–15.90% per a shared rate card (**unverified** on official page) | Allows `/` except cart/checkout/auth/search/query strings | Terms: commercial use / copying site content prohibited without express written consent → **affiliate links only** |
| **Rokomari** (rokomari.com) | Affiliate portal exists (affiliate.rokomari.io); rates/payout not public, dashboard only | **403 Forbidden** — skipped, not bypassed | **Affiliate links only** |
| **PriyoShop** (priyoshop.com) | No public consumer affiliate found | 404 (no robots.txt) | Site is now a **B2B retailer marketplace** ("B2B Marketplace in Bangladesh with embedded finance") — not a consumer offer source → tile only |
| **Othoba** (othoba.com, PRAN-RFL) | No official affiliate programme found (only third-party network listings) | Allows `/` (admin/search/API disallowed) | Terms page has no anti-scraping/reproduction clause found 2026-12-29 → **offers collected, link-out** (8) |
| **Shajgoj** (shop.shajgoj.com) | No public affiliate programme found (influencer/brand programmes only) | Allows `/` (account/checkout/api disallowed) | Terms page: no anti-scraping clause found → **offers collected, link-out** (8 new beauty; perfume already in perfume_offers.json) |
| AjkerDeal (ajkerdeal.com) | No public affiliate verified | Unreachable (connection closed) — skipped | Tile only; needs permission/affiliate |
| Chaldal (chaldal.com) | No public affiliate verified | Timeout — skipped | Tile only; grocery already covered by superstore segment |

Next affiliate steps for Iqbal (unchanged order): finish Daraz approval →
Pickaboo footer application → Cartup Affise → Rokomari portal. Until then
the tiles link to homepages with no tracking; do not add scraped
Daraz/Pickaboo/Cartup/Rokomari product prices.

## B) Phone / gadget shops

- **Sumash Tech** (sumashtech.com, confirmed chain; site printed on its own
  Facebook posts) — robots.txt **403**, skipped, not bypassed (same as
  2026-12-28). Needs merchant permission/feed or Facebook-page route.
- **Kry International** (kryinternational.com) — robots allows `/`
  (Content-Signal: search=yes, ai-train=no, use=reference; this collector is
  reference/link-out, not training). Homepage + phone/watch/audio/accessories
  category pages fetched: embedded JSON `discountPrice` is a discount
  *amount* (8,000/10,000 on ~৳195–200k iPhones, 0 elsewhere; 245 pairs
  checked) with **no visible selling price** in fetched HTML to verify the
  resulting price → **0 offers taken**, as before. Merchant feed/permission
  is the route for Kry.
- **Gadget Kingdom** — real shop: Gadget Kingdom Bangladesh, Jamuna Future
  Park Level-4 Block-C Shop 28/B, Facebook page `gadgetkingdombd`. But
  gadgetkingdom.com still serves a **114-byte parked/lander shell** — no
  collectable website. Facebook-page route only, with permission.
  (Not to confuse with **Gadget King BD**, Bashundhara City Basement-2,
  gadgetkingbd.com — domain still resets connections at robots.txt, skipped.)
- **Rio International / Grabee** — already collected 2026-12-28
  (gadgetshops_offers.json, 8 each); not recollected here.
- **Alpha Gadget** (alphagadget.com.bd) and **Phone Sell BD**
  (phonesell.com.bd) — both reset connections on 2026-12-28; robots and
  homepages now readable → **6 and 8 offers** collected.
- New shops verified by web search and collected: **GadgetHubz**
  (gadgethubz.com, 8), **Gadget Hub One** (gadgethub1.com, Savar, 8),
  **Cell Tech BD** (celltechbd.com.bd, Bashundhara/Jamuna/Mirpur/Uttara, 8;
  no robots.txt), **Pochondo Shop** (pochondoshop.com, same mall chain
  footprint, 4), **RSM International** (rsm.com.bd, Jamuna Future Park, 8).
- Attempted, 0 verifiable offers: **Mobile Club BD** (mobileclub.com.bd,
  Jamuna + Khulna; homepage JS-rendered, no price pairs in HTML) and
  **iStock BD** (istockbd.com, Apple shop Jamuna + Bashundhara; single
  prices only, no old/new pairs). Retry later or merchant permission.

## Notes for integration (parent agent)

- Additive file: merging adds 9 new shop names (Othoba, Shajgoj-beauty,
  Alpha Gadget, Phone Sell BD, GadgetHubz, Gadget Hub One, Cell Tech BD,
  Pochondo Shop, RSM International) and 66 offers; route by `segment`
  (gadget → Gadget & Tech, ecommerce → its own section or Beauty/Home).
- `platformTiles` is separate from `offers` — render as "shop on Daraz /
  Pickaboo / Cartup / Rokomari…" link-out tiles, swap URLs for affiliate
  links once Iqbal is approved. Never merge tiles into offer counts.
- RSM has two same-title variant pairs at different prices (distinct product
  URLs) — kept deliberately.
- Sumash/Kry/Gadget Kingdom/Gadget King BD/Mobile Club/iStock need merchant
  permission, a feed, or a later retry; nothing was bypassed.
