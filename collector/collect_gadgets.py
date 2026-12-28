#!/usr/bin/env python3
"""
OfferKhuji BD — Gadget segment collector (free, Python stdlib only).

Lawful/gentle: robots.txt first per shop (403/unreachable robots = skip
shop, no bypass), ~1 request/second, honest UA, cap 8 offers/shop.
Only verifiable old>new price pairs from pages actually fetched:
OpenCart price-new/price-old cards (Star Tech, Computer Village),
Next.js line-through/prePrice cards (Apple Gadgets, Gadget & Gear),
embedded initialProducts JSON (Dazzle), sf-pc now/was cards
(Gadget Monkey), generic <del>/<ins>. Validity only if the page
states it (Gadget & Gear campaign dates), else null — never invented.

Daraz: NO scraping (affiliate only) — skipped, noted.
MobileDokan: phone-info/database site, does not sell — skipped, noted.
Kry International: embedded discountPrice semantics could not be
verified against a visible price, so no offers are taken from it.

Run: python3 collect_gadgets.py  -> gadget_offers.json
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
OUT = Path(__file__).with_name("gadget_offers.json")
DELAY = 1.0
MAX_PER_SHOP = 8

# Domains verified via web search 2026-12-28 (see ../gadget-list.csv).
SITES = [
    {"shopName": "Star Tech", "base": "https://www.startech.com.bd/",
     "listings": ["https://www.startech.com.bd/12-12-deal", "https://www.startech.com.bd/"]},
    {"shopName": "Techland BD", "base": "https://www.techlandbd.com/", "listings": ["https://www.techlandbd.com/"]},
    {"shopName": "Ryans Computers", "base": "https://www.ryans.com/", "listings": ["https://www.ryans.com/"]},
    {"shopName": "Gadget & Gear", "base": "https://gadgetandgear.com/",
     "listings": ["https://gadgetandgear.com/offers", "https://gadgetandgear.com/"]},
    {"shopName": "Apple Gadgets", "base": "https://www.applegadgetsbd.com/",
     "listings": ["https://www.applegadgetsbd.com/offer/year-end-mega-sale", "https://www.applegadgetsbd.com/"]},
    {"shopName": "Dazzle", "base": "https://dazzle.com.bd/", "listings": ["https://dazzle.com.bd/hot-deal"]},
    {"shopName": "Kry International", "base": "https://kryinternational.com/",
     "listings": ["https://kryinternational.com/"],
     "note": "embedded discountPrice semantics unverified vs visible price; no offers taken"},
    {"shopName": "Sumash Tech", "base": "https://www.sumashtech.com/", "listings": ["https://www.sumashtech.com/"]},
    {"shopName": "Gadget Monkey", "base": "https://gadgetmonkeybd.com/",
     "listings": ["https://gadgetmonkeybd.com/offers"]},
    {"shopName": "Pickaboo", "base": "https://www.pickaboo.com/", "listings": ["https://www.pickaboo.com/"],
     "note": "public homepage only; affiliate route preferred (see INCOME-SEO-PLAN.md)"},
    {"shopName": "Computer Village", "base": "https://www.computervillage.com.bd/",
     "listings": ["https://www.computervillage.com.bd/deals"]},
    {"shopName": "Smart Technologies", "base": "https://www.smartbd.com/", "listings": ["https://www.smartbd.com/"]},
    {"shopName": "UCC", "base": "https://www.ucc.com.bd/",
     "listings": ["https://www.ucc.com.bd/latest-offer", "https://www.ucc.com.bd/"]},
    {"shopName": "Binary Logic", "base": "https://www.binarylogic.com.bd/",
     "listings": ["https://www.binarylogic.com.bd/"]},
]
SKIPPED = {
    "Daraz": "NO scraping — affiliate only (per project rule); skipped",
    "Mobile Dokan": "mobiledokan.co/.com are phone-info/database sites that do not sell; not a shop source",
}

BRANDS = ["Apple", "Samsung", "Xiaomi", "Redmi", "Realme", "Vivo", "Oppo", "OnePlus",
          "Honor", "Huawei", "Google", "Nothing", "Infinix", "Tecno", "Itel", "Nokia",
          "Sony", "JBL", "Anker", "Baseus", "Oraimo", "Ugreen", "Logitech", "HP",
          "Dell", "Lenovo", "Asus", "Acer", "MSI", "Canon", "Epson", "Philips",
          "PITAKA", "Onikuma", "QKZ", "ENCHEN", "Minister", "Walton", "Vision"]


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
    if re.search(r"power ?bank|power station", t):
        return "Power Bank"
    if re.search(r"earbud|headphone|earphone|neckband|airpods|speaker|soundbar|headset|buds|bullets wireless", t):
        return "Audio"
    if re.search(r"case|cover|charger|cable|adapter|watch|mouse|keyboard|hub|stand|"
                 r"protector|glass|strap|bag|cooling|cooler|fan|shaver|trimmer|stylus", t):
        return "Accessories"
    if re.search(r"laptop|macbook|notebook|chromebook", t):
        return "Laptop"
    if re.search(r"iphone|galaxy|smartphone|\bphone\b|vivo |oppo |realme \w|redmi|poco|iqoo|"
                 r"oneplus|honor \d|infinix|tecno|pixel", t):
        return "Phone"
    return "Other"


def brand_of(title):
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    w = re.findall(r"[A-Za-z][A-Za-z0-9&.-]*", title)
    return w[0] if w else None


def img_in(chunk, base):
    # prefer data-src (lazyload real image) over placeholder src
    ds = re.findall(r'data-src="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
    if ds:
        return htmlmod.unescape(ds[-1])
    srcs = [htmlmod.unescape(x) for x in re.findall(r'<img[^>]+src="([^"]+)"', chunk, re.I)
            if not x.startswith("data:") and "logo" not in x.lower()]
    if srcs:
        return urllib.parse.urljoin(base, srcs[-1])
    # Next.js image optimizer: url= encoded original
    m = re.search(r'src="(/_next/image\?url=([^&"]+)[^"]*)"', chunk)
    if m:
        return urllib.parse.unquote(m.group(2))
    return None


def make_offer(shop, title, old, new, url, img, base, valid=(None, None), conditions=None):
    title = clean_title(title)
    if not title or not old or not new or old <= new or new < 50:
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1:
        return None
    return {
        "shopName": shop, "brand": brand_of(title), "category": classify(title),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": valid[0], "validTo": valid[1], "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)),
        "imageUrl": img, "conditions": conditions,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_page(shop, base, page_url, body):
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    # campaign validity: only if page states exactly one date pair (G&G)
    starts = re.findall(r'discountedPriceStart\\?":\\?"?(\d{4}-\d{2}-\d{2}|null)', body)
    pairs = set(zip(re.findall(r'discountedPriceStart\\?":\\?"(\d{4}-\d{2}-\d{2})', body),
                    re.findall(r'discountedPriceEnd\\?":\\?"(\d{4}-\d{2}-\d{2})', body)))
    valid = pairs.pop() if len(pairs) == 1 and starts and "null" not in starts else (None, None)

    # A. OpenCart price-new / price-old cards
    for m in re.finditer(r'class="price-old">\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3500):m.start()]
        nm = list(re.finditer(r'class="price-new">\s*([\d,]+)', chunk))
        links = list(re.finditer(r'<a href="([^"]+)"[^>]*>([^<]{4,160})</a>', chunk))
        if not nm or not links:
            continue
        href, title = links[-1].group(1), links[-1].group(2)
        if any(x in href for x in ("index.php", "/category", "checkout", "account")):
            continue
        add(make_offer(shop, title, num(m.group(1)), num(nm[-1].group(1)), href,
                       img_in(chunk, base), base))

    # B. Gadget Monkey sf-pc now/was
    for m in re.finditer(r'sf-pc-price__was">\s*৳\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 9000):m.start()]
        nm = list(re.finditer(r'sf-pc-price__now">\s*৳\s*([\d,]+)', chunk))
        links = list(re.finditer(r'href="([^"]+/p/[^"]+)"[^>]*>\s*<h3[^>]*>([^<]+)</h3>', chunk))
        if nm and links:
            add(make_offer(shop, links[-1].group(2), num(m.group(1)), num(nm[-1].group(1)),
                           links[-1].group(1), img_in(chunk, base), base,
                           conditions="Listed with was/now price on shop offers page"))

    # C. Gadget & Gear prePrice
    for m in re.finditer(r'__prePrice"><span></span>Tk\.\s*(?:<!-- -->)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3000):m.start()]
        nm = list(re.finditer(r'__price">Tk\.\s*(?:<!-- -->)?\s*([\d,]+)', chunk))
        links = list(re.finditer(r'href="(/product/[^"]+)"', chunk))
        alt = list(re.finditer(r'<img alt="([^"]+)"', chunk))
        if nm and links and alt:
            add(make_offer(shop, max((a.group(1) for a in alt), key=len), num(m.group(1)), num(nm[-1].group(1)),
                           links[-1].group(1), img_in(chunk, base), base, valid=valid))

    # D. Next.js line-through old price (Apple Gadgets visible cards)
    for m in re.finditer(r'class="line-through[^"]*">\s*৳\s*(?:<!-- -->)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3000):m.start()]
        nm = list(re.finditer(r'৳\s*(?:<!-- -->)?\s*([\d,]{3,})</span>', chunk))
        links = list(re.finditer(r'href="(/product/[^"]+)"', chunk))
        titles = list(re.finditer(r'line-clamp-2[^"]*">([^<]{3,160})</p>', chunk))
        if nm and links and titles:
            add(make_offer(shop, titles[-1].group(1), num(m.group(1)), num(nm[-1].group(1)),
                           links[-1].group(1), img_in(chunk, base), base))

    # E. Dazzle embedded initialProducts
    for m in re.finditer(
            r'\\"title\\":\\"([^"]+)\\",\\"slug\\":\\"([^"]+)\\",\\"price\\":(\d+),'
            r'\\"originalPrice\\":(\d+).*?\\"image\\":\\"(https?[^"]+)\\"', body):
        add(make_offer(shop, m.group(1), num(m.group(4)), num(m.group(3)),
                       "/product/" + m.group(2), m.group(5).replace("\\/", "/"), base))

    # F. generic WooCommerce del/ins
    for m in re.finditer(r'<del[^>]*>.*?(?:৳|Tk\.?)\s*([\d,]+).*?</del>\s*<ins[^>]*>.*?(?:৳|Tk\.?)\s*([\d,]+)',
                         body, re.S | re.I):
        chunk = body[max(0, m.start() - 3000):m.start()]
        links = list(re.finditer(r'<a href="([^"]+)"[^>]*>(?:<img[^>]+alt="([^"]*)")?', chunk))
        if links:
            add(make_offer(shop, links[-1].group(2) or "", num(m.group(1)), num(m.group(2)),
                           links[-1].group(1), img_in(chunk, base), base))
    return offers


def select_diverse(offers, cap=MAX_PER_SHOP):
    # dedupe near-identical (same prices + first 3 title words), keep max 2
    kept, counts = [], {}
    for o in sorted(offers, key=lambda x: -x["discountPercent"]):
        key = (o["oldPrice"], o["newPrice"], " ".join(o["title"].lower().split()[:3]))
        if counts.get(key, 0) >= 2:
            continue
        counts[key] = counts.get(key, 0) + 1
        kept.append(o)
    # round-robin by category, best discount first within category
    by_cat = {}
    for o in kept:
        by_cat.setdefault(o["category"], []).append(o)
    order = ["Phone", "Audio", "Power Bank", "Laptop", "Accessories"]
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    while len(out) < cap and by_cat.get("Other"):
        out.append(by_cat["Other"].pop(0))
    return out


def collect_gadgets():
    report, all_offers = {}, []
    for name, reason in SKIPPED.items():
        report[name] = {"status": "skipped: " + reason, "offers_extracted": 0}
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"listings": site["listings"], "offers_extracted": 0}
        if site.get("note"):
            rep["note"] = site["note"]
        # robots first
        rp = urllib.robotparser.RobotFileParser()
        try:
            status, _, robots_body = fetch(urllib.parse.urljoin(base, "/robots.txt"))
            rp.parse(robots_body.splitlines())
            rep["robots"] = "rules read"
        except Exception as e:
            rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            rep["status"] = "blocked/unreachable at robots.txt — skipped"
            report[shop] = rep
            time.sleep(DELAY)
            continue
        time.sleep(DELAY)
        found = []
        for url in site["listings"]:
            if not rp.can_fetch(UA, url):
                rep.setdefault("robots_disallowed", []).append(url)
                continue
            try:
                status, final, body = fetch(url)
            except Exception as e:
                rep.setdefault("fetch_errors", []).append(f"{url}: {e}")
                time.sleep(DELAY)
                continue
            if "One moment, please" in body[:2000] or "Just a moment" in body[:2000]:
                rep.setdefault("fetch_errors", []).append(f"{url}: bot-challenge page — not bypassed")
                time.sleep(DELAY)
                continue
            page_offers = parse_page(shop, base, url, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body), "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            time.sleep(DELAY)
        # dedupe across pages, keep first (offer-page validity wins)
        dedup = {}
        for o in found:
            dedup.setdefault(o["sourceUrl"], o)
        selected = select_diverse(list(dedup.values()))
        rep["offers_found_total"] = len(dedup)
        rep["offers_extracted"] = len(selected)
        rep["status"] = (f"worked: {len(selected)} offers" if selected else
                         "no verifiable discount in fetched HTML (JS-rendered, image-only, or no old/new pair)")
        report[shop] = rep
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup))

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Real gadget offers fetched from shop websites; validFrom/validTo=null means "
                 "the site did not state validity dates. Daraz skipped (affiliate only)."),
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "->", OUT)
    return data


if __name__ == "__main__":
    collect_gadgets()
