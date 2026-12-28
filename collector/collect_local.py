#!/usr/bin/env python3
"""
OfferKhuji BD — Local popular Dhaka shops collector (free, stdlib only).

Same offer schema as tech_offers.json (shopName/brand/category/title/
oldPrice/newPrice/discountPercent/validFrom/validTo/sourceType/sourceUrl/
imageUrl/conditions/lastChecked/isReal) plus city/area (as in offers.json)
so the app can show which Dhaka area each local shop is in.

Gentle/lawful: robots.txt first per shop (403/unreachable robots = skip
shop, never bypass), ~1 request/second, honest UA, max 5 pages/shop,
cap 8 offers/shop. Category/sale pages are DISCOVERED from links on the
homepage actually fetched — no invented listing URLs (seed = homepage
only, domains verified by web search 2026-12-28, see
local-shops-research.md). Only verifiable old>new price pairs with a
product photo and deep link are kept; validFrom/validTo stay null unless
a page states dates (none parsed here).

Name verification (2026-12-28):
  "Super Saver Shop" (trimmer) -> no BD shop of that name found; the big
    BD trimmer seller is Shaver Shop Bangladesh (shavershop.com.bd,
    Maniknagar), sister brand of SSB Leather.
  "SSBL" -> SSB Leather (ssbleather.com, Banani + Maniknagar showrooms;
    "SSBL Leather" is used in its own sale posts).
  "desis bile darası" -> garbled, UNVERIFIABLE as spoken. Closest real
    "deshi" clothing names found: Deshiflex (Mirpur-11), Deshi Dosh,
    Deshi E-shop (Mirpur-2), Deshi Bazar BD (small FB pages). Deshiflex
    is attempted as a candidate only — confirm with Iqbal.
  Export-goods: Kashas Export Shoes (Uttara), HyperShop (Mirpur-10,
    export/wholesale clothing + retail shop).
  Areas: ChoronJugol Mirpur-10, Shordindu New Market, Orange Lifestyle
    + Healthy Feet Shop Elephant Road, Cats Eye Gulshan-2, Moment
    Fashion Islampur (Old Dhaka), BD Choice New Market (Facebook-only,
    no verified website -> skipped, not invented).

Run: python3 collect_local.py  ->  local_offers.json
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
OUT = Path(__file__).with_name("local_offers.json")
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 5

# segment: shoe | trimmer | clothing  (drives discovery + classification)
SITES = [
    {"shopName": "ChoronJugol", "segment": "shoe", "city": "Dhaka",
     "area": "Mirpur-10", "base": "https://choronjugol.com/",
     "note": "Mirpur-10 showroom (beside Popular Diagnostic Centre Unit-2); also Cumilla outlet. Already in tech_offers.json (12) — dedupe by sourceUrl when merging."},
    {"shopName": "Shaver Shop Bangladesh", "segment": "trimmer", "city": "Dhaka",
     "area": "Maniknagar", "base": "https://shavershop.com.bd/",
     "note": "Iqbal's 'Super Saver Shop' (trimmer) — no BD shop with that exact name verified; this is the large BD trimmer seller, Maniknagar corporate office/showroom, sister brand of SSB Leather."},
    {"shopName": "SSB Leather", "segment": "shoe", "city": "Dhaka",
     "area": "Banani", "base": "https://ssbleather.com/",
     "note": "Iqbal's 'SSBL' — SSB Leather ('SSBL Leather' in its own sale posts); Banani Rd-11 + Maniknagar showrooms."},
    {"shopName": "Kashas Export Shoes", "segment": "shoe", "city": "Dhaka",
     "area": "Uttara", "base": "https://kashasbd.com/",
     "note": "Export-quality leather shoes; Uttara Sector-9 (opp. Mascot Plaza) + Sector-7 BGB Market outlets."},
    {"shopName": "HyperShop", "segment": "clothing", "city": "Dhaka",
     "area": "Mirpur-10", "base": "https://hypershop.com.bd/",
     "note": "Export/wholesale clothing supplier (Shah Ali Plaza, Mirpur-10) with retail online shop."},
    {"shopName": "Shordindu", "segment": "clothing", "city": "Dhaka",
     "area": "New Market", "base": "https://shordindu.com.bd/",
     "note": "Ethnic clothing; Shop-159, Dhaka New Market (+ Mirpur/Uttara/Bashundhara City outlets)."},
    {"shopName": "Orange Lifestyle", "segment": "shoe", "city": "Dhaka",
     "area": "Elephant Road", "base": "https://orangelifestyle.com.bd/",
     "note": "Shoe store, Chourongi Bhaban, New Elephant Road (New Market area)."},
    {"shopName": "Cats Eye", "segment": "clothing", "city": "Dhaka",
     "area": "Gulshan-2", "base": "https://catseye.com.bd/",
     "note": "Clothing chain; Gulshan-2 Rupayan Golden Age showroom (+ New Elephant Road, Mirpur, Uttara outlets)."},
    {"shopName": "Healthy Feet Shop", "segment": "shoe", "city": "Dhaka",
     "area": "Elephant Road", "base": "https://www.healthyfeetshop.com/",
     "note": "Shoe shop, Elephant Road (per its LinkedIn/company listing)."},
    {"shopName": "Moment Fashion", "segment": "clothing", "city": "Dhaka",
     "area": "Islampur, Old Dhaka", "base": "https://momentfashion.com.bd/",
     "note": "Old Dhaka wholesale/retail dresses, Babuli Islampur Complex, Patuatuli Road; domain as listed on its Facebook page — verify homepage title in siteReport."},
    {"shopName": "Deshiflex", "segment": "clothing", "city": "Dhaka",
     "area": "Mirpur-11", "base": "https://www.deshiflex.shop/",
     "note": "CANDIDATE ONLY for garbled 'desis bile darası' (unverifiable as spoken); streetwear, Mirpur-11 address on site. Confirm name with Iqbal."},
]
SKIPPED = {
    "BD Choice (New Market)": ("popular New Market dress shop (Biswas Building, Shop-148) but "
                               "Facebook-only; 'bdchoice.com.bd' is its FB handle, no verified "
                               "website found 2026-12-28 — skipped, not invented. "
                               "Route: permission/merchant-submit for FB offers."),
    "Super Saver Shop (exact name)": ("no Bangladeshi shop with this exact name verified "
                                      "2026-12-28 (web results are a German store + CareMe "
                                      "'Super Saver' campaign); collected Shaver Shop "
                                      "Bangladesh instead — confirm with Iqbal."),
    "'desis bile darası' (exact)": ("garbled name, unverifiable as spoken; candidates: Deshiflex, "
                                   "Deshi Dosh, Deshi E-shop (Mirpur-2), Deshi Bazar BD. "
                                   "Deshiflex attempted as candidate only."),
}

BUCKETS = {
    "shoe": [(r"(sale|offer|discount|clearance)"), (r"(sneaker|running)"),
             (r"(formal|leather|loafer)"), (r"(ladies|women)"), (r"(shop|collection|category)")],
    "trimmer": [(r"(trimmer|shaver|clipper)"), (r"(sale|offer|flash)"),
                (r"(grooming|hair)"), (r"(shop)")],
    "clothing": [(r"(sale|offer|discount|clearance)"), (r"(shirt|panjabi|kurta)"),
                 (r"(saree|dress|three-piece|kurti)"), (r"(jeans|pant|trouser)"),
                 (r"(shop|collection|category)")],
}

BRANDS = ["Kemei", "Philips", "Xiaomi", "ENCHEN", "Oraimo", "VGR", "Panasonic", "HTC",
          "Geemy", "Braun", "Wahl", "Nova", "SSB", "Kashas", "Cats Eye", "Shordindu",
          "ChoronJugol", "HyperShop", "Deshiflex", "Nike", "Adidas", "Puma", "Fila",
          "Redtape", "Red Tape"]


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


def classify(title, segment):
    t = title.lower()
    if re.search(r"trimmer|shaver|clipper|epilator|straightener|straightening|styler|hair dryer|body groom|oneblade|curler|grooming|multigrooming|lady care|facial hair|haircutting|super taper", t):
        return "Trimmer"
    if re.search(r"belt|wallet|bag|backpack|socks|insole|brush|polish|cap\b|perfume|"
                 r"shoe ?horn|shoehorn|bottle|boxer|underwear|key ?ring|ankle support|"
                 r"sponge|crease|beard.*oil|deodorizer|deodorant|cleaning agent|passport|cleaner", t):
        return "Accessories"
    if re.search(r"women|ladies", t) and re.search(r"kurta|kameez|tunic|dress", t):
        return "Dress"
    if segment == "shoe" or re.search(r"sneaker|shoe|sandal|loafer|slipper|footwear|boot", t):
        return "Shoe"
    if re.search(r"panjabi|kurta", t):
        return "Panjabi"
    if re.search(r"saree|sharee", t):
        return "Saree"
    if re.search(r"jeans|denim pant", t):
        return "Jeans"
    if re.search(r"t-?shirt|tee\b|polo", t):
        return "T-Shirt"
    if re.search(r"shirt", t):
        return "Shirt"
    if re.search(r"jacket|hoodie|sweater|blazer|coat", t):
        return "Jacket"
    if re.search(r"dress|kurti|kameez|three.?piece|gown|borka|burqa|abaya", t):
        return "Dress"
    if re.search(r"pant|trouser|jogger|shorts", t):
        return "Pant"
    return "Clothing" if segment == "clothing" else "Other"


def brand_of(title, shop):
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    return shop


def img_in(chunk, base):
    ds = re.findall(r'data-src="([^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
    if ds:
        return urllib.parse.urljoin(base, htmlmod.unescape(ds[-1]))
    ms = re.findall(r'src="(/_next/image\?url=([^&"]+)[^"]*)"', chunk)
    if ms:
        return urllib.parse.urljoin(base, urllib.parse.unquote(ms[-1][1]))
    srcs = [htmlmod.unescape(x) for x in re.findall(r'<img[^>]+src="([^"]+)"', chunk, re.I)
            if not x.startswith("data:") and "logo" not in x.lower()
            and "placeholder" not in x.lower()]
    if srcs:
        return urllib.parse.urljoin(base, srcs[-1])
    ss = re.findall(r'srcset="([^"]+)"', chunk, re.I)
    if ss:
        first = htmlmod.unescape(ss[-1]).split(",")[0].strip().split(" ")[0]
        if first and not first.startswith("data:"):
            return urllib.parse.urljoin(base, first)
    return None


def title_link(chunk):
    links = [(h, clean_title(t)) for h, t in
             re.findall(r'<a href="([^"]+)"[^>]*>(.{4,400}?)</a>', chunk, re.S)]
    links = [(h, t) for h, t in links if len(t) >= 4 and
             t.lower() not in ("buy now", "add to cart", "quick view", "shop now",
                               "order now", "view details")]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("index.php", "/category", "checkout", "account",
                                         "wishlist", "compare", "javascript:", "mailto:",
                                         "facebook.com", "instagram.com"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{8,200})"', chunk)]
    names = [clean_title(x) for x in re.findall(
        r'class="[^"]*(?:tile-name|product-title|product-name|card__heading)[^"]*"[^>]*>([^<]{4,160})<',
        chunk)]
    prod = [h for h in re.findall(r'<a[^>]+href="([^"]+)"', chunk)
            if re.search(r"/(product|item)/", h)]
    if prod and names:
        return prod[-1], names[-1]
    if links:
        href, title = links[-1]
        if alts and (title.endswith("...") or len(title) < 12):
            title = max(alts, key=len)
        return href, title
    if prod:
        return prod[-1], (max(alts, key=len) if alts else "")
    return None, (max(alts, key=len) if alts else "")


def make_offer(site, title, old, new, url, img, base):
    title = clean_title(title)
    if not title or not old or not new or old <= new or new < 50 or not img or not url:
        return None
    if re.search(r"/(collections?|category|c|shop|sale|item-category)/?$|/(collections?|category|c)/",
                 urllib.parse.urlparse(urllib.parse.urljoin(base, url)).path, re.I):
        return None  # listing page, not a product deep link
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 65:
        return None
    return {
        "shopName": site["shopName"], "brand": brand_of(title, site["shopName"]),
        "city": site["city"], "area": site["area"],
        "category": classify(title, site["segment"]),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": None, "validTo": None, "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)),
        "imageUrl": img, "conditions": None,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_page(site, base, body):
    body = body.replace("&#2547;", "৳")  # else "2547" is captured as a price
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    # A. WooCommerce <del>old</del> <ins>new</ins> (most BD local shops)
    for m in re.finditer(
            r'<del[^>]*>(?:(?!</del>).)*?([\d,]+(?:\.\d+)?)(?:(?!</del>).)*?</del>'
            r'\s*(?:<span class="screen-reader-text">.*?</span>\s*)?'
            r'<ins[^>]*>(?:(?!</ins>).)*?([\d,]+(?:\.\d+)?)',
            body, re.S | re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base))
    # B. OpenCart price-old / price-new
    for m in re.finditer(r'class="price-old">\s*(?:৳|Tk\.?)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(r'class="price-new">\s*(?:৳|Tk\.?)?\s*([\d,]+)', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(site, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))
    # C. "price old" style: new first, old in *-old class
    for m in re.finditer(r'class="[^"]*\bold\b[^"]*">\s*(?:৳|Tk\.?)?\s*([\d,]{3,})\s*(?:৳)?\s*<', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(
            r'class="(?:price|[^"]*\bnew\b[^"]*)">\s*(?:৳|Tk\.?)?\s*([\d,]{3,})\s*(?:৳)?\s*<', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(site, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))
    # D. line-through old price, new price before it (Next.js style)
    for m in re.finditer(r'class="[^"]*line-through[^"]*">\s*(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3500):m.start()]
        nm = list(re.finditer(r'(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]{3,})', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(site, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))
    # E. <s>old</s> / <strike>old</strike> with a plain ৳ amount nearby
    for m in re.finditer(r'<(?:s|strike)[^>]*>\s*(?:৳|Tk\.?)?\s*([\d,]{3,})\s*(?:৳)?\s*</(?:s|strike)>', body, re.I):
        chunk = body[max(0, m.start() - 4000):m.start()]
        after = body[m.end():m.end() + 400]
        nm = list(re.finditer(r'(?:৳|Tk\.?)\s*([\d,]{3,})', chunk)) or \
            list(re.finditer(r'(?:৳|Tk\.?)\s*([\d,]{3,})', after))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(site, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))
    # F. Shopify-style compare_at_price embedded JSON near title/url/image
    for m in re.finditer(r'"compare_at_price"\s*:\s*"?([\d,]+(?:\.\d+)?)"?', body):
        chunk = body[max(0, m.start() - 3000):m.start() + 500]
        pm = list(re.finditer(r'"price"\s*:\s*"?([\d,]+(?:\.\d+)?)"?', chunk))
        href, title = title_link(chunk)
        if pm and href:
            old, new = num(m.group(1)), num(pm[-1].group(1))
            if old and new and old > 100000:  # Shopify cents
                old, new = old / 100, new / 100
            add(make_offer(site, title, old, new, href, img_in(chunk, base), base))
    # G. Shopify: <s class="price-item--regular">Tk OLD</s> ... price-item--sale Tk NEW
    for m in re.finditer(r'<s class="price-item[^"]*">\s*(?:Tk\.?|৳)\s*([\d,]+(?:\.\d+)?)',
                         body, re.I):
        after = body[m.end():m.end() + 600]
        nm = re.search(r'price-item--sale[^"]*">\s*(?:Tk\.?|৳)\s*([\d,]+(?:\.\d+)?)', after)
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(site, title, num(m.group(1)), num(nm.group(1)),
                           href, img_in(chunk, base), base))
    # H. HyperShop tiles: hs-tile-amt NEW ... <s>৳OLD</s>
    for m in re.finditer(r'class="hs-tile-amt">([\d,]+)</span>.{0,300}?<s>\s*৳\s*([\d,]+)</s>',
                         body, re.S):
        chunk = body[max(0, m.start() - 2500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, num(m.group(2)), num(m.group(1)),
                           href, img_in(chunk, base), base))
    return offers


def discover(base, segment, body, already):
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href))
        p = urllib.parse.urlparse(url)
        if p.netloc != host or p.query or url in already:
            continue
        if re.search(r"/product/|/item/|checkout|account|cart|login|wishlist|compare|"
                     r"about|contact|blog|faq|policy|track", p.path, re.I):
            continue
        for i, pat in enumerate(BUCKETS[segment]):
            if re.search(pat, p.path, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                score = (len(segs), len(p.path))
                if i not in cands or score < cands[i][0]:
                    cands[i] = (score, url)
    return [cands[i][1] for i in sorted(cands)]


def select_diverse(offers, segment=None, cap=MAX_PER_SHOP):
    kept, counts = [], {}
    for o in sorted(offers, key=lambda x: -x["discountPercent"]):
        key = (o["oldPrice"], o["newPrice"], " ".join(o["title"].lower().split()[:3]))
        if counts.get(key, 0) >= 2:
            continue
        counts[key] = counts.get(key, 0) + 1
        kept.append(o)
    if segment == "shoe" and sum(1 for o in kept if o["category"] == "Shoe") >= cap:
        kept = [o for o in kept if o["category"] == "Shoe"]
    by_cat = {}
    for o in kept:
        by_cat.setdefault(o["category"], []).append(o)
    order = ["Shoe", "Trimmer", "Shirt", "T-Shirt", "Panjabi", "Saree", "Dress",
             "Jeans", "Jacket", "Pant", "Clothing", "Accessories", "Other"]
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    return out


def collect_local():
    report, all_offers = {}, []
    for name, reason in SKIPPED.items():
        report[name] = {"status": "skipped: " + reason, "offers_extracted": 0}
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"segment": site["segment"], "city": site["city"], "area": site["area"],
               "base": base, "note": site["note"], "offers_extracted": 0}
        rp = urllib.robotparser.RobotFileParser()
        try:
            _, _, robots_body = fetch(urllib.parse.urljoin(base, "/robots.txt"))
            if "<html" in robots_body[:500].lower():
                rep["robots"] = "no robots.txt (HTML/SPA shell returned); homepage only, no rules to read"
            else:
                rp.parse(robots_body.splitlines())
                rep["robots"] = "rules read"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                rep["robots"] = "no robots.txt (404); no rules to read"
                rp = None
            else:
                rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
                rep["status"] = "blocked/unreachable at robots.txt — skipped"
                report[shop] = rep
                print(shop, rep["status"])
                time.sleep(DELAY)
                continue
        except Exception as e:
            rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            rep["status"] = "blocked/unreachable at robots.txt — skipped"
            report[shop] = rep
            print(shop, rep["status"])
            time.sleep(DELAY)
            continue
        time.sleep(DELAY)

        queue, fetched, found = [base], [], []
        while queue and len(fetched) < MAX_PAGES:
            url = queue.pop(0)
            if url in fetched:
                continue
            if rep["robots"] == "rules read" and rp is not None and not rp.can_fetch(UA, url):
                rep.setdefault("robots_disallowed", []).append(url)
                continue
            try:
                _, final, body = fetch(url)
            except Exception as e:
                rep.setdefault("fetch_errors", []).append(f"{url}: {e}")
                time.sleep(DELAY)
                continue
            fetched.append(url)
            if "One moment, please" in body[:2000] or "Just a moment" in body[:2000]:
                rep.setdefault("fetch_errors", []).append(f"{url}: bot-challenge page — not bypassed")
                time.sleep(DELAY)
                continue
            if len(fetched) == 1:
                tm = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
                rep["homepage_title"] = clean_title(tm.group(1)) if tm else None
                rep["homepage_final_url"] = final
            page_offers = parse_page(site, base, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body),
                 "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            if len(fetched) == 1:
                for durl in discover(base, site["segment"], body, set(queue) | set(fetched)):
                    if durl not in queue:
                        queue.append(durl)
                        rep.setdefault("discovered", []).append(durl)
            time.sleep(DELAY)

        dedup = {}
        for o in found:
            dedup.setdefault(o["sourceUrl"], o)
        selected = select_diverse(list(dedup.values()), site["segment"])
        rep["offers_found_total"] = len(dedup)
        rep["offers_extracted"] = len(selected)
        if selected:
            rep["status"] = f"worked: {len(selected)} offers"
        elif rep.get("fetch_errors") and not rep.get("pages"):
            rep["status"] = "blocked/unreachable on listing pages — skipped, not bypassed"
        else:
            rep["status"] = ("no verifiable old>new discount with photo in fetched HTML "
                             "(JS-rendered, single price only, or bot-challenge)")
        report[shop] = rep
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup))

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Real offers from local popular Dhaka shop websites (shoes/clothing/trimmer/"
                 "export goods), with city/area of the shop's showroom. validFrom/validTo=null "
                 "means the site did not state validity dates. Category pages discovered from "
                 "links on fetched homepages; 403/bot-challenge shops skipped, never bypassed. "
                 "ChoronJugol also appears in tech_offers.json — dedupe by sourceUrl on merge."),
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "->", OUT)
    return data


if __name__ == "__main__":
    collect_local()
