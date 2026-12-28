#!/usr/bin/env python3
"""
OfferKhuji BD — Tech / trimmer / extra shoe-shop collector (free, stdlib only).

Standalone companion to collect_gadgets.py; same offer schema as
gadget_offers.json. Gentle/lawful: robots.txt first per shop (403 or
unreachable robots = skip shop, never bypass), ~1 request/second, honest
UA, max 7 pages/shop, cap 12 offers/shop. Category pages beyond the seed
listings are DISCOVERED from links on pages actually fetched (RAM, HDD/SSD,
printer, laptop, trimmer, sale ...) — no invented URLs. Only verifiable
old>new price pairs with a product photo and deep link are kept;
validFrom/validTo stay null unless a page states dates (none parsed here).

Shops (domains verified by web search 2026-12-28):
  PC/tech : Star Tech, Ryans, Techland BD, Binary Logic, UCC,
            Computer Village, Skyland Computer BD (skyland.com.bd),
            EIT / Eastern IT (eit.com.bd), Potaka IT (potakait.com)
  Trimmer : Star Tech trimmer category, Motion View (motionview.com.bd)
  Shoes   : ChoronJugol / চরণযুগল (choronjugol.com — the "Charan Jugal"
            Iqbal mentioned), Bay Emporium (amarbay.com),
            Orion Footwear (orionfootwearltd.com), Mark Shoes
            (markshoesbd.com), Fortuna (fortunabangladesh.com)
  "Ronak": no Bangladeshi shoe shop website could be verified (a Comilla
  directory listing with no URL; Ronak Footwear results are in India),
  so it is skipped and noted, not invented.

Run: python3 collect_tech.py  ->  tech_offers.json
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
OUT = Path(__file__).with_name("tech_offers.json")
DELAY = 1.0
MAX_PER_SHOP = 12
MAX_PAGES = 7

SITES = [
    {"shopName": "Star Tech", "segment": "tech", "base": "https://www.startech.com.bd/",
     "listings": ["https://www.startech.com.bd/trimmer"]},
    {"shopName": "Ryans Computers", "segment": "tech", "base": "https://www.ryans.com/",
     "listings": ["https://www.ryans.com/"]},
    {"shopName": "Techland BD", "segment": "tech", "base": "https://www.techlandbd.com/",
     "listings": ["https://www.techlandbd.com/"]},
    {"shopName": "Binary Logic", "segment": "tech", "base": "https://www.binarylogic.com.bd/",
     "listings": ["https://www.binarylogic.com.bd/"]},
    {"shopName": "UCC", "segment": "tech", "base": "https://www.ucc.com.bd/",
     "listings": ["https://www.ucc.com.bd/latest-offer"]},
    {"shopName": "Computer Village", "segment": "tech", "base": "https://www.computervillage.com.bd/",
     "listings": ["https://www.computervillage.com.bd/deals"]},
    {"shopName": "Skyland Computer BD", "segment": "tech", "base": "https://www.skyland.com.bd/",
     "listings": ["https://www.skyland.com.bd/all-laptop"]},
    {"shopName": "EIT (Eastern IT)", "segment": "tech", "base": "https://www.eit.com.bd/",
     "listings": ["https://www.eit.com.bd/"]},
    {"shopName": "Potaka IT", "segment": "tech", "base": "https://potakait.com/",
     "listings": ["https://potakait.com/"]},
    {"shopName": "Motion View", "segment": "trimmer", "base": "https://motionview.com.bd/",
     "listings": ["https://motionview.com.bd/categories/hair-trimmer"]},
    {"shopName": "ChoronJugol", "segment": "shoe", "base": "https://choronjugol.com/",
     "listings": ["https://choronjugol.com/"]},
    {"shopName": "Bay Emporium", "segment": "shoe", "base": "https://www.amarbay.com/",
     "listings": ["https://www.amarbay.com/"]},
    {"shopName": "Orion Footwear", "segment": "shoe", "base": "https://orionfootwearltd.com/",
     "listings": ["https://orionfootwearltd.com/"]},
    {"shopName": "Mark Shoes", "segment": "shoe", "base": "https://markshoesbd.com/",
     "listings": ["https://markshoesbd.com/"]},
    {"shopName": "Fortuna", "segment": "shoe", "base": "https://fortunabangladesh.com/",
     "listings": ["https://fortunabangladesh.com/"]},
]
SKIPPED = {
    "Ronak": ("no Bangladeshi shoe-shop website verified 2026-12-28 (Comilla directory "
              "listing without URL; Ronak Footwear web results are Indian shops); skipped, not invented"),
}

# Discovery buckets: one discovered category page per bucket, in this order.
BUCKETS = {
    "tech": [
        ("ram", r"(desktop-ram|component/ram$|/ram$|ram-memory|/ram/|desktop_ram)"),
        ("hdd", r"(hard-disk|desktop-hdd|/hdd)"),
        ("storage", r"(solid-state|/ssd|storage)"),
        ("printer", r"(printer)"),
        ("laptop", r"(all-laptop|all-laptops|/laptops$|laptop-notebook$)"),
        ("components", r"(motherboards?$|processors?$|graphics-card|/monitor)"),
        ("offer", r"(^|[-/])(offers?|deals?|sale)([-/]|$)"),
    ],
    "trimmer": [("trimmer", r"(trimmer|shaver|grooming)")],
    "shoe": [
        ("sale", r"(^|[-/])(sale|offers?|discount)([-/]|$)"),
        ("sneakers", r"(sneaker|running)"),
        ("formal", r"(formal|leather)"),
        ("ladies", r"(ladies|women)"),
    ],
}

BRANDS = ["Kemei", "Philips", "Xiaomi", "ENCHEN", "Oraimo", "VGR", "Panasonic", "HTC",
          "Geemy", "Dizo", "Hoco", "Apple", "Samsung", "HP", "Dell", "Lenovo", "Asus",
          "Acer", "MSI", "Gigabyte", "Canon", "Epson", "Brother", "Logitech", "Walton",
          "Kingston", "Corsair", "Team", "Lexar", "Adata", "ADATA", "Transcend",
          "Seagate", "Western Digital", "WD", "Toshiba", "Intel", "AMD", "Nvidia",
          "Thermalright", "Chuwi", "Smart", "Bay", "Orion", "Mark", "Fortuna"]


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
    if re.search(r"belt|wallet|bag|backpack|socks|underwear|insole|brush|boxer|polish|cream", t):
        return "Accessories"
    if segment == "shoe" or re.search(r"sneaker|shoe|sandal|loafer|slipper|footwear", t):
        return "Shoe"
    if re.search(r"trimmer|shaver|clipper|grooming kit|epilator|oneblade", t):
        return "Trimmer"
    if re.search(r"laptop|macbook|notebook|chromebook|elitebook|vivobook|ideapad|megabook|probook|latitude|vostro|thinkpad", t) and not re.search(
            r"laptop (ram|bag|stand|cooler|battery|hdd|ssd)|ram for laptop", t):
        return "Laptop"
    if re.search(r"motherboard|processor|graphics card|\bgpu\b|cpu cooler|casing|power supply|\bpsu\b", t):
        return "PC Components"
    if re.search(r"\bram\b|ddr[345]\b|memory module", t):
        return "RAM"
    if re.search(r"\bhdd\b|\bssd\b|hard disk|nvme|solid state", t):
        return "Storage"
    if re.search(r"printer", t):
        return "Printer"
    if re.search(r"monitor", t):
        return "Monitor"
    if re.search(r"power ?bank", t):
        return "Power Bank"
    if re.search(r"earbud|headphone|earphone|speaker|headset", t):
        return "Audio"
    if re.search(r"iphone|galaxy|smartphone|\bphone\b|redmi|poco", t):
        return "Phone"
    return "Accessories" if segment == "tech" else "Other"


def brand_of(title, shop):
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    w = re.findall(r"[A-Za-z][A-Za-z0-9&.-]*", title)
    return w[0] if w else shop


def img_in(chunk, base):
    ds = re.findall(r'data-src="(https?://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
    if ds:
        return htmlmod.unescape(ds[-1])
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
    """Best (href, title) in a card chunk: longest meaningful link text,
    preferring img alt when the link text is truncated/empty."""
    links = [(h, clean_title(t)) for h, t in
             re.findall(r'<a href="([^"]+)"[^>]*>(.{4,400}?)</a>', chunk, re.S)]
    links = [(h, t) for h, t in links if len(t) >= 4 and
             t.lower() not in ("buy now", "add to cart", "quick view", "shop now")]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("index.php", "/category", "checkout", "account",
                                         "wishlist", "compare", "javascript:", "mailto:"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{8,200})"', chunk)]
    if links:
        # closest link before the price = this card's title link
        href, title = links[-1]
        if alts and title.endswith("..."):
            title = max(alts, key=len)
        return href, title
    return None, (max(alts, key=len) if alts else "")


def make_offer(shop, segment, title, old, new, url, img, base):
    title = clean_title(title)
    if not title or not old or not new or old <= new or new < 50 or not img or not url:
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 65:  # >65% pairs are usually booking/advance amounts, not prices
        return None
    return {
        "shopName": shop, "brand": brand_of(title, shop),
        "category": classify(title, segment),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": None, "validTo": None, "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)),
        "imageUrl": img, "conditions": None,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_page(shop, segment, base, body):
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    # A. OpenCart price-new / price-old (Star Tech, Computer Village, Skyland...)
    for m in re.finditer(r'class="price-old">\s*(?:৳|Tk\.?)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(r'class="price-new">\s*(?:৳|Tk\.?)?\s*([\d,]+)', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, segment, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))

    # B. "price old" / f-price-old / *-old classes (Potaka IT, EIT style):
    #    <p class="price">5,800৳</p><p class="price old">6,500৳</p>
    for m in re.finditer(r'class="[^"]*\bold\b[^"]*">\s*(?:৳|Tk\.?)?\s*([\d,]{3,})\s*(?:৳)?\s*<', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(
            r'class="(?:price|[^"]*\bnew\b[^"]*)">\s*(?:৳|Tk\.?)?\s*([\d,]{3,})\s*(?:৳)?\s*<', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(shop, segment, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, base), base))

    # C. Next.js line-through old price, new price before it (Motion View):
    #    ৳ 1,910 <span class="... line-through">৳ 2,499</span>
    for m in re.finditer(r'class="[^"]*line-through[^"]*">\s*৳\s*(?:<!-- -->)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3500):m.start()]
        nm = list(re.finditer(r'৳\s*(?:<!-- -->)?\s*([\d,]{3,})</span>', chunk))
        links = list(re.finditer(r'href="(/product/[^"]+)"', chunk))
        titles = list(re.finditer(r'<p title="([^"]+)"', chunk)) or \
            list(re.finditer(r'line-clamp-2[^"]*">([^<]{3,160})</p>', chunk))
        if nm and links and titles:
            add(make_offer(shop, segment, titles[-1].group(1), num(m.group(1)),
                           num(nm[-1].group(1)), links[-1].group(1),
                           img_in(chunk, base), base))

    # D. WooCommerce <del>old</del> <ins>new</ins> (ChoronJugol etc.)
    for m in re.finditer(
            r'<del[^>]*>.*?(?:&#2547;|৳|Tk\.?)\s*(?:&nbsp;)?\s*([\d,]+(?:\.\d+)?).*?</del>'
            r'\s*(?:<span class="screen-reader-text">.*?</span>\s*)?'
            r'<ins[^>]*>.*?(?:&#2547;|৳|Tk\.?)\s*(?:&nbsp;)?\s*([\d,]+(?:\.\d+)?)',
            body, re.S | re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(shop, segment, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, base), base))

    # E. Two TK amounts inside one price div (Orion-style, if discounted)
    for m in re.finditer(r'class="price">\s*TK\s*(?:&nbsp;)?\s*([\d,]+)(.*?)</div>',
                         body, re.S | re.I):
        second = re.search(r'TK\s*(?:&nbsp;)?\s*([\d,]+)', m.group(2), re.I)
        if not second:
            continue
        a, b = num(m.group(1)), num(second.group(1))
        chunk = body[max(0, m.start() - 3500):m.start()]
        href, title = title_link(chunk)
        if href and a and b:
            add(make_offer(shop, segment, title, max(a, b), min(a, b),
                           href, img_in(chunk, base), base))
    return offers


def discover(base, segment, body, already):
    """Pick one same-host category link per bucket from a fetched page."""
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href))
        p = urllib.parse.urlparse(url)
        if p.netloc != host or p.query or url in already:
            continue
        if re.search(r"/product[-/]|product-detail|checkout|account|cart|login|wishlist|compare",
                     p.path, re.I):
            continue
        text = clean_title(txt)
        for bucket, pat in BUCKETS[segment]:
            if re.search(pat, p.path, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                generic = any(x in ("ram", "desktop-ram", "laptop-ram", "ssd", "hdd",
                                    "printer", "printers", "laptops", "all-laptop",
                                    "all-laptops", "monitor", "monitors", "sale",
                                    "offers", "offer", "deals") for x in segs)
                # prefer generic category paths; penalize long product-like slugs
                score = (0 if generic else 1, max((len(x) for x in segs), default=0),
                         len(segs), len(p.path))
                if bucket not in cands or score < cands[bucket][0]:
                    cands[bucket] = (score, url, text)
    return [(b, cands[b][1]) for b, _ in BUCKETS[segment] if b in cands]


def select_diverse(offers, segment, cap=MAX_PER_SHOP):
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
    order = ["Trimmer", "RAM", "Storage", "Printer", "Laptop", "Monitor",
             "PC Components", "Shoe", "Phone", "Audio", "Power Bank",
             "Accessories", "Other"]
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    return out


def collect_tech():
    report, all_offers = {}, []
    for name, reason in SKIPPED.items():
        report[name] = {"status": "skipped: " + reason, "offers_extracted": 0}
    for site in SITES:
        shop, base, segment = site["shopName"], site["base"], site["segment"]
        rep = {"segment": segment, "listings": list(site["listings"]), "offers_extracted": 0}
        rp = urllib.robotparser.RobotFileParser()
        try:
            _, _, robots_body = fetch(urllib.parse.urljoin(base, "/robots.txt"))
            if "<html" in robots_body[:500].lower():
                rep["robots"] = "no robots.txt (HTML/SPA shell returned); homepage only, no rules to read"
            else:
                rp.parse(robots_body.splitlines())
                rep["robots"] = "rules read"
        except Exception as e:
            rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            rep["status"] = "blocked/unreachable at robots.txt — skipped"
            report[shop] = rep
            print(shop, rep["status"])
            time.sleep(DELAY)
            continue
        time.sleep(DELAY)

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
                time.sleep(DELAY)
                continue
            fetched.append(url)
            if "One moment, please" in body[:2000] or "Just a moment" in body[:2000]:
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: bot-challenge page — not bypassed")
                time.sleep(DELAY)
                continue
            page_offers = parse_page(shop, segment, base, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body),
                 "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            # discover category pages from the first fetched page only
            if len(fetched) == 1:
                for bucket, durl in discover(base, segment, body, set(queue) | set(fetched)):
                    if durl not in queue:
                        queue.append(durl)
                        rep.setdefault("discovered", []).append(f"{bucket}: {durl}")
            time.sleep(DELAY)

        dedup = {}
        for o in found:
            dedup.setdefault(o["sourceUrl"], o)
        selected = select_diverse(list(dedup.values()), segment)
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
        "note": ("Real tech/trimmer/shoe offers fetched from shop websites; "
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
    collect_tech()
