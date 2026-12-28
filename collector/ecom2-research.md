# E-commerce popular discounted items — ecom2 (2026-12-29)

Collector: `collect_ecom2.py` → `ecom2.json`. Schema = `ecom_gadget_offers.json`
(top-level `generatedAt/note/existingUrlCounts/overlapExcluded/platformTiles/
siteReport/offers`; same offer fields) **plus** `description` on offers
(= listing title verbatim, no invented specs) and `campaignUrl/campaign/
categories/renderTile` on tiles. Gentle ~1 req/s, robots.txt first,
blocked/unreachable = skipped, never bypassed. Cost: ৳0. App not edited,
nothing pushed.

## Result

**33 new real cards** (Othoba 13, Shajgoj 20), all validated: old>new,
discount % recomputes, photo + description + deep link present, 0 duplicates
in file, **0 overlap vs every existing `collector/*.json`** (14 overlapping
sourceUrls found during collection and dropped — includes the prior
8 Othoba + 8 Shajgoj from `ecom_gadget_offers.json`). Discounts 12–66%.
Categories: Beauty & Personal Care 12, Electronics & Appliance 7,
E-commerce 5, Jewellery & Accessories 4, Home & Kitchen 2,
Smartphone & Gadget 1, Baby & Kids 1, Grocery & Food 1.
`validFrom/validTo = null` (no listing page stated dates).

Selection = "popular" proxy only: deepest discounts first, round-robin by
category with per-category/brand caps. No sales/ranking data is published by
either store, so no popularity claim beyond that.

## Lawful route per platform

| Platform | Route | Why |
|---|---|---|
| **Daraz** | Campaign tile only → daraz.com.bd homepage. 1.1 sale 25 Dec–5 Jan per Daraz BD Instagram (2026-12-28); no official campaign URL verified, so homepage link-out. Categories hinted: gadget/clothing/shoes/Samsung store | Affiliate application pending (code never arrived); affiliate agreement bars quoting prices/deals without written approval → **no scraped product cards** |
| **Pickaboo** | Campaign tile → pickaboo.com/product/year-end-sale (Year-End Sale up to 70% off + Nagad cashback, official page; end date not stated) | Affiliate programme exists, not yet joined; terms bar reproducing/copying site content commercially |
| **Cartup** | Campaign tile → blog.cartup.com/cartup-year-end-sale-2026/ (Year End Sale 21–31 Dec 2026, up to 60% flat, official blog) | Affiliate on Affise, not yet joined; terms prohibit commercial use/copying without express written consent |
| **Rokomari** | Tile → rokomari.com homepage (Quick Deal/Today's Deal per third-party Dec 2026 reports; not scraped) | Affiliate portal exists (affiliate.rokomari.io), not joined; robots.txt connection closed 2026-12-29 (403 earlier same day) — skipped, not bypassed |
| **PriyoShop** | Tile only → priyoshop.com | Now a B2B MSME retailer marketplace, not a consumer shop; no consumer affiliate/offers. robots 404 |
| **AjkerDeal** | Tile emitted with `renderTile: false`, `campaignUrl: null` — **do not render** | robots.txt connection closed 2026-12-29; third-party reports claim 2026 shutdown (unverified on an official source). Verify alive before any link-out |
| **Othoba** | **13 cards collected** | robots Allow `/` (admin/search/API disallowed); no anti-scraping clause found; no affiliate programme found → link-out cards |
| **Shajgoj** | **20 cards collected** | robots Allow `/` (account/checkout/api disallowed); no anti-scraping clause found → link-out cards |

## Collection notes / limits

- Othoba: only homepage + `/special-weekly-offer` carry server-rendered
  prices (25 offers found, 8 already known). `/campaign`, `/signature-deals`,
  `/buy1-get1` and category pages (beauty/home-appliances/kitchen/home-decor)
  render prices via JS — `<ins>/<del>` tags are empty in fetched HTML, so
  **0 taken** rather than guessing. Pagination (`?pagenumber=2/3`) returned
  the same 25. That is why no Othoba clothing/shoe/Samsung-phone cards:
  signature-deals advertises TV/smartphone/men's fashion, but prices are not
  verifiable in HTML. Merchant feed/permission is the route for those.
- Shajgoj: 10 category pages fetched (offers/men/tools-accessories/mom-baby/
  personal-care/k-beauty/jewellery/makeup/skin/hair), 125 offers found on the
  final run, 6 already known. Yield varies run to run (125–145).
- Gadget/clothing/shoe/Samsung-store depth therefore comes from the
  Daraz/Pickaboo/Cartup campaign tiles until affiliate approvals land;
  swapping tile `campaignUrl`s for affiliate links is the income step.
  Next affiliate order unchanged: Daraz → Pickaboo → Cartup → Rokomari.

## Integration (parent agent)

- Merge `offers[]` additively (33); render `platformTiles[]` as link-out
  campaign tiles, never in offer counts; honour `renderTile: false`
  (AjkerDeal). PriyoShop tile is B2B — consider hiding from consumer UI.
- Re-run `python3 collect_ecom2.py` to refresh; it re-dedupes against all
  collector JSONs including itself-excluded prior files.
