# Gadget shops expansion — research (2026-12-28)

Collector: `collect_gadgetshops.py` → `gadgetshops_offers.json` (schema = `tech_offers.json`).
Cap 8/shop, robots.txt first (403/unreachable = skip, never bypassed), ~1 req/sec,
only verifiable old>new pairs with photo + deep link. Offers whose `sourceUrl` already
exists in `gadget_offers.json` / `tech_offers.json` / `local_offers.json` are excluded
and counted as overlap. App not edited, nothing pushed (per task).

## Name verification (web search, 2026-12-28)

- **Gadget Kingdom** — real shop: Gadget Kingdom Bangladesh, Jamuna Future Park
  Level-4 Block-C Shop 28/B (directory listings + its Facebook page). BUT
  `gadgetkingdom.com` currently serves a parked lander redirect (`/lander`, 114-byte
  shell) — no collectable website. Not to confuse with:
- **Gadget King BD** — different real shop, Bashundhara City Basement-2 Shop 120,
  large Facebook following; its own posters print `www.gadgetkingbd.com`. That domain
  reset connections to the collector (robots + homepage) — skipped, not bypassed.
- **"Six Master"** — no Bangladeshi gadget/phone shop of this name could be verified.
  Nearest real names found: Mobile Masters (Narayanganj, mobilemastersbd.com),
  Gadget Master (repair/accessories shop), Master Tech (accessories shop). None is a
  clear match, so nothing was invented or collected under this name. Ask Iqbal which
  shop he meant.
- **"Careway"** — no Bangladeshi gadget/phone shop of this name could be verified.
  Nearest real "Care" name: **Rio Care** (riocare.com.bd), Rio International's
  smartphone repair/service centre, Bashundhara City Level-5 Block-A Shop 43-44 —
  a service centre, not a discount-offer shop, so not collected.
- **Kry** = **Kry International** (kryinternational.com), confirmed: Bashundhara City +
  Jamuna Future Park branches, 17 showrooms listed. Robots allows `/` for `*`
  (Content-Signal: search=yes, ai-train=no, use=reference). Category pages are
  JS-rendered shells; homepage embeds product JSON where `discountPrice` looks like a
  discount *amount* (8000 on a 199,999 iPhone 18 Pro Max), but no visible price in the
  fetched HTML verifies the resulting selling price — so, as before, no Kry offers taken.
- **Sumash** = **Sumash Tech** (sumashtech.com), confirmed chain (Bashundhara City,
  Jamuna, Barishal, Bogura, Rangpur, Narayanganj…). Robots/homepage return 403 to the
  collector — skipped, not bypassed (same as earlier gadget run).
- **Phone Sell BD** — real shop (large Facebook page); its shopping bag prints
  `www.phonesell.com.bd`. Domain reset connections to the collector — skipped.
  (`phonesellbd.com` also reset; not used.)
- **Mobile Bazar** — mobilebazar24.com / mobilebazar.com.bd are phone price/spec
  comparison sites that explicitly do not sell (like Mobile Dokan) — excluded as a source.
- **Rio International** — real, riointernational.com.bd (Bashundhara City Basement-2
  Shop 65-66 + Jamuna branch). Site uses `<ins class="new-price">` / `<del class="old-price">`.
- **Jack N Gadget** — real Bashundhara City shop, BUT jackngadget.com now serves
  unrelated parked/foreign-language content — domain not trusted, excluded.
- **Alpha Gadget** — real Bashundhara City Basement-2 Shop 102 shop,
  alphagadget.com.bd (WooCommerce). Connection resets in probing; collector retries once.
- **Grabee** (grabee.com.bd) — online gadget shop, Motion View sister concern
  (stated on both sites); smartwatch/audio/accessories with line-through old prices.
- **Motion View** (motionview.com.bd) — already in tech_offers.json for trimmers only;
  here attempted for smartwatch/audio/accessories categories (dedupe by sourceUrl).
- **Gadget & Gear / Dazzle / Apple Gadgets** — already in gadget_offers.json (8 each);
  refreshed here only, duplicates excluded, so only genuinely new offers are output.
- Also verified but not attempted this run (12-shop cap): GadgetHubz (gadgethubz.com,
  WooCommerce) and Gadget Hub One (gadgethub1.com, WooCommerce, Savar) — candidates
  for a later run.

## Results (run 2026-12-28 ~22:38 +06)

**41 new offers** in `gadgetshops_offers.json`, 0 duplicates within the file,
0 overlap with existing files in the output (24 overlapping sourceUrls were found
during refresh and excluded: Apple Gadgets 8, Gadget & Gear 8, Dazzle 8 — i.e. all
previously collected offers from those shops are still live at the same URLs/prices
as far as the listing pages show).

| Shop | Attempted | Found (deduped) | Overlap excluded | New offers output |
|---|---|---|---|---|
| Apple Gadgets (refresh) | yes | 95 | 8 | 8 |
| Gadget & Gear (refresh) | yes | 27 | 8 | 8 |
| Dazzle (refresh) | yes | 9 | 8 | 1 (iQOO Neo 11) |
| Rio International | yes | 109 | 0 | 8 |
| Grabee | yes | 14 | 0 | 8 |
| Motion View (watch/audio) | yes | 62 | 0 | 8 |
| Gadget Kingdom | yes | 0 | 0 | 0 — parked lander domain |
| Gadget King BD | yes | — | — | 0 — connection reset at robots.txt |
| Sumash Tech | yes | — | — | 0 — robots.txt 403, not bypassed |
| Kry International | yes | 0 | 0 | 0 — JS-rendered; discountPrice semantics unverified vs visible price |
| Phone Sell BD | yes | — | — | 0 — connection reset at robots.txt |
| Alpha Gadget | yes | — | — | 0 — connection reset at robots.txt |

Categories output: Watch 12, Audio 10, Accessories 8, Smartphone 7, Gadget 4.
All offers: old>new, photo, deep link, discount % recomputed and validated,
schema identical to tech_offers.json. Gadget & Gear offers carry the site's stated
campaign validity where the page gave a single date pair (2026-12-24 → 2026-12-31);
all others validFrom/validTo = null (not stated, not invented).

Notes for integration (parent agent): this file is additive — merging it into the
app's Gadget & Tech segment adds 41 offers / 3 new shop names (Rio International,
Grabee, Motion View watch/audio) plus fresh Apple Gadgets/Gadget & Gear/Dazzle
offers beyond the existing 8 each. Watch out: refresh shops would then show 16/16/9
offers if merged naively with gadget_offers.json — decide cap per shop at merge time.
Sumash/Kry/Phone Sell BD/Alpha/Gadget King BD need merchant permission/feed or a
later retry; Gadget Kingdom and Jack N Gadget have no trustworthy website right now
(Facebook-page route only, with permission).
