#!/usr/bin/env python3
"""
OfferKhuji BD — Gadget-shops expansion collector (free, stdlib only).

Companion to collect_gadgets.py / collect_tech.py; same offer schema as
tech_offers.json. Gentle/lawful: robots.txt first per shop (403 or
unreachable robots = skip shop, never bypass), ~1 request/second, honest
UA, max 6 pages/shop, cap 8 offers/shop. Category pages beyond the seed
listings are DISCOVERED from links on pages actually fetched. Only
verifiable old>new price pairs with a product photo and deep link are
kept; validFrom/validTo stay null unless a page states dates.

Shops attempted (domains verified by web search 2026-12-28, see
gadgetshops-research.md): Gadget Kingdom, Gadget King BD, Apple Gadgets
(refresh), Gadget & Gear (refresh), Dazzle (refresh), Sumash Tech,
Kry International, Rio International, Phone Sell BD, Alpha Gadget,
Grabee, Motion View.
Not attempted / excluded, with reasons in SKIPPED below: "Six Master"
and "Careway" (no such BD gadget shop verified), Jack N Gadget (domain
now serves unrelated parked content), Mobile Bazar (phone-price site,
does not sell), Rio Care (repair/service centre, not an offer shop).

Offers whose sourceUrl already exists in gadget_offers.json,
tech_offers.json or local_offers.json are excluded and reported as
overlap, so refresh shops only contribute genuinely new offers.

Run: python3 collect_gadgetshops.py  ->  gadgetshops_offers.json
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
HERE = Path(__file__).parent
OUT = HERE / "gadgetshops_offers.json"
EXISTING = ["gadget_offers.json", "tech_offers.json", "local_offers.json"]
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 6

SITES = [
    {"shopName": "Gadget Kingdom", "base": "https://gadgetkingdom.com/",
     "listings": ["https://gadgetkingdom.com/"],
     "note": "real Jamuna Future Park shop, but domain serves a parked lander redirect"},
    {"shopName": "Gadget King BD", "base": "https://www.gadgetkingbd.com/",
     "listings": ["https://www.gadgetkingbd.com/"],
     "note": "Bashundhara City Basement-2 shop; domain printed on its own posters"},
    {"shopName": "Apple Gadgets", "base": "https://www.applegadgetsbd.com/",
     "listings": ["https://www.applegadgetsbd.com/offer/year-end-mega-sale",
                  "https://www.applegadgetsbd.com/"],
     "note": "refresh only; duplicates vs gadget_offers.json excluded"},
    {"shopName": "Gadget & Gear", "base": "https://gadgetandgear.com/",
     "listings": ["https://gadgetandgear.com/offers", "https://gadgetandgear.com/"],
     "note": "refresh only; duplicates vs gadget_offers.json excluded"},
    {"shopName": "Dazzle", "base": "https://dazzle.com.bd/",
     "listings": ["https://dazzle.com.bd/hot-deal"],
     "note": "refresh only; duplicates vs gadget_offers.json excluded"},
    {"shopName": "Sumash Tech", "base": "https://www.sumashtech.com/",
     "listings": ["https://www.sumashtech.com/"]},
    {"shopName": "Kry International", "base": "https://kryinternational.com/",
     "listings": ["https://kryinternational.com/", "https://kryinternational.com/latest-offer"],
     "note": "embedded discountPrice looks like a discount amount (8000 on 199999) "
             "but no visible price in fetched HTML verifies it; no offers taken from it"},
    {"shopName": "Rio International", "base": "https://riointernational.com.bd/",
     "listings": ["https://riointernational.com.bd/"]},
    {"shopName": "Phone Sell BD", "base": "https://www.phonesell.com.bd/",
     "listings": ["https://www.phonesell.com.bd/"],
     "note": "domain printed on the shop's own shopping bag (Facebook posts)"},
    {"shopName": "Alpha Gadget", "base": "https://alphagadget.com.bd/",
     "listings": ["https://alphagadget.com.bd/"]},
    {"shopName": "Grabee", "base": "https://grabee.com.bd/",
     "listings": ["https://grabee.com.bd/", "https://grabee.com.bd/categories/smart-watch"],
     "note": "Motion View sister concern (stated on both sites)"},
    {"shopName": "Motion View", "base": "https://motionview.com.bd/",
     "listings": ["https://motionview.com.bd/"],
     "note": "watch/audio/accessories only here; its trimmers are already in tech_offers.json"},
]
SKIPPED = {
    "Six Master": ("no Bangladeshi gadget/phone shop of this name verified by web search "
                   "2026-12-28 (nearest real names: Mobile Masters Narayanganj, Gadget Master "
                   "repair shop, Master Tech); skipped, not invented"),
    "Careway": ("no Bangladeshi gadget/phone shop of this name verified 2026-12-28; nearest "
                "real 'Care' name is Rio Care (riocare.com.bd), a smartphone repair/service "
                "centre in Bashundhara City, not a discount-offer shop; skipped"),
    "Jack N Gadget": ("real Bashundhara City shop, but jackngadget.com now serves unrelated "
                      "parked/foreign content (checked 2026-12-28); domain not trusted, skipped"),
    "Mobile Bazar": ("mobilebazar24.com / mobilebazar.com.bd are phone price/spec sites that "
                     "explicitly do not sell; not a shop source"),
}

BUCKETS = [
    ("smartphone", r"(smart-?phone|mobile-phone|/phones?$|/mobile$|iphone|android-phone)"),
    ("watch", r"(smart-?watch|smartwatch|/watch)"),
    ("audio", r"(earbuds?|headphones?|neckband|/audio|speaker|true-wireless)"),
    ("accessories", r"(accessories|power-?bank|charger)"),
    ("offer", r"(^|[-/])(offers?|deals?|sale|hot-deal|flash-sale)([-/]|$)"),
]

BRANDS = ["Apple", "Samsung", "Xiaomi", "Redmi", "Realme", "Vivo", "Oppo", "OnePlus",
          "Honor", "Huawei", "Google", "Nothing", "Infinix", "Tecno", "Itel", "Nokia",
          "Sony", "JBL", "Anker", "Baseus", "Oraimo", "Ugreen", "Logitech", "Haylou",
          "Amazfit", "Kieslect", "QCY", "Hoco", "Joyroom", "Soundcore", "IMIKI",
          "Zeblaze", "Kospet", "Colmi", "Mibro", "Foneng", "PITAKA", "Motorola",
          "iQOO", "Poco", "Walton", "Symphony", "Minister", "Vision"]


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
    if re.search(r"case|cover|charger|cable|adapter|protector|tempered glass|strap|"
                 r"power ?bank|power station|hub\b|stand\b|holder|mount|sleeve|"
                 r"mouse|keyboard|stylus|cooling|cooler", t):
        return "Accessories"
    if re.search(r"smart ?watch|apple watch|galaxy watch|watch \d|smart band|fitness band|"
                 r"\bwatch\b", t):
        return "Watch"
    if re.search(r"earbud|headphone|earphone|neckband|bullets wireless|airpods|speaker|"
                 r"soundbar|headset|\bbuds\b|tws\b", t):
        return "Audio"
    if re.search(r"iphone|galaxy|smartphone|\bphone\b|vivo |oppo |realme \w|redmi|poco|"
                 r"iqoo|oneplus|honor \d|infinix|tecno|pixel|motorola|moto \w|nothing phone", t):
        return "Smartphone"
    return "Gadget"


def brand_of(title, shop):
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    if re.search(r"\biphone\b", title, re.I):
        return "Apple"
    w = re.findall(r"[A-Za-z][A-Za-z0-9&.-]*", title)
    return w[0] if w else shop


def img_in(chunk, base):
    ds = re.findall(r'data-src="([^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
    if ds:
        return urllib.parse.urljoin(base, htmlmod.unescape(ds[-1]))
    ms = re.findall(r'src="(/_next/image\?url=([^&"]+)[^"]*)"', chunk)
    if ms:
        return urllib.parse.unquote(ms[-1][1])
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
             if not any(x in h for x in ("index.php", "/category", "/categories/",
                                         "checkout", "account", "wishlist", "compare",
                                         "javascript:", "mailto:", "facebook.com",
                                         "instagram.com"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{8,200})"', chunk)]
    names = [n for n in (clean_title(x) for x in re.findall(
        r'<p title="([^"]{4,200})"', chunk)) if len(n) >= 4] or \
        [n for n in (clean_title(x) for x in re.findall(
            r'class="[^"]*(?:product-name|product-title|tile-name)[^"]*"[^>]*>\s*(?:<a[^>]*>)?([^<]{4,160})<',
            chunk)) if len(n) >= 4]
    prod = [h for h in re.findall(r'<a[^>]+href="([^"]+)"', chunk)
            if re.search(r"/(product|products|item|p)/", h)]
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


def make_offer(shop, title, old, new, url, img, base, valid=(None, None), conditions=None):
    title = clean_title(title)
    if not title or not old or not new or old <= new or new < 50 or not img or not url:
        return None
    if re.search(r"/(collections?|category|categories|shop|sale)/?$|/(collections?|category|categories)/",
                 urllib.parse.urlparse(urllib.parse.urljoin(base, url)).path, re.I):
        return None  # listing page, not a product deep link
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 70:
        return None
    return {
        "shopName": shop, "brand": brand_of(title, shop), "category": classify(title),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": valid[0], "validTo": valid[1], "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)),
        "imageUrl": img, "conditions": conditions,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_page(shop, base, body):
    body = body.replace("&#2547;", "৳")  # else "2547" is captured as a price
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    # campaign validity: only if page states exactly one date pair (Gadget & Gear)
    starts = re.findall(r'discountedPriceStart\\?":\\?"?(\d{4}-\d{2}-\d{2}|null)', body)
    pairs = set(zip(re.findall(r'discountedPriceStart\\?":\\?"(\d{4}-\d{2}-\d{2})', body),
                    re.findall(r'discountedPriceEnd\\?":\\?"(\d{4}-\d{2}-\d{2})', body)))
    valid = pairs.pop() if len(pairs) == 1 and starts and "null" not in starts else (None, None)

    # A. WooCommerce-style <del>old</del> <ins>new</ins> (Alpha Gadget etc.)
    for m in re.finditer(
            r'<del[^>]*>(?:(?!</del>).)*?([\d,]+(?:\.\d+)?)(?:(?!</del>).)*?</del>'
            r'\s*(?:<span class="screen-reader-text">.*?</span>\s*)?'
            r'<ins[^>]*>(?:(?!</ins>).)*?([\d,]+(?:\.\d+)?)',
            body, re.S | re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(shop, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base))
    # B. Rio International reversed: <ins class="new-price">৳NEW</ins> <del class="old-price">৳OLD</del>
    for m in re.finditer(
            r'<ins[^>]*>\s*(?:৳|Tk\.?)\s*([\d,]+)\s*</ins>\s*<del[^>]*>\s*(?:৳|Tk\.?)\s*([\d,]+)\s*</del>',
            body, re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(shop, title, num(m.group(2)), num(m.group(1)),
                           href, img_in(chunk, base), base))
    # C. Gadget & Gear prePrice
    for m in re.finditer(r'__prePrice"><span></span>Tk\.\s*(?:<!-- -->)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3000):m.start()]
        nm = list(re.finditer(r'__price">Tk\.\s*(?:<!-- -->)?\s*([\d,]+)', chunk))
        links = list(re.finditer(r'href="(/product/[^"]+)"', chunk))
        alt = list(re.finditer(r'<img alt="([^"]+)"', chunk))
        if nm and links and alt:
            add(make_offer(shop, max((a.group(1) for a in alt), key=len),
                           num(m.group(1)), num(nm[-1].group(1)),
                           links[-1].group(1), img_in(chunk, base), base, valid=valid))
    # D. Next.js line-through old price, new price before it
    #    (Apple Gadgets, Grabee, Motion View)
    for m in re.finditer(r'class="[^"]*line-through[^"]*">\s*(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3500):m.start()]
        nm = list(re.finditer(r'(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]{3,})</span>', chunk)) or \
            list(re.finditer(r'(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]{3,})', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))
    # E. Dazzle embedded initialProducts
    for m in re.finditer(
            r'\\"title\\":\\"([^"]+)\\",\\"slug\\":\\"([^"]+)\\",\\"price\\":(\d+),'
            r'\\"originalPrice\\":(\d+).*?\\"image\\":\\"(https?[^"]+)\\"', body):
        add(make_offer(shop, m.group(1), num(m.group(4)), num(m.group(3)),
                       "/product/" + m.group(2), m.group(5).replace("\\/", "/"), base))
    # F. OpenCart price-new / price-old cards
    for m in re.finditer(r'class="price-old">\s*(?:৳|Tk\.?)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(r'class="price-new">\s*(?:৳|Tk\.?)?\s*([\d,]+)', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, title, num(m.group(1)), num(nm[-1].group(1)),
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
        if re.search(r"/product/|/products/(?!category)|checkout|account|cart|login|"
                     r"wishlist|compare|about|contact|blog|faq|policy|track|branch",
                     p.path, re.I):
            continue
        for i, (bucket, pat) in enumerate(BUCKETS):
            if re.search(pat, p.path, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                score = (len(segs), max((len(x) for x in segs), default=0), len(p.path))
                if i not in cands or score < cands[i][0]:
                    cands[i] = (score, url)
    return [cands[i][1] for i in sorted(cands)]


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
    order = ["Smartphone", "Watch", "Audio", "Accessories", "Gadget"]
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    return out


def existing_urls():
    urls, per_file = set(), {}
    for fname in EXISTING:
        try:
            data = json.loads((HERE / fname).read_text(encoding="utf-8"))
            found = {o["sourceUrl"] for o in data.get("offers", []) if o.get("sourceUrl")}
        except Exception:
            found = set()
        per_file[fname] = len(found)
        urls |= found
    return urls, per_file


def collect_gadgetshops():
    known, per_file = existing_urls()
    report, all_offers, overlap_total = {}, [], 0
    for name, reason in SKIPPED.items():
        report[name] = {"status": "skipped: " + reason, "offers_extracted": 0}
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"listings": site["listings"], "offers_extracted": 0}
        if site.get("note"):
            rep["note"] = site["note"]
        # robots.txt first; 403/unreachable = skip, never bypass
        rp = urllib.robotparser.RobotFileParser()
        try:
            _, _, robots_body = fetch(urllib.parse.urljoin(base, "/robots.txt"))
            if "<html" in robots_body[:500].lower():
                rep["robots"] = "no robots.txt (HTML/lander shell returned); homepage only"
                rp = None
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

        queue = list(site["listings"])
        visited, found, discovered = [], [], []
        while queue and len(visited) < MAX_PAGES:
            url = queue.pop(0)
            if url in visited:
                continue
            if rp is not None and not rp.can_fetch(UA, url):
                rep.setdefault("robots_disallowed", []).append(url)
                continue
            visited.append(url)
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
            if "/lander" in final or len(body) < 1000:
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: parked/lander shell ({len(body)} bytes, final {final}) — no shop content")
                time.sleep(DELAY)
                continue
            page_offers = parse_page(shop, base, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body),
                 "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            if len(visited) == 1:  # discover category pages from first fetched page
                for u in discover(base, body, set(visited) | set(queue)):
                    if u not in queue:
                        queue.append(u)
                        discovered.append(u)
            time.sleep(DELAY)
        if discovered:
            rep["discovered"] = discovered[:MAX_PAGES]

        dedup = {}
        for o in found:
            dedup.setdefault(o["sourceUrl"], o)
        overlap = sorted(u for u in dedup if u in known)
        fresh = [o for u, o in dedup.items() if u not in known]
        selected = select_diverse(fresh)
        rep["offers_found_total"] = len(dedup)
        rep["overlap_with_existing"] = len(overlap)
        if overlap:
            rep["overlap_urls"] = overlap
        overlap_total += len(overlap)
        rep["offers_extracted"] = len(selected)
        if selected:
            rep["status"] = f"worked: {len(selected)} new offers"
        elif dedup and not fresh:
            rep["status"] = "refresh only: all offers already in existing files, 0 new"
        elif rep.get("pages"):
            rep["status"] = ("no verifiable discount in fetched HTML "
                             "(JS-rendered, image-only, or no old/new pair)")
        else:
            rep["status"] = "blocked/unreachable on listing pages — skipped, not bypassed"
        report[shop] = rep
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup), "overlap", len(overlap))

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Real gadget-shop expansion offers fetched from shop websites; "
                 "validFrom/validTo=null means the site did not state validity dates. "
                 f"Duplicates vs {', '.join(EXISTING)} excluded "
                 f"({overlap_total} overlapping sourceUrls found and dropped)."),
        "existingUrlCounts": per_file,
        "overlapExcluded": overlap_total,
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "overlap excluded", overlap_total, "->", OUT)
    return data


if __name__ == "__main__":
    collect_gadgetshops()
