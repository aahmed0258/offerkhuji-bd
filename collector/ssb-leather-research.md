# SSB Leather (Bangladesh) — verification & collection research

Checked: 2026-12-28 evening (+06), research only. No app/collector files edited.
Output: `collector/ssb_offers.json` (12 offers, same schema as `tech_offers.json`).

## Verdict

**Verified — collectable.** SSB Leather is a real Bangladeshi leather-goods brand
(founded 2019, sister concern of Shaver Shop Bangladesh) with a working official
e-commerce site at **https://ssbleather.com/** showing many genuine old > new
discount prices with product photos and deep links. 106 verifiable discount
candidates were found; 12 diverse offers were extracted (project cap is 8–12/shop).
**Bags: 0 verifiable offers** — bag category pages render no products in fetched
HTML (see below), so no bag offer was invented.

## Official-site evidence

- LinkedIn company page lists website `https://ssbleather.com/`, HQ Dhaka,
  founded 2019, "sister concern of Shaver Shop Bangladesh", producing
  wallets, bags, belts, shoes.
- Site footer/contact (fetched live): Banani Showroom, House No. 49, Road No. 11,
  Block H, Banani, Dhaka-1213; phone 09610-957957; support@ssbleather.com.
  The same address/phone/email appear in independent directory listings
  (bangladeshbusinessdir.com) and in search-indexed product pages.
- Facebook presence describes itself as the official page since 2019 and links
  "Shop Now: https://ssbleather.com". SSB also sells via Daraz/Rokomari, but
  those are marketplaces — not used here (link-out should go to the official site).
- **Not official / not used:** `leatherssbdemo.sellifybd.com` — a demo copy with
  placeholder contact details (support@leatherdemo.com). Its prices were ignored.
- A search-indexed duffle-bag product
  (`/product/ssb-genuine-leather-duffle-bag-sb-tb312-maroon`, was ৳12,999 → ৳11,999,
  out of stock in the snippet) now returns **HTTP 404** live — excluded.

## Robots / method

- `GET https://ssbleather.com/robots.txt` → **HTTP 404** (no robots.txt published,
  i.e. no crawl restrictions stated). No 403/bot challenge encountered; nothing bypassed.
- Fetched gently (~1 request/sec, honest `OfferKhujiBD-collector` UA), 11 listing
  pages + 1 product-page spot check + 1 image HEAD check (200, image/webp).
- Site is Next.js, server-rendered on the pages that matter. Each product card
  carries `data-price` (old), `data-discount` (sale price), `data-offer-end`
  (flash-sale countdown end), `data-slug`, `data-name`, `data-image`.
  **Every kept offer was cross-checked:** the visible sale price and struck-through
  old price in the card HTML match the data attributes (0 mismatches across all
  116 unique cards). Photo URL = `https://ssbleather.com/media/<data-image>`;
  deep link = `https://ssbleather.com/product/<slug>`.
- Spot check: `/product/black-leather-loafers-for-men-s1247` live shows
  ৳1,350 / ৳1,800, "25% OFF", cow leather, sizes 39–44 — matches its listing card.

## Pages fetched

| Page | Cards | Unique products | Note |
|---|---|---|---|
| `/` (home) | 70 | 53 | flash sale + new arrivals + gift vouchers |
| `/offered/product` | 90 | 90 | **best seed page** — all flash-sale offers |
| `/shoes` | 16 | 16 | |
| `/wallet` | 9 | 9 | |
| `/belt` | 4 | 4 | |
| `/accessories-ivl0q` | 3 | 3 | earbuds cover, insoles |
| `/bags`, `/bags/mens-bags/backpack`, `/bags/womens-bags`, `/bags/mens-bags/executive-bags` | 0 | 0 | "No products match your filters" in fetched HTML (client-side filter, price filter shows ৳0–৳1) |
| `/shop` | 0 | 0 | "Showing all 0 results" server-side — do not use as seed |

## Counts

- Unique product cards across all pages: **116**, all with old > new.
- Excluded: **10 gift-voucher cards** (৳1,000–৳20,000 face value at 10% off — not leather goods).
- **Verifiable candidates: 106** — Shoes 90, Wallet 9, Belt 4, Accessories 3, **Bag 0**.
- Discount range among candidates: ~10% to 60% (top: Leather Slide Sandal
  SB-S1134, ৳2,500 → ৳999).
- Extracted into `ssb_offers.json`: **12** (7 Shoes incl. sandal/half-shoe/loafer/
  casual/formal/boots/sneaker, 2 Wallet, 2 Belt, 1 Accessories), chosen for
  discount strength + type diversity, sorted by discount %.

## Validity dates — handle with care

- 90 of 106 candidates carry a flash-sale countdown ending **2026-12-29**
  (mostly 11:30 +06). Those got `validTo: "2026-12-29"` and a conditions note
  with the exact end time. **These offers expire fast — re-collect before/after
  2026-12-29 11:30 or they will show as ended.** The countdown appears to roll
  (search snippets from earlier days show similar "Offer ends in …" timers), so a
  scheduled re-collect from `/offered/product` is the right long-term route.
- Other cards have `data-offer-end` = `1970-01-01 06:00:00` (epoch = unset),
  blank, or already past (e.g. 2026-12-19 for two Chelsea boots whose discounted
  price is still displayed). Those were treated as **no stated validity**
  (`validFrom/validTo = null`) — dates were never invented. `validFrom` is null
  throughout; the site does not state start dates.

## Integration notes for the owning agent

- Schema matches `tech_offers.json` exactly (top-level `generatedAt/note/siteReport/offers`;
  same 15 offer fields in the same order). `shopName: "SSB Leather"`;
  `brand` is "SSB Leather" except the Monfia sneaker (`brand: "Monfia"` — SSB's
  sub-brand, also listed under the site's brand menu with Aaj/Slick).
- Category vocabulary used: `Shoes` (as in fashion `offers.json`, not tech's
  `Shoe`), `Wallet`, `Belt`, `Accessories`. Map on integration if the app expects
  a single category set; Wallet/Belt may belong under a future "Leather Goods"
  grouping. No `Bag` offers exist yet — if bag coverage is wanted, it needs the
  client-side category API or merchant/Facebook submission, not scraping of the
  empty server-rendered bag pages.
- If more than 12 SSB offers are wanted, re-run collection against
  `/offered/product` (90 cards) + `/wallet` + `/belt` using the card
  data-attributes described above; do not seed from `/shop` or `/bags*`
  (0 server-rendered products).
- Prices are BDT, as displayed; no VAT note was stated on the cards, so none was added.
