#!/usr/bin/env python3
"""
OfferKhuji BD — Superstore / grocery segment collector (free, stdlib only).

Same offer schema as tech_offers.json, plus area/city (null for chains
whose offer page does not state a branch; filled only when the shop's
own site states a single location, e.g. Khulshi Mart, South Khulshi,
Chattogram). Categories: Grocery / Meat / Household / Personal Care,
classified from the product title only.

Gentle/lawful: robots.txt first per shop (403 or unreachable robots =
skip shop, never bypass; 404 = no robots.txt; an HTML shell returned
for /robots.txt = no rules to read), ~1 request/second, honest UA,
max 5 pages/shop, cap 8 offers/shop. Category/offer pages beyond the
seed listings are DISCOVERED from links on pages actually fetched —
no invented URLs. Only verifiable old>new price pairs with a product
photo and deep link are kept; validFrom/validTo stay null unless a
page states dates (none parsed here).

Shops (official domains verified by web search 2026-12-28; see
superstore-research.md for evidence and for Wholesale Club / CSD,
verified but deferred):
  Shwapno (shwapno.com), Agora (agorasuperstores.com, /offerlist),
  Meena Bazar (meenabazar.com.bd), Daily Shopping
  (dailyshoppingbd.com — redirects to othoba.com/daily-shopping),
  Bengal Meat (bengalmeat.com), Unimart (unimart.online),
  Prince Bazar (princebazarbd.com), Khulshi Mart (khulshimart.com),
  Lavender Super Store (lavendersuperstore.com.bd),
  Khaas Food (khaasfood.com)

Agora note: its offer list states an exact "X TK OFF" badge next to
the listed price, so oldPrice = listed price + X (exact, stated on
the page; recorded in `conditions`). "% OFF" badges are NOT used —
deriving an old price from a rounded percent would be guessing.

Run: python3 collect_superstore.py  ->  superstore_offers.json
"""
import html as htmlmod
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 OfferKhujiBD-collector/0.1")
DHAKA = timezone(timedelta(hours=6))
OUT = Path(__file__).with_name("superstore_offers.json")
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 5

SITES = [
    {"shopName": "Shwapno", "base": "https://www.shwapno.com/",
     "listings": ["https://www.shwapno.com/"]},
    {"shopName": "Agora", "base": "https://agorasuperstores.com/",
     "listings": ["https://agorasuperstores.com/offerlist"]},
    {"shopName": "Meena Bazar", "base": "https://www.meenabazar.com.bd/",
     "listings": ["https://www.meenabazar.com.bd/"]},
    {"shopName": "Daily Shopping", "base": "https://dailyshoppingbd.com/",
     "listings": ["https://dailyshoppingbd.com/"]},
    {"shopName": "Bengal Meat", "base": "https://bengalmeat.com/",
     "listings": ["https://bengalmeat.com/"]},
    {"shopName": "Unimart", "base": "https://unimart.online/",
     "listings": ["https://unimart.online/"]},
    {"shopName": "Prince Bazar", "base": "https://princebazarbd.com/",
     "listings": ["https://princebazarbd.com/"]},
    {"shopName": "Khulshi Mart", "base": "https://khulshimart.com/",
     "listings": ["https://khulshimart.com/shop"],
     "area": "South Khulshi", "city": "Chattogram"},
    {"shopName": "Lavender Super Store",
     "base": "https://www.lavendersuperstore.com.bd/",
     "listings": ["https://www.lavendersuperstore.com.bd/"]},
    {"shopName": "Khaas Food", "base": "https://www.khaasfood.com/",
     "listings": ["https://www.khaasfood.com/"]},
]

# Verified 2026-12-28 but not in this rotation (see superstore-research.md).
SKIPPED = {
    "Wholesale Club": ("verified wholesaleclubltd.com; probed 2026-12-28 — "
                       "/offer/all and /offer/price-cut-offer render no "
                       "products/prices server-side (JS shell); deferred"),
    "CSD": ("verified csdbangladesh.com; probed 2026-12-28 — super_shop "
            "page lists outlets/timings only, no product prices; deferred"),
}

# Discovery buckets: one discovered category/offer page per bucket, in order.
BUCKETS = [
    ("offers", r"(^|[-/])(offers?|flash-deals|combo-offer|deals?|sale)([-/]|$)"),
    ("meat", r"(meat|beef|poultry|fish)"),
    ("household", r"(household|home-and-cleaning|cleaning)"),
    ("personal", r"(personal-care|beauty-and-health)"),
    ("grocery", r"(grocery|commodities|food)"),
]

BRANDS = ["Himalaya", "Nivea", "Dove", "Lux", "Lifebuoy", "Colgate", "Pepsodent",
          "Sunsilk", "Pantene", "Clear", "Vaseline", "Ponds", "Garnier", "L'Oreal",
          "Aarong", "Pran", "Ruchi", "Fresh", "ACI", "Teer", "Rupchanda", "Pusti",
          "Marks", "Dano", "Nestle", "Danish", "Farm Fresh", "Golden Harvest",
          "Kazi Farms", "Bengal Meat", "HIT", "Mortein", "Wheel", "Rin", "Surf",
          "Vim", "Harpic", "Dettol", "Savlon", "Meril", "Square", "Kumarika",
          "Shashroy", "Khaas", "Seylon", "Ispahani", "Finlay", "Coca-Cola", "Pepsi",
          "Sprite", "Mountain Dew", "Mojo", "Speed", "Tiger", "Frooto", "Frutika"]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.url, r.read(6_000_000).decode("utf-8", "ignore")


def num(s):
    try:
        v = float(str(s).replace(",", "").strip())
        return int(v) if v == int(v) else v
    except Exception:
        return None


def clean_title(t):
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t or ""))
    t = re.sub(r"<!--.*?-->", " ", t)
    return re.sub(r"\s+", " ", t).strip()[:160]


def classify(title):
    t = title.lower()
    if re.search(r"\bbeef\b|\bmutton\b|chicken|sausage|\bfish\b|prawn|shrimp|"
                 r"\bmeat\b|kebab|nugget|steak", t):
        return "Meat"
    if re.search(r"detergent|insect|mosquito|cleaner|cleaning|dishwash|floor|"
                 r"toilet|tissue|napkin|bleach|phenyl|air freshener|garbage|"
                 r"laundry|fabric|hit\b|mortein|harpic|surf excel|domex|"
                 r"\bvim\b|\bwheel\b|\brin\b|detergent powder|washing", t):
        return "Household"
    if re.search(r"soap|shampoo|conditioner|face wash|face cream|cream|lotion|"
                 r"toothpaste|toothbrush|body wash|perfume|deodorant|talcum|"
                 r"hair oil|hair gel|sanitary|diaper|wipes|sunscreen|serum|"
                 r"moistur|lipstick|makeup|razor|shaving", t):
        return "Personal Care"
    return "Grocery"


def brand_of(title, shop):
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    w = re.findall(r"[A-Za-z][A-Za-z0-9&.'-]*", title)
    return w[0] if w else shop


def img_in(chunk, base):
    # Agora cards put the real photo in the add-to-cart button data-image
    # and in <img src>; prefer a product-looking URL, never a logo/default.
    cands = []
    for pat in (r'data-image="([^"]+)"', r'data-src="([^"]+)"',
                r'<img[^>]+src="([^"]+)"'):
        cands += re.findall(pat, chunk, re.I)
    cands = [htmlmod.unescape(c) for c in cands
             if not c.startswith("data:") and "logo" not in c.lower()
             and "placeholder" not in c.lower()
             and "default_img" not in c.lower()
             and re.search(r"\.(jpg|jpeg|png|webp)", c, re.I)]
    if cands:
        return urllib.parse.urljoin(base, cands[-1])
    ss = re.findall(r'srcset="([^"]+)"', chunk, re.I)
    if ss:
        first = htmlmod.unescape(ss[-1]).split(",")[0].strip().split(" ")[0]
        if first and not first.startswith("data:"):
            return urllib.parse.urljoin(base, first)
    return None


def title_link(chunk):
    """Best (href, title) in a card chunk: closest meaningful link before
    the price, preferring img alt / title attr when link text is empty."""
    links = [(h, clean_title(t)) for h, t in
             re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.{0,400}?)</a>', chunk, re.S)]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("javascript:", "mailto:", "checkout",
                                         "/cart", "/account", "/login",
                                         "/category", "/shop/", "/products/"))]
    titled = [(h, clean_title(t)) for h, t in re.findall(
        r'<a[^>]+href="([^"]+)"[^>]+title="([^"]{4,200})"', chunk)]
    if titled:
        return titled[-1]
    good = [(h, t) for h, t in links if len(t) >= 4 and
            t.lower() not in ("buy now", "add to cart", "quick view", "shop now")]
    if good:
        return good[-1]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{4,200})"', chunk)]
    if links and alts:
        return links[-1][0], max(alts, key=len)
    return None, ""


def snap(v):
    """Round float artifacts (Agora data-price=129.996) to clean taka."""
    if v is None:
        return None
    v = round(float(v), 2)
    return int(round(v)) if abs(v - round(v)) < 0.01 else v


def make_offer(site, title, old, new, url, img, base, conditions=None):
    title = clean_title(title)
    old, new = snap(old), snap(new)
    if not title or not old or not new or old <= new or new < 10 or not img or not url:
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 80:
        return None
    return {
        "shopName": site["shopName"], "brand": brand_of(title, site["shopName"]),
        "category": classify(title),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": None, "validTo": None, "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)),
        "imageUrl": img, "conditions": conditions,
        "area": site.get("area"), "city": site.get("city"),
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_page(site, base, body):
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    # A. Shwapno: <span class="old-price ...">৳165</span>
    #              <span class="active-price ...">৳134</span>
    for m in re.finditer(
            r'class="old-price[^"]*">\s*৳\s*([\d,]+(?:\.\d+)?)</span>\s*'
            r'<span class="active-price[^"]*">\s*৳\s*([\d,]+(?:\.\d+)?)</span>', body):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base))

    # B. Agora offer list: "20 TK OFF" badge/subtext + listed price.
    #    old = listed + TK off (exact, both stated on the page).
    for m in re.finditer(r'(\d+(?:\.\d+)?)\s*TK OFF', body):
        seg = body[m.start():m.start() + 700]
        pm = re.search(r'class="(?:allProduct|veg)-price"[^>]*data-price="([\d.]+)"', seg) \
            or re.search(r'class="(?:allProduct|veg)-price"[^>]*>\s*৳\s*([\d,]+)', seg)
        if not pm:
            continue
        chunk = body[max(0, m.start() - 2500):m.start() + 700]
        # card <a> wraps badge+img+title (too long for title_link);
        # take the closest product-details href before the badge
        hrefs = re.findall(r'href="([^"]*product-details/[^"]+)"',
                           body[max(0, m.start() - 2500):m.start()])
        href = hrefs[-1] if hrefs else None
        subs = [clean_title(s) for s in re.findall(
            r'class="allProduct-subtext[^"]*"[^>]*>([^<]{3,120})<', chunk)]
        subs = [s for s in subs if "TK OFF" not in s and "% OFF" not in s]
        heads = [clean_title(s) for s in re.findall(
            r'class="(?:allProduct-title|veg-title)"[^>]*>([^<]{2,120})<', chunk)]
        title = subs[-1] if subs else (heads[-1] if heads else "")
        new = num(pm.group(1))
        if href and title and new:
            add(make_offer(site, title, new + num(m.group(1)), new, href,
                           img_in(chunk, base), base,
                           conditions=(f"{m.group(1)} TK OFF badge on Agora offer "
                                       "list; old price = listed price + TK off")))

    # C. <del>old</del> then new price span (Khaas Food, Lavender):
    #    <del ...>৳ 4,900</del><span ...>৳ 3,920</span>
    for m in re.finditer(
            r'<del[^>]*>\s*(?:৳|Tk\.?)\s*([\d,]+(?:\.\d+)?)\s*</del>(.{0,300}?)'
            r'(?:৳|Tk\.?)\s*([\d,]+(?:\.\d+)?)', body, re.S | re.I):
        chunk = body[max(0, m.start() - 6000):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, num(m.group(1)), num(m.group(3)),
                           href, img_in(chunk, base), base))
    return offers


def discover(base, body, already):
    """Pick one same-host category/offer link per bucket from a fetched page."""
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href))
        p = urllib.parse.urlparse(url)
        if p.netloc != host or p.query or url in already:
            continue
        if re.search(r"/product/|product-details|checkout|account|cart|login|"
                     r"wishlist|compare|register|blog|about|contact|faq|terms|"
                     r"privacy|branch|outlet", p.path, re.I):
            continue
        for bucket, pat in BUCKETS:
            if re.search(pat, p.path, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                # plain /offers pages are often empty shells; prefer
                # specific ones (combo-offer, flash-deals, hot-deals)
                vague = 1 if p.path.rstrip("/") in ("/offers", "/offer") else 0
                score = (vague, len(segs), len(p.path))
                if bucket not in cands or score < cands[bucket][0]:
                    cands[bucket] = (score, url)
    return [(b, cands[b][1]) for b, _ in BUCKETS if b in cands]


def robots_ok(base):
    """(allowed_fn, note). 403/unreachable robots = skip shop entirely."""
    robots_url = urllib.parse.urljoin(base, "/robots.txt")
    try:
        _, _, body = fetch(robots_url)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return (lambda u: True), "no robots.txt (404)"
        raise
    if "<html" in body[:2000].lower() and "user-agent" not in body.lower():
        return (lambda u: True), "no robots.txt (HTML/SPA shell returned); no rules to read"
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.splitlines())
    note = "rules read"
    if "content-signal" in body.lower():
        sig = re.search(r"Content-Signal:\s*([^\n\r]+)", body, re.I)
        note += f"; Content-Signal: {sig.group(1).strip() if sig else '?'}"
    return (lambda u: rp.can_fetch(UA, u)), note


def select(offers, cap):
    """Cap per shop, round-robin across categories, best discount first."""
    by_cat = {}
    for o in sorted(offers, key=lambda x: -x["discountPercent"]):
        by_cat.setdefault(o["category"], []).append(o)
    picked, cats = [], list(by_cat)
    while len(picked) < cap and any(by_cat[c] for c in cats):
        for c in cats:
            if by_cat[c] and len(picked) < cap:
                picked.append(by_cat[c].pop(0))
    return picked


def main():
    report, all_offers = {}, []
    for name, why in SKIPPED.items():
        report[name] = {"status": f"skipped/deferred: {why}", "offers_extracted": 0}

    for site in SITES:
        shop, base = site["shopName"], site["base"]
        entry = {"listings": site["listings"], "offers_extracted": 0}
        report[shop] = entry
        try:
            allowed, note = robots_ok(base)
            entry["robots"] = note
        except Exception as e:
            entry["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            entry["status"] = "blocked/unreachable at robots.txt — skipped"
            print(shop, entry["status"]); time.sleep(DELAY); continue

        queue = list(site["listings"])
        fetched, found, errors, discovered = [], [], [], []
        while queue and len(fetched) < MAX_PAGES:
            url = queue.pop(0)
            if url in [f["url"] for f in fetched]:
                continue
            if not allowed(url):
                errors.append(f"{url}: disallowed by robots.txt — not fetched")
                continue
            time.sleep(DELAY)
            try:
                _, final, body = fetch(url)
            except Exception as e:
                errors.append(f"{url}: {e}")
                continue
            if re.search(r"just a moment|attention required|cf-challenge|"
                         r"verify you are human", body[:5000], re.I):
                errors.append(f"{url}: bot-challenge page — not bypassed")
                continue
            page_offers = parse_page(site, final, body)
            fetched.append({"url": url, "finalUrl": final, "bytes": len(body),
                            "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            if len(fetched) == 1 and \
                    urllib.parse.urlparse(final).netloc == \
                    urllib.parse.urlparse(base).netloc:
                # discover from the seed page only, and only on the shop's
                # own host (Daily Shopping redirects to othoba.com — do
                # not wander onto the marketplace's other categories)
                for bucket, durl in discover(final, body, set(queue)):
                    if durl not in queue:
                        queue.append(durl)
                        discovered.append(f"{bucket}: {durl}")

        # dedupe by sourceUrl, keep first
        uniq, seen = [], set()
        for o in found:
            if o["sourceUrl"] not in seen:
                seen.add(o["sourceUrl"]); uniq.append(o)
        picked = select(uniq, MAX_PER_SHOP)
        entry.update({"pages": fetched, "discovered": discovered,
                      "offers_found_total": len(uniq),
                      "offers_extracted": len(picked)})
        if errors:
            entry["fetch_errors"] = errors
        if picked:
            entry["status"] = f"worked: {len(picked)} offers"
        elif not fetched:
            entry["status"] = "blocked/unreachable on listing pages — skipped, not bypassed"
        else:
            entry["status"] = ("fetched OK but no verifiable old>new price pairs "
                               "in server-rendered HTML (JS-rendered or single-price)")
        all_offers.extend(picked)
        print(shop, entry["status"], f"(found {len(uniq)})")

    out = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Real superstore/grocery offers fetched from official shop "
                 "websites; validFrom/validTo=null means the site did not state "
                 "validity dates. Agora oldPrice = listed price + exact TK OFF "
                 "badge. Category pages discovered from links on fetched pages; "
                 "403/bot-challenge shops skipped, never bypassed."),
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"\nWrote {OUT} — {len(all_offers)} offers from "
          f"{len(set(o['shopName'] for o in all_offers))} shops")
    return out


collect_superstore = main


if __name__ == "__main__":
    main()
