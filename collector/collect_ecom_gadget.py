#!/usr/bin/env python3
"""
OfferKhuji BD — E-commerce platforms + phone/gadget shops collector.
Free, stdlib only. Schema = gadgetshops_offers.json offer fields PLUS
`segment` ("gadget" | "ecommerce") on every offer and tile.

LAWFUL ROUTE (checked 2026-12-29, see ecom-gadget-research.md):
- Daraz / Pickaboo / Cartup / Rokomari: affiliate programmes exist and/or
  terms restrict commercial reproduction / quoting prices without approval
  (Rokomari robots.txt also 403s). Their offers are NOT scraped. They are
  emitted as link-out `platformTiles` only, to use with affiliate links
  once Iqbal's accounts are approved (Daraz application pending).
- PriyoShop: now a B2B retailer marketplace (priyoshop.com homepage title),
  no public consumer affiliate found -> link-out tile only, no offers.
- Othoba / Shajgoj: own retail storefronts, robots.txt allows `/`, terms
  pages state no anti-scraping / anti-reproduction clause found
  2026-12-29 -> offers collected like other shops, link-out only.
  (Shajgoj perfume offers already exist; dedupe excludes them.)
- Gadget shops: Sumash Tech (robots 403), Gadget King BD (connection
  reset) skipped, never bypassed. Gadget Kingdom domain is a parked
  lander shell. Kry International: embedded JSON `discountPrice` is a
  discount *amount* (8000/10000 on ~200k iPhones, else 0) with no visible
  selling price in fetched HTML to verify -> no Kry offers taken.
  Rio International / Grabee already collected in gadgetshops_offers.json
  -> not recollected here.

Gentle: robots.txt first per shop (403/unreachable = skip; 404 = no rules),
~1 req/sec, honest UA, max 5 pages/shop, cap 8 offers/shop. Only verifiable
old>new pairs with photo + product deep link. validFrom/validTo null unless
a page states dates (none did). Duplicates vs every existing *_offers.json
/ offers.json sourceUrl are excluded and counted.

Run: python3 collect_ecom_gadget.py  ->  ecom_gadget_offers.json
"""
import glob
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
OUT = HERE / "ecom_gadget_offers.json"
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 5

# Link-out tiles ONLY for these platforms — offers are never scraped from
# them (affiliate terms / robots / B2B). URLs are the platforms' own
# homepages / official affiliate pages verified 2026-12-29.
PLATFORM_TILES = [
    {"shopName": "Daraz", "segment": "ecommerce",
     "url": "https://www.daraz.com.bd/",
     "affiliateStatus": "programme exists; Iqbal's application pending "
                        "(verification code did not arrive, postponed 2026-12-28)",
     "affiliateUrl": "https://www.daraz.com.bd/wow/i/bd/help-pages/daraz-affiliate-program",
     "lawfulRoute": "affiliate links only after approval; affiliate agreement "
                    "bars quoting prices/deals unless Daraz approves in writing",
     "robots": "allows / except checkout/customer/cart/catalog etc. (read 2026-12-29)",
     "collectOffers": False},
    {"shopName": "Pickaboo", "segment": "ecommerce",
     "url": "https://www.pickaboo.com/",
     "affiliateStatus": "Affiliate Partner Programme exists (unique code/link, "
                        "commission rate not public); apply via footer "
                        "'Pickaboo Affiliate' link on pickaboo.com",
     "affiliateUrl": None,
     "lawfulRoute": "affiliate code/link only; terms bar reproducing/copying/"
                    "exploiting site content commercially",
     "robots": "allows / for * except catalog/customer/checkout etc.; "
               "meta-externalagent disallowed (read 2026-12-29)",
     "collectOffers": False},
    {"shopName": "Cartup", "segment": "ecommerce",
     "url": "https://cartup.com/",
     "affiliateStatus": "affiliate programme on Affise (cartup.affise.com) + "
                        "footer 'Join the Cartup Affiliate Program'; category "
                        "rates 3.40-15.90% per a shared rate card (unverified "
                        "on official page)",
     "affiliateUrl": "https://cartup.affise.com/",
     "lawfulRoute": "affiliate links only; terms: commercial use / copying "
                    "site content prohibited without express written consent",
     "robots": "allows / except cart/checkout/auth/search/query strings "
               "(read 2026-12-29)",
     "collectOffers": False},
    {"shopName": "Rokomari", "segment": "ecommerce",
     "url": "https://www.rokomari.com/",
     "affiliateStatus": "affiliate portal exists (affiliate.rokomari.io); "
                        "rates/payout not public, shown in dashboard",
     "affiliateUrl": "https://affiliate.rokomari.io/",
     "lawfulRoute": "affiliate links only; robots.txt returns 403 to this "
                    "collector — skipped, not bypassed",
     "robots": "403 Forbidden (2026-12-29)",
     "collectOffers": False},
    {"shopName": "PriyoShop", "segment": "ecommerce",
     "url": "https://priyoshop.com/",
     "affiliateStatus": "no public consumer affiliate programme found; site is "
                        "now 'B2B Marketplace in Bangladesh with embedded "
                        "finance' for retailers, not a consumer offer source",
     "affiliateUrl": None,
     "lawfulRoute": "link-out tile only; no consumer offers to collect",
     "robots": "404 (no robots.txt) 2026-12-29",
     "collectOffers": False},
    {"shopName": "AjkerDeal", "segment": "ecommerce",
     "url": "https://ajkerdeal.com/",
     "affiliateStatus": "no public affiliate programme verified 2026-12-29",
     "affiliateUrl": None,
     "lawfulRoute": "not collected: robots.txt connection closed — skipped, "
                    "not bypassed; merchant permission/affiliate needed",
     "robots": "unreachable (connection closed) 2026-12-29",
     "collectOffers": False},
    {"shopName": "Chaldal", "segment": "ecommerce",
     "url": "https://chaldal.com/",
     "affiliateStatus": "no public affiliate programme verified 2026-12-29",
     "affiliateUrl": None,
     "lawfulRoute": "not collected: robots.txt timed out — skipped, not "
                    "bypassed; grocery segment already covers superstores",
     "robots": "timeout 2026-12-29",
     "collectOffers": False},
]

SITES = [
    # --- e-commerce retail storefronts (offers collected) ---
    {"shopName": "Othoba", "segment": "ecommerce", "base": "https://othoba.com/",
     "listings": ["https://othoba.com/", "https://othoba.com/signature-deals"],
     "note": "robots allows / (admin/search/API disallowed); terms page has no "
             "anti-scraping/reproduction clause found 2026-12-29; no affiliate "
             "programme found — link-out offers only"},
    {"shopName": "Shajgoj", "segment": "ecommerce", "base": "https://shop.shajgoj.com/",
     "listings": ["https://shop.shajgoj.com/product-category/makeup",
                  "https://shop.shajgoj.com/product-category/hair",
                  "https://shop.shajgoj.com/product-category/skin-care"],
     "note": "beauty retail; robots allows /; perfume offers already in "
             "perfume_offers.json and deduped out; no affiliate found"},
    # --- phone / gadget shops ---
    {"shopName": "Sumash Tech", "segment": "gadget", "base": "https://www.sumashtech.com/",
     "listings": ["https://www.sumashtech.com/"],
     "note": "official site sumashtech.com (printed on its FB posts); robots 403"},
    {"shopName": "Kry International", "segment": "gadget", "base": "https://kryinternational.com/",
     "listings": ["https://kryinternational.com/"],
     "note": "robots allows / (Content-Signal search=yes, ai-train=no, "
             "use=reference); embedded discountPrice is an unverified discount "
             "amount — no offers taken from it"},
    {"shopName": "Gadget Kingdom", "segment": "gadget", "base": "https://gadgetkingdom.com/",
     "listings": ["https://gadgetkingdom.com/"],
     "note": "real Jamuna Future Park shop, but gadgetkingdom.com serves a "
             "114-byte parked/lander shell — Facebook-page route only, with permission"},
    {"shopName": "Gadget King BD", "segment": "gadget", "base": "https://www.gadgetkingbd.com/",
     "listings": ["https://www.gadgetkingbd.com/"],
     "note": "different shop from Gadget Kingdom (Bashundhara City Basement-2); "
             "domain resets connections"},
    {"shopName": "Alpha Gadget", "segment": "gadget", "base": "https://alphagadget.com.bd/",
     "listings": ["https://alphagadget.com.bd/"],
     "note": "Bashundhara City shop, WooCommerce; robots now readable (was resetting 2026-12-28)"},
    {"shopName": "Phone Sell BD", "segment": "gadget", "base": "https://www.phonesell.com.bd/",
     "listings": ["https://www.phonesell.com.bd/"],
     "note": "WooCommerce; robots now readable (was resetting 2026-12-28)"},
    {"shopName": "GadgetHubz", "segment": "gadget", "base": "https://gadgethubz.com/",
     "listings": ["https://gadgethubz.com/"], "note": "WooCommerce gadget shop"},
    {"shopName": "Gadget Hub One", "segment": "gadget", "base": "https://gadgethub1.com/",
     "listings": ["https://gadgethub1.com/"], "note": "WooCommerce gadget shop (Savar)"},
    {"shopName": "Mobile Club BD", "segment": "gadget", "base": "https://www.mobileclub.com.bd/",
     "listings": ["https://www.mobileclub.com.bd/"],
     "note": "Jamuna Future Park + Khulna outlets; no robots.txt (404)"},
    {"shopName": "Cell Tech BD", "segment": "gadget", "base": "https://www.celltechbd.com.bd/",
     "listings": ["https://www.celltechbd.com.bd/"],
     "note": "Bashundhara City/Jamuna/Mirpur/Uttara chain; no robots.txt (404)"},
    {"shopName": "Pochondo Shop", "segment": "gadget", "base": "https://www.pochondoshop.com/",
     "listings": ["https://www.pochondoshop.com/"],
     "note": "Bashundhara City/Jamuna/Mirpur/Uttara chain; robots allows /"},
    {"shopName": "RSM International", "segment": "gadget", "base": "https://www.rsm.com.bd/",
     "listings": ["https://www.rsm.com.bd/"],
     "note": "Jamuna Future Park phone/gadget shop; robots allows /"},
    {"shopName": "iStock BD", "segment": "gadget", "base": "https://istockbd.com/",
     "listings": ["https://istockbd.com/"],
     "note": "Apple-products shop, Jamuna + Bashundhara City; robots allows /"},
]
ALREADY = {
    "Rio International": "already collected in gadgetshops_offers.json (8 offers) — not recollected",
    "Grabee": "already collected in gadgetshops_offers.json (8 offers) — not recollected",
}

BUCKETS = [
    ("smartphone", r"(smart-?phone|mobile-phone|/phones?$|/mobile$|iphone|android-phone)"),
    ("watch", r"(smart-?watch|smartwatch|/watch)"),
    ("audio", r"(earbuds?|headphones?|neckband|/audio|speaker|true-wireless)"),
    ("accessories", r"(accessories|power-?bank|charger)"),
    ("offer", r"(^|[-/])(offers?|deals?|sale|hot-deal|flash-sale|signature-deals)([-/]|$)"),
]
BRANDS = ["Apple", "Samsung", "Xiaomi", "Redmi", "Realme", "Vivo", "Oppo", "OnePlus",
          "Honor", "Huawei", "Google", "Nothing", "Infinix", "Tecno", "Itel", "Nokia",
          "Sony", "JBL", "Anker", "Baseus", "Oraimo", "Ugreen", "Logitech", "Haylou",
          "Amazfit", "Kieslect", "QCY", "Hoco", "Joyroom", "Soundcore", "Motorola",
          "iQOO", "Poco", "Walton", "Symphony", "Boya", "Vaseline", "L'Oreal", "Nivea",
          "Garnier", "Maybelline", "Simple", "CeraVe", "Neutrogena", "Dove", "Pantene",
          "Tresemme", "Head & Shoulders", "Sunsilk", "Parachute", "Himalaya", "Mamaearth",
          "The Ordinary", "COSRX", "Some By Mi", "Innisfree", "Drinkit", "Philips"]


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
    if segment == "ecommerce":
        if re.search(r"lip|makeup|mascara|foundation|serum|cream|shampoo|conditioner|"
                     r"hair|skin|face|body lotion|sunscreen|sun protection|perfume|fragrance|soap|shower gel|cotton pad|olive oil|"
                     r"toothpaste|beauty|cosmetic|kajal|eyeliner|powder|moistur", t):
            return "Beauty & Personal Care"
        if re.search(r"purifier|blender|cooker|kettle|fan|iron|fridge|washing|"
                     r"kitchen|home|bedsheet|towel|mop|vacuum|shoe rack|toilet cleaning|cleaning liquid", t):
            return "Home & Kitchen"
        if re.search(r"phone|earbud|headphone|watch|charger|speaker|gadget|electronic", t):
            return "Electronics & Gadget"
        if re.search(r"shirt|pant|dress|saree|shoe|sandal|bag|fashion", t):
            return "Fashion"
        if re.search(r"rice|\boil\b|tea|coffee|food|snack|grocery|honey|spice", t):
            return "Grocery & Food"
        return "E-commerce"
    if re.search(r"\bcase\b|cover|protector|tempered glass|\bstrap\b|gimbal|stabilizer", t):
        return "Accessories"
    if re.search(r"smart ?watch|apple watch|galaxy watch|watch \d|smart band|fitness band|"
                 r"\bwatch\b|\bband \d", t):
        return "Watch"
    if re.search(r"earbud|headphone|earphone|neckband|airpods|speaker|soundbar|headset|"
                 r"\bbuds\b|tws\b", t):
        return "Audio"
    if re.search(r"charger|cable|adapter|power ?bank|power station|hub\b|stand\b|holder|"
                 r"mount|sleeve|mouse|keyboard|stylus|cooling|cooler|microphone", t):
        return "Accessories"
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
    ds = re.findall(r'data-src="?([^"\s>]+\.(?:jpg|jpeg|png|webp)[^"\s>]*)', chunk, re.I)
    ds = [d for d in ds if "loader" not in d.lower() and "placeholder" not in d.lower()]
    if ds:
        return urllib.parse.urljoin(base, htmlmod.unescape(ds[-1]))
    ms = re.findall(r'src="(/_next/image\?url=([^&"]+)[^"]*)"', chunk)
    if ms:
        return urllib.parse.unquote(ms[-1][1])
    srcs = [htmlmod.unescape(x) for x in re.findall(r'<img[^>]+src="([^"]+)"', chunk, re.I)
            if not x.startswith("data:") and "logo" not in x.lower()
            and "placeholder" not in x.lower() and "loader" not in x.lower()]
    if srcs:
        return urllib.parse.urljoin(base, srcs[-1])
    ss = re.findall(r'srcset="([^"]+)"', chunk, re.I)
    if ss:
        first = htmlmod.unescape(ss[-1]).split(",")[0].strip().split(" ")[0]
        if first and not first.startswith("data:"):
            return urllib.parse.urljoin(base, first)
    return None


def title_link(chunk):
    # quoted and unquoted (Othoba) hrefs
    links = [(h, clean_title(t)) for h, t in
             re.findall(r'<a[^>]+href="?([^"\s>]+)"?[^>]*>(.{4,400}?)</a>', chunk, re.S)]
    links = [(h, t) for h, t in links if len(t) >= 4 and
             t.lower() not in ("buy now", "add to cart", "quick view", "shop now",
                               "order now", "view details", "select options")]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("index.php", "/category", "/categories/",
                                         "/product-category", "checkout", "account",
                                         "wishlist", "compare", "javascript:", "mailto:",
                                         "facebook.com", "instagram.com", "#scroll"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{8,200})"', chunk)
            if clean_title(a).lower() != "product"]
    names = [n for n in (clean_title(x) for x in re.findall(
        r'<p[^>]+title="([^"]{4,200})"', chunk)) if len(n) >= 4] or \
        [n for n in (clean_title(x) for x in re.findall(
            r'class="?[^">]*(?:product-name|product-title|tile-name)[^">]*"?[^>]*>\s*(?:<a[^>]*>)?([^<]{4,160})<',
            chunk)) if len(n) >= 4] or \
        [n for n in (clean_title(x) for x in re.findall(
            r'<h[34][^>]*>([^<]{4,160})</h[34]>', chunk)) if len(n) >= 4]
    prod = [h for h in re.findall(r'<a[^>]+href="?([^"\s>]+)"?', chunk)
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
    if names:
        # Othoba-style bare slug hrefs: last slug-like link in chunk
        slugs = [h for h in re.findall(r'<a[^>]+href="?([a-z0-9][a-z0-9-]{8,})"?[\s>]', chunk)
                 if "-" in h]
        if slugs:
            return slugs[-1], names[-1]
    return None, (max(alts, key=len) if alts else "")


def make_offer(site, title, old, new, url, img):
    shop, base, segment = site["shopName"], site["base"], site["segment"]
    title = clean_title(title)
    if not title or not old or not new or old <= new or new < 40 or not img or not url:
        return None
    full = urllib.parse.urljoin(base, htmlmod.unescape(url))
    if re.search(r"/(collections?|category|categories|product-category|shop|sale)/?$|"
                 r"/(collections?|category|categories|product-category)/",
                 urllib.parse.urlparse(full).path, re.I):
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 70:
        return None
    return {
        "shopName": shop, "segment": segment, "brand": brand_of(title, shop),
        "category": classify(title, segment), "title": title,
        "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": None, "validTo": None, "sourceType": "Website",
        "sourceUrl": full, "imageUrl": img, "conditions": None,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_page(site, body):
    body = body.replace("&#2547;", "৳")
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    # A. WooCommerce <del>old</del> ... <ins>new</ins>
    for m in re.finditer(
            r'<del[^>]*>(?:(?!</del>).)*?([\d,]+(?:\.\d+)?)(?:(?!</del>).)*?</del>'
            r'\s*(?:<span class="screen-reader-text">.*?</span>\s*)?'
            r'<ins[^>]*>(?:(?!</ins>).)*?([\d,]+(?:\.\d+)?)',
            body, re.S | re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, num(m.group(1)), num(m.group(2)),
                           href, img_in(chunk, site["base"])))
    # B. Reversed ins-new / del-old (Othoba, Rio style; attrs may be unquoted)
    for m in re.finditer(
            r'<ins[^>]*>\s*(?:৳|Tk\.?)\s*([\d,]+)\s*</ins>\s*'
            r'<del[^>]*>\s*(?:৳|Tk\.?)\s*([\d,]+)\s*</del>', body, re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, num(m.group(2)), num(m.group(1)),
                           href, img_in(chunk, site["base"])))
    # C. line-through old price; new price just before (Cell Tech/Pochondo/RSM)
    #    or just after (Shajgoj)
    for m in re.finditer(
            r'class="[^"]*line-through[^"]*">\s*(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]+(?:\.\d+)?)',
            body):
        old = num(m.group(1))
        chunk = body[max(0, m.start() - 3500):m.start()]
        tail = body[m.end():m.end() + 400]
        after = re.search(r'(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]+(?:\.\d+)?)', tail)
        if after and re.match(r'\s*OFF\b', tail[after.end():after.end() + 6], re.I):
            after = None  # "৳400 OFF" badge, not the selling price (RSM)
        new = num(after.group(1)) if after and old and num(after.group(1)) \
            and num(after.group(1)) < old else None
        if new is None:
            before = list(re.finditer(r'(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]{2,}(?:\.\d+)?)',
                                      chunk))
            # ignore "Tk X Off" badges: amount followed by Off
            before = [b for b in before
                      if not re.match(r'\s*Off\b', chunk[b.end():b.end() + 6], re.I)]
            if before:
                new = num(before[-1].group(1))
        href, title = title_link(chunk)
        if href and new:
            add(make_offer(site, title, old, new, href, img_in(chunk, site["base"])))
    # D. OpenCart price-new / price-old
    for m in re.finditer(r'class="?price-old"?>\s*(?:৳|Tk\.?)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(r'class="?price-new"?>\s*(?:৳|Tk\.?)?\s*([\d,]+)', chunk))
        href, title = title_link(chunk)
        if nm and href:
            add(make_offer(site, title, num(m.group(1)), num(nm[-1].group(1)),
                           href, img_in(chunk, site["base"])))
    return offers


def discover(base, body, already):
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href in re.findall(r'<a[^>]+href="?([^"\s>]+)"?', body, re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href))
        p = urllib.parse.urlparse(url)
        if p.netloc != host or p.query or url in already:
            continue
        if any(len(seg) > 40 for seg in p.path.split("/")):
            continue  # long product/blog slug, not a category page
        if re.search(r"/product/|/products/(?!category)|checkout|account|cart|login|"
                     r"wishlist|compare|about|contact|blog|faq|policy|track|branch|terms",
                     p.path, re.I):
            continue
        for i, (bucket, pat) in enumerate(BUCKETS):
            if re.search(pat, p.path, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                score = (len(segs), max((len(x) for x in segs), default=0), len(p.path))
                if i not in cands or score < cands[i][0]:
                    cands[i] = (score, url)
    return [cands[i][1] for i in sorted(cands)]


def select_diverse(offers, segment, cap=MAX_PER_SHOP):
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
    order = (["Smartphone", "Watch", "Audio", "Accessories", "Gadget"]
             if segment == "gadget" else
             ["Beauty & Personal Care", "Home & Kitchen", "Electronics & Gadget",
              "Fashion", "Grocery & Food", "E-commerce"])
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    return out


def existing_urls():
    urls, per_file = set(), {}
    for path in sorted(glob.glob(str(HERE / "*_offers.json"))) + [str(HERE / "offers.json")]:
        if Path(path) == OUT:
            continue
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            found = {o["sourceUrl"] for o in data.get("offers", []) if o.get("sourceUrl")}
        except Exception:
            found = set()
        per_file[Path(path).name] = len(found)
        urls |= found
    return urls, per_file


def collect():
    known, per_file = existing_urls()
    report, all_offers, overlap_total = {}, [], 0
    for name, reason in ALREADY.items():
        report[name] = {"status": "skipped: " + reason, "offers_extracted": 0,
                        "segment": "gadget"}
    for tile in PLATFORM_TILES:
        report[tile["shopName"]] = {
            "status": "link-out tile only — offers not scraped (see platformTiles)",
            "offers_extracted": 0, "segment": "ecommerce",
            "affiliateStatus": tile["affiliateStatus"],
            "lawfulRoute": tile["lawfulRoute"], "robots": tile["robots"]}
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"listings": site["listings"], "offers_extracted": 0,
               "segment": site["segment"]}
        if site.get("note"):
            rep["note"] = site["note"]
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
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: bot-challenge page — not bypassed")
                time.sleep(DELAY)
                continue
            if "/lander" in final or len(body) < 1000:
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: parked/lander shell ({len(body)} bytes, final {final}) "
                    "— no shop content")
                time.sleep(DELAY)
                continue
            page_offers = parse_page(site, body)
            rep.setdefault("pages", []).append(
                {"url": url, "finalUrl": final, "bytes": len(body),
                 "offers_on_page": len(page_offers)})
            found.extend(page_offers)
            if len(visited) == 1:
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
        selected = select_diverse(fresh, site["segment"])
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
                             "(JS-rendered, single price, or unverified discount field)")
        else:
            rep["status"] = "blocked/unreachable on listing pages — skipped, not bypassed"
        report[shop] = rep
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup), "overlap", len(overlap))

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("E-commerce + gadget expansion. Marketplace platforms (Daraz/"
                 "Pickaboo/Cartup/Rokomari/PriyoShop/AjkerDeal/Chaldal) are "
                 "link-out platformTiles ONLY — offers not scraped (affiliate/"
                 "terms/robots; see ecom-gadget-research.md). Offers are real "
                 "old>new pairs with photo + deep link from Othoba/Shajgoj and "
                 "gadget shops; validFrom/validTo=null = not stated on page. "
                 f"Duplicates vs existing offer files excluded ({overlap_total} "
                 "overlapping sourceUrls found and dropped)."),
        "existingUrlCounts": per_file,
        "overlapExcluded": overlap_total,
        "platformTiles": PLATFORM_TILES,
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "offers,", len(PLATFORM_TILES),
          "platform tiles, overlap excluded", overlap_total, "->", OUT)
    return data


if __name__ == "__main__":
    collect()
