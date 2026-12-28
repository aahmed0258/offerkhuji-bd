#!/usr/bin/env python3
"""
OfferKhuji BD — Perfume segment collector (free, stdlib only).

Same offer schema as tech_offers.json, plus one extra field "subtype"
(Attar / Oud / EDP / EDT / Body spray / Deodorant / Body mist / Cologne /
Perfume) derived only from words in the product title; category is always
"Perfume". Includes perfume + body spray + attar + deodorant fragrance
items; excludes bukhoor/incense/candles and non-fragrance combo kits
(shampoo, face wash, shower gel, lip balm...).

Gentle/lawful: robots.txt first per shop (403/unreachable robots = skip,
never bypass; crawl-delay honoured), ~1 request/second otherwise,
honest UA, max 5 pages/shop, cap 8 offers/shop. Category pages beyond
seeds are DISCOVERED from links on pages actually fetched. Only
verifiable old>new price pairs with a product photo and deep link are
kept; validFrom/validTo stay null unless a page states dates (none
parsed here).

Shops (domains verified by web search 2026-12-28; see perfume-research.md):
  Perfume BD (perfume-bd.com), FragranceBD (fragrancebd.com),
  Shajgoj (shop.shajgoj.com), Perfume Shop BD (perfumeshop.com.bd),
  Perfume Center (perfumecenter.com.bd),
  Al Haramain BD (shop.alharamainperfumes.com/bangladesh/ redirects to
  www.alharamainperfumes.com.bd), ScentBD (scentbd.com),
  BPIB (buyperfumeinbangladesh.com), Arabian Shelf (arabianshelf.com),
  Scent Zone BD (scentzonebd.com)
Not collected (no BD official shop site verified): Perfume Paradise,
Aromatix, Perfumance, Arabian Oud BD — see perfume-research.md.

Run: python3 collect_perfume.py  ->  perfume_offers.json
"""
import html as htmlmod
import json
import re
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 OfferKhujiBD-collector/0.1")
DHAKA = timezone(timedelta(hours=6))
OUT = Path(__file__).with_name("perfume_offers.json")
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 5

SITES = [
    {"shopName": "Perfume BD", "base": "https://perfume-bd.com/",
     "listings": ["https://perfume-bd.com/"]},
    {"shopName": "FragranceBD", "base": "https://fragrancebd.com/",
     "listings": ["https://fragrancebd.com/"]},
    {"shopName": "Shajgoj", "base": "https://shop.shajgoj.com/",
     "listings": ["https://shop.shajgoj.com/product-category/perfume",
                  "https://shop.shajgoj.com/product-category/perfume-cologne"]},
    {"shopName": "Perfume Shop BD", "base": "https://perfumeshop.com.bd/",
     "listings": ["https://perfumeshop.com.bd/"]},
    {"shopName": "Perfume Center", "base": "https://perfumecenter.com.bd/",
     "listings": ["https://perfumecenter.com.bd/",
                  "https://perfumecenter.com.bd/shop/"]},
    {"shopName": "Al Haramain BD", "base": "https://www.alharamainperfumes.com.bd/",
     "listings": ["https://www.alharamainperfumes.com.bd/",
                  "https://www.alharamainperfumes.com.bd/category/attar",
                  "https://www.alharamainperfumes.com.bd/category/deodorant"]},
    {"shopName": "ScentBD", "base": "https://scentbd.com/",
     "listings": ["https://scentbd.com/"]},
    {"shopName": "BPIB (Buy Perfume in Bangladesh)",
     "base": "https://buyperfumeinbangladesh.com/",
     "listings": ["https://buyperfumeinbangladesh.com/",
                  "https://buyperfumeinbangladesh.com/shop/"]},
    {"shopName": "Arabian Shelf", "base": "https://arabianshelf.com/",
     "listings": ["https://arabianshelf.com/"]},
    {"shopName": "Scent Zone BD", "base": "https://scentzonebd.com/",
     "listings": ["https://scentzonebd.com/",
                  "https://scentzonebd.com/brand/arabian-oud-perfumes-bangladesh/"]},
]
SKIPPED = {
    "Perfume Paradise": ("no Bangladesh official shop website verified 2026-12-28 "
                         "(perfumeparadise.com prices in USD / non-BD; BD presence is a "
                         "Cartup marketplace seller — affiliate route, not scraped)"),
    "Aromatix": ("no BD shop by this name verified; Aromatix is a French Avenue "
                 "fragrance line / non-BD shop (shoparomatix.com). Aromatica "
                 "(aromatica.one) is a different BD decant shop, not Aromatix"),
    "Perfumance": ("BD attar brand verified, but no own official shop website found "
                   "2026-12-28 (sold via Rokomari marketplace); not scraped"),
    "Arabian Oud BD": ("no BD official Arabian Oud shop site verified; brand is sold "
                       "by Perfume Center / Scent Zone BD etc., collected via those shops"),
    "Paris Perfume": ("parisperfumebd.com verified but returned a bot-challenge page "
                      "('One moment, please...') on probe 2026-12-28; not bypassed"),
}

BUCKETS = [
    ("sale", r"(^|[-/])(super-)?(sale|offers?|discount|deals?)([-/]|$)"),
    ("attar", r"(attar|perfume-oil)"),
    ("deodorant", r"(deodorant|body-?spray|body-?mist)"),
    ("oud", r"(^|[-/])oud(h)?([-/]|$)"),
    ("shop", r"(^|[-/])(shop|perfumes?|fragrances?)([-/]|$)"),
]

BRANDS = ["Al Haramain", "Arabian Oud", "Lattafa", "Rasasi", "Armaf", "Afnan",
          "Swiss Arabian", "Ahmed Al Maghribi", "French Avenue", "Rayhaan",
          "Khadlaj", "Orientica", "Davidoff", "Calvin Klein", "Hugo Boss",
          "Boss", "Dior", "Chanel", "Gucci", "Versace", "Armani", "Giorgio Armani",
          "Paco Rabanne", "Carolina Herrera", "Jean Paul Gaultier", "Lancôme",
          "Lancome", "Yves Saint Laurent", "YSL", "Montblanc", "Dunhill",
          "Jaguar", "Azzaro", "Antonio Banderas", "Banderas", "Remy Marquis",
          "Chris Adams", "Colour Me", "Enchanteur", "Fogg", "Wild Stone",
          "Denver", "Park Avenue", "Axe", "Nivea", "Ossum", "Vibe", "Ombre",
          "Nirvana Color", "Revlon", "Bellavita", "Skinn", "Essentials",
          "Bath & Beauty", "Daily Comma", "Creation Lamis", "Hot Black",
          "Dashing", "Firnas", "He Advanced", "HE", "Surrati", "Ajmal",
          "Mancera", "Niche", "Creed", "Tom Ford", "Bvlgari", "Burberry",
          "Lacoste", "Nautica", "Police", "Ferrari", "Bentley", "Mercedes-Benz",
          "Dolce & Gabbana", "Dolce-Gabbana", "Victoria's Secret", "Clinique", "Marc Jacobs", "Lanvin", "Salvatore Ferragamo"]

EXCLUDE = re.compile(
    r"shampoo|facial|face wash|shower gel|lip balm|body wash|soap|lotion|"
    r"hair (oil|serum|mask)|bukhoor|bakhoor|incense|candle|atomizer bottle|"
    r"empty bottle|atomizer|beard oil|after ?shave balm|talcum|powder puff|\d+\s*gms?\b", re.I)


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


def subtype_of(title):
    t = title.lower()
    if re.search(r"\battar\b|perfume oil|concentrated perfume oil", t):
        return "Attar"
    if re.search(r"body ?spray|deo ?spray|body perfume|perfume spray.*body", t):
        return "Body spray"
    if re.search(r"deodorant|\bdeo\b", t):
        return "Deodorant"
    if re.search(r"body ?mist|fragrance mist|perfume mist", t):
        return "Body mist"
    if re.search(r"\boudh?\b", t):
        return "Oud"
    if re.search(r"\bedp\b|eau de parfum|extrait de parfum|parfum\b", t):
        return "EDP"
    if re.search(r"\bedt\b|eau de toilette", t):
        return "EDT"
    if re.search(r"cologne|\bedc\b|eau de cologne", t):
        return "Cologne"
    return "Perfume"


def brand_of(title, shop):
    if shop == "Al Haramain BD":
        return "Al Haramain"
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    w = re.findall(r"[A-Za-z][A-Za-z0-9&.'-]*", title)
    return w[0] if w else shop


def img_in(chunk, base):
    ds = [htmlmod.unescape(x) for x in
          re.findall(r'data-src="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
          if "placeholder" not in x.lower()]
    if ds:
        return ds[-1]
    m = re.search(r'src="(/_next/image\?url=([^&"]+)[^"]*)"', chunk)
    if m:
        return urllib.parse.unquote(m.group(2))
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
    """Best (href, title) in a card chunk before the price."""
    titles = [clean_title(x) for x in re.findall(r'<p[^>]+title="([^"]{4,200})"', chunk)]
    links = [(h, clean_title(t)) for h, t in
             re.findall(r'<a href="([^"]+)"[^>]*>(.{4,400}?)</a>', chunk, re.S)]
    links = [(h, t) for h, t in links if len(t) >= 4 and
             t.lower() not in ("buy now", "add to cart", "quick view", "shop now",
                             "in stock", "out of stock", "wishlist")]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("index.php", "/category", "product-category",
                                         "checkout", "account", "wishlist", "compare",
                                         "javascript:", "mailto:", "add-to-cart",
                                         "/brand/", "/gender/", "filter_"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{8,200})"', chunk)]
    if links:
        href, title = links[-1]
        if titles and len(titles[-1]) >= len(title):
            title = titles[-1]
        elif alts and (title.endswith("...") or len(title) < 8):
            title = max(alts, key=len)
        return href, title
    # Next.js cards (Shajgoj): product href wraps image, title in <p title=>
    hrefs = re.findall(r'href="(/product/[^"]+|https?://[^"]+/product/[^"]+)"', chunk)
    if hrefs and titles:
        return hrefs[-1], titles[-1]
    if hrefs and alts:
        return hrefs[-1], max(alts, key=len)
    return None, (titles[-1] if titles else (max(alts, key=len) if alts else ""))


def make_offer(shop, title, old, new, url, img, base):
    title = clean_title(title).rstrip(" -")
    if " " not in title and title.count("-") >= 3:
        title = title.replace("-", " ")
    if (not title or not old or not new or old <= new or new < 40
            or not img or not url or EXCLUDE.search(title)):
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 70:  # >70% pairs are usually variant/tester mismatches
        return None
    return {
        "shopName": shop, "brand": brand_of(title, shop),
        "category": "Perfume", "subtype": subtype_of(title),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": None, "validTo": None, "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)),
        "imageUrl": img, "conditions": None,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


CUR = r"(?:&#2547;|৳|Tk\.?|BDT)"
AMT = r"([\d,]+(?:\.\d+)?)"


def parse_page(shop, base, body):
    offers, seen = [], set()

    def add(o, chunk):
        # skip sold-out cards where the card itself says so
        tail = chunk[-2500:]
        if "outofstock" in tail and "instock" not in tail.split("outofstock")[-1]:
            return
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    # A. WooCommerce <del>old</del> <ins>new</ins>
    for m in re.finditer(
            r"<del[^>]*>.*?" + CUR + r"(?:\s|&nbsp;|<[^>]+>)*" + AMT + r".*?</del>"
            r"\s*(?:<span class=\"screen-reader-text\">.*?</span>\s*)?"
            r"<ins[^>]*>.*?" + CUR + r"(?:\s|&nbsp;|<[^>]+>)*" + AMT,
            body, re.S | re.I):
        chunk = body[max(0, m.start() - 6000):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(shop, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base), chunk)

    # B. Active-eCommerce style: <del>৳old</del> <span ...>৳new</span> (Al Haramain)
    for m in re.finditer(
            r"<del[^>]*>\s*" + CUR + r"\s*" + AMT + r"\s*</del>\s*"
            r"<span[^>]*>\s*" + CUR + r"\s*" + AMT + r"\s*</span>", body, re.I):
        chunk = body[max(0, m.start() - 4000):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(shop, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base), chunk)

    # C. Next.js line-through old, new price in following span (Shajgoj)
    for m in re.finditer(
            r'class="[^"]*line-through[^"]*">\s*' + CUR + r"\s*(?:<!-- -->)?\s*" + AMT +
            r"</span>\s*<span[^>]*>\s*" + CUR + r"\s*(?:<!-- -->)?\s*" + AMT, body):
        chunk = body[max(0, m.start() - 6000):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(shop, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base), chunk)

    # E. New price first, then <del>old</del> with no <ins> (Perfume Center cards)
    for m in re.finditer(r"<del[^>]*>.*?" + CUR + r"(?:\s|&nbsp;|<[^>]+>)*" + AMT +
                         r".*?</del>", body, re.S | re.I):
        chunk = body[max(0, m.start() - 6000):m.start()]
        nm = list(re.finditer(CUR + r"(?:\s|&nbsp;|<[^>]+>)*" + AMT, chunk[-700:]))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base), chunk)

    # D. Shopify-style <s>old</s> with a following price amount
    for m in re.finditer(r"<s[^>]*>\s*" + CUR + r"\s*" + AMT + r"\s*</s>", body, re.I):
        after = body[m.end():m.end() + 400]
        nm = re.search(CUR + r"\s*" + AMT, after)
        chunk = body[max(0, m.start() - 5000):m.start()]
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, title, num(m.group(1)), num(nm.group(1)),
                           href, img_in(chunk, base), base), chunk)
    return offers


def discover(base, body, already):
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href))
        p = urllib.parse.urlparse(url)
        if p.netloc != host or p.query or url in already:
            continue
        if re.search(r"/product[-/]|product-detail|checkout|account|cart|login|"
                     r"wishlist|compare|my-account", p.path, re.I):
            continue
        for bucket, pat in BUCKETS:
            if re.search(pat, p.path, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                score = (len(segs), len(p.path))
                if bucket not in cands or score < cands[bucket][0]:
                    cands[bucket] = (score, url)
    return [(b, cands[b][1]) for b, _ in BUCKETS if b in cands]


def select_diverse(offers, cap=MAX_PER_SHOP):
    by_sub = {}
    for o in sorted(offers, key=lambda x: -x["discountPercent"]):
        by_sub.setdefault(o["subtype"], []).append(o)
    order = ["Attar", "Oud", "EDP", "EDT", "Body spray", "Deodorant",
             "Body mist", "Cologne", "Perfume"]
    out = []
    while len(out) < cap and any(by_sub.get(c) for c in order):
        for c in order:
            if by_sub.get(c) and len(out) < cap:
                out.append(by_sub[c].pop(0))
    return out


def collect_perfume():
    report, all_offers = {}, []
    for name, reason in SKIPPED.items():
        report[name] = {"status": "skipped: " + reason, "offers_extracted": 0}
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"segment": "perfume", "listings": list(site["listings"]),
               "offers_extracted": 0}
        delay = DELAY
        rp = urllib.robotparser.RobotFileParser()
        try:
            _, _, robots_body = fetch(urllib.parse.urljoin(base, "/robots.txt"))
            if "<html" in robots_body[:500].lower():
                rep["robots"] = "no robots.txt (HTML/SPA shell returned); homepage only, no rules to read"
            else:
                rp.parse(robots_body.splitlines())
                rep["robots"] = "rules read"
                cd = rp.crawl_delay(UA)
                if cd:
                    delay = max(DELAY, float(cd))
                    rep["crawl_delay"] = delay
        except Exception as e:
            rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            rep["status"] = "blocked/unreachable at robots.txt — skipped"
            report[shop] = rep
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
            if rep["robots"] == "rules read" and not rp.can_fetch(UA, url):
                rep.setdefault("robots_disallowed", []).append(url)
                continue
            try:
                _, final, body = fetch(url)
            except Exception as e:
                rep.setdefault("fetch_errors", []).append(f"{url}: {e}")
                time.sleep(delay)
                continue
            fetched.append(url)
            if "One moment, please" in body[:2000] or "Just a moment" in body[:2000]:
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: bot-challenge page — not bypassed")
                time.sleep(delay)
                continue
            page_offers = parse_page(shop, base, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body),
                 "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            if len(fetched) == 1:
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
        else:
            rep["status"] = ("no verifiable old>new discount with photo in fetched HTML "
                             "(JS-rendered, single price only, or bot-challenge)")
        report[shop] = rep
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup), flush=True)

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Real perfume/body-spray/attar/deodorant offers fetched from BD shop "
                 "websites; category=Perfume with subtype from title wording; "
                 "validFrom/validTo=null means the site did not state validity dates. "
                 "Category pages discovered from links on fetched pages; "
                 "403/bot-challenge shops skipped, never bypassed."),
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "->", OUT)
    return data


if __name__ == "__main__":
    collect_perfume()
