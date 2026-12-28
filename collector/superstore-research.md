# Superstore / grocery segment — research (2026-12-28)

Collector: `collect_superstore.py` → `superstore_offers.json`
(schema = tech_offers.json + `area`/`city`, null for chains whose offer
page states no branch). Cap 8 offers/shop, max 5 pages/shop, ~1 req/s,
robots.txt first, 403/bot-challenge never bypassed. Only verifiable
old>new price pairs with photo + deep link; `validFrom/validTo` null
(no product page stated dates). Categories Grocery/Meat/Household/
Personal Care from title only. No app edit, no push (per task).

## Domain verification (web search, 2026-12-28)

| Shop | Verified official domain | Evidence |
|---|---|---|
| Shwapno | shwapno.com | own /campaigns page (SAVE8/SAVE10, 24 Dec 2026–5 Jan 2027) |
| Agora | agorasuperstores.com | Wikipedia official website; own /offerlist, /outlets |
| Meena Bazar | meenabazar.com.bd | Daily Star + directories; customerservice@meenabazar.com.bd |
| Daily Shopping | dailyshoppingbd.com | LinkedIn company page, news reports, Play Store listing |
| Bengal Meat | bengalmeat.com (+ shop.bengalmeat.com) | LinkedIn, Play/App Store listings |
| Unimart | unimart.online | LinkedIn, EBL merchant list, United Group concern |
| Prince Bazar | princebazarbd.com | own /about, /terms, /privacy-policy (Mirpur 1 & 14, Dhaka); older princebazar.com in directories |
| Khulshi Mart | khulshimart.com | own site: Arcadia Shopping Centre, South Khulshi, Chattogram |
| Lavender Super Store | lavendersuperstore.com.bd | brand Facebook posts print the URL; company profile |
| Wholesale Club | wholesaleclubltd.com | LinkedIn, brand posts (Jamuna Future Park) |
| Khaas Food | khaasfood.com | LinkedIn company page |
| CSD | csdbangladesh.com | Wikipedia, LinkedIn (Canteen Stores Department) |

## Attempted in collector (10 shops)

- **Shwapno — worked, 8 offers** (26 found on homepage).
  `old-price`/`active-price` pairs in server HTML. Discovered
  /Hot-Deals, /fish, /home-cleaning, /personal-care, /food rendered
  0 pairs (JS/lazy), homepage alone is enough. Robots: Allow /*,
  disallows query strings/my-account/checkout/api — collector fetches
  no query URLs. Campaign vouchers (SAVE8/SAVE10) are basket codes,
  not product price pairs, so not collected as offers.
- **Agora — worked, 8 offers** (223 found). /offerlist cards state an
  exact "X TK OFF" badge + listed price → oldPrice = listed + X
  (recorded in `conditions`). "% OFF" badges deliberately NOT used
  (old price would be derived from a rounded percent). Category pages
  (cleaning-needs, personal-care) also yielded pairs; meat/baby-food 0.
  Robots: `User-agent: * / Disallow:` (empty = allow all).
- **Meena Bazar — failed.** Robots readable (Cloudflare template,
  `Content-Signal: search=yes,ai-train=no,use=reference`, Allow / for
  `*`; named AI-training bots disallowed — this collector is
  reference/link-out, not training). Homepage returns HTTP 530.
  Skipped, not bypassed. Retry on a later run.
- **Daily Shopping — 0.** dailyshoppingbd.com redirects to
  othoba.com/daily-shopping (Daily Shopping Ltd operates Othoba).
  Prices are empty JS placeholders (`<ins id="price_…">`,
  `<del class="old-price" id="oldPrice_…">` with no amounts).
  Collector does not wander onto other othoba.com categories.
  Same Cloudflare Content-Signal robots as Meena Bazar.
- **Bengal Meat — 0.** bengalmeat.com is a JS storefront; /beef
  renders "No Data", no prices server-side. /robots.txt returns an
  HTML shell (no rules). shop.bengalmeat.com closed the connection
  on a single probe — not retried/bypassed.
- **Unimart — 0.** unimart.online is a Flutter JS shell
  ("requires JavaScript"), no products/prices in HTML.
  Robots allow `*` (Bytespider/PetalBot disallowed).
- **Prince Bazar — 0.** Next.js; homepage server-renders
  "No best sellers found", /offers has no products server-side.
  Robots allow /, disallow admin/api/cart/checkout/account/search.
- **Khulshi Mart — 0.** /shop + category pages list 100+ products
  with single prices only; no discount/old-price markup anywhere.
  area/city would be South Khulshi/Chattogram if offers appear.
- **Lavender Super Store — intermittent.** First probe: category
  pages full-size, 1 verifiable pair found (HIT Insect Killer 400ml
  ৳290→৳145 on /category/household); /flash-deals empty server-side.
  Later runs returned truncated ~12 KB pages (vs ~198–224 KB) —
  looks like server throttling; collector keeps whatever a run
  actually fetched and invents nothing. Robots: 404/HTML shell.
- **Khaas Food — worked, 7 offers.** `<del>old</del>` + new-price
  pairs on homepage and discovered /product-category/combo-offer
  (preferred over the empty /offers shell). Robots allow /,
  disallow api/checkout/cart/account/admin.

## Verified but deferred (not in collector rotation)

- **Wholesale Club** (wholesaleclubltd.com): /offer/all and
  /offer/price-cut-offer render no products/prices server-side
  (JS shell). Cloudflare Content-Signal robots, Allow /.
- **CSD** (csdbangladesh.com): /super_shop lists outlets, managers
  and timings only — no product prices. /robots.txt returns HTML.

## Notes for app integration (parent agent)

- Segment name suggestion: "Superstore" / সুপারশপ; offers already
  carry Grocery/Meat/Household/Personal Care categories.
- Agora `conditions` explains the TK-OFF derivation; display old
  price as-is. Shwapno/Agora/Khaas are the live sources today;
  Meena Bazar (530) and Lavender (truncation) may recover on later
  scheduled runs — collector already retries them each run.
- Daily Shopping/Unimart/Prince Bazar/Bengal Meat need a JS-capable
  or API route (or merchant permission) — do not scrape around
  their JS/bot protections.
