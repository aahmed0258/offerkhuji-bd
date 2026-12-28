# Perfume segment — research notes (2026-12-28)

Collector: `collect_perfume.py` → `perfume_offers.json`
Schema: same as `tech_offers.json` (`generatedAt` / `note` / `siteReport` /
`offers[]` with shopName, brand, category, title, oldPrice, newPrice,
discountPercent, validFrom, validTo, sourceType, sourceUrl, imageUrl,
conditions, lastChecked, isReal) **plus one extra field `subtype`**
(Attar / Oud / EDP / EDT / Body spray / Deodorant / Body mist / Cologne /
Perfume, derived only from title wording). `category` is always `"Perfume"`.
Segment includes perfume + body spray + attar + deodorant fragrance items.
Excluded: bukhoor/incense/candles, empty atomizers, non-fragrance combo
kits (shampoo / face wash / shower gel / lip balm), sold-out cards, and
discount pairs >70% (usually variant/tester price mismatches).
Cap 8 offers/shop, max 5 pages/shop, robots.txt first (crawl-delay
honoured — BPIB asks 5s), ~1 req/s otherwise, honest UA. 403 /
bot-challenge / unreachable shops are skipped, never bypassed.
No validity dates were stated on fetched listing pages, so
validFrom/validTo are null.

## Result of final run (2026-12-28 22:13 +06)

**40 real offers, 5 shops × 8.** Subtypes: EDP 15, Oud 5, EDT 5,
Perfume 5, Body spray 3, Cologne 3, Attar 2, Deodorant 2.
All offers validated: oldPrice > newPrice, discountPercent recomputes,
photo + deep link present, no duplicate sourceUrls.

## Attempted shops (10) — domains verified by web search 2026-12-28

| Shop | Verified site | Outcome |
|---|---|---|
| Perfume BD (Perfume Bangladesh) | perfume-bd.com | ✅ 8 offers (49 found) |
| FragranceBD | fragrancebd.com | ❌ robots.txt fetch 403 Forbidden (earlier probe: connection closed) — skipped, not bypassed |
| Shajgoj | shop.shajgoj.com/product-category/perfume (+ perfume-cologne) | ✅ 8 offers (37 found) |
| Perfume Shop BD | perfumeshop.com.bd | ❌ robots.txt fetch 403 Forbidden (earlier probe: connection closed) — skipped, not bypassed |
| Perfume Center | perfumecenter.com.bd | ✅ 8 offers (17 found; discovered /category/attar link 404s on their site) |
| Al Haramain BD | shop.alharamainperfumes.com/bangladesh/ → redirects to www.alharamainperfumes.com.bd | ✅ 8 offers (52 found; attar + deodorant categories) |
| ScentBD | scentbd.com | ❌ robots.txt fetch: connection closed without response — skipped |
| BPIB (Buy Perfume in Bangladesh) | buyperfumeinbangladesh.com | ✅ 8 offers (16 found; robots crawl-delay 5 honoured) |
| Arabian Shelf | arabianshelf.com | ❌ robots.txt fetch HTTP 522 — skipped |
| Scent Zone BD | scentzonebd.com | ❌ robots.txt fetch: connection closed without response — skipped |

Robots notes: perfume-bd.com and perfumecenter.com.bd serve Cloudflare
managed robots with `Content-Signal: search=yes, ai-train=no, use=reference`
and `Allow: /` — link-out search/reference use is consistent with that;
no training use. Shajgoj robots allows `/` (disallows account/checkout/api
only). Al Haramain robots allows `/` (Magento utility paths disallowed).

## Candidates checked but NOT collected (no BD official shop site verified)

- **Perfume Paradise** — no Bangladesh official shop website found.
  perfumeparadise.com prices in USD (non-BD store). BD presence is a
  seller on Cartup (marketplace) — affiliate route later, not scraped.
- **Aromatix** — no BD shop by this name. Aromatix is a French Avenue
  fragrance line and a non-BD shop (shoparomatix.com). **Aromatica**
  (aromatica.one) is a different BD decant shop — not attempted this round,
  could be added later if Iqbal wants decants.
- **Perfumance** — real BD attar brand (since 2014), but no own official
  shop website found; sold via Rokomari marketplace — not scraped.
- **Arabian Oud BD** — no BD official Arabian Oud shop site; the brand is
  sold by Perfume Center, Scent Zone BD, Wazih, Obsidian Co. etc.
  Arabian Oud offers can come through those shops when reachable.
- **Paris Perfume** (parisperfumebd.com) — verified BD shop, but the probe
  returned a bot-challenge page ("One moment, please...") — not bypassed,
  not in the collector's shop list.

## Other BD perfume sellers seen in search (not attempted this round)

MMC Luxury Perfume BD (mmcluxuryperfumebd.com), Perfume Nation BD
(perfumenationbd.com), Fragrantica Bangladesh (fragranticabangladesh.com),
FragWave BD (fragwavebd.com), UKShop (ukshop.com.bd), Wazih (wazih.com.bd,
Arabian Oud attars), Arabian Nights (anperfumes.com, attar/oud, Tangail),
Aromatica (aromatica.one, decants), Sundora (sundora.com.bd/perfume).
Good candidates to replace the 5 unreachable shops in a later round.
