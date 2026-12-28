# OfferKhuji BD

Bangladesh discount & offer locator — brand shop, non-brand shop, Facebook/Instagram page আর e-commerce-এর চলমান discount offer এক জায়গায়। Link-out only: offer-এ click করলে সরাসরি shop-এর নিজের website/page-এর offer page-এ যাবে; এখানে কোনো বিক্রি/checkout নেই।

## Structure
- `app/index.html` — single-file web app (Search by Brand → Shop by Category → Search → Gadget/Jewellery/Restaurant/Resort coming soon → all offers; city filter, sort, validity dates, brand logos)
- `collector/collect.py` — stdlib-only collector (robots.txt মেনে, gentle rate); writes `collector/offers.json`
- `shop-list.csv` — source registry (64 shops)
- `PLAN.md` — project plan ও সিদ্ধান্তসমূহ

## Data honesty
Real offers are collected from brand websites with exact deep links and last-checked time. Sample offers are clearly labelled. No invented prices or dates; unknown validity is shown as such.

## Automation (free)
GitHub Actions runs the collector every 6 hours and commits updated `offers.json`. Hosting: Cloudflare Pages free tier (static `app/` folder).

Built free-tier only.
