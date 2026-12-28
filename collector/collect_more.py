#!/usr/bin/env python3
"""
OfferKhuji BD — "more shops" collector (free, stdlib only).

Gap-fill batch (2026-12-29): popular BD shops with websites missed so far.
  Electronics beyond Vision/Walton/Transcom/Minister/Jamuna: Electra + Fair
  (previously verified 0-tiles, deferred in electronics_offers.json — now
  collected), Esquire (Sharp/General), Electronics Bangladesh (Haier's
  official online partner; Hitachi/Hisense/TCL/Sharp retail), Digico,
  Dream Electronics, Miyako, Super Star (SSG), Haier BD, Energypac.
  NOTE: Singer/Samsung/RFL Best Buy/Sony Rangs/Marcel/Butterfly/Best
  Electronics are ALREADY 0-offer tiles in electronics_offers.json
  (403/JS/single-price on 2026-12-28) — not re-attempted here.
  Hitachi/Hisense/TCL/Sharp have no own priced BD shop found; they are
  sold via Transcom/Esquire/Fair/Electronics Bangladesh (see research md).
  Shoes beyond Bata/Apex/Step/Lotto/Vibrant/ChoronJugol/SSB/Kashas:
  Bay Emporium + Orion (retry; 0 in tech_offers.json), Walkar, Leatherex,
  Footloose, Crescent, Legacy Sneakers, La Mode, Pegasus.
  Fashion/watch popular missed: Pride, Raw Nation, Plus Point, Top Ten
  Mart, HOOR, Fascino, Tangail Saree Kutir, Gorur Ghash, Time Zone,
  Time Park, Fastrack BD, Casio BD.
Domains: missing-shops.csv (researched 2026-12-28) + web search 2026-12-29
(see more-research.md). Seeds = homepage only; sale/category pages are
DISCOVERED from links on the fetched homepage — no invented listing URLs.

Schema = electronics_offers.json/offers.json offer fields PLUS segment
(electronics|fashion|watch), city, area. Top-level "shops" lists EVERY
attempted shop incl. 0-offer ones for honest "currently no discount"
tiles. Offers whose sourceUrl already exists in another collector JSON
are excluded (overlapExcluded count reported).

Gentle/lawful: robots.txt first per shop (403/unreachable robots = skip,
never bypass; 404 = no robots file), ~1 req/sec, honest UA, max 5
pages/shop, cap 8 offers/shop. Only verifiable old>new pairs with photo
+ product deep link; validFrom/validTo null (no dates parsed/stated).

Run: python3 collect_more.py  ->  more_offers.json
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
OUT = HERE / "more_offers.json"
DELAY = 1.0
MAX_PER_SHOP = 8
MAX_PAGES = 5

# segment: electronics | fashion | watch ; category derived per title/segment
SITES = [
    # --- electronics ---
    {"shopName": "Electra", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://electrabd.com/",
     "note": "Was deferred 0-tile in electronics_offers.json; Samsung/Whirlpool/Philips distributor, own Electra brand."},
    {"shopName": "Fair Electronics", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://fairelectronics.com.bd/",
     "note": "Was deferred 0-tile in electronics_offers.json; Samsung manufacturer in BD, Hisense via Fair."},
    {"shopName": "Esquire Electronics", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://esquireelectronicsltd.com/",
     "note": "Authorized sole distributor GENERAL + SHARP; also Samsung/Haier/Hitachi/Beko/Whirlpool/Panasonic retail."},
    {"shopName": "Electronics Bangladesh", "segment": "electronics", "city": "Dhaka", "area": "Mirpur ECB Chattar",
     "base": "https://electronicsbangladesh.com/",
     "note": "Haier official online partner; Samsung/LG/Sony/Hitachi/Sharp/Haier/Hisense/Gree/Midea/TCL retail."},
    {"shopName": "Digico", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.digico.com.bd/",
     "note": "~100 retail points claimed; multi-brand electronics/gadgets."},
    {"shopName": "Dream Electronics BD", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.drm.com.bd/",
     "note": "Authorized seller Haier/TCL/Hisense/Gree/Xiaomi etc. (site claim)."},
    {"shopName": "Miyako", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://miyako.com.bd/",
     "note": "Kitchen/home appliances; search snippet said online store temporarily unavailable — attempt homepage honestly."},
    {"shopName": "Super Star (SSG)", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://ssgeshop.com/",
     "note": "Super Star Group e-shop: lighting/fans/electrical."},
    {"shopName": "Haier BD", "segment": "electronics", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.haier.com/bd/", "robots": "https://www.haier.com/robots.txt",
     "note": "Official BD brand site; priced models but sales via partners (Electronics BD/Daraz/Pickaboo)."},
    {"shopName": "Energypac Electronics", "segment": "electronics", "city": "Dhaka", "area": "Tejgaon",
     "base": "https://www.energypacelectronics.com/",
     "note": "Electrical/lighting (Legrand etc.); may be corporate, no priced shop."},
    # --- shoes (fashion segment, Shoes category) ---
    {"shopName": "Bay Emporium", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.amarbay.com/", "shoes": True,
     "note": "Retry: 0 in tech_offers.json 2026-12-28; ~22 branches claimed."},
    {"shopName": "Orion Footwear", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://orionfootwearltd.com/", "shoes": True,
     "note": "Retry: 0 in tech_offers.json 2026-12-28; ~30 outlets claimed."},
    {"shopName": "Walkar Footwear", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://walkarfootwear.com/", "shoes": True,
     "note": "PRAN-RFL footwear, ~70 outlets claimed (missing-shops.csv)."},
    {"shopName": "Leatherex", "segment": "fashion", "city": "Dhaka", "area": "Khilgaon",
     "base": "https://www.leatherex-fashion.com/", "shoes": True,
     "note": "Leather shoes/bags; Khilgaon/Banani/Dhanmondi/Bailey Road/Banasree/Farmgate."},
    {"shopName": "Footloose BD", "segment": "fashion", "city": "Dhaka", "area": "Banani",
     "base": "https://footloosebd.com/", "shoes": True,
     "note": "Women's leather footwear; Banani + Uttara Centrepoint."},
    {"shopName": "Crescent Footwear", "segment": "fashion", "city": "Dhaka", "area": "New Elephant Road",
     "base": "https://crescentfootwear.com/", "shoes": True, "note": "Verify live catalogue."},
    {"shopName": "Legacy Sneakers", "segment": "fashion", "city": "Chattogram", "area": "Kazir Dewri",
     "base": "https://legacysneakersbd.com/", "shoes": True,
     "note": "Multi-brand sneakers, Chattogram; NOT Legacy Footwear PLC (export manufacturer)."},
    {"shopName": "La Mode", "segment": "fashion", "city": "Dhaka", "area": "Banani",
     "base": "https://www.lamodebd.com/", "shoes": True,
     "note": "Women's footwear/bags; Banani/Bailey Road/Dhanmondi."},
    {"shopName": "Pegasus Shoes", "segment": "fashion", "city": "Gazipur", "area": "Nationwide",
     "base": "https://www.pegasusshoes.com.bd/", "shoes": True,
     "note": "Manufacturer — verify retail offers exist."},
    # --- fashion popular missed ---
    {"shopName": "Pride Limited", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.pride-limited.com/", "note": "Ethnic/family chain, e-commerce site."},
    {"shopName": "Raw Nation", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.rawnation.net/", "note": "Premium casual; Jamuna/Bashundhara City/Dhanmondi."},
    {"shopName": "Plus Point", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://pluspoint.com.bd/", "note": "Menswear, 30+ outlets claimed."},
    {"shopName": "Top Ten Mart", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://toptenmartltd.com/", "note": "Family fashion; not Top Ten-1."},
    {"shopName": "HOOR", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://hoor.com.bd/", "note": "Women's ethnic, Jamuna Group."},
    {"shopName": "Fascino", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.fascinobd.com/", "note": "Womenswear; Dhanmondi/Uttara/Mirpur/Chattogram."},
    {"shopName": "Tangail Saree Kutir", "segment": "fashion", "city": "Dhaka", "area": "Nationwide",
     "base": "https://www.tskbd.com/", "note": "Saree since 1982; Bailey Road/Gulshan/Bashundhara City."},
    {"shopName": "Gorur Ghash", "segment": "fashion", "city": "Dhaka", "area": "Online",
     "base": "https://gorurghash.com/", "note": "Unisex casual online brand."},
    # --- watch popular missed ---
    {"shopName": "Time Zone", "segment": "watch", "city": "Dhaka", "area": "Nationwide",
     "base": "https://timezonebd.com/", "note": "Biggest watch chain claimed, 70+ centres."},
    {"shopName": "Time Park", "segment": "watch", "city": "Dhaka", "area": "Dhanmondi",
     "base": "https://timepark.com.bd/", "note": "Shimanto Square Dhanmondi; Shopify-like."},
    {"shopName": "Fastrack BD", "segment": "watch", "city": "Dhaka", "area": "Nationwide",
     "base": "https://fastrackbd.com/", "note": "Claims official; authorization not verified — label as shop name only."},
    {"shopName": "Casio BD (Japan Timepiece)", "segment": "watch", "city": "Dhaka", "area": "Purana Paltan",
     "base": "https://casio.com.bd/", "note": "Seller named Japan Timepiece; do not label official Casio."},
]

BUCKETS = {
    "electronics": [r"sale|offer|discount|deal|promo", r"television|/tv\b|smart-tv",
                    r"refrigerator|fridge|freezer", r"air-conditioner|split-ac|/ac\b",
                    r"washing", r"kitchen|rice-cooker|blender|oven"],
    "fashion": [r"sale|offer|discount|deal|clearance", r"/shop\b|all-product|collection",
                r"shoe|sneaker|sandal|footwear", r"panjabi|saree|kurti|dress",
                r"shirt|t-shirt|polo|jeans|pant", r"men|women|ladies"],
    "watch": [r"sale|offer|discount|deal|clearance", r"/shop\b|collection|all-product",
              r"watch", r"men|women"],
}
BRANDS = ["Electra", "Samsung", "Whirlpool", "Philips", "Sharp", "General", "Haier",
          "Hisense", "Hitachi", "TCL", "LG", "Sony", "Gree", "Midea", "Panasonic",
          "Beko", "Toshiba", "Xiaomi", "Miyako", "Novena", "Konka", "Walton",
          "Singer", "Minister", "Vision", "Danaaz", "Casio", "Fastrack", "Titan",
          "Nike", "Adidas", "Puma", "Skechers", "New Balance", "Reebok"]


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


def classify(site, title):
    t = title.lower()
    if site["segment"] == "watch":
        # strap-only products are accessories; "silicone strap watch" is a watch
        return "Accessories" if re.search(r"^\d+mm|mixed strap|leather strap for|strap\s*$", t) and not re.search(r"watch|quartz|multifunction|dial", t) else "Watch"
    if site["segment"] == "electronics":
        if re.search(r"washing machine|washer", t):
            return "Washing Machine"
        if re.search(r"remote control|\bremote\b", t):
            return "Other"
        if re.search(r"air conditioner|split ac|inverter ac|\bac\b.*(ton|\d\.?\d?t\b)|ton.*\bac\b", t):
            return "AC"
        if re.search(r"refrigerator|fridge|freezer", t):
            return "Fridge"
        if re.search(r"\btv\b|television|qled|oled|google tv|smart tv", t):
            return "TV"
        if re.search(r"rice cooker|blender|mixer|oven|microwave|kettle|cooker|"
                     r"air fryer|toaster|juicer|grinder|kitchen|purifier|"
                     r"dispenser|induction|infrared|gas stove|burner|coffee|chopper", t):
            return "Kitchen"
        return "Other"
    if site.get("shoes") or re.search(r"sneaker|shoe|sandal|loafer|slipper|footwear|boot|heel", t):
        if re.search(r"\bbag\b|wallet|belt|backpack", t) and not re.search(r"shoe|sandal|sneaker", t):
            return "Accessories"
        return "Shoes"
    if re.search(r"panjabi|kurta", t):
        return "Panjabi"
    if re.search(r"saree|sharee", t):
        return "Saree"
    if re.search(r"jeans|denim", t):
        return "Jeans"
    if re.search(r"t-?shirt|polo", t):
        return "T-Shirt"
    if re.search(r"shirt", t):
        return "Shirt"
    if re.search(r"jacket|hoodie|sweater|blazer|coat", t):
        return "Jacket"
    if re.search(r"dress|kurti|kameez|three.?piece|gown|abaya|borka|burqa", t):
        return "Dress"
    if re.search(r"pant|trouser|jogger|shorts", t):
        return "Pant"
    if re.search(r"\bbag\b|wallet|belt|watch", t):
        return "Accessories"
    return "Clothing"


def brand_of(title, shop):
    for b in BRANDS:
        if re.search(r"\b" + re.escape(b) + r"\b", title, re.I):
            return b
    return shop


def img_in(chunk, base):
    ds = re.findall(r'data-(?:src|lazy-src|original)="([^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"', chunk, re.I)
    if ds:
        return urllib.parse.urljoin(base, htmlmod.unescape(ds[-1]))
    ms = re.findall(r'src="(/_next/image\?url=([^&"]+)[^"]*)"', chunk)
    if ms:
        return urllib.parse.urljoin(base, urllib.parse.unquote(ms[-1][1]))
    srcs = [htmlmod.unescape(x) for x in re.findall(r'<img[^>]+src="([^"]+)"', chunk, re.I)
            if not x.startswith("data:") and "logo" not in x.lower()
            and "placeholder" not in x.lower() and "icon" not in x.lower()]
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
             re.findall(r"<a [^>]*href=[\"']([^\"']+)[\"'][^>]*>(.{4,400}?)</a>", chunk, re.S)]
    links = [(h, t) for h, t in links if len(t) >= 4 and not h.startswith("#") and
             t.lower() not in ("buy now", "add to cart", "quick view", "shop now",
                               "order now", "view details", "add to wish list", "add to compare")]
    links = [(h, t) for h, t in links
             if not any(x in h for x in ("index.php", "/category", "checkout", "account",
                                         "wishlist", "compare", "javascript:", "mailto:",
                                         "facebook.com", "instagram.com"))]
    alts = [clean_title(a) for a in re.findall(r'<img[^>]+alt="([^"]{8,200})"', chunk)]
    names = [clean_title(x) for x in re.findall(
        r'class="[^"]*(?:product-title|product-name|card__heading|tile-name)[^"]*"[^>]*>([^<]{4,160})<',
        chunk)]
    prod = [h for h in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"']", chunk)
            if re.search(r"/(product|item|products)/", h)]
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
    path = urllib.parse.urlparse(urllib.parse.urljoin(base, url)).path
    if "/products/" not in path and re.search(
            r"/(collections?|category|c|shop|sale|item-category|brand)/?$|/(collections?|category|c|brand)/",
            path, re.I):
        return None  # listing/brand page, not a product deep link
    # Shopify /collections/<x>/products/<slug> IS a product deep link
    if re.search(r"-price-in-(bd|bangladesh)/?$", path, re.I):
        return None  # category listing slug (e.g. /haiko-price-in-bd)
    if len(title.split()) == 1 and title.lower() in [b.lower() for b in BRANDS]:
        return None  # brand name only = listing card, not a product
    if len(set(title.lower().split())) == 1 and title.split()[0].lower() in [b.lower() for b in BRANDS]:
        return None  # e.g. "LG LG" brand listing card
    if "/products/" in path:
        slug = path.rstrip("/").split("/")[-1].lower()
        toks = [w for w in re.findall(r"[a-z0-9]+", title.lower()) if len(w) > 2]
        if toks and not any(w in slug for w in toks):
            return None  # title/link mismatch (wrong card picked up)
    if re.search(r"out of stock|stock out|sold out", title, re.I):
        return None
    pct = round((old - new) * 100 / old)
    if pct < 1 or pct > 70:
        return None
    return {
        "segment": site["segment"],
        "shopName": site["shopName"], "brand": brand_of(title, site["shopName"]),
        "city": site["city"], "area": site["area"],
        "category": classify(site, title),
        "title": title, "oldPrice": old, "newPrice": new, "discountPercent": pct,
        "validFrom": None, "validTo": None, "sourceType": "Website",
        "sourceUrl": urllib.parse.urljoin(base, htmlmod.unescape(url)).replace(" ", "%20"),
        "imageUrl": img, "conditions": None,
        "lastChecked": datetime.now(DHAKA).isoformat(), "isReal": True,
    }


def parse_page(site, base, body):
    body = body.replace("&#2547;", "৳").replace("&nbsp;", " ")
    offers, seen = [], set()

    def add(o):
        if o and o["sourceUrl"] not in seen:
            seen.add(o["sourceUrl"]); offers.append(o)

    def from_chunk(m, old, new, chunk_start=None):
        chunk = body[max(0, (chunk_start if chunk_start is not None else m.start()) - 4500):
                     (chunk_start if chunk_start is not None else m.start())]
        href, title = title_link(chunk)
        if href:
            add(make_offer(site, title, old, new, href, img_in(chunk, base), base))

    # A. WooCommerce <del>old</del> <ins>new</ins>
    for m in re.finditer(
            r'<del[^>]*>(?:(?!</del>).)*?([\d,]+(?:\.\d+)?)(?:(?!</del>).)*?</del>'
            r'\s*(?:<span class="screen-reader-text">.*?</span>\s*)?'
            r'<ins[^>]*>(?:(?!</ins>).)*?([\d,]+(?:\.\d+)?)', body, re.S | re.I):
        from_chunk(m, num(m.group(1)), num(m.group(2)))
    # B. OpenCart price-old (new before it) / price-new
    for m in re.finditer(r'class="price-old">\s*(?:৳|Tk\.?)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 4000):m.start()]
        nm = list(re.finditer(r'class="price-new">\s*(?:৳|Tk\.?)?\s*([\d,]+)', chunk))
        if nm:
            from_chunk(m, num(m.group(1)), num(nm[-1].group(1)))
    # C. *-old-price / regular-price class, new price after (or before)
    for m in re.finditer(
            r'class="[^"]*(?:old[-_ ]?price|regular[-_ ]?price|compare[-_ ]?price|was[-_ ]?price)[^"]*"[^>]*>'
            r'\s*(?:৳|Tk\.?|BDT)?\s*([\d,]{3,}(?:\.\d+)?)', body, re.I):
        after = body[m.end():m.end() + 800]
        nm = re.search(r'class="[^"]*(?:new[-_ ]?price|sale[-_ ]?price|special[-_ ]?price|'
                       r'current[-_ ]?price|product[-_ ]?price|price)[^"]*"[^>]*>'
                       r'\s*(?:৳|Tk\.?|BDT)?\s*([\d,]{3,}(?:\.\d+)?)', after, re.I)
        if not nm:
            nm2 = re.search(r'(?:৳|Tk\.?)\s*([\d,]{3,}(?:\.\d+)?)', after)
            nm = nm2
        if nm and "stock out" not in after.lower() and "out of stock" not in after.lower():
            from_chunk(m, num(m.group(1)), num(nm.group(1)))
    # D. line-through old, new before it (Next.js style)
    for m in re.finditer(r'class="[^"]*line-through[^"]*">\s*(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]+)', body):
        chunk = body[max(0, m.start() - 3500):m.start()]
        nm = list(re.finditer(r'(?:৳|Tk\.?)\s*(?:<!-- -->)?\s*([\d,]{3,})', chunk))
        if nm:
            from_chunk(m, num(m.group(1)), num(nm[-1].group(1)))
    # E. <s>old</s>/<strike>old</strike> with plain ৳ amount nearby (before or after)
    for m in re.finditer(r'<(?:s|strike)[^>]*>\s*(?:৳|Tk\.?)?\s*([\d,]{3,}(?:\.\d+)?)\s*(?:৳)?\s*</(?:s|strike)>',
                         body, re.I):
        chunk = body[max(0, m.start() - 4000):m.start()]
        after = body[m.end():m.end() + 400]
        nm = list(re.finditer(r'(?:৳|Tk\.?)\s*([\d,]{3,})', chunk)) or \
            list(re.finditer(r'(?:৳|Tk\.?)\s*([\d,]{3,})', after))
        if nm:
            from_chunk(m, num(m.group(1)), num(nm[-1].group(1)))
    # F. Shopify compare_at_price embedded JSON
    for m in re.finditer(r'"compare_at_price"\s*:\s*"?([\d,]+(?:\.\d+)?)"?', body):
        chunk = body[max(0, m.start() - 3000):m.start() + 500]
        pm = list(re.finditer(r'"price"\s*:\s*"?([\d,]+(?:\.\d+)?)"?', chunk))
        if pm:
            old, new = num(m.group(1)), num(pm[-1].group(1))
            if old and new and old > 100000:
                old, new = old / 100, new / 100
            from_chunk(m, old, new)
    # G. <del>old</del> <span>new</span>, title heading AFTER price (Electra)
    for m in re.finditer(r'<del[^>]*>\s*(?:৳|Tk\.?)?\s*([\d,]+(?:\.\d+)?)\s*</del>'
                         r'\s*<span[^>]*>\s*(?:৳|Tk\.?)?\s*([\d,]+(?:\.\d+)?)\s*</span>',
                         body, re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        hm = re.search(r'<h[23][^>]*>\s*<a href="([^"]+)"[^>]*>([^<]{4,160})</a>',
                       body[m.end():m.end() + 900])
        if hm:
            add(make_offer(site, hm.group(2), num(m.group(1)), num(m.group(2)),
                           hm.group(1), img_in(chunk, base), base))
        else:
            from_chunk(m, num(m.group(1)), num(m.group(2)))
    # H. Next.js RSC / JSON product objects: name, price, old_price, media, link
    #    (Electronics Bangladesh; image resolved from a real <img> URL in page)
    for m in re.finditer(
            r'\\?"name\\?":\\?"([^"]{8,160})\\?",\\?"price\\?":([\d.]+),'
            r'\\?"old_price\\?":([\d.]+),\\?"media\\?":\\?"([^"]+)\\?"'
            r'.{0,300}?\\?"link\\?":\\?"([^"]+)\\?"', body):
        title, new, old, media, link = [g.rstrip("\\") for g in m.groups()]
        img = None
        im = re.search(r'url=([^&"]*' + re.escape(urllib.parse.quote(media, safe="")) + r'[^&"]*)', body)
        if im:
            img = urllib.parse.unquote(im.group(1))
        else:
            im2 = re.search(r'(https?://[^" ]*' + re.escape(media) + r')', body)
            img = im2.group(1) if im2 else None
        if img and num(old) and num(new) and num(old) > num(new):
            add(make_offer(site, title, num(old), num(new), link, img, base))
    # I. Magento (Pride): displayed final price before, displayed Regular Price
    #    after. Displayed text only — data-price-amount disagreed with display.
    for m in re.finditer(r'class="old-price">.*?<span class="price"[^>]*>\s*Tk\s*([\d,]+(?:\.\d+)?)\s*</span>',
                         body, re.S | re.I):
        chunk = body[max(0, m.start() - 4500):m.start()]
        nm = list(re.finditer(r'class="price"[^>]*>\s*Tk\s*([\d,]+(?:\.\d+)?)\s*</span>', chunk))
        if nm:
            from_chunk(m, num(m.group(1)), num(nm[-1].group(1)))
    # J. Shopify themes: price-item--regular (in <s>) + price-item--sale,
    #    and Price--highlight + Price--compareAt (La Mode / Plus Point / Top Ten)
    for m in re.finditer(r'<s class="price-item[^"]*">\s*(?:Tk\.?|৳)\s*([\d,]+(?:\.\d+)?)(?:\s*BDT)?\s*</s>',
                         body, re.I):
        after = body[m.end():m.end() + 800]
        nm = re.search(r'price-item--sale[^"]*">\s*(?:Tk\.?|৳)\s*([\d,]+(?:\.\d+)?)', after)
        if nm:
            from_chunk(m, num(m.group(1)), num(nm.group(1)))
    for m in re.finditer(r'class="[^"]*Price--highlight[^"]*"[^>]*>\s*(?:Tk\.?|৳)\s*([\d,]+(?:\.\d+)?)</span>'
                         r'\s*<span class="[^"]*Price--compareAt[^"]*"[^>]*>\s*(?:Tk\.?|৳)\s*([\d,]+(?:\.\d+)?)</span>',
                         body, re.I):
        from_chunk(m, num(m.group(2)), num(m.group(1)))
    return offers


def discover(base, segment, body, already):
    host = urllib.parse.urlparse(base).netloc
    cands = {}
    for href, txt in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", body, re.S | re.I):
        url = urllib.parse.urljoin(base, htmlmod.unescape(href))
        p = urllib.parse.urlparse(url)
        if p.netloc != host or p.query or url in already:
            continue
        if re.search(r"/product/|/products/|/item/|checkout|account|cart|login|wishlist|"
                     r"compare|about|contact|blog|faq|policy|track|store-locator|dealer",
                     p.path, re.I):
            continue
        for i, pat in enumerate(BUCKETS[segment]):
            if re.search(pat, p.path, re.I):
                segs = [x for x in p.path.strip("/").split("/") if x]
                score = (len(segs), len(p.path))
                if i not in cands or score < cands[i][0]:
                    cands[i] = (score, url)
    return [cands[i][1] for i in sorted(cands)]


def select_diverse(offers, site, cap=MAX_PER_SHOP):
    kept, counts = [], {}
    for o in sorted(offers, key=lambda x: -x["discountPercent"]):
        key = (o["oldPrice"], o["newPrice"], " ".join(o["title"].lower().split()[:3]))
        if counts.get(key, 0) >= 2:
            continue
        counts[key] = counts.get(key, 0) + 1
        kept.append(o)
    if site.get("shoes") and sum(1 for o in kept if o["category"] == "Shoes") >= cap:
        kept = [o for o in kept if o["category"] == "Shoes"]
    by_cat = {}
    for o in kept:
        by_cat.setdefault(o["category"], []).append(o)
    order = ["TV", "Fridge", "AC", "Washing Machine", "Kitchen", "Shoes", "Watch",
             "Panjabi", "Saree", "Dress", "Shirt", "T-Shirt", "Jeans", "Jacket",
             "Pant", "Clothing", "Accessories", "Other"]
    out = []
    while len(out) < cap and any(by_cat.get(c) for c in order):
        for c in order:
            if by_cat.get(c) and len(out) < cap:
                out.append(by_cat[c].pop(0))
    return out


def existing_urls():
    urls = set()
    for f in HERE.glob("*.json"):
        if f.name == OUT.name:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for o in (d.get("offers") or []) if isinstance(d, dict) else []:
            if isinstance(o, dict) and o.get("sourceUrl"):
                urls.add(o["sourceUrl"])
    return urls


def collect_more():
    already = existing_urls()
    report, all_offers, shops = {}, [], []
    overlap = 0
    for site in SITES:
        shop, base = site["shopName"], site["base"]
        rep = {"segment": site["segment"], "city": site["city"], "area": site["area"],
               "url": base, "note": site["note"], "offers_extracted": 0}
        rp = urllib.robotparser.RobotFileParser()
        robots_url = site.get("robots", urllib.parse.urljoin(base, "/robots.txt"))
        try:
            _, _, robots_body = fetch(robots_url)
            if "<html" in robots_body[:500].lower():
                rep["robots"] = "no robots.txt (HTML/SPA shell returned); homepage only, no rules to read"
                rp = None
            else:
                rp.parse(robots_body.splitlines())
                rep["robots"] = "rules read"
                if "Content-Signal: search=yes" in robots_body:
                    rep["robots"] += " (Content-Signal: search=yes, ai-train=no, use=reference)"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                rep["robots"] = "no robots.txt (404); no rules to read"
                rp = None
            else:
                rep["robots"] = f"fetch failed (HTTP {e.code}); shop skipped, not bypassed"
                rep["status"] = "blocked/unreachable at robots.txt — skipped, not bypassed"
                report[shop] = rep
                shops.append({"name": shop, "segment": site["segment"], "url": base,
                              "area": site["area"], "offerCount": 0, "status": rep["status"]})
                print(shop, rep["status"]); time.sleep(DELAY); continue
        except Exception as e:
            rep["robots"] = f"fetch failed ({e}); shop skipped, not bypassed"
            rep["status"] = "blocked/unreachable at robots.txt — skipped, not bypassed"
            report[shop] = rep
            shops.append({"name": shop, "segment": site["segment"], "url": base,
                          "area": site["area"], "offerCount": 0, "status": rep["status"]})
            print(shop, rep["status"]); time.sleep(DELAY); continue
        time.sleep(DELAY)

        queue, fetched, found = [base], [], []
        while queue and len(fetched) < MAX_PAGES:
            url = queue.pop(0)
            if url in fetched:
                continue
            if rp is not None and not rp.can_fetch(UA, url):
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
        fresh = {u: o for u, o in dedup.items() if u not in already}
        rep["overlap_excluded"] = len(dedup) - len(fresh)
        overlap += rep["overlap_excluded"]
        selected = select_diverse(list(fresh.values()), site)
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
        shops.append({"name": shop, "segment": site["segment"], "url": base,
                      "area": site["area"], "offerCount": len(selected),
                      "status": rep["status"]})
        all_offers.extend(selected)
        print(shop, rep["status"], "found", len(dedup))

    data = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Gap-fill real offers from popular BD shop websites missed in earlier "
                 "segments (electronics beyond Vision/Walton/Transcom/Minister/Jamuna; "
                 "shoes beyond Bata/Apex/Step/Lotto/Vibrant/ChoronJugol/SSB/Kashas; "
                 "fashion/watch popular missed). validFrom/validTo=null means the site "
                 "did not state validity dates. shops lists EVERY attempted shop incl. "
                 "0-offer ones for honest 'currently no discount' tiles. Singer/Samsung/"
                 "RFL Best Buy/Sony Rangs/Marcel/Butterfly/Best Electronics already "
                 "0-tiles in electronics_offers.json, not re-attempted. 403/bot-challenge "
                 "skipped, never bypassed."),
        "overlapExcluded": overlap,
        "shops": shops,
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("TOTAL", len(all_offers), "offers,", len(shops), "shops, overlap excluded",
          overlap, "->", OUT)
    return data


if __name__ == "__main__":
    collect_more()
