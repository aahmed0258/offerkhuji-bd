# Local popular BD shops — research notes (2026-12-28)

Collector: `collect_local.py` → `local_offers.json` (cap 8 offers/shop,
max 5 pages/shop, robots.txt first, ~1 req/sec, 403/bot-challenge never
bypassed). Schema = tech_offers.json fields + `city`/`area` (as in
offers.json). Only verifiable old>new prices with photo + product deep
link; `validFrom`/`validTo` null (no site stated validity dates).

## Name verification (Iqbal's names)

- **"Super Saver Shop" (trimmer)** — no Bangladeshi shop with this exact
  name could be verified. Web results: a German store (supersavershop.net)
  and CareMe's "Super Saver" campaign. The large BD trimmer seller is
  **Shaver Shop Bangladesh** (shavershop.com.bd, Maniknagar
  corporate office/showroom, ~470K FB followers), sister brand of SSB
  Leather (SSB's own FB group announced Shaver Shop's 11.11 sale).
  Collected Shaver Shop; **confirm with Iqbal** that this is the shop he meant.
- **"SSBL"** — **SSB Leather** (ssbleather.com; "SSBL Leather" used in its
  own sale posts). Showrooms: Banani House 49, Road 11, Block H +
  Maniknagar. ~600K FB followers. Collected.
- **"desis bile darası"** — garbled, **unverifiable as spoken**. Closest
  real "deshi" clothing names: Deshiflex (deshiflex.shop, Mirpur-11
  streetwear), Deshi Dosh (fashion houses' joint outlet, Gulshan Link
  Road etc.), Deshi E-shop (deshieshop.com, Mirpur-2), Deshi Bazar BD
  (several tiny new FB pages, Mirpur/Kakrail). Deshiflex attempted as a
  candidate only; **ask Iqbal to re-say/type the name**.
- **ChoronJugol** (চরণযুগল, choronjugol.com) — Mirpur-10 showroom beside
  Popular Diagnostic Centre Unit-2 (+ Cumilla Eastern Yakub Plaza
  outlet). Already collected in tech_offers.json (12 shoes); collected
  again here with area=Mirpur-10 — **dedupe by sourceUrl when merging**.
- **Export-goods shops** — Kashas Export Shoes (kashasbd.com, Uttara
  Sector-9 opp. Mascot Plaza + Sector-7 BGB Market; export-quality
  leather shoes) and HyperShop (hypershop.com.bd, Shah Ali Plaza
  Mirpur-10; export/wholesale clothing supplier with retail shop).
  Uttara Rajuk Commercial export-clothing shops (SK Export Collection,
  UK Lifestyle, New Outlook, Time Tex…) appear Facebook/YouTube-only —
  no websites verified, not collected.

## Attempted shops by area

| Shop | Area | Website | Result |
|---|---|---|---|
| ChoronJugol | Mirpur-10 | choronjugol.com | worked (see JSON) |
| Shaver Shop Bangladesh | Maniknagar | shavershop.com.bd | worked |
| SSB Leather | Banani (+Maniknagar) | ssbleather.com | worked |
| Kashas Export Shoes | Uttara | kashasbd.com | worked |
| HyperShop | Mirpur-10 | hypershop.com.bd | worked |
| Shordindu | New Market (Shop-159) | shordindu.com.bd | 0 — homepage+/shop fetched, no old>new pair in HTML (single price / JS) |
| Orange Lifestyle | Elephant Road | orangelifestyle.com.bd | 0 — Shopify; fetched pages show sale price = regular price (empty `<s>`), no verifiable discount |
| Cats Eye | Gulshan-2 | catseye.com.bd | skipped — robots.txt returned 403, not bypassed |
| Healthy Feet Shop | Elephant Road | healthyfeetshop.com | skipped — connection closed at robots.txt, not bypassed |
| Moment Fashion | Islampur, Old Dhaka | momentfashion.com.bd | 0 — site verified (title "হোম - Moment Fashion", Babuli Islampur Complex per FB), category pages fetched but no product old>new pair with deep link extracted |
| Deshiflex | Mirpur-11 | deshiflex.shop | 0 — candidate for garbled name; /shop fetched, no old>new pair in HTML (single prices/JS) |
| BD Choice | New Market | — | skipped — popular dress shop (Biswas Building Shop-148, ~380K FB) but Facebook-only; "bdchoice.com.bd" is its FB handle, no website verified. Route: permission/merchant-submit |

Already collected elsewhere, not repeated here: Gadget & Gear
(Banasree/Rampura, Gulshan-1 Gadget Studio, Uttara, Mirpur outlets —
gadget_offers.json), Dazzle + Apple Gadgets (Bashundhara City/Jamuna —
gadget_offers.json), Star Tech/Motion View trimmers (tech_offers.json).
Badda/Rampura/Banasree/Gulshan gadget coverage therefore already exists
via Gadget & Gear; no new Badda-specific shop website was verified.

Old Dhaka note: Islampur wholesale clothing (Moment Fashion, Shofik
Cloth Store, Big Bazar…) is mostly Facebook/WhatsApp commerce; Moment
Fashion is the one with a verified website. New Market/Elephant Road
malls similarly Facebook-heavy (BD Choice, Juvenile Trend/Step In,
Cartier Shoes, NSA Shoes — FB-only, no websites verified).

## Method / honesty notes

- robots.txt 404 = no robots file (no rules), collection proceeded;
  403 or connection failure = shop skipped, never bypassed.
- Category/sale pages discovered from homepage links only; no invented
  listing URLs. Listing/category URLs rejected as offer deep links.
- Discounts capped at 65% (higher pairs are usually advance/booking
  amounts). Shoe shops: accessories dropped when ≥8 real shoes found.
- Prices are the shops' own listed old vs new prices at lastChecked;
  validity dates were not stated on any fetched page (null).
