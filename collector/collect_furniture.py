#!/usr/bin/env python3
"""
OfferKhuji BD — Furniture segment collector (free, stdlib only).

Same offer schema as tech_offers.json, plus a top-level "shops" list
(name/url/offerCount/status for EVERY attempted shop, including 0-offer
shops, so the app can show shop tiles with an honest
"currently no discount" empty state). Categories: Table / Chair / Sofa /
Bed / Wardrobe / Other, classified from the product title / category name
/ deep-link wording only.

Gentle/lawful: robots.txt first per shop (a 404 robots.txt means no
robots file / no rules; 403/unreachable robots = skip, never bypass;
crawl-delay honoured), ~1 request/second otherwise, honest UA, max
6 pages/shop, cap 8 offers/shop. Category pages beyond seeds are
DISCOVERED from links on pages actually fetched. Only verifiable
old>new price pairs with a product photo and deep link are kept;
a "% off" badge with a single price is NOT turned into an invented
old price. validFrom/validTo stay null unless the site states dates
(Brothers payload states fg_discount_end_date).

Shops (official domains verified by web search 2026-12-28; see
furniture-research.md):
  Otobi (otobi.com), Nadia Furniture (nadiafurniture.com),
  Hatil (hatil.com), Akhtar Furnishers (akhtar.com.bd),
  Partex Furniture (partexfurniture.com),
  Regal Furniture / RFL (regalfurniturebd.com),
  Brothers Furniture (brothersfurniture.com.bd),
  Living Room (livingroombd.com — bedding/decor shop found, security
  check page; not verified as a furniture brand),
  JMG Furniture (jmg.furniture), ISHO (isho.com),
  Navana Furniture (navanafurniture.com)

Run: python3 collect_furniture.py  ->  furniture_offers.json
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
OUT = Path(__file__).with_name("furniture_offers.json")
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 6

SITES = [
    {"shopName": "Otobi", "brand": "Otobi", "base": "https://otobi.com/",
     "listings": ["https://otobi.com/"]},
    {"shopName": "Nadia Furniture", "brand": "Nadia",
     "base": "https://www.nadiafurniture.com/",
     "listings": ["https://www.nadiafurniture.com/",
                  "https://www.nadiafurniture.com/shop/category/bedroom-beds-1344"]},
    {"shopName": "Hatil", "brand": "Hatil", "base": "https://hatil.com/",
     "listings": ["https://hatil.com/"]},
    {"shopName": "Akhtar Furnishers", "brand": "Akhtar",
     "base": "https://akhtar.com.bd/",
     "listings": ["https://akhtar.com.bd/shop"]},
    {"shopName": "Partex Furniture", "brand": "Partex",
     "base": "https://www.partexfurniture.com/",
     "listings": ["https://www.partexfurniture.com/"]},
    {"shopName": "Regal Furniture", "brand": "Regal",
     "base": "https://regalfurniturebd.com/",
     "listings": ["https://regalfurniturebd.com/",
                  "https://regalfurniturebd.com/c/products"]},
    {"shopName": "Brothers Furniture", "brand": "Brothers",
     "base": "https://www.brothersfurniture.com.bd/",
     "listings": ["https://www.brothersfurniture.com.bd/all-discounted",
                  "https://www.brothersfurniture.com.bd/"]},
    {"shopName": "Living Room", "brand": "Living Room",
     "base": "https://livingroombd.com/",
     "listings": ["https://livingroombd.com/"]},
    {"shopName": "JMG Furniture", "brand": "JMG",
     "base": "https://jmg.furniture/",
     "listings": ["https://jmg.furniture/", "https://jmg.furniture/shop/"]},
    {"shopName": "ISHO", "brand": "ISHO", "base": "https://www.isho.com/",
     "listings": ["https://www.isho.com/"]},
    {"shopName": "Navana Furniture", "brand": "Navana",
     "base": "https://www.navanafurniture.com/",
     "listings": ["https://www.navanafurniture.com/",
                  "https://www.navanafurniture.com/shop/"]},
]

BUCKETS = [
    ("sale", r"(^|[-/])(all-)?(sale|offers?|discounted?|deals?|flashsale)([-/]|$)"),
    ("sofa", r"sofa|divan"),
    ("bed", r"(^|[-/])beds?([-/]|$)|bedroom"),
    ("chair", r"(^|[-/])chairs?([-/]|$)|stool|ottoman"),
    ("table", r"(^|[-/])tables?([-/]|$)|(^|[-/])desk([-/]|$)"),
    ("wardrobe", r"wardrobe|almirah|cupboard"),
]

EXCLUDE = re.compile(
    r"mattress|bed ?sheet|bedding|pillow|comforter|curtain|blanket|"
    r"table ?lamp|floor lamp|wall decor|showpiece|door lock|"
    r"bed ?cover|quilt|towel", re.I)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.url, r.read(6_000_000).decode("utf-8", "ignore")


def num(s):
    try:
        v = float(str(s).replace(",", "").strip())
        # site payloads sometimes carry float dust (9000.00005); taka prices
        # are whole, so snap near-integers instead of publishing dust
        return int(round(v)) if abs(v - round(v)) < 0.01 else v
    except Exception:
        return None


def clean_title(t):
    t = htmlmod.unescape(re.sub(r"<[^>]+>", " ", t or ""))
    t = re.sub(r"<!--.*?-->", " ", t)
    return re.sub(r"\s+", " ", t).strip()[:160]


def category_of(title, url="", hint=""):
    t = f"{title} {hint} {urllib.parse.unquote(url)}".lower()
    t = t.replace("-", " ").replace("_", " ").replace("/", " ")
    if re.search(r"\brack\b|cabinet|showcase|bookshelf|book shelf|shoe rack",
                 title.lower()):
        return "Other"
    if re.search(r"sofa cum bed|sofa bed", t):
        return "Sofa"
    if re.search(r"bed ?side|bedside|dressing table|center table|centre table|"
                 r"coffee table|dining table|reading table|computer table|"
                 r"director table|executive table|conference table|side table|"
                 r"tea table|console table", t):
        return "Table"
    if re.search(r"\bsofa\b|divan|sectional|loveseat|recliner", t):
        return "Sofa"
    if re.search(r"wardrobe|almirah|cupboard|closet", t):
        return "Wardrobe"
    if re.search(r"\bbed\b|bedroom set|bunk", t) and "bedroom" not in title.lower():
        return "Bed"
    if re.search(r"\bchair\b|stool|ottoman|armchair|bench", t):
        return "Chair"
    if re.search(r"\btable\b|\bdesk\b", t):
        return "Table"
    if re.search(r"\bbed\b", title.lower()):
        return "Bed"
    return "Other"


def img_in(chunk, base):
    ds = [htmlmod.unescape(x) for x in
          re.findall(r'data-src="([^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
          if "placeholder" not in x.lower() and not x.startswith("data:")]
    if ds:
        return urllib.parse.urljoin(base, ds[-1])
    srcs = [htmlmod.unescape(x) for x in re.findall(r'<img[^>]+src="([^"]+)"', chunk, re.I)
            if not x.startswith("data:") and "logo" not in x.lower()
            and "placeholder" not in x.lower()]
    if srcs:
        return urllib.parse.urljoin(base, srcs[-1])
    ss = re.findall(r'srcset="([^"]+)"', chunk, re.I)
    if ss:
        parts = [p.strip().split(" ")[0] for p in htmlmod.unescape(ss[-1]).split(",")]
        parts = [p for p in parts if p and not p.startswith("data:")]
        if parts:
            return urllib.parse.urljoin(base, parts[len(parts) // 2])
    return None


def title_link(chunk):
    titles = [clean_title(x) for x in
              re.findall(r'woocommerce-loop-product__title[^>]*>(?:<a[^>]*>)?([^<]{3,200})', chunk)]
    links = [(h, clean_title(t)) for h, t in
             re.findall(r'<a href="([^"]+)"[^>]*>(.{3,400}?)</a>', chunk, re.S)]
    links = [(h, t) for h, t in links if len(t) >= 3 and
             t.lower() not in ("buy now", "add to cart", "quick view", "shop now",
                               "in stock", "out of stock", "wishlist", "view product")]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("product-category", "/category/", "/category-",
                                         "checkout", "account", "wishlist", "compare",
                                         "javascript:", "mailto:", "add-to-cart",
                                         "/brand/", "filter_", "/cart", "/shop/category"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{3,200})"', chunk)]
    if links:
        href, title = links[-1]
        if titles and len(titles[-1]) >= len(title):
            title = titles[-1]
        elif alts and (title.endswith("...") or len(title) < 5):
            title = max(alts, key=len)
        return href, title
    if titles:
        return None, titles[-1]
    return None, (max(alts, key=len) if alts else "")


def make_offer(site, title, old, new, url, img, base, hint="",
               valid_from=None, valid_to=None):
    title = clean_title(title).rstrip(" -")
    if (not title or not old or not new or old <= new or new < 300
            or not img or not url or EXCLUDE.search(title)):
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 80:
        return None
    today = datetime.now(DHAKA).date().isoformat()
    if valid_to and valid_to < today:
        return None  # stated end date already passed
    if valid_from and valid_from > today:
        return None  # stated start date not reached yet
    full_url = urllib.parse.urljoin(base, htmlmod.unescape(url))
    return {
        "shopName": site["shopName"], "brand": site["brand"],
        "category": category_of(title, full_url, hint),
        "title": title, "oldPrice": old, "newPrice": new,
        "discountPercent": pct,
        "validFrom": valid_from, "validTo": valid_to,
        "sourceType": "Website",
        "sourceUrl": full_url,
        "imageUrl": img, "conditions": None,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


CUR = r"(?:&#2547;|৳|Tk\.?|BDT)"
AMT = r"([\d,]+(?:\.\d+)?)"


def amounts_in(fragment):
    out = []
    for m in re.finditer(CUR + r"(?:\s|&nbsp;|<[^>]+>)*" + AMT, fragment, re.I):
        out.append(num(m.group(1)))
    for m in re.finditer(AMT + r"(?:\s|&nbsp;)*" + CUR, fragment, re.I):
        out.append(num(m.group(1)))
    return [a for a in out if a]


def parse_brothers_payload(site, base, body):
    """Brothers (Nuxt/devalue): fg_up=old price, fg_up_final=new price,
    fg_discount_end_date stated on site. Explicit pair, not derived."""
    offers = []
    m = re.search(r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', body, re.S)
    if not m:
        return offers
    try:
        arr = json.loads(htmlmod.unescape(m.group(1)))
    except Exception:
        return offers
    if not isinstance(arr, list):
        return offers

    def resolve(i, depth=0):
        if depth > 30 or not isinstance(i, int) or i < 0 or i >= len(arr):
            return i
        v = arr[i]
        if isinstance(v, dict):
            return {k: resolve(val, depth + 1) for k, val in v.items()}
        if isinstance(v, list):
            if v and v[0] in ("ShallowReactive", "Reactive", "Ref", "ShallowRef"):
                return resolve(v[1], depth + 1) if len(v) > 1 else None
            if v and v[0] == "Date":
                return v[1] if len(v) > 1 else None
            return [resolve(x, depth + 1) for x in v]
        return v

    found = []

    def walk(x):
        if isinstance(x, dict):
            if "fg_up" in x and "fg_up_final" in x and "fg_url" in x:
                found.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(resolve(0))
    for x in found:
        end = x.get("fg_discount_end_date")
        start = x.get("fg_discount_start_date")
        o = make_offer(
            site, x.get("acc_ledger_name") or "", num(x.get("fg_up")),
            num(x.get("fg_up_final")),
            urllib.parse.urljoin(base, "/product/" + str(x.get("fg_url"))),
            x.get("fg_image"), base, hint=str(x.get("fg_category_name") or ""),
            valid_from=start if isinstance(start, str) and re.match(r"\d{4}-\d{2}-\d{2}", start) else None,
            valid_to=end if isinstance(end, str) and re.match(r"\d{4}-\d{2}-\d{2}", end) else None)
        if o:
            offers.append(o)
    return offers


def parse_page(site, base, body):
    shop = site["shopName"]
    offers, seen = [], set()

    def add(o, chunk=""):
        tail = chunk[-2500:]
        if "outofstock" in tail and "instock" not in tail.split("outofstock")[-1]:
            return
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"])
            offers.append(o)

    for o in parse_brothers_payload(site, base, body):
        add(o)

    # A. WooCommerce / generic <del>old</del> ... <ins>new</ins>
    for m in re.finditer(r"<del[^>]*>(.*?)</del>(.{0,600}?)<ins[^>]*>(.*?)</ins>",
                         body, re.S | re.I):
        olds, news = amounts_in(m.group(1)), amounts_in(m.group(3))
        chunk = body[max(0, m.start() - 6000):m.start()]
        href, title = title_link(chunk)
        if olds and news and href:
            add(make_offer(site, title, olds[0], news[0], href,
                           img_in(chunk, base), base), chunk)

    # B. <del>old</del> then a following plain price (Odoo/Active style);
    #    screen-reader duplicate of the old price is rejected by old<=new.
    for m in re.finditer(r"<del[^>]*>(.*?)</del>", body, re.S | re.I):
        olds = amounts_in(m.group(1))
        after = body[m.end():m.end() + 500]
        news = [a for a in amounts_in(after) if olds and a < olds[0]]
        chunk = body[max(0, m.start() - 6000):m.start()]
        href, title = title_link(chunk)
        if olds and news and href:
            add(make_offer(site, title, olds[0], news[0], href,
                           img_in(chunk, base), base), chunk)

    # C. Magento old-price / special-price data-price-amount (Partex)
    for m in re.finditer(
            r"old-price.*?data-price-amount=\"([\d.]+)\".{0,1200}?"
            r"(?:special-price|finalPrice).*?data-price-amount=\"([\d.]+)\"",
            body, re.S | re.I):
        chunk = body[max(0, m.start() - 6000):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base), chunk)

    # D. <s>old</s> / line-through old, with a following price amount
    for pat in (r"<s[^>]*>(.*?)</s>",
                r'class="[^"]*line-through[^"]*"[^>]*>(.*?)</span>'):
        for m in re.finditer(pat, body, re.S | re.I):
            olds = amounts_in(m.group(1))
            after = body[m.end():m.end() + 400]
            news = [a for a in amounts_in(after) if olds and a < olds[0]]
            chunk = body[max(0, m.start() - 5000):m.start()]
            href, title = title_link(chunk)
            if olds and news and href:
                add(make_offer(site, title, olds[0], news[0], href,
                               img_in(chunk, base), base), chunk)
    return offers


def discover(base, body, already):
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href).strip())
        p = urllib.parse.urlparse(url)
        if p.netloc != host or url in already:
            continue
        if p.query and "categoryName" not in p.query and "categoryId" not in p.query:
            continue
        if re.search(r"checkout|account|cart|login|wishlist|compare|add-to-cart|"
                     r"/feed|/page/\d|my-account", p.path, re.I):
            continue
        # product deep links are not category pages (product-category is)
        if re.search(r"/product/(?!category)", p.path) or "/details" in p.path:
            continue
        hay = urllib.parse.unquote(p.path + " " + p.query)
        for bucket, pat in BUCKETS:
            if re.search(pat, hay, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                # prefer the bucket's own word (sofa over divan, bed over
                # bedroom), category-ish paths, and non-truncated slugs
                # (Hatil menu has hrefs ending in "-")
                score = (0 if bucket in hay.lower() else 1,
                         1 if p.path.rstrip("/").endswith("-") else 0,
                         0 if re.search(r"categor|shop|furniture|range|/c/",
                                        p.path, re.I) else 1,
                         len(segs), len(p.path))
                if bucket not in cands or score < cands[bucket][0]:
                    cands[bucket] = (score, url)
    return [(b, cands[b][1]) for b, _ in BUCKETS if b in cands]


def select_diverse(offers, cap=MAX_PER_SHOP):
    by_cat = {}
    for o in sorted(offers, key=lambda x: -x["discountPercent"]):
        by_cat.setdefault(o["category"], []).append(o)
    order = ["Sofa", "Bed", "Table", "Chair", "Wardrobe", "Other"]
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    return out


def collect_furniture():
    report, all_offers, shops = {}, [], []
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"segment": "furniture", "url": base,
               "listings": list(site["listings"]), "offers_extracted": 0}
        delay = DELAY
        rp = urllib.robotparser.RobotFileParser()
        robots_ok = False
        try:
            _, _, robots_body = fetch(urllib.parse.urljoin(base, "/robots.txt"))
            if "<html" in robots_body[:500].lower():
                rep["robots"] = "no robots.txt (HTML/SPA shell returned); no rules to read"
            elif not robots_body.strip():
                rep["robots"] = "robots.txt empty; no rules to read"
            else:
                rp.parse(robots_body.splitlines())
                robots_ok = True
                rep["robots"] = "rules read"
                cd = rp.crawl_delay(UA)
                if cd:
                    delay = max(DELAY, float(cd))
                    rep["crawl_delay"] = delay
        except urllib.error.HTTPError as e:
            if e.code == 404:
                rep["robots"] = "no robots.txt (404); no rules to read"
            else:
                rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
                rep["status"] = "blocked/unreachable at robots.txt — skipped"
                rep["offers_found_total"] = 0
                report[shop] = rep
                shops.append({"name": shop, "url": base, "offerCount": 0,
                              "status": rep["status"]})
                print(shop, rep["status"], flush=True)
                time.sleep(DELAY)
                continue
        except Exception as e:
            rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            rep["status"] = "blocked/unreachable at robots.txt — skipped"
            rep["offers_found_total"] = 0
            report[shop] = rep
            shops.append({"name": shop, "url": base, "offerCount": 0,
                          "status": rep["status"]})
            print(shop, rep["status"], flush=True)
            time.sleep(DELAY)
            continue
        time.sleep(delay)

        queue = list(site["listings"])
        fetched, found = [], []
        while queue and len(fetched) < MAX_PAGES:
            url = queue.pop(0)
            if url in fetched:
                continue
            if robots_ok and not rp.can_fetch(UA, url):
                rep.setdefault("robots_disallowed", []).append(url)
                continue
            try:
                _, final, body = fetch(url)
            except Exception as e:
                rep.setdefault("fetch_errors", []).append(f"{url}: {e}")
                time.sleep(delay)
                continue
            fetched.append(url)
            if ("One moment, please" in body[:2000] or "Just a moment" in body[:2000]
                    or "Security Check Required" in body[:3000]):
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: bot-challenge/security-check page — not bypassed")
                time.sleep(delay)
                continue
            page_offers = parse_page(site, base, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body),
                 "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            if len(fetched) <= 2:
                for bucket, durl in discover(base, body, set(queue) | set(fetched)):
                    if durl not in queue:
                        queue.append(durl)
                        rep.setdefault("discovered", []).append(f"{bucket}: {durl}")
            time.sleep(delay)

        dedup = {}
        for o in found:
            dedup.setdefault(o["sourceUrl"], o)
        selected = select_diverse(list(dedup.values()))
        rep["offers_found_total"] = len(dedup)
        rep["offers_extracted"] = len(selected)
        if selected:
            rep["status"] = f"worked: {len(selected)} offers"
        elif rep.get("fetch_errors") and not rep.get("pages"):
            rep["status"] = "blocked/unreachable on listing pages — skipped, not bypassed"
        elif rep.get("fetch_errors") and all(
                "bot-challenge" in e or "security-check" in e
                for e in rep["fetch_errors"]):
            rep["status"] = ("blocked: bot-challenge/security-check page — "
                             "not bypassed; currently no discount collected")
        else:
            rep["status"] = ("no verifiable old>new discount with photo in fetched HTML "
                             "(single price only, JS-rendered, or no sale running); "
                             "currently no discount collected")
        report[shop] = rep
        shops.append({"name": shop, "url": base,
                      "offerCount": len(selected), "status": rep["status"]})
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup), flush=True)

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Real furniture offers fetched from official BD shop websites; "
                 "categories Table/Chair/Sofa/Bed/Wardrobe/Other; "
                 "validFrom/validTo=null means the site did not state validity "
                 "dates. Category pages discovered from links on fetched pages; "
                 "403/bot-challenge shops skipped, never bypassed. shops lists "
                 "every attempted shop including 0-offer shops for app shop "
                 "tiles with an honest 'currently no discount' empty state."),
        "siteReport": report,
        "shops": shops,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "shops", len(shops), "->", OUT)
    return data


if __name__ == "__main__":
    collect_furniture()
