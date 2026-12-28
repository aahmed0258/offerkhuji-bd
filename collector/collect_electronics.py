#!/usr/bin/env python3
"""
OfferKhuji BD — Electronics segment collector (free, stdlib only).

Same offer schema as tech_offers.json, PLUS a top-level "shops" list with
EVERY attempted/verified shop (name, url, area, offerCount, status) so the
app can show shop tiles with an honest "currently no discount" empty state
for 0-offer shops. siteReport also carries every shop incl. 0-offer ones.

Gentle/lawful: robots.txt first per shop (403/unreachable robots = skip shop,
never bypass; 404 = no robots file, no rules), ~1 request/second, honest UA,
max 6 pages/shop, cap 8 offers/shop. Only verifiable old>new price pairs
with a product photo and deep link are kept; validFrom/validTo stay null
unless a page states dates (none parsed here). Stock-out items excluded
where the site marks them. Never invent data.

Shops (official domains verified by web search 2026-12-28, see
electronics-research.md):
  Attempted (12): Vision (vision.com.bd, PRAN-RFL), Walton Plaza
    (waltonplaza.com.bd, Walton's B2C shop; waltonbd.com is corporate),
    Singer BD (singerbd.com), Samsung BD (samsung.com/bd),
    RFL Best Buy (rflbestbuy.com — this IS "Best Buy" in Bangladesh, RFL
    Group retail chain, NOT US Best Buy; also distinct from the small
    bestbuy.bd/BESTCO site and from Best Electronics),
    Best Electronics (bestelectronics.com.bd, Zaman Group multi-brand),
    Sony Rangs (shop.rangs.com.bd — official Sony + LG distributor),
    Transcom Digital (transcomdigital.com), Minister (ministerbd.com
    Magento shop; ministerbd.net is the corporate/Woo site linking to it),
    Marcel (marcelbd.com, Walton Group brand), Jamuna Electronics
    (estorejamuna.com), Butterfly / LG (butterflygroupbd.com).
  Verified, deferred to next batch (in shops list, offerCount 0):
    Electra International (electrabd.com, Samsung distributor),
    Fair Electronics (fairelectronics.com.bd, Samsung manufacturer).

Run: python3 collect_electronics.py  ->  electronics_offers.json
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
OUT = Path(__file__).with_name("electronics_offers.json")
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 6

SITES = [
    {"shopName": "Vision", "base": "https://vision.com.bd/", "area": "Nationwide",
     "listings": ["https://vision.com.bd/offer-products",
                  "https://vision.com.bd/tv-av/televisions",
                  "https://vision.com.bd/air-conditioning-refrigeration/refrigerators",
                  "https://vision.com.bd/air-conditioning-refrigeration/air-conditioners",
                  "https://vision.com.bd/home-appliances/washing-machines",
                  "https://vision.com.bd/kitchen-appliances/rice-cookers"]},
    {"shopName": "Walton", "base": "https://waltonplaza.com.bd/", "area": "Nationwide",
     "listings": ["https://waltonplaza.com.bd/"]},
    {"shopName": "Singer BD", "base": "https://www.singerbd.com/", "area": "Nationwide",
     "listings": ["https://www.singerbd.com/"]},
    {"shopName": "Samsung BD", "base": "https://www.samsung.com/bd/", "area": "Nationwide",
     "robots": "https://www.samsung.com/robots.txt",
     "listings": ["https://www.samsung.com/bd/"]},
    {"shopName": "RFL Best Buy", "base": "https://rflbestbuy.com/", "area": "Nationwide",
     "listings": ["https://rflbestbuy.com/",
                  "https://rflbestbuy.com/collection/discounted"]},
    {"shopName": "Best Electronics", "base": "https://www.bestelectronics.com.bd/",
     "area": "Nationwide", "listings": ["https://www.bestelectronics.com.bd/"]},
    {"shopName": "Sony Rangs", "base": "https://shop.rangs.com.bd/", "area": "Nationwide",
     "listings": ["https://shop.rangs.com.bd/",
                  "https://shop.rangs.com.bd/tv",
                  "https://shop.rangs.com.bd/fridge",
                  "https://shop.rangs.com.bd/ac"]},
    {"shopName": "Transcom Digital", "base": "https://transcomdigital.com/",
     "area": "Nationwide",
     "listings": ["https://transcomdigital.com/",
                  "https://transcomdigital.com/tv-av",
                  "https://transcomdigital.com/refrigerators",
                  "https://transcomdigital.com/air-conditioner"]},
    {"shopName": "Minister", "base": "https://ministerbd.com/", "area": "Nationwide",
     "listings": ["https://ministerbd.com/television.html",
                  "https://ministerbd.com/refrigerator.html",
                  "https://ministerbd.com/air-conditioner.html",
                  "https://ministerbd.com/home-appliances/washing-machine.html",
                  "https://ministerbd.com/home-appliances/kitchen-appliances.html"]},
    {"shopName": "Marcel", "base": "https://www.marcelbd.com/", "area": "Nationwide",
     "listings": ["https://www.marcelbd.com/"]},
    {"shopName": "Jamuna Electronics", "base": "https://www.estorejamuna.com/",
     "area": "Nationwide",
     "listings": ["https://www.estorejamuna.com/category/television",
                  "https://www.estorejamuna.com/category/refrigerator",
                  "https://www.estorejamuna.com/category/air-conditioner",
                  "https://www.estorejamuna.com/category/washing-machine",
                  "https://www.estorejamuna.com/category/kitchen-appliance"]},
    {"shopName": "Butterfly (LG)", "base": "https://www.butterflygroupbd.com/",
     "area": "Nationwide", "listings": ["https://www.butterflygroupbd.com/"]},
]
# Verified official sites, not collected this run — still listed as tiles.
DEFERRED = [
    {"shopName": "Electra", "base": "https://electrabd.com/", "area": "Nationwide",
     "status": "verified official site (Samsung distributor); not collected in this run — next batch"},
    {"shopName": "Fair Electronics", "base": "https://fairelectronics.com.bd/",
     "area": "Nationwide",
     "status": "verified official site (Samsung manufacturer in BD); not collected in this run — next batch"},
]

# Discovery buckets for shops seeded with only a homepage (Marcel, Transcom).
BUCKETS = [
    ("tv", r"(television|/tv\b|led-tv|smart-tv)"),
    ("fridge", r"(refrigerator|fridge|freezer)"),
    ("ac", r"(air-conditioner|air_conditioner|split-ac|/ac\b)"),
    ("washing", r"(washing-machine|washing_machine)"),
    ("kitchen", r"(kitchen)"),
]

BRANDS = ["Vision", "Walton", "Singer", "Samsung", "LG", "Sony", "Rangs",
          "Transcom", "Transtec", "Minister", "Marcel", "Jamuna", "Tesla",
          "Butterfly", "Electra", "Fair", "Beko", "Hitachi", "Whirlpool",
          "Panasonic", "Philips", "Sharp", "Toshiba", "Hisense", "Haier",
          "Gree", "Midea", "Daikin", "Kelvinator", "Conion", "Hyundai",
          "Xiaomi", "TCL", "Black+Decker", "Black & Decker", "Moulinex",
          "Sanford", "Sebec", "Chigo", "Skyworth", "Yasuka", "Daewoo",
          "Electrolux", "Fuji", "Kenstar", "Eco+", "Vigo", "MyOne", "RFL"]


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
    if re.search(r"washing machine|washer", t):
        return "Washing Machine"
    if re.search(r"air conditioner|split ac|inverter ac|\bac\b.*ton|ton.*\bac\b", t):
        return "AC"
    if re.search(r"refrigerator|fridge|freezer", t):
        return "Fridge"
    if re.search(r"\btv\b|television|qled|oled|led tv|smart led|google tv|smart tv", t):
        return "TV"
    if re.search(r"rice cooker|blender|mixer|oven|microwave|kettle|cooker|"
                 r"air fryer|toaster|sandwich|juicer|grinder|kitchen|"
                 r"water purifier|dispenser|induction|infrared|gas stove|"
                 r"burner|coffee|food processor|chopper", t):
        return "Kitchen"
    if re.search(r"air cooler|fan|iron|heater|geyser|vacuum|trimmer|"
                 r"sound|speaker|soundbar|cctv|generator|stabilizer|"
                 r"sewing|air purifier|dishwasher", t):
        return "Other"
    return "Other"


def brand_of(title, shop):
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    w = re.findall(r"[A-Za-z][A-Za-z0-9&.-]*", title)
    if w and w[0].lower() not in ("top", "front", "frypan", "gas", "rice",
                                  "electric", "smart", "digital", "inverter"):
        return w[0]
    return shop.split()[0]


def img_in(chunk, base):
    ds = re.findall(r'data-src="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
    if ds:
        return htmlmod.unescape(ds[-1])
    srcs = [htmlmod.unescape(x) for x in re.findall(r'<img[^>]+src="([^"]+)"', chunk, re.I)
            if not x.startswith("data:") and "logo" not in x.lower()
            and "placeholder" not in x.lower() and "icon" not in x.lower()]
    if srcs:
        return urllib.parse.urljoin(base, srcs[-1])
    return None


def title_link(chunk):
    links = [(h, clean_title(t)) for h, t in
             re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.{4,400}?)</a>', chunk, re.S)]
    links = [(h, t) for h, t in links if len(t) >= 4 and not h.startswith("#") and
             t.lower() not in ("buy now", "add to cart", "quick view", "shop now",
                               "add to wish list", "add to compare")]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("index.php", "/category", "checkout", "account",
                                         "wishlist", "compare", "javascript:", "mailto:"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{8,200})"', chunk)]
    if links:
        href, title = links[-1]
        if alts and (title.endswith("...") or len(title) < 12):
            title = max(alts, key=len)
        return href, title
    return None, (max(alts, key=len) if alts else "")


def make_offer(shop, title, old, new, url, img, base, brand=None, category=None):
    title = clean_title(title)
    if not title or not old or not new or old <= new or new < 300 or not img or not url:
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 70:
        return None
    return {
        "shopName": shop, "brand": brand or brand_of(title, shop),
        "category": category or classify(title),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": None, "validTo": None, "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)),
        "imageUrl": img, "conditions": None,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_transcom(shop, base, body):
    """Next.js __NEXT_DATA__ product dicts with ProductPrice Old/Price values."""
    offers = []
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', body, re.S)
    if not m:
        return offers
    try:
        data = json.loads(m.group(1))
    except Exception:
        return offers

    def walk(o):
        if isinstance(o, dict):
            if "ProductPrice" in o and isinstance(o.get("ProductPrice"), dict):
                pp = o["ProductPrice"]
                old, new = pp.get("OldPriceValue"), pp.get("PriceValue")
                imgs = o.get("ProductImageList") or []
                img = imgs[0].get("ImageUrl") if imgs else None
                if o.get("StockQuantity") == 0:
                    pass  # stock-out: exclude
                elif old and new and o.get("SeName"):
                    offers.append(make_offer(
                        shop, o.get("Name", ""), num(old), num(new),
                        "/" + o["SeName"], img, base))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    walk(data)
    return [o for o in offers if o]


def parse_vision(shop, base, body):
    """Next.js RSC escaped JSON: slug/title/category/brand/image/price/compareAtPrice."""
    offers = []
    pat = re.compile(
        r'\\"slug\\":\\"([^"]+)\\",\\"title\\":\\"([^"]+)\\".{0,600}?'
        r'\\"category\\":\\"([^"]*)\\".{0,300}?\\"brand\\":\\"([^"]*)\\",'
        r'\\"image\\":\\"([^"]+)\\",\\"price\\":(\d+),'
        r'\\"compareAtPrice\\":(\d+|null),\\"discount\\":[^,]+,\\"inStock\\":(true|false)',
        re.S)
    for slug, title, cat, brand, img, price, compare, stock in pat.findall(body):
        if compare == "null" or stock != "true":
            continue
        offers.append(make_offer(
            shop, title, num(compare), num(price), "/products/" + slug,
            img.replace("\\/", "/"), base, brand=brand or None))
    return [o for o in offers if o]


def parse_page(shop, base, body):
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    for o in parse_transcom(shop, base, body):
        add(o)
    for o in parse_vision(shop, base, body):
        add(o)

    # Minister Magento: old-price data-price-amount, then special/offer price.
    for m in re.finditer(r'old-price-\d+"[^>]*data-price-amount="([\d.]+)"', body):
        chunk = body[max(0, m.start() - 4500):m.start()]
        nm = re.search(r'product-price-\d+"[^>]*data-price-amount="([\d.]+)"',
                       body[m.start():m.start() + 1200])
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, title, num(m.group(1)), num(nm.group(1)),
                           href, img_in(chunk, base), base))

    # Jamuna: <p class="old-price">TK. X</p> ... product-price TK. Y, Stock Out marker after.
    for m in re.finditer(r'class="old-price[^"]*">\s*TK\.?\s*([\d,]+(?:\.\d+)?)', body):
        chunk = body[max(0, m.start() - 2500):m.start()]
        after = body[m.start():m.start() + 1200]
        nm = re.search(r'product-price[^"]*">\s*TK\.?\s*([\d,]+(?:\.\d+)?)', after)
        if "Stock Out" in after:
            continue
        href, title = title_link(chunk)
        strong = re.findall(r'<strong>([^<]{8,160})</strong>', chunk)
        if strong:
            title = strong[-1]
        prod = re.findall(r'href="(https?://[^"]*/product/\d+)"', chunk)
        if prod:
            href = prod[-1]
        if nm and href:
            add(make_offer(shop, title, num(m.group(1)), num(nm.group(1)),
                           href, img_in(chunk, base), base))

    # OpenCart price-new / price-old (Marcel etc.)
    for m in re.finditer(r'class="price-old">\s*(?:৳|Tk\.?)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(r'class="price-new">\s*(?:৳|Tk\.?)?\s*([\d,]+)', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))

    # WooCommerce <del>old</del> <ins>new</ins>
    for m in re.finditer(
            r'<del[^>]*>.*?(?:&#2547;|৳|Tk\.?|BDT)\s*(?:&nbsp;)?\s*([\d,]+(?:\.\d+)?).*?</del>'
            r'\s*(?:<span class="screen-reader-text">.*?</span>\s*)?'
            r'<ins[^>]*>.*?(?:&#2547;|৳|Tk\.?|BDT)\s*(?:&nbsp;)?\s*([\d,]+(?:\.\d+)?)',
            body, re.S | re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(shop, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base))
    return offers


def discover(base, body, already):
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href))
        p = urllib.parse.urlparse(url)
        if p.netloc != host or p.query or url in already:
            continue
        if re.search(r"product|checkout|account|cart|login|wishlist|compare", p.path, re.I):
            continue
        for bucket, pat in BUCKETS:
            if re.search(pat, p.path, re.I):
                score = (len([x for x in p.path.strip("/").split("/") if x]), len(p.path))
                if bucket not in cands or score < cands[bucket][0]:
                    cands[bucket] = (score, url)
    return [(b, cands[b][1]) for b, _ in BUCKETS if b in cands]


def select_diverse(offers, cap=MAX_PER_SHOP):
    kept, counts = [], {}
    for o in sorted(offers, key=lambda x: -x["discountPercent"]):
        key = (o["oldPrice"], o["newPrice"], " ".join(o["title"].lower().split()[:3]))
        if counts.get(key, 0) >= 2:
            continue
        counts[key] = counts.get(key, 0) + 1
        kept.append(o)
    by_cat = {}
    for o in kept:
        by_cat.setdefault(o["category"], []).append(o)
    order = ["TV", "Fridge", "AC", "Washing Machine", "Kitchen", "Other"]
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    return out


def collect_electronics():
    report, all_offers, shops = {}, [], []
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"segment": "electronics", "url": base, "area": site["area"],
               "listings": list(site["listings"]), "offers_extracted": 0}
        rp = urllib.robotparser.RobotFileParser()
        robots_url = site.get("robots", urllib.parse.urljoin(base, "/robots.txt"))
        try:
            _, _, robots_body = fetch(robots_url)
            if "<html" in robots_body[:500].lower():
                rep["robots"] = "no robots.txt (HTML/SPA shell returned); homepage only, no rules to read"
            else:
                rp.parse(robots_body.splitlines())
                rep["robots"] = "rules read"
                if "Content-Signal: search=yes" in robots_body:
                    rep["robots"] += " (Content-Signal: search=yes, ai-train=no, use=reference)"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                rep["robots"] = "no robots.txt (404); no rules to read"
            else:
                rep["robots"] = f"fetch failed (HTTP {e.code}); shop skipped, not bypassed"
                rep["status"] = "blocked/unreachable at robots.txt — skipped, not bypassed"
                report[shop] = rep
                shops.append({"name": shop, "url": base, "area": site["area"],
                              "offerCount": 0, "status": rep["status"]})
                print(shop, rep["status"]); time.sleep(DELAY); continue
        except Exception as e:
            rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            rep["status"] = "blocked/unreachable at robots.txt — skipped, not bypassed"
            report[shop] = rep
            shops.append({"name": shop, "url": base, "area": site["area"],
                          "offerCount": 0, "status": rep["status"]})
            print(shop, rep["status"]); time.sleep(DELAY); continue
        time.sleep(DELAY)

        queue = list(site["listings"])
        fetched, found = [], []
        while queue and len(fetched) < MAX_PAGES:
            url = queue.pop(0)
            if url in fetched:
                continue
            if rep["robots"].startswith("rules read") and not rp.can_fetch(UA, url):
                rep.setdefault("robots_disallowed", []).append(url)
                continue
            try:
                _, final, body = fetch(url)
            except Exception as e:
                rep.setdefault("fetch_errors", []).append(f"{url}: {e}")
                time.sleep(DELAY); continue
            fetched.append(url)
            if "One moment, please" in body[:2000] or "Just a moment" in body[:2000]:
                rep.setdefault("fetch_errors", []).append(f"{url}: bot-challenge page — not bypassed")
                time.sleep(DELAY); continue
            page_offers = parse_page(shop, base, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body),
                 "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            if len(fetched) == 1 and len(site["listings"]) <= 4:
                for bucket, durl in discover(base, body, set(queue) | set(fetched)):
                    if durl not in queue:
                        queue.append(durl)
                        rep.setdefault("discovered", []).append(f"{bucket}: {durl}")
            time.sleep(DELAY)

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
        else:
            rep["status"] = ("currently no verifiable discount: no old>new price pair "
                             "with photo in fetched HTML (JS-rendered, single price only, "
                             "or no discount running)")
        report[shop] = rep
        shops.append({"name": shop, "url": base, "area": site["area"],
                      "offerCount": len(selected), "status": rep["status"]})
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup))

    for d in DEFERRED:
        report[d["shopName"]] = {"segment": "electronics", "url": d["base"],
                                 "area": d["area"], "offers_extracted": 0,
                                 "status": d["status"]}
        shops.append({"name": d["shopName"], "url": d["base"], "area": d["area"],
                      "offerCount": 0, "status": d["status"]})

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Real electronics offers fetched from official shop websites; "
                 "validFrom/validTo=null means the site did not state validity dates. "
                 "shops lists EVERY attempted/verified shop incl. 0-offer ones for "
                 "honest 'currently no discount' tiles. 403/bot-challenge shops "
                 "skipped, never bypassed."),
        "shops": shops,
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "offers,", len(shops), "shops ->", OUT)
    return data


if __name__ == "__main__":
    collect_electronics()
