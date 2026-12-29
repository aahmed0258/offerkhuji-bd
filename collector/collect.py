#!/usr/bin/env python3
"""
OfferKhuji BD — real-offer collector (free, Python stdlib only).

Fetches ~46 Bangladeshi brand websites gently:
- robots.txt checked first (and per product/feed URL) and respected;
  a site whose robots.txt disallows a path is never fetched there.
- ~1 request/second, few pages per site, honest user-agent,
  no login/captcha/bot-challenge bypass. Blocked/challenge sites are
  reported as blocked, not worked around.
- If a listing redirects to an unrelated host (e.g. an expired domain
  now pointing elsewhere), the site is skipped and reported.

Adapters:
- "html": sale/listing page -> product links -> product page, where
  title + old/new price are read from explicit markup only
  (<del>/<ins>, struck-through old price next to current price, or
  embedded JSON old/regular vs current/effective price pairs).
- "shopify_json": the store's own public collection feed
  (/collections/<handle>/products.json); only variants that are
  available AND have compare_at_price > price become offers.
  Deep link = <base>/products/<handle> from the feed.

Every offer comes from a page/feed this script actually fetched;
sourceUrl is the exact product-page URL (deep link). Validity dates
are recorded only if a site states them — otherwise null, never
invented. Prices with no verifiable old price are not offers.

Run:  python3 collect.py
Later: schedule free with GitHub Actions cron (see PLAN.md).
"""
import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 OfferKhujiBD-collector/0.2")
DHAKA = timezone(timedelta(hours=6))
OUT = Path(__file__).with_name("offers.json")
DELAY_SECONDS = 1.0          # gentle rate
MAX_PRODUCTS_PER_SITE = 8    # few requests per site

# Websites verified in ../shop-list.csv (Bata/Apex/Rise domains verified
# via web search 2026-12-28: batabd.com, apex4u.com, rise-brand.com).
# Listing URLs are the sites' own sale/collection pages, found in their
# navigation, homepage links, or published sitemap (Sailor).
SITES = [
    # --- Iqbal-named top brands ---
    {"brand": "Aarong", "base": "https://www.aarong.com/",
     "listings": ["https://www.aarong.com/"]},
    {"brand": "Bata", "base": "https://www.batabd.com/", "adapter": "shopify_json",
     "listings": ["https://www.batabd.com/collections/discounted-products/products.json?limit=24"]},
    {"brand": "Apex", "base": "https://www.apex4u.com",
     "listings": ["https://apex4u.com/category/men"]},
    {"brand": "Infinity", "shopName": "Infinity Mega Mall",
     "base": "https://www.infinitymegamall.com/",
     "listings": ["https://www.infinitymegamall.com/category/sale-2"]},
    {"brand": "Rise", "base": "https://www.rise-brand.com/", "adapter": "shopify_json",
     "listings": ["https://rise-brand.com/collections/sale/products.json?limit=24"]},
    # --- previously attempted ---
    {"brand": "Yellow", "base": "https://www.yellowclothing.net/", "adapter": "shopify_json",
     "listings": ["https://www.yellowclothing.net/collections/50-off/products.json?limit=24"]},
    {"brand": "Sailor", "base": "https://www.sailor.clothing/",
     "listings": ["https://sailor.clothing/category/50-sale-ljgsa"]},
    {"brand": "Ecstasy", "base": "https://ecstasybd.com",
     "listings": ["https://ecstasybd.com?page=sale"]},
    {"brand": "Le Reve", "base": "https://www.lerevecraze.com/",
     "listings": ["https://www.lerevecraze.com/product-category/sale/"]},
    # --- more CSV brands with verified websites ---
    {"brand": "Richman", "base": "https://richmanbd.com/",
     "listings": ["https://richmanbd.com/product-category/sale/"]},
    {"brand": "Cats Eye", "base": "https://www.catseye.com.bd/",
     "listings": ["https://catseye.com.bd/"]},  # robots disallows /catalog/ product paths
    {"brand": "Twelve", "shopName": "Twelve Clothing", "base": "https://twelvebd.com/",
     "adapter": "shopify_json",
     "listings": ["https://twelvebd.com/collections/super-sale-40-off/products.json?limit=24"]},
    {"brand": "Easy Fashion", "base": "https://easyfashion.com.bd/",
     "listings": ["https://easyfashion.com.bd/shop/"]},
    {"brand": "Anjan's", "base": "https://www.anjans.com/",
     "adapter": "listing_cards",
     "listings": ["https://www.anjans.com/index.php?route=product/special"]},
    {"brand": "Kay Kraft", "base": "https://www.kaykraft.com/",
     "listings": ["https://www.kaykraft.com/product-category/sale/"]},
    {"brand": "Dorjibari", "base": "http://www.dorjibaribd.com/",
     "listings": ["http://www.dorjibaribd.com/"]},
    {"brand": "Bishwo Rang", "base": "http://bishworang.com",
     "listings": ["http://bishworang.com"]},  # host-mismatch guard skips if redirected away
    {"brand": "Texmart", "base": "http://www.texmartfashion.com/",
     "listings": ["http://www.texmartfashion.com/"]},
    {"brand": "Trendz", "base": "https://trendzbd.com/",
     "listings": ["https://trendzbd.com/shop?category=panjabi"]},
    {"brand": "Deshal", "base": "https://deshal.net/",
     "listings": ["https://deshal.net/collections/women"]},
    {"brand": "Gentle Park", "base": "https://gentlepark.com",
     "listings": ["https://gentlepark.com/products"]},
    {"brand": "Klubhaus", "base": "https://klubhaus.com.bd", "adapter": "shopify_json",
     "listings": ["https://klubhaus.com.bd/collections/annual-sale/products.json?limit=24"]},
    {"brand": "Aranya", "base": "https://www.aranya.com.bd/",
     "listings": ["https://www.aranya.com.bd/"]},
    {"brand": "Sadakalo", "base": "http://sadakalo.net",
     "listings": ["http://sadakalo.net"]},
    # --- batch 2 (2026-12-28): remaining CSV brands + discovered popular
    # brands. Domains verified from brands' own posts/search:
    # fabrilife.com, blucheez.fashion, adjectivebd.com, noirbd.com,
    # saralifestyle.com, rang-bd.com, lubnanbd.com, ilyn.global,
    # jatrabangladesh.com, sogo.com.bd, peplos.shop. ---
    {"brand": "Fabrilife", "base": "https://fabrilife.com/",
     "listings": ["https://fabrilife.com/shop/men"]},
    {"brand": "Blucheez", "base": "https://blucheez.fashion/", "adapter": "shopify_json",
     "listings": ["https://blucheez.fashion/collections/sale/products.json?limit=24"]},
    {"brand": "Adjective", "base": "https://adjectivebd.com/",
     "listings": ["https://adjectivebd.com/shop/"]},
    {"brand": "Noir", "base": "https://noirbd.com/",
     "listings": ["https://noirbd.com/kurta"]},
    {"brand": "SaRa Lifestyle", "base": "https://saralifestyle.com/",
     "adapter": "sara_feed",
     "listings": ["https://saralifestyle.com/api/feeds/catalog"]},
    {"brand": "Rang", "base": "https://www.rang-bd.com/",
     "listings": ["https://www.rang-bd.com/collections"]},
    {"brand": "Lubnan", "base": "https://lubnanbd.com/",
     "listings": ["https://lubnanbd.com/product-category/flat-50-sale/"]},
    {"brand": "ILLIYEEN", "base": "https://www.ilyn.global/",
     "listings": ["https://www.ilyn.global/"]},
    {"brand": "Jatra", "base": "https://www.jatrabangladesh.com/",
     "listings": ["https://www.jatrabangladesh.com/"]},
    {"brand": "SOGO", "base": "https://sogo.com.bd/",
     "listings": ["https://sogo.com.bd/shop?category=winter"]},
    {"brand": "Nogordola", "base": "http://www.nogordolabd.com/",
     "listings": ["http://www.nogordolabd.com/"]},
    {"brand": "NogorPolli", "base": "https://www.nogorpolli.com/",
     "listings": ["https://www.nogorpolli.com/shop/"]},
    {"brand": "Grameen Uniqlo", "base": "https://www.grameenuniqlo.com/",
     "listings": ["https://www.grameenuniqlo.com/"]},
    {"brand": "Menz Klub", "base": "https://www.menzklub.com/",
     "listings": ["https://www.menzklub.com/"]},
    {"brand": "Mens World", "base": "https://mensworld.com.bd/",
     "listings": ["https://mensworld.com.bd/shop"]},
    {"brand": "Westecs", "base": "http://westecs.com/",
     "listings": ["http://westecs.com/"]},
    {"brand": "Smartex", "base": "https://smartex-bd.com/",
     "listings": ["https://smartex-bd.com/product-category/men-wear/"]},
    {"brand": "Fit Elegance", "base": "https://fitelegance.com/",
     "listings": ["https://fitelegance.com/category/men-collection/shirt/"]},
    {"brand": "Lavender", "base": "https://www.lavenderbd.com/",
     "listings": ["https://www.lavenderbd.com/"]},
    {"brand": "Nabila", "base": "http://www.nabila.com.bd/",
     "listings": ["http://www.nabila.com.bd/"]},
    {"brand": "Peplos", "base": "https://peplos.shop/",
     "listings": ["https://peplos.shop/product-category/men/"]},
    {"brand": "Artisan Outfitters", "base": "https://theartisanclothing.com/",
     "listings": ["https://theartisanclothing.com/"]},
    # --- batch 3 (2026-12-28): missing popular shops (missing-shops.csv).
    # Shoes/watch/clothing with verified websites + stated sale prices.
    # Skipped (no verifiable discount): Bay, Orion, Raw Nation,
    # Plus Point, Top Ten Mart, HOOR, Manfare, Fascino, Tangail Saree
    # Kutir, ILLIYEEN, Rang, Yellow/Rise (0 compare-at in feeds). ---
    {"brand": "Step", "shopName": "Step Footwear",
     "base": "https://stepfootwear.com/", "adapter": "listing_cards",
     "defaultCategory": "Shoes",
     "listings": ["https://stepfootwear.com/special/discounts"]},
    {"brand": "Lotto", "shopName": "Lotto BD",
     "base": "https://www.lottobd.com/", "adapter": "shopify_json",
     "defaultCategory": "Shoes",
     "listings": ["https://www.lottobd.com/collections/hot-deals/products.json?limit=24"]},
    {"brand": "Vibrant", "base": "https://www.vibrantbd.com/",
     "adapter": "shopify_json", "defaultCategory": "Shoes",
     "listings": ["https://www.vibrantbd.com/collections/flash-deal/products.json?limit=24"]},
    {"brand": "Valor", "base": "https://valor.com.bd/",
     "adapter": "shopify_json", "defaultCategory": "Panjabi",
     "listings": ["https://valor.com.bd/collections/clearance-sale/products.json?limit=24"]},
    {"brand": "Freeland", "base": "https://www.freeland.com.bd/",
     "adapter": "listing_cards",
     "listings": ["https://www.freeland.com.bd/offers/man"]},
    {"brand": "Watch Shop BD", "base": "https://watchshopbd.com/",
     "adapter": "listing_cards", "defaultCategory": "Watch",
     "listings": ["https://watchshopbd.com/"]},
    {"brand": "Watch Zone BD", "base": "https://watchzonebd.com/",
     "adapter": "listing_cards", "defaultCategory": "Watch",
     "listings": ["https://watchzonebd.com/sale"]},
    {"brand": "Watches World", "shopName": "Watches World BD",
     "base": "https://watchesworldbd.com/", "adapter": "listing_cards",
     "defaultCategory": "Watch",
     "listings": ["https://watchesworldbd.com/sale/"]},
    {"brand": "Time Access", "base": "https://timeaccess-store.com/",
     "adapter": "shopify_json", "defaultCategory": "Watch",
     "listings": ["https://timeaccess-store.com/collections/on-sale-now/products.json?limit=24"]},
]

PRODUCT_LINK = re.compile(
    r"(/product/|/products/|/product-detail/|/product-details/|/details/|"
    r"page=product-details|route=product/product|/shop/product/)", re.I)
PRICE_RE = re.compile(
    r"(?:৳|Tk\.?|TK\.?|BDT)\s*([\d,]+(?:\.\d{1,2})?)", re.I)
BARE_NUM_RE = re.compile(r"([\d,]+(?:\.\d{1,2})?)")


def now_dhaka():
    return datetime.now(DHAKA)


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/json",
        "Accept-Language": "en,bn;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read(2_500_000)
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.geturl(), raw.decode(charset, errors="replace")


def host_key(url):
    host = urllib.parse.urlparse(url).hostname or ""
    return host[4:] if host.startswith("www.") else host


class Robots:
    """One robots.txt fetch per site; allows() checked per URL.

    Implements longest-match Allow/Disallow semantics (the stdlib
    RobotFileParser uses first-match, which would let a leading
    "Allow: /" override a later "Disallow: /catalog/")."""

    def __init__(self, base):
        self.groups = []  # [( [agent, ...], [(allow_bool, path), ...] )]
        self.note = "no rules found"
        robots_url = urllib.parse.urljoin(base, "/robots.txt")
        try:
            _, text = fetch(robots_url)
        except Exception as exc:
            self.note = f"robots.txt unreadable ({type(exc).__name__})"
            return
        # Some JS sites return an HTML shell for /robots.txt; if it does
        # not look like robots rules, treat as "no rules published".
        if "user-agent" not in text.lower():
            return
        agents, rules = [], []
        for raw in text.splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, value = [part.strip() for part in line.split(":", 1)]
            key = key.lower()
            if key == "user-agent":
                if rules:
                    self.groups.append((agents, rules))
                    agents, rules = [], []
                agents.append(value.lower())
            elif key in ("allow", "disallow") and agents and value:
                rules.append((key == "allow", value))
        if agents:
            self.groups.append((agents, rules))
        self.note = "rules read"

    def allows(self, url):
        if not self.groups:
            return None  # no published rules; proceed gently
        parsed = urllib.parse.urlparse(url)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        # Specific agent group beats "*"; our token is in the UA.
        applicable = None
        for agents, rules in self.groups:
            if any(a != "*" and a in UA.lower() for a in agents):
                applicable = rules
                break
            if "*" in agents and applicable is None:
                applicable = rules
        if not applicable:
            return True
        best_len, best_allow = -1, True
        for allow, pattern in applicable:
            regex = "^" + re.escape(pattern).replace(r"\*", ".*")
            if pattern.endswith("$"):
                regex = regex[:-2] + "$"
            if re.match(regex, path) and len(pattern) > best_len:
                best_len, best_allow = len(pattern), allow
        return best_allow


def strip_tags(markup):
    markup = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", markup)
    markup = re.sub(r"(?s)<!--.*?-->", " ", markup)
    text = re.sub(r"(?s)<[^>]+>", " ", markup)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def find_product_links(page_html, page_url):
    links, seen = [], set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href)).split("#")[0]
        if not PRODUCT_LINK.search(url) or url in seen:
            continue
        if "/product-category/" in url or "cdn" in url:
            continue
        if re.search(r"\.(jpg|jpeg|png|webp|css|js)(\?|$)", url, re.I):
            continue
        if "add-to-cart" in url:
            continue
        if re.search(r"/products?/(account|orders|checkout|cart)", url, re.I):
            continue
        seen.add(url)
        links.append(url)
    return links


def clean_title(title, brand):
    title = re.sub(r"\s+", " ", html.unescape(title or "")).strip()
    title = re.split(r"\s*[|–—-]\s*(?=" + re.escape(brand) +
                     r"|Ecstasy BD|Le Reve|Yellow|Sailor|Aarong|Bata|Apex|"
                     r"Infinity|RISE|Richman|Cats Eye|Twelve|Kay Kraft|"
                     r"Trendz|Deshal|Gentle Park|Klubhaus)", title,
                     flags=re.I)[0].strip()
    letters = [c for c in title if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
        title = title.title().replace("'S ", "'s ").replace("'S-", "'s-")
    return title[:140]


def extract_title(page_html):
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', page_html, re.I)
    if m:
        return m.group(1)
    m = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", page_html)
    if m:
        return strip_tags(m.group(1))
    m = re.search(r"(?is)<title>(.*?)</title>", page_html)
    return strip_tags(m.group(1)) if m else ""


def amounts(text, bare=False):
    pattern = BARE_NUM_RE if bare else PRICE_RE
    out = []
    for raw in pattern.findall(text):
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            continue
        if 50 <= value <= 500000:
            out.append(value)
    return out


def extract_prices(page_html):
    """Return (old, new) or (None, None). Only from explicit markup.

    Visible struck-through prices are trusted first; embedded JSON
    pairs are a fallback (they can belong to related products)."""
    # 1) WooCommerce / generic <del>old</del> ... <ins>new</ins>
    for block in re.findall(r"(?is)<del(?:\s[^>]*)?>(.*?)</del>(.{0,400}?)<ins(?:\s[^>]*)?>(.*?)</ins>", page_html):
        old = amounts(strip_tags(block[0]), bare=True)
        new = amounts(strip_tags(block[2]), bare=True)
        if old and new and old[0] > new[0]:
            return old[0], new[0]
    # 2) Struck-through old price next to current price in visible text,
    #    e.g. Ecstasy "TK. 935 <del>TK. 1870</del>", Sailor
    #    "৳ 325 <del>650</del>", Infinity "৳1,074 <del>৳1,790</del>".
    #    (Tag pattern must not match <span>.)
    for match in re.finditer(r"(?is)<(?:del|s)(?:\s[^>]*)?>(.*?)</(?:del|s)>", page_html):
        old = amounts(strip_tags(match.group(1)), bare=True)
        if not old:
            continue
        # Only trust a price immediately adjacent to the struck-through
        # old price — amounts elsewhere may be banners/thresholds.
        before = amounts(strip_tags(page_html[max(0, match.start() - 300):match.start()]))
        after = amounts(strip_tags(page_html[match.end():match.end() + 300]))
        for value in list(reversed(before)) + after:
            if value < old[0] and value > old[0] * 0.2:
                return old[0], value
    # 3) Embedded JSON pairs (Next.js etc., possibly escaped quotes):
    #    "OldPrice":4990,"Price":4242  (Apex)
    #    "regular_price":"2091.00","effective_price":1464  (Gentle Park)
    for old_key, new_key in (("OldPrice", "Price"),
                             ("regular_price", "effective_price")):
        m = re.search(
            r'\\?"' + old_key + r'\\?"\s*:\s*\\?"?([\d.]+)\\?"?\s*,\s*\\?"' +
            new_key + r'\\?"\s*:\s*\\?"?([\d.]+)', page_html)
        if m:
            old, new = float(m.group(1)), float(m.group(2))
            if old > new > 0:
                return old, new
        # reversed key order
        m = re.search(
            r'\\?"' + new_key + r'\\?"\s*:\s*\\?"?([\d.]+)\\?"?\s*,\s*\\?"' +
            old_key + r'\\?"\s*:\s*\\?"?([\d.]+)', page_html)
        if m:
            new, old = float(m.group(1)), float(m.group(2))
            if old > new > 0:
                return old, new
    # 4) Explicit current/strike price elements (SOGO product pages):
    #    id="productDetailCurrentPrice" + id="productDetailStrikePrice"
    cur = re.search(r'id=["\']productDetailCurrentPrice["\'][^>]*>(.*?)</', page_html, re.I | re.S)
    strike = re.search(r'id=["\']productDetailStrikePrice["\'][^>]*>(.*?)</', page_html, re.I | re.S)
    if cur and strike:
        new_v = amounts(strip_tags(cur.group(1)), bare=True)
        old_v = amounts(strip_tags(strike.group(1)), bare=True)
        if old_v and new_v and old_v[0] > new_v[0]:
            return old_v[0], new_v[0]
    # 5) JSON-LD offer price + ListPrice priceSpecification (Fabrilife):
    #    "price":2450 ... "priceType":"https://schema.org/ListPrice","price":3300
    list_m = re.search(r'"priceType"\s*:\s*"[^"]*(?:ListPrice|StrikethroughPrice)"\s*,\s*"price"\s*:\s*([\d.]+)', page_html)
    if list_m:
        before = page_html[:list_m.start()]
        prices = re.findall(r'"price"\s*:\s*([\d.]+)', before)
        if prices:
            old_v, new_v = float(list_m.group(1)), float(prices[-1])
            if old_v > new_v > 0:
                return old_v, new_v
    # 6) A lone current price (JSON-LD/meta) is not a discount claim.
    return None, None


def guess_category(title, product_type=""):
    t = (title + " " + (product_type or "")).lower()
    rules = [
        ("Watch", ["watch", "chronograph"]),
        ("Panjabi", ["panjabi", "punjabi"]),
        ("Saree", ["saree", "sari"]),
        ("Jeans", ["jeans", "denim"]),
        ("Shoes", ["shoe", "sandal", "sneaker", "loafer", "boot", "slipper",
                   "heel", "footwear"]),
        ("Shirt", ["shirt", "polo", "t-shirt", "tee", "tops", "top"]),
        ("Dress", ["dress", "gown", "kameez", "kurti", "kurta", "tunic",
                   "anarkali", "salwar", "three piece", "two piece",
                   "sweater", "jacket", "hoodie", "hoody", "sweatshirt", "blazer",
                   "suit", "3 piece", "coaty", "coat",
                   "sweat-shirt", "ethnic", "legging", "chinos", "pant",
                   "trouser", "jogger"]),
    ]
    for category, words in rules:
        if any(w in t for w in words):
            return category
    return "Other"


def clean_image_url(raw, page_url):
    """Absolute https image URL from the shop's own site/CDN, or None."""
    if not raw:
        return None
    url = urllib.parse.urljoin(page_url, html.unescape(str(raw).strip()))
    if url.startswith("http://"):
        url = "https://" + url[7:]
    if not url.startswith("https://"):
        return None
    if re.search(r"(logo|favicon|icon|placeholder|sprite|payment|bkash|"
                 r"nagad|visa|mastercard|\.svg(\?|$))", url, re.I):
        return None
    return url


def extract_image(page_html, page_url):
    """Product photo: og:image / twitter:image / JSON-LD / img tags."""
    for pattern in (
            r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]+content=["\']([^"\']+)',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)',
            r'"image"\s*:\s*\[?\s*"(https?:[^"]+)"',
            r'"imageUrl"\s*:\s*"(https?:[^"]+)"',
            r'"featured_image"\s*:\s*\{[^}]*"src"\s*:\s*"([^"]+)"'):
        m = re.search(pattern, page_html, re.I)
        if m:
            url = clean_image_url(m.group(1).replace("\\/", "/"), page_url)
            if url:
                return url
    # <img> tags: prefer product/upload paths, data-src/srcset aware
    candidates = []
    for tag in re.findall(r"(?is)<img\b[^>]*>", page_html):
        src = None
        for attr in ("data-src", "data-lazy-src", "data-original", "src"):
            m = re.search(attr + r'=["\']([^"\']+)', tag, re.I)
            if m and not m.group(1).startswith("data:"):
                src = m.group(1)
                break
        if not src:
            m = re.search(r'(?:data-)?srcset=["\']([^"\']+)', tag, re.I)
            if m:
                parts = [p.strip().split(" ")[0] for p in m.group(1).split(",")]
                src = parts[-1] if parts else None
        url = clean_image_url(src, page_url)
        if url:
            score = 2 if re.search(r"(product|upload|cdn|media|images?/)", url, re.I) else 0
            candidates.append((score, url))
    if candidates:
        candidates.sort(key=lambda c: -c[0])
        return candidates[0][1]
    return None


def make_offer(site, title, old, new, source_url, checked, method, product_type="", image_url=None):
    pct = round((1 - new / old) * 100)
    if not (1 <= pct <= 90) or not title:
        return None
    return {
        "shopName": site.get("shopName", site["brand"]),
        "brand": site["brand"],
        "city": "Online",
        "area": "Online shop",
        "category": guess_category(title, product_type or site.get("defaultCategory", "")),
        "title": title,
        "oldPrice": int(old) if old == int(old) else old,
        "newPrice": int(new) if new == int(new) else new,
        "discountPercent": pct,
        "validFrom": None,  # site did not state dates; never invent
        "validTo": None,
        "sourceType": "Website",
        "sourceUrl": source_url,
        "imageUrl": image_url,
        "conditions": "দাম ও মেয়াদ shop-এর page-এ যাচাই করুন। +VAT প্রযোজ্য হতে পারে।",
        "lastChecked": checked.strftime("%Y-%m-%d %H:%M") + " (Asia/Dhaka)",
        "method": method,
        "isReal": True,
    }


def collect_shopify_json(site, robots, report):
    """Public collection feed; available variants with compare_at > price."""
    brand, offers = site["brand"], []
    checked = now_dhaka()
    seen = set()
    for listing in site["listings"]:
        if robots.allows(listing) is False:
            report[brand]["status"] = "skipped: robots.txt disallows feed"
            return offers
        time.sleep(DELAY_SECONDS)
        try:
            final_url, text = fetch(listing)
        except Exception as exc:
            report[brand]["status"] = f"blocked/fetch failed: {type(exc).__name__} {exc}"
            return offers
        if host_key(final_url) != host_key(site["base"]):
            report[brand]["status"] = (f"skipped: domain redirects to unrelated "
                                       f"host {host_key(final_url)}")
            return offers
        try:
            products = json.loads(text).get("products", [])
        except Exception:
            report[brand]["status"] = "feed did not return JSON (JS/blocked?)"
            return offers
        report[brand]["listing"] = listing
        report[brand]["products_in_feed"] = len(products)
        for product in products:
            if len(offers) >= MAX_PRODUCTS_PER_SITE:
                break
            title = clean_title(product.get("title", ""), brand)
            for variant in product.get("variants", []):
                if not variant.get("available"):
                    continue
                try:
                    new = float(variant["price"])
                    old = float(variant["compare_at_price"])
                except (TypeError, ValueError, KeyError):
                    continue
                if not old > new > 0:
                    continue
                key = (title, old, new)
                if key in seen:
                    break
                seen.add(key)
                deep_link = urllib.parse.urljoin(
                    site["base"], "/products/" + product["handle"])
                img = None
                images = product.get("images") or []
                if images and isinstance(images[0], dict):
                    img = images[0].get("src")
                if not img and isinstance(variant.get("featured_image"), dict):
                    img = variant["featured_image"].get("src")
                offer = make_offer(
                    site, title, old, new, deep_link, checked,
                    "collector: robots-checked Shopify public collection feed "
                    "(compare_at_price vs price, available variant)",
                    product.get("product_type", ""),
                    clean_image_url(img, site["base"]))
                if offer:
                    offers.append(offer)
                break  # one offer per product
    return offers



def extract_listing_offers(site, listing_html, listing_url, checked):
    """Fallback: discounted cards on the listing page itself.

    Used when product pages carry no server-rendered price (Trendz):
    each struck-through price is paired with the nearest preceding
    product link + its link text, all from the fetched listing."""
    offers, seen_urls = [], set()
    anchor_re = re.compile(
        r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', re.I | re.S)
    for match in re.finditer(r"(?is)<del(?:\s[^>]*)?>(.*?)</del>", listing_html):
        if len(offers) >= MAX_PRODUCTS_PER_SITE:
            break
        window_start = max(0, match.start() - 2500)
        window = listing_html[window_start:match.start()]
        candidates = []
        for anchor in anchor_re.finditer(window):
            url = urllib.parse.urljoin(
                listing_url, html.unescape(anchor.group(1))).split("#")[0]
            if PRODUCT_LINK.search(url) and "/product-category/" not in url:
                candidates.append((url, strip_tags(anchor.group(2))))
        if not candidates:
            continue
        url, title = candidates[-1]
        if url in seen_urls or not title:
            continue
        segment = listing_html[max(0, match.start() - 600):match.end() + 100]
        old, new = extract_prices(segment)
        if old is None:
            continue
        img = extract_image(window, listing_url) or extract_image(
            listing_html[match.end():match.end() + 1200], listing_url)
        offer = make_offer(
            site, clean_title(title, site["brand"]), old, new, url, checked,
            "collector: robots-checked listing card (product page price "
            "is JS-rendered; deep link from listing)", "", img)
        if offer:
            seen_urls.add(url)
            offers.append(offer)
    return offers



def _card_title(raw_text, url, brand):
    """Clean a listing-card anchor text into a product title."""
    title = PRICE_RE.sub(" ", raw_text)
    title = re.sub(r"(?i)\b(sale|add to cart|quick view|buy now|view|"
                   r"original price was|current price is|inc\.? vat|off)\b",
                   " ", title)
    title = re.sub(r"-?\s*\d{1,2}\s*%", " ", title)
    title = re.sub(r"\s+", " ", title).strip(" -|")
    slug = urllib.parse.urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
    slug = re.sub(r"\.html?$", "", slug)
    slug_title = slug.replace("-", " ").replace("_", " ").strip().title()
    if len(title) < 3 or len(slug_title.split()) > len(title.split()) + 2:
        title = slug_title
    return clean_title(title, brand)


def collect_listing_cards(site, robots, report):
    """Sale listing cards with adjacent old/new prices (no <del> needed).

    Each product anchor's card text (anchor inner + following markup up
    to the next product anchor) must state two currency amounts; the
    higher is the old price, the lower the current price. Used for
    Step, Freeland, Watch Shop BD, Watch Zone BD, Anjan's."""
    brand, offers = site["brand"], []
    checked = now_dhaka()
    for listing in site["listings"]:
        if robots.allows(listing) is False:
            report[brand]["status"] = "skipped: robots.txt disallows listing"
            return offers
        time.sleep(DELAY_SECONDS)
        try:
            final_url, page = fetch(listing)
        except Exception as exc:
            report[brand]["status"] = f"blocked/fetch failed: {type(exc).__name__} {exc}"
            return offers
        if host_key(final_url) != host_key(site["base"]):
            report[brand]["status"] = (f"skipped: domain redirects to unrelated "
                                       f"host {host_key(final_url)}")
            return offers
        report[brand]["listing"] = listing
        anchors = []
        for m in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
                             page, re.I | re.S):
            url = urllib.parse.urljoin(
                final_url, html.unescape(m.group(1))).split("#")[0]
            if not PRODUCT_LINK.search(url) or "/product-category/" in url \
                    or "add-to-cart" in url:
                continue
            if robots.allows(url) is False:
                continue
            anchors.append((m.start(), m.end(), url, m.group(2)))
        report[brand]["product_links_found"] = len({a[2] for a in anchors})
        seen_urls, seen_keys = set(), set()
        for i, (start, end, url, inner) in enumerate(anchors):
            if len(offers) >= MAX_PRODUCTS_PER_SITE:
                break
            if url in seen_urls:
                continue
            next_start = anchors[i + 1][0] if i + 1 < len(anchors) else len(page)
            segment = page[end:min(next_start, end + 2500)]
            text = strip_tags(inner) + " " + strip_tags(segment)
            values = []
            for v in amounts(text):
                if v not in values:
                    values.append(v)
            if len(values) < 2:
                continue
            old, new = max(values[:2]), min(values[:2])
            if not (0.15 <= new / old <= 0.95):
                continue
            title = _card_title(strip_tags(inner), url, brand)
            key = (title.lower(), old, new)
            if key in seen_keys or not title:
                continue
            img = extract_image(inner, final_url) or extract_image(
                page[max(0, start - 1800):end], final_url)
            offer = make_offer(
                site, title, old, new, url, checked,
                "collector: robots-checked sale listing card "
                "(adjacent old/new prices stated on card)", "", img)
            if offer:
                seen_urls.add(url)
                seen_keys.add(key)
                offers.append(offer)
    return offers


def collect_sara_feed(site, robots, report):
    """SaRa Lifestyle catalog feed (robots.txt explicitly allows it):
    Google RSS with g:price vs g:sale_price per item."""
    brand, offers = site["brand"], []
    checked = now_dhaka()
    for listing in site["listings"]:
        if robots.allows(listing) is False:
            report[brand]["status"] = "skipped: robots.txt disallows feed"
            return offers
        time.sleep(DELAY_SECONDS)
        try:
            final_url, text = fetch(listing)
        except Exception as exc:
            report[brand]["status"] = f"blocked/fetch failed: {type(exc).__name__} {exc}"
            return offers
        if host_key(final_url) != host_key(site["base"]):
            report[brand]["status"] = (f"skipped: domain redirects to unrelated "
                                       f"host {host_key(final_url)}")
            return offers
        items = re.findall(r"(?is)<item>(.*?)</item>", text)
        report[brand]["listing"] = listing
        report[brand]["products_in_feed"] = len(items)
        seen_keys = set()
        for item in items:
            if len(offers) >= MAX_PRODUCTS_PER_SITE:
                break
            def field(tag):
                m = re.search(r"(?is)<" + tag + r">\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</" + tag + r">", item)
                return html.unescape(m.group(1)).strip() if m else ""
            title = clean_title(field("g:title") or field("title"), brand)
            link = field("g:link") or field("link")
            old = amounts(field("g:price"), bare=True)
            new = amounts(field("g:sale_price"), bare=True)
            if not (title and link and old and new and old[0] > new[0] > 0):
                continue
            if robots.allows(link) is False:
                continue
            key = (title.lower(), old[0], new[0])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            offer = make_offer(
                site, title, old[0], new[0], link, checked,
                "collector: robots-allowed catalog feed "
                "(g:price vs g:sale_price)", field("g:product_type"),
                clean_image_url(field("g:image_link"), site["base"]))
            if offer:
                offers.append(offer)
    return offers


def collect_html(site, robots, report):
    brand, offers, product_urls, listing_pages = site["brand"], [], [], []
    for listing in site["listings"]:
        if robots.allows(listing) is False:
            report[brand]["status"] = "skipped: robots.txt disallows listing"
            return offers
        time.sleep(DELAY_SECONDS)
        try:
            final_url, page = fetch(listing)
        except Exception as exc:  # blocked / network / HTTP error
            report[brand]["status"] = f"blocked/fetch failed: {type(exc).__name__} {exc}"
            return offers
        if host_key(final_url) != host_key(site["base"]):
            report[brand]["status"] = (f"skipped: domain redirects to unrelated "
                                       f"host {host_key(final_url)}")
            return offers
        title = extract_title(page)
        if re.search(r"one moment|just a moment|attention required|"
                     r"verify you are human", title, re.I):
            report[brand]["status"] = "blocked: bot-challenge page (not bypassed)"
            return offers
        listing_pages.append((final_url, page))
        found = find_product_links(page, final_url)
        report[brand]["listing"] = listing
        report[brand]["product_links_found"] = len(found)
        product_urls.extend(found)

    product_urls = list(dict.fromkeys(product_urls))[:MAX_PRODUCTS_PER_SITE]
    checked = now_dhaka()
    robots_skipped = 0
    for url in product_urls:
        if robots.allows(url) is False:
            robots_skipped += 1
            continue
        time.sleep(DELAY_SECONDS)
        try:
            final_url, page = fetch(url)
        except Exception as exc:
            report[brand].setdefault("product_errors", []).append(
                f"{url}: {type(exc).__name__}")
            continue
        if host_key(final_url) != host_key(site["base"]):
            continue
        title = clean_title(extract_title(page), brand)
        old, new = extract_prices(page)
        if old is None:
            continue
        offer = make_offer(
            site, title, old, new, final_url, checked,
            "collector: robots-checked listing + product page fetch", "",
            extract_image(page, final_url))
        if offer and not any(
                o["title"] == offer["title"] and o["oldPrice"] == offer["oldPrice"]
                and o["newPrice"] == offer["newPrice"] for o in offers):
            offers.append(offer)
    if not offers and not robots_skipped:
        for listing_url, listing_html in listing_pages:
            offers.extend(extract_listing_offers(
                site, listing_html, listing_url, checked))
            if offers:
                report[brand]["method_note"] = "offers from listing cards"
                break
    if robots_skipped:
        report[brand]["product_urls_robots_disallowed"] = robots_skipped
    return offers


def collect_site(site, report):
    brand = site["brand"]
    report[brand] = {"adapter": site.get("adapter", "html")}
    time.sleep(DELAY_SECONDS)
    robots = Robots(site["base"])
    report[brand]["robots"] = robots.note
    if site.get("adapter") == "shopify_json":
        offers = collect_shopify_json(site, robots, report)
    elif site.get("adapter") == "listing_cards":
        offers = collect_listing_cards(site, robots, report)
    elif site.get("adapter") == "sara_feed":
        offers = collect_sara_feed(site, robots, report)
    else:
        offers = collect_html(site, robots, report)
    report[brand]["offers_extracted"] = len(offers)
    if offers:
        report[brand]["status"] = f"worked: {len(offers)} offers"
    elif "status" not in report[brand]:
        if report[brand].get("product_urls_robots_disallowed"):
            report[brand]["status"] = "robots.txt disallows product paths"
        elif report[brand].get("product_links_found", 0) == 0 and \
                report[brand].get("products_in_feed", 0) == 0:
            report[brand]["status"] = ("no products in fetched HTML/feed "
                                       "(JS-rendered or empty sale collection)")
        else:
            report[brand]["status"] = ("no verifiable discount "
                                       "(no old/new price pair stated)")
    return offers


def main():
    report, all_offers = {}, []
    for site in SITES:
        try:
            all_offers.extend(collect_site(site, report))
        except Exception as exc:  # never let one site kill the run
            report.setdefault(site["brand"], {})["status"] = (
                f"error: {type(exc).__name__} {exc}")
            report[site["brand"]].setdefault("offers_extracted", 0)
    payload = {
        "generatedAt": now_dhaka().isoformat(),
        "note": "Real offers fetched from brand websites; validFrom/validTo=null "
                "means the site did not state validity dates.",
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nTotal real offers: {len(all_offers)} -> {OUT}")
    # Card & MFS offers (bKash/Nagad/banks) -> card_offers.json.
    # Runs here so the existing GitHub Actions workflow refreshes both.
    try:
        from collect_cards import collect_cards
        card_payload = collect_cards()
        print(f"Total card/MFS offers: {len(card_payload['offers'])}")
    except Exception as exc:  # card run must not kill the fashion run
        print(f"Card/MFS collector failed: {type(exc).__name__} {exc}")
    # Restaurant / Resort & Hotel / Transport offers -> own JSON files.
    for mod_name, fn_name, label in [
            ("collect_restaurants", "collect_restaurants", "restaurant"),
            ("collect_resorts", "collect_resorts", "resort/hotel"),
            ("collect_transport", "collect_transport", "transport"),
            ("collect_boats", "collect_boats", "boat/ship/launch/houseboat"),
            ("collect_gadgets", "collect_gadgets", "gadget"),
            ("collect_tech", "collect_tech", "tech"),
            ("collect_vehicles", "collect_vehicles", "vehicle"),
            ("collect_local", "collect_local", "local"),
            ("collect_perfume", "collect_perfume", "perfume"),
            ("collect_superstore", "collect_superstore", "superstore"),
            ("collect_gadgetshops", "collect_gadgetshops", "gadgetshops"),
            ("collect_electronics", "collect_electronics", "electronics"),
            ("collect_furniture", "collect_furniture", "furniture"),
            ("collect_more", "collect_more", "more (electronics/fashion/watch)"),
            ("collect_ecom_gadget", "collect", "e-commerce/gadget"),
            ("collect_ecom2", "collect", "e-commerce popular (ecom2)"),
            ("collect_missing100", "collect_missing100", "missing shops + sweep")]::
        try:
            mod = __import__(mod_name)
            payload = getattr(mod, fn_name)()
            print(f"Total {label} offers: {len(payload['offers'])}")
        except Exception as exc:  # segment run must not kill others
            print(f"{label} collector failed: {type(exc).__name__} {exc}")
    # Doctor/hospital directory -> doctors.json (directory, not offers;
    # merges regional doctor_*.json, refreshes lastChecked from the
    # official source pages, robots-respecting).
    try:
        from collect_doctors import collect_doctors
        doctor_payload = collect_doctors()
        print(f"Total doctors: {doctor_payload['totals']['doctors']} "
              f"doctors, {doctor_payload['totals']['hospitals']} hospitals")
    except Exception as exc:  # doctor run must not kill others
        print(f"Doctor collector failed: {type(exc).__name__} {exc}")


if __name__ == "__main__":
    main()
