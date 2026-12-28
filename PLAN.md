# Bangladesh Discount & Offer Locator — Detailed Plan (Fashion MVP first)

> Iqbal-এর idea: বাংলাদেশের brand shop, non-brand shop, Facebook/Instagram page — সব জায়গার চলমান discount/offer এক জায়গায়। User search করবে “jeans”, দেখবে কোন কোন shop-এ offer চলছে, সবচেয়ে কম দাম কোথায়, মেয়াদ কতদিন বাকি। Dhaka, Chattogram, Khulna, Jashore — সারা বাংলাদেশ + online।
>
> এই plan-এ Fashion category দিয়ে MVP, পরে jewellery, plane fare ইত্যাদি। সময়/খরচের হিসাবগুলো **estimate**, guarantee না। Shop list: `shop-list.csv` (64টা source, research করে বানানো; যেখানে verify করা যায়নি সেখানে `verify` লেখা আছে)।

---

## 1. Product scope — Fashion MVP

### MVP-তে থাকবে
- **Search:** jeans, panjabi, saree, kurti, t-shirt, shirt, shoes ইত্যাদি — Bangla, English, Banglish তিনভাবেই (জিন্স / jeans / jins).
- **Category browse:** Men / Women / Kids → Jeans, Panjabi, Saree, Kurti, T-shirt, Shirt, Trouser, Shoes, Ethnic, Western.
- **Offer card:** ছবি, product নাম, আগের দাম, এখনকার দাম, discount %, shop নাম, area/city, online নাকি outlet, offer শেষ তারিখ, original link (shop website/post).
- **Filter/sort:** কম দাম আগে, বেশি discount আগে, city (Dhaka/Chattogram/Khulna/Jashore/online), মেয়াদ বাকি, online/offline.
- **Shop page:** একটা shop-এর সব চলমান offer একসাথে।
- **“শেষ হতে চলেছে” section:** ৩ দিনের মধ্যে মেয়াদ শেষ এমন offer.
- Mobile-first web (বেশিরভাগ user phone থেকে আসবে), Bangla+English UI mix.

### MVP-তে থাকবে না (পরে)
- নিজের checkout/payment — user original shop-এ গিয়ে কিনবে (link out). এতে trust/return-এর ঝামেলা shop-এর কাছেই থাকে।
- Jewellery, plane fare, electronics — আলাদা data model লাগবে বলে Phase 3.
- User account বাধ্যতামূলক করা — search সবার জন্য খোলা, account শুধু alert/save-এর জন্য (Phase 2).

### User flow (example)
1. User লিখলো “jeans” → সব shop-এর jeans offer, কম দাম আগে।
2. Filter দিলো: Dhaka + ৳১,৫০০-এর নিচে + outlet-এ পাওয়া যাবে।
3. Card-এ দেখলো: ৳১,৮৫০ → ৳১,২৯৫ (30% off), shop, area, “আর ৪ দিন বাকি”, source link।
4. Click → original shop website/Facebook post-এ গিয়ে order/visit।
5. (Phase 2) “Jeans-এ 40%+ discount এলে জানাও” alert set করলো।

---

## 2. আসল চ্যালেঞ্জ: app না, data pipeline

Website বানানো সহজ অংশ। কঠিন অংশ হলো **প্রতিদিন সঠিক, চলমান offer** জোগাড় করা। তাই architecture-এর কেন্দ্রে data pipeline:

```
Source Registry (shop-list.csv থেকে শুরু)
        │
        ▼
Collectors ── website collector / social (permission/API) / merchant submit / manual admin
        │
        ▼
Raw store (post/product-এর কাঁচা data + ছবি + source link + fetch time)
        │
        ▼
AI/OCR extraction (Bangla/English/Banglish text + ছবির উপর লেখা)
        │
        ▼
Normalisation (category taxonomy, দাম, discount, city, মেয়াদ)
        │
        ▼
Dedupe + Verification score + Expiry check
        │
        ▼
Search index → Web app (search, filter, shop page)
        │
        └─► Admin panel (ভুল ঠিক করা, shop approve, offer hide)
```

প্রতিটা offer-এর সাথে **source link আর last-checked time** থাকতেই হবে — user যেন নিজে যাচাই করতে পারে, আর আমরা যেন পুরনো offer “চলমান” বলে না দেখাই।

---

## 3. Source type অনুযায়ী data collection — কীভাবে scrape/সংগ্রহ হবে

### 3.1 Official website আছে এমন brand (Aarong, Yellow, Sailor, Ecstasy, Le Reve, Richman, Cats Eye, Twelve, Easy Fashion…)
- **পদ্ধতি:** scheduled collector (দিনে ২–৪ বার, estimate) — product/category/sale page থেকে নাম, ছবি, আগের/এখনকার দাম।
- **নিয়ম মানতে হবে:** site-এর `robots.txt` ও Terms of Service দেখা, rate limit রাখা (একসাথে অনেক request না), নিজেকে পরিচয় দেওয়া (honest user-agent), login wall/paywall bypass না করা, ছবি hotlink/copy করার বদলে source link দেওয়া ও thumbnail ব্যবহারে সতর্ক থাকা (copyright)।
- যেসব site-এ structured data (JSON-LD, sitemap, product feed) আছে সেগুলো আগে — ভাঙে কম।
- Site-এর design বদলালে collector ভাঙতে পারে — তাই প্রতি source-এর জন্য health check: “আজ data আসেনি কেন” alert।
- **Daraz-এর মতো marketplace:** সরাসরি scrape না করে affiliate/API/permission পথ খোঁজা — বড় platform গুলো scraping block করে এবং ToS-এ নিষেধ থাকে। CSV-তে Daraz-কে `merchant_submit` রাখা হয়েছে এই কারণে।

### 3.2 Facebook/Instagram page (brand page + ছোট non-brand page)
এটাই তোমার idea-র সবচেয়ে আলাদা অংশ — reach কম এমন page-এর offer কেউ দেখে না, তুমি visibility দেবে। কিন্তু:
- **Platform-এর নিয়ম ভেঙে scrape করা যাবে না** — login করে automated scraping, fake account, এসব account ban ও legal ঝুঁকি আনে। তাই পথ তিনটা:
  1. **Page owner-এর permission:** shop আমাদের app-এ connect করবে / official API দিয়ে তার page-এর post পড়ার অনুমতি দেবে।
  2. **Merchant submission:** shop নিজে form/WhatsApp-এর মতো সহজ মাধ্যমে offer পাঠাবে (ছবি + দাম + মেয়াদ)। ছোট shop-এর জন্য এটা সবচেয়ে সহজ — ১ মিনিটের কাজ, বদলে free প্রচার।
  3. **Manual/admin entry:** শুরুতে আমরা নিজেরা public post দেখে offer তুলবো (source link সহ), তারপর shop-কে claim করতে ডাকবো।
- MVP-তে বাস্তবসম্মত মিশ্রণ: বড় brand = website collector; ছোট page = manual + merchant submit; permission/API integration Phase 2-তে।

### 3.3 Non-brand / এলাকার দোকান (Jashore, Khulna, Chattogram-এর local shop)
- বেশিরভাগের website নেই, Facebook/Instagram-ই ভরসা। CSV-তে উদাহরণ: Sharmin's Flow ও Panjabi Corner (Jashore, Instagram), Adjective ও Blucheez (Khulna outlet), AVIX/EVANA (Dhaka local)।
- এদের জন্য **merchant submission + manual**-ই পথ। এলাকা ধরে ধরে onboarding: প্রথমে Dhaka, তারপর Khulna/Jashore/Chattogram-এর পরিচিত market এলাকা।
- দোকান যাচাই: phone/WhatsApp number, দোকানের ঠিকানা, প্রয়োজনে trade licence — ভুয়া shop ঠেকাতে।

### 3.4 Data কতটা “live” হবে — সৎ প্রত্যাশা
- Website source: দিনে কয়েকবার refresh (estimate) — প্রায় live।
- Social/manual source: post হওয়ার পর কয়েক ঘণ্টা থেকে ১ দিন দেরি হতে পারে।
- তাই প্রতিটা card-এ **“last checked: …”** দেখানো হবে। “সবসময় up to date” দাবি না করে স্বচ্ছ থাকাই trust বানাবে।

---

## 4. AI/OCR extraction — Bangla/English/Banglish offer বোঝা

বাংলাদেশে offer লেখা হয় মিশ্র ভাষায়, অনেক সময় শুধু ছবির উপর: “ঈদ অফার! জিন্স মাত্র ৯৯৯ টাকা, ৫০% ছাড়, স্টক শেষ হওয়ার আগেই অর্ডার করুন” / “Baggy Jeans 1030tk only, 2ta nile 10% discount”.

Pipeline:
1. **Text সংগ্রহ:** post caption, product title/description.
2. **OCR:** ছবির উপর লেখা দাম/discount পড়া (Bangla + English).
3. **LLM extraction:** structured field বের করা — category, দাম, আগের দাম, discount %, মেয়াদ (“৩১ তারিখ পর্যন্ত”, “Eid porjonto” → তারিখে রূপান্তর, না পারলে `expiry_unknown`), শর্ত (“শুধু outlet-এ”, “2টা নিলে”), city/area, online/offline, delivery/COD আছে কিনা।
4. **Confidence score:** কম confidence হলে offer সরাসরি live না করে admin review queue-তে যাবে।
5. **Taxonomy mapping:** “জিন্স/pant/denim” → `men > jeans`; “পাঞ্জাবি/panjabi/kurta” আলাদা করে চেনা। এই mapping table-টাই search-এর প্রাণ।

---

## 5. Data model (মূল field)

**Shop:** id, নাম, type (brand/non-brand/online/facebook-based), city/coverage, outlet ঠিকানা(গুলো), website/Facebook/Instagram link, phone/WhatsApp, verified কিনা, source_method, priority, last_checked_at.

**Offer/Product:** id, shop_id, title, category path, gender/age, ছবি, আগের দাম, এখনকার দাম, discount %, currency (BDT), শর্ত, শুরু/শেষ তারিখ, online/offline, city/area, source_url, source_type, extraction confidence, verification status, first_seen_at, last_seen_at, price_history[].

**Price history:** প্রতিবার fetch-এ দাম লিখে রাখা — এটা দিয়েই বোঝা যাবে discount আসল নাকি সাজানো (নিচে দেখো)।

---

## 6. Ranking ও trust — ভুয়া discount সমস্যা

- অনেক shop দাম বাড়িয়ে তারপর “50% off” দেখায়। শুধু discount % দিয়ে rank করলে user ঠকবে, app-এর বিশ্বাস যাবে।
- সমাধান: **আসল দাম দিয়ে rank** (কম দাম আগে default), discount % পাশে দেখানো; price history থাকলে “আগে ৳১,২০০ ছিল, এখন ৳১,১০০” জাতীয় সৎ তথ্য দেখানো; হঠাৎ দাম বাড়িয়ে discount দিলে flag করা।
- **Verification score:** source কতটা reliable (official website > verified merchant > manual entry), দাম শেষ কবে check করা, মেয়াদ স্পষ্ট কিনা।
- **Expiry:** মেয়াদ শেষ হলে auto-hide; মেয়াদ অজানা হলে নির্দিষ্ট দিন পর (estimate: ৭–১৪ দিন) “আর চলছে কিনা নিশ্চিত না” বলে নামিয়ে দেওয়া বা re-check করা।
- **Duplicate:** একই offer website + Facebook দুই জায়গায় এলে একটাই card, দুটো source link সহ।
- **Report button:** user “এই offer আর নেই / দাম মিলছে না” জানাতে পারবে — moderation queue-তে যাবে।

---

## 7. Admin / moderation

- Offer review queue (কম confidence, নতুন shop, report করা offer).
- Shop approve/claim: shop নিজের page দাবি করে নিজের offer নিজে update করতে পারবে।
- Collector health dashboard: কোন source থেকে আজ data আসেনি, কোনটা ভেঙেছে।
- ভুয়া/বিভ্রান্তিকর offer hide করা, repeat offender shop-কে deprioritise করা।

---

## 8. Tech stack — তোমার connected tool দিয়ে

| অংশ | প্রস্তাব | মন্তব্য |
|---|---|---|
| Web frontend (MVP prototype) | **Lovable** | দ্রুত UI/search/filter prototype; পরে প্রয়োজনে নিজের code-এ migrate |
| Backend/API + database | Supabase/Postgres জাতীয় managed DB (estimate) | Shop/offer/price history; Lovable-এর সাথে সহজে জোড়ে |
| Collector worker | **Replit**-এ scheduled job / ছোট Python service | Website fetch, OCR/LLM extraction queue |
| Search | প্রথমে DB full-text, পরে Meilisearch/Typesense জাতীয় index | Bangla/Banglish synonym সহ |
| Shop list/plan/ops | **Notion** | Source registry, onboarding tracking |
| Automation glue | **Zapier** (apps connect করার পর) | যেমন নতুন merchant submit এলে Notion/Slack-এ alert — মূল pipeline Zapier-এ নয়, শুধু glue |
| Payment (পরে, merchant featured) | **Stripe** connected আছে, তবে বাংলাদেশি merchant-এর জন্য local payment (bKash/Nagad) লাগবে কিনা যাচাই করতে হবে | Monetisation phase-এ সিদ্ধান্ত |
| Promo video/image | **Runway** | Launch প্রচারের জন্য, core product-এ নয় |

নীতি: MVP-তে managed/no-code যতটা সম্ভব, যাতে data-তে মনোযোগ থাকে; scale বাড়লে collector আর search আলাদা service হবে।

---

## 9. Phased roadmap (সময় estimate)

**Phase 0 — Source যাচাই (কয়েক দিন, estimate):** CSV-র priority-1 shop গুলোর link/website ঠিক আছে কিনা যাচাই, কোন site থেকে data তোলা যায় পরীক্ষা, ৫–১০টা ছোট page-এর সাথে কথা বলে merchant submit-এ আগ্রহ মাপা।

**Phase 1 — Fashion MVP (estimate: ২–৪ সপ্তাহ part-time গতিতে):** ১৩টা priority-1 + কিছু priority-2 source, website collector + manual entry, search/filter/shop page, expiry auto-hide, admin review। লক্ষ্য: “jeans” search-এ সত্যিকারের চলমান offer-এর তালিকা।

**Phase 2 — Merchant ও alert:** Shop claim/submit form, WhatsApp-ভিত্তিক সহজ submission (সম্ভব হলে), user alert (“category + discount threshold”), price history graph, Facebook/Instagram official permission integration যেখানে সম্ভব।

**Phase 3 — নতুন category:** Jewellery (weight, making charge, gold rate অনুযায়ী দাম বদলায় — আলাদা model), plane fare (route/date/airline, দাম প্রতি মুহূর্তে বদলায় — affiliate/API ছাড়া scrape করে টেকা কঠিন), electronics, grocery। প্রতিটা category-র জন্য আলাদা taxonomy ও source যাচাই।

**Phase 4 — Monetisation (trust তৈরি হওয়ার পর):** Featured placement (স্পষ্টভাবে “sponsored” লেখা সহ), merchant dashboard/subscription, affiliate commission যেখানে program আছে। Ranking কখনো টাকার বিনিময়ে গোপনে বদলানো যাবে না — সেটাই এই product-এর মূল সম্পদ।

---

## 10. Risks ও mitigation

| Risk | Mitigation |
|---|---|
| Facebook/Instagram scraping-এ ban/legal | Permission/API/merchant submit/manual — নিয়ম ভেঙে scrape নয় |
| Website collector ভেঙে যাওয়া (design বদল) | Structured data আগে, health check, manual fallback |
| পুরনো/মেয়াদ শেষ offer দেখানো | Expiry auto-hide, last-checked দেখানো, report button |
| ভুয়া বাড়ানো discount | Price history, আসল দামে ranking, flag |
| ছবি copyright | Thumbnail + source link, shop claim করলে নিজের ছবি |
| ছোট shop-এর data পাওয়া কঠিন | Free visibility-র বিনিময়ে সহজ submission; এলাকা ধরে onboarding |
| Daraz/বড় marketplace block | Affiliate/API/permission; ওদের ছাড়াই MVP চলবে |
| একা সব category করতে যাওয়া | Fashion দিয়ে শুরু, প্রমাণ হলে বাড়ানো |

---

## 11. Iqbal-এর সিদ্ধান্ত দরকার

1. **নাম/branding:** app-এর নাম কী হবে? (Lovable prototype-এর জন্য দরকার)
2. **প্রথম শহর focus:** Dhaka-first, নাকি শুরু থেকেই Khulna/Jashore/Chattogram-এর local shop সমান গুরুত্বে? (Plan-এ Dhaka-heavy + regional উদাহরণ রাখা হয়েছে)
3. **Merchant onboarding:** ছোট Facebook page গুলোর সাথে তুমি নিজে কথা বলবে, নাকি প্রথমে শুধু website/manual data দিয়ে launch করে পরে ডাকবে?
4. **Prototype-এর data:** Lovable prototype-এ আসল shop-এর নামসহ sample offer (স্পষ্টভাবে sample লেখা) চলবে, নাকি পুরোপুরি dummy নাম চাও?
5. **ভাষা:** UI Bangla-first, English-first, নাকি mix?

---

## Appendix: research note

Shop list বানানো হয়েছে web research থেকে (brand list, e-commerce list, outlet/social post)। যেসব URL search result-এ সরাসরি পাওয়া গেছে শুধু সেগুলোই CSV-তে দেওয়া হয়েছে; বাকিগুলো `verify` লেখা। কিছু domain নিয়ে source-গুলোর মধ্যে অমিল আছে (যেমন Dorjibari, Bibiana) — Phase 0-তে যাচাই করতে হবে। Outlet coverage বেশিরভাগ brand-এর ক্ষেত্রে যাচাই করা হয়নি, তাই `verify outlets` লেখা আছে; Aarong (Dhaka/Chattogram/Khulna/Jashore সহ), Sailor ও Twelve (Jashore), Adjective ও Blucheez (Khulna) — এগুলোর regional উপস্থিতি search-এ পাওয়া গেছে।

## সিদ্ধান্ত (2026-12-28)
- Iqbal সিদ্ধান্ত দিয়েছেন: Dhaka-first নয় — শুরু থেকেই সব শহর সমান গুরুত্ব পাবে (Dhaka, Chattogram, Khulna, Jashore সহ সারা বাংলাদেশ + Online)।
- এর মানে: source registry ও shop onboarding-এ regional/local shop-কে শুরু থেকেই priority দিতে হবে, city filter ও ranking-এ কোনো শহরকে default সুবিধা দেওয়া যাবে না, এবং প্রতিটা শহরের জন্য আলাদা করে source যাচাই করতে হবে।

## অতিরিক্ত source ও category (Iqbal, 2026-12-28)
- E-commerce platform-ও source হবে: Daraz, Cartup-জাতীয় platform-এও discount offer থাকে। এগুলোর জন্য scraping-এর বদলে affiliate/API/permission পথ আগে যাচাই করতে হবে; একই product-এর অনেক seller থাকায় seller rating, delivery charge সহ মোট দাম, আর ভুয়া discount যাচাই জরুরি।
- Category ধাপে ধাপে বাড়বে: Fashion (MVP) → Gadget/electronics page ও shop → Jewellery → অন্যান্য (plane fare সহ)। প্রতিটা category-র data model আলাদা (gadget-এ model/warranty, jewellery-তে weight/making charge)।
- Prototype-এ Gadget ও Jewellery "coming soon" হিসেবে দেখানো যেতে পারে, যাতে user বুঝতে পারে সামনে কী আসছে, কিন্তু MVP-র মূল focus Fashion-ই থাকবে।

## শহর priority (Iqbal, 2026-12-28)
সব শহর সমান গুরুত্ব পাবে, কিন্তু data collection ও shop onboarding হবে বাজার-আকার অনুযায়ী ধাপে ধাপে:
- **Tier 1 (সবার আগে, সবচেয়ে বেশি shop/client):** Dhaka, Chattogram
- **Tier 2 (বড় শহর):** Rajshahi, Khulna, Sylhet, Narayanganj, Bogura, Cumilla
- **Tier 3 (এরপর):** Feni, Noakhali, Jashore, Barishal, Rangpur, Mymensingh
- **Tier 4:** বাকি বড় জেলা শহরগুলো, ধাপে ধাপে।
- Online/e-commerce (Daraz, Cartup ইত্যাদি) সব tier-এর পাশাপাশি চলবে, কারণ ওগুলো সারা দেশে delivery দেয়।

## Business model সিদ্ধান্ত (Iqbal, 2026-12-28)
- আমরা নিজেরা sell করবো না — কোনো checkout/cart এখন নয়।
- Offer card-এ click করলে user সরাসরি shop-এর নিজের website-এ যাবে (Aarong, Infinity ইত্যাদি বড় brand); যাদের website নেই, তারা যাবে Facebook/Instagram page-এ। এতে shop/client-এর ঝামেলা কম, order/payment/delivery সব তাদের কাছেই থাকে।
- আগে platform দাঁড় করানো ও user বাড়ানোই লক্ষ্য। User বাড়লে shop গুলো নিজেরাই connect হতে চাইবে — তখন featured placement / partnership / affiliate নিয়ে কথা হবে। সেটা পরের ধাপ, এখন নয়।

## Budget সিদ্ধান্ত (Iqbal, 2026-12-28)
- কোনো টাকা খরচ করা হবে না — শুধু free version/tier দিয়ে বানাতে হবে (Replit, Lovable, বা অন্য যেকোনো free platform)।
- Lovable credits শেষ হওয়ার পর Replit-এ free version বানানোর সিদ্ধান্ত।
- Free tier-এর সীমা মেনেই design: static/sample data দিয়ে শুরু, পরে free database (যেমন Supabase/Neon free tier) ও free hosting-এর মধ্যে থাকা।

## Homepage সাজানো (Iqbal, 2026-12-28)
1. সবার আগে **Search by Brand** — top brand shop ও বেশি follower-ওয়ালা popular showroom (Aarong, Bata, Apex, Infinity, Rise ইত্যাদি); brand-এ click করলে সেই brand-এর offer, সেখান থেকে ওদের website/page-এ link-out।
2. তারপর **Shop by Category** — Jeans, Shirt, Panjabi, Saree, Shoes, Dress ইত্যাদি।
3. **Search** — user নিজে খুঁজে বের করতে পারবে।
4. তারপর **Gadget**, তারপর **Jewellery**।
5. তারপর মানুষ যা যা কেনে, সব রকমের offer/discount ধাপে ধাপে।

## Scraping / regular update process (free-tier design)
1. **Source registry:** shop-list.csv থেকে প্রতিটা shop-এর website/Facebook/Instagram, city, category, priority, collection method, last-checked রাখা হবে।
2. **Collector (scheduled robot):** GitHub Actions-এর free scheduled run (cron) দিয়ে দিনে কয়েকবার collector script চলবে — server কিনতে হবে না। Tier 1 brand দিনে 4-6 বার, বাকিরা দিনে 1-2 বার।
3. **Website shop:** offer/sale page থেকে product, আগের দাম, নতুন দাম, link সংগ্রহ; robots.txt ও rate limit মেনে, ধীরে ধীরে request।
4. **Facebook/Instagram:** সরাসরি scraping নয় (block/ban ঝুঁকি) — page owner-এর permission, merchant submit form, আর শুরুতে manual entry; পরে official API পথ।
5. **Daraz/Cartup:** affiliate/API পথ যাচাই; seller rating + delivery charge সহ মোট দাম।
6. **Extraction:** Bangla/English/Banglish লেখা থেকে দাম, discount %, মেয়াদ বের করা — নিয়ম-ভিত্তিক parser + দরকারে free AI; ছবির লেখার জন্য OCR।
7. **Clean ও যাচাই:** category ঠিক করা (jeans/shirt...), duplicate বাদ, মেয়াদ শেষ হলে auto-hide, দাম বদলালে update, "last checked" সময় রাখা।
8. **Database ও app:** free database (Supabase/Neon free tier) বা JSON file; app সেখান থেকে পড়ে দেখাবে। ভুল offer report করার button ও admin review queue থাকবে।
9. **নজরদারি:** কোনো shop-এর collector ভাঙলে (website বদলে গেলে) alert আসবে, ঠিক করে আবার চালু করা হবে।

## Area/district-wise discovery ও validity (Iqbal, 2026-12-28)
- অনেক Facebook page-এরই website আছে — website থেকে scrape করলেই recent offer পাওয়া যাবে; Facebook page link-out-এর জন্য থাকবে।
- Google-এ area-wise সব পাওয়া যায়: জেলা/এলাকা ধরে ধরে shop, restaurant, resort খুঁজে বের করা যাবে (Google Maps/Places discovery হিসেবে, official পথে ও free quota-র মধ্যে; Maps scrape করা যাবে না)। সেখান থেকে তাদের website/Facebook পেয়ে offer collection-এ যোগ করা হবে।
- প্রতিটা offer-এ **validity: কোন তারিখ থেকে কোন তারিখ পর্যন্ত** স্পষ্ট থাকতে হবে (যেমন 23-31 তারিখ পর্যন্ত 40% offer)। মেয়াদ শেষ হলে auto-hide।
- নতুন category ধাপে ধাপে: Restaurant (BOGO/buy-one-get-one সহ সব offer), Resort/hotel offer — fashion/gadget/jewellery-র পাশাপাশি।

## Logo ও deep link (Iqbal, 2026-12-28)
- Brand tile/card-এ brand-এর আসল logo থাকবে (official website থেকে নেওয়া logo/favicon, শুধু চেনার জন্য; logo না মিললে letter avatar fallback)।
- Offer-এ click করলে homepage নয় — সরাসরি সেই product/offer-এর নির্দিষ্ট page-এ (deep link) যাবে, যেখান থেকে user কিনতে পারবে। Collector প্রতিটা offer-এর exact sourceUrl সংরক্ষণ করবে।
