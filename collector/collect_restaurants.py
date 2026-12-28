#!/usr/bin/env python3
"""
OfferKhuji BD — Restaurant food offers collector (free, stdlib only).

Collects real current FOOD offers (discount / BOGO / platter / buffet /
set menu) from official restaurant & hotel-restaurant websites only.
Hotel room/stay offers are excluded; a hotel page only counts when it
states a food offer (e.g. "% off dining", BOGO buffet, priced buffet).

Rules (same as collect.py / collect_cards.py): robots.txt checked
first and respected, ~1 request/second, few pages per site, honest
user-agent, no login/captcha/bot-challenge bypass, no Facebook
scraping. Blocked/JS-rendered/robots-disallowed sources are reported
as such. Every offer comes from a page actually fetched; sourceUrl is
the exact official page. Prices/dates are recorded only when the page
states them — never invented. Offers with a stated end date in the
past, and seasonal offers (Ramadan/Eid/Christmas/Valentine) with no
future end date, are dropped.

Writes restaurant_offers.json next to this file. Run standalone:
    python3 collect_restaurants.py
Exposes collect_restaurants() for the parent collector to integrate.
"""
import html
import json
import re
import time
import unicodedata
import urllib.parse
from datetime import date
from pathlib import Path

from collect import Robots, fetch, host_key, now_dhaka, strip_tags, DELAY_SECONDS
from collect_cards import og_content, validity

OUT = Path(__file__).with_name("restaurant_offers.json")
MAX_PAGES_PER_SITE = 10
MAX_OFFERS_PER_SITE = 10

# Official domains verified via web search 2026-12-28 (brand/hotel
# sites and their own pages: amari.com/dhaka, dhakaregency.com,
# hoteldmore.com, burgerkingbangladesh.com, m.dominos.com.bd,
# sultansdinebd.com, kacchibhai.com, madchef.com.bd, bdtakeout.com,
# pizzaburg.com, bfcbd.com, sixseasonshotel.com, lakeshorehotel.com.bd,
# peninsulactg.com, grandsylhet.com, grandsultanresort.com,
# grandriverviewbd.com, seagullhotelbd.com, sayemanresort.com,
# longbeachhotelbd.com, sandylandbd.com, hotel-amin.com,
# oceanparadisehotel.com, sikderresort.com, hotelgrandparkbarisal.com,
# cityinnltd.com, chillox.com). KFC BD (kfcbd.com) and Pizza Hut BD
# (pizzahutbd.com) robots.txt disallow crawling (probed 2026-12-28) —
# reported below, never fetched.
SITES = [
    # --- Dhaka: chains ---
    {"restaurant": "Burger King Bangladesh", "city": "Dhaka",
     "area": "Multiple outlets", "base": "https://www.burgerkingbangladesh.com/",
     "logoDomain": "burgerkingbangladesh.com",
     "pages": ["https://www.burgerkingbangladesh.com/"]},
    {"restaurant": "Domino's Pizza Bangladesh", "city": "Dhaka",
     "area": "Multiple outlets", "base": "https://m.dominos.com.bd/",
     "logoDomain": "dominos.com.bd",
     "pages": ["https://m.dominos.com.bd/"]},
    {"restaurant": "Sultan's Dine", "city": "Dhaka",
     "area": "Multiple branches (also Chattogram, Sylhet, Rajshahi, Khulna, Narayanganj)",
     "base": "https://sultansdinebd.com/", "logoDomain": "sultansdinebd.com",
     "pages": ["https://sultansdinebd.com/menu/"]},
    {"restaurant": "Kacchi Bhai", "city": "Dhaka",
     "area": "Multiple branches (also Cox's Bazar, Sylhet, Chattogram, Bogura)",
     "base": "https://www.kacchibhai.com/", "logoDomain": "kacchibhai.com",
     "pages": ["https://www.kacchibhai.com/offer"]},
    {"restaurant": "Madchef", "city": "Dhaka", "area": "Multiple outlets",
     "base": "https://madchef.com.bd/", "logoDomain": "madchef.com.bd",
     "pages": ["https://madchef.com.bd/"]},
    {"restaurant": "Takeout", "city": "Dhaka",
     "area": "Multiple outlets (also Chattogram)",
     "base": "http://bdtakeout.com/", "logoDomain": "bdtakeout.com",
     "pages": ["http://bdtakeout.com/"]},
    {"restaurant": "Chillox", "city": "Dhaka",
     "area": "Multiple outlets (also Chattogram, Sylhet, Rajshahi, Khulna, Cox's Bazar)",
     "base": "http://chillox.com/", "logoDomain": "chillox.com",
     "pages": ["http://chillox.com/"]},
    {"restaurant": "PizzaBurg", "city": "Dhaka",
     "area": "22 branches (also Chattogram, Rajshahi, Feni, Khulna, Barishal, Cumilla)",
     "base": "https://www.pizzaburg.com/", "logoDomain": "pizzaburg.com",
     "pages": ["https://www.pizzaburg.com/"]},
    {"restaurant": "BFC (Best Fried Chicken)", "city": "Dhaka",
     "area": "Multiple outlets", "base": "https://bfcbd.com/",
     "logoDomain": "bfcbd.com", "pages": ["https://bfcbd.com/"]},
    # --- Dhaka: hotel restaurants (food offers only) ---
    {"restaurant": "Amari Dhaka (Amaya Food Gallery)", "city": "Dhaka",
     "area": "Gulshan-2", "base": "https://www.amari.com/dhaka",
     "logoDomain": "amari.com",
     "pages": ["https://www.amari.com/dhaka/special-offers"]},
    {"restaurant": "Dhaka Regency Hotel & Resort", "city": "Dhaka",
     "area": "Airport Road, Nikunja", "base": "https://www.dhakaregency.com/",
     "logoDomain": "dhakaregency.com",
     "pages": ["https://www.dhakaregency.com/offer"]},
    {"restaurant": "Six Seasons Hotel (Sky Pool / Bunka)", "city": "Dhaka",
     "area": "Gulshan-2", "base": "https://sixseasonshotel.com/",
     "logoDomain": "sixseasonshotel.com",
     "pages": ["https://sixseasonshotel.com/"]},
    {"restaurant": "Lakeshore Hotel Gulshan", "city": "Dhaka",
     "area": "Gulshan", "base": "https://lakeshorehotel.com.bd/",
     "logoDomain": "lakeshorehotel.com.bd",
     "pages": ["https://lakeshorehotel.com.bd/"]},
    # --- Chattogram ---
    {"restaurant": "The Peninsula Chittagong (Laguna Restaurant)",
     "city": "Chattogram", "area": "GEC Circle, CDA Avenue",
     "base": "https://www.peninsulactg.com/", "logoDomain": "peninsulactg.com",
     "pages": ["https://www.peninsulactg.com/peninsula-offers"]},
    # --- Sylhet / Sreemangal ---
    {"restaurant": "Grand Sylhet Hotel & Resort (Signature Restaurant)",
     "city": "Sylhet", "area": "Airport Road, Khadimnagar",
     "base": "https://grandsylhet.com/", "logoDomain": "grandsylhet.com",
     "pages": ["https://grandsylhet.com/special-offers/",
               "https://grandsylhet.com/dining/"]},
    {"restaurant": "Grand Sultan Tea Resort & Golf", "city": "Sreemangal",
     "area": "Radhanagar", "base": "https://grandsultanresort.com/",
     "logoDomain": "grandsultanresort.com",
     "pages": ["https://grandsultanresort.com/special-offers/"]},
    # --- Rajshahi ---
    {"restaurant": "Grand River View Hotel (Karnaphuli Restaurant)",
     "city": "Rajshahi", "area": "Kazihata",
     "base": "https://www.grandriverviewbd.com/",
     "logoDomain": "grandriverviewbd.com",
     "pages": ["https://www.grandriverviewbd.com/"]},
    # --- Cox's Bazar ---
    {"restaurant": "Seagull Hotel Cox's Bazar", "city": "Cox's Bazar",
     "area": "Hotel Motel Zone, Sea Beach", "base": "https://seagullhotelbd.com/",
     "logoDomain": "seagullhotelbd.com",
     "pages": ["https://seagullhotelbd.com/"]},
    {"restaurant": "Sayeman Beach Resort (Casablanca Restaurant)",
     "city": "Cox's Bazar", "area": "Kolatoli, Marine Drive",
     "base": "https://sayemanresort.com/", "logoDomain": "sayemanresort.com",
     "pages": ["https://sayemanresort.com/special-offer-package-deal-dicount-honeymoon-couple-family-low-rate-best-rate/",
               "https://sayemanresort.com/best-cheap-local-seafood-buffet-and-ala-carte-restaurant-cox-bazar/"]},
    {"restaurant": "Long Beach Hotel Cox's Bazar", "city": "Cox's Bazar",
     "area": "Kolatoli, Hotel-Motel Zone", "base": "https://longbeachhotelbd.com/",
     "logoDomain": "longbeachhotelbd.com",
     "pages": ["https://longbeachhotelbd.com/"]},
    {"restaurant": "Sandy Land Hotel & Resort", "city": "Cox's Bazar",
     "area": "Sea Beach", "base": "https://www.sandylandbd.com/",
     "logoDomain": "sandylandbd.com",
     "pages": ["https://www.sandylandbd.com/dining-lounges"]},
    {"restaurant": "Hotel Amin International", "city": "Cox's Bazar",
     "area": "Kolatoli Dolphin Circle", "base": "https://hotel-amin.com/",
     "logoDomain": "hotel-amin.com",
     "pages": ["https://hotel-amin.com/offers"]},
    {"restaurant": "Ocean Paradise Hotel & Resort (Curry Leaf)",
     "city": "Cox's Bazar", "area": "Hotel Motel Zone, Kolatoli",
     "base": "https://www.oceanparadisehotel.com/",
     "logoDomain": "oceanparadisehotel.com",
     "pages": ["https://www.oceanparadisehotel.com/"]},
    {"restaurant": "D'More Hotels (Hotel The Cox Today)", "city": "Cox's Bazar",
     "area": "Participating D'More restaurants", "base": "https://hoteldmore.com/",
     "logoDomain": "hoteldmore.com", "pages": ["https://hoteldmore.com/"]},
    # --- Kuakata / Barishal / Khulna ---
    {"restaurant": "Sikder Resort & Villas", "city": "Kuakata",
     "area": "Opposite Eco Park", "base": "https://www.sikderresort.com/",
     "logoDomain": "sikderresort.com",
     "pages": ["https://www.sikderresort.com/restaurant/"]},
    {"restaurant": "Hotel Grand Park Barishal (Bell's Diner)", "city": "Barishal",
     "area": "Band Road", "base": "https://hotelgrandparkbarisal.com/",
     "logoDomain": "hotelgrandparkbarisal.com",
     "pages": ["https://hotelgrandparkbarisal.com/offers/",
               "https://hotelgrandparkbarisal.com/restaurants/"]},
    {"restaurant": "City Inn Ltd Khulna", "city": "Khulna",
     "area": "KDA Commercial Area, Majid Sarani", "base": "https://cityinnltd.com/",
     "logoDomain": "cityinnltd.com", "pages": ["https://cityinnltd.com/"]},
]

# Probed 2026-12-28: robots.txt disallows crawling. Never fetched.
SKIPPED_ROBOTS = [
    {"restaurant": "KFC Bangladesh", "city": "Dhaka",
     "status": "skipped: kfcbd.com robots.txt disallows crawling (probed 2026-12-28, respected)"},
    {"restaurant": "Pizza Hut Bangladesh", "city": "Dhaka",
     "status": "skipped: pizzahutbd.com robots.txt disallows crawling (probed 2026-12-28, respected)"},
]

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
BN_MONTHS = {"জানুয়ারি": 1, "ফেব্রুয়ারি": 2, "মার্চ": 3, "এপ্রিল": 4, "মে": 5,
             "জুন": 6, "জুলাই": 7, "আগস্ট": 8, "সেপ্টেম্বর": 9,
             "অক্টোবর": 10, "নভেম্বর": 11, "ডিসেম্বর": 12}
FOOD_WORD = re.compile(
    r"dining|food|f&b|buffet|restaurant|à la carte|a la carte|menu|pizza|"
    r"burger|breakfast|lunch|dinner|brunch|platter|kacchi|biryani|bbq|"
    r"barbecue|takeaway|cafe|café", re.I)
BOGO_RE = re.compile(
    r"\b(B1G[1-4]|Buy\s*1\s*Get\s*[1-4](?:\s*Free)?|Buy\s+One\s+Get\s+"
    r"(?:One|Two|Three|Four)(?:\s+Free)?|Pay\s*1\s*(?:&|and)?\s*Eat\s*[2-5]|"
    r"Dine\s*[2-5]\s*,?\s*Pay\s*1|Eat\s*[2-5]\s*,?\s*Pay\s*1)\b", re.I)
PCT_RE = re.compile(r"(\d{1,2})\s*%\s*(off|discount)?", re.I)
PRICE_RE = re.compile(r"(?:BDT|Tk\.?|৳)\s*([\d,]{2,7})(?:\s*/-)?", re.I)
SEASONAL_RE = re.compile(r"ramadan|eid|christmas|valentine|iftar|sehri|suhoor", re.I)
ROOM_RE = re.compile(
    r"\b(room|rooms|suite|stay|night|nights|rack rate|accommodation|"
    r"honeymoon|wedding|spa|gym|laundry)\b", re.I)
LINK_HINT = re.compile(r"offer|dining|restaurant|deal|promo|buffet|bbq", re.I)
LINK_EXCLUDE = re.compile(
    r"room|suite|spa|gym|wedding|honeymoon|meeting|banquet|investor|"
    r"career|wp-json|feed|login|cart|checkout|\.(pdf|jpg|jpeg|png|css|js|zip)$",
    re.I)


def normalize(text):
    """NFKC folds fancy unicode (𝐁𝟏𝐆𝟑 -> B1G3); Bangla digits -> ASCII."""
    return unicodedata.normalize("NFKC", text).translate(BN_DIGITS)


def bn_dates(text):
    found = []
    for m in re.finditer(r"(\d{1,2})\s*(?:ই|শে|রা|ঠা)?\s*(" +
                         "|".join(BN_MONTHS) + r")\s*,?\s*(\d{4})", text):
        try:
            found.append(date(int(m.group(3)), BN_MONTHS[m.group(2)],
                              int(m.group(1))))
        except ValueError:
            pass
    for m in re.finditer(r"(\d{1,2})\s*-\s*(\d{1,2})\s*(" +
                         "|".join(BN_MONTHS) + r")\s*,?\s*(\d{4})", text):
        try:
            found.append(date(int(m.group(4)), BN_MONTHS[m.group(3)],
                              int(m.group(2))))
        except ValueError:
            pass
    return found


def price_in(text):
    m = PRICE_RE.search(text)
    if not m:
        return None
    try:
        value = int(m.group(1).replace(",", ""))
    except ValueError:
        return None
    return value if 50 <= value <= 100000 else None


def window(text, start, end, before=140, after=260):
    return text[max(0, start - before):min(len(text), end + after)].strip()


def clean_title(raw, fallback):
    title = re.sub(r"\s+", " ", raw).strip(" -–—|:•")
    if len(title) < 8:
        return fallback
    return title[:130]


def make_offer(cfg, otype, title, detail, source_url, image_url, checked, price=None):
    detail = re.sub(r"\s+", " ", detail).strip()
    if len(detail) < 15:
        return None
    valid_from, valid_to = validity(detail)
    # "Seafood Festival 2026 from 25th June onwards" style start date.
    if not valid_from:
        m = re.search(r"from\s+(\d{1,2})(?:st|nd|rd|th)?\s+"
                      r"(January|February|March|April|May|June|July|August|"
                      r"September|October|November|December)\b[^.]{0,40}?"
                      r"\b(20\d{2})\b", detail, re.I)
        if not m:
            m = re.search(r"\b(20\d{2})\b[^.]{0,60}?from\s+(\d{1,2})"
                          r"(?:st|nd|rd|th)?\s+(January|February|March|April|"
                          r"May|June|July|August|September|October|November|"
                          r"December)\b", detail, re.I)
            if m:
                m = type("M", (), {"group": lambda s, i, m=m:
                                   (m.group(2), m.group(3), m.group(1))[i - 1]})()
        if m:
            months = {n: i + 1 for i, n in enumerate(
                ["january", "february", "march", "april", "may", "june",
                 "july", "august", "september", "october", "november",
                 "december"])}
            try:
                valid_from = date(int(m.group(3)),
                                  months[m.group(2).lower()],
                                  int(m.group(1))).isoformat()
            except (ValueError, KeyError):
                pass
    today = date.today().isoformat()
    if valid_to and valid_to < today:
        return None  # stated end date already passed
    past_bn = [d for d in bn_dates(detail) if d.isoformat() < today]
    if past_bn and not (valid_to and valid_to >= today):
        return None  # Bangla-dated offer already expired
    if SEASONAL_RE.search(title + " " + detail) and not (
            valid_to and valid_to >= today):
        return None  # seasonal offer, no future end date stated
    conditions = "শর্ত ও মেয়াদ official page-এ যাচাই করুন।"
    if re.search(r"selected bank card|bank cards", detail, re.I):
        conditions = "Selected bank cards only — শর্ত official page-এ যাচাই করুন।"
    elif re.search(r"member|loyalty|privilege club|onyx", detail, re.I):
        conditions = "Membership/loyalty offer — শর্ত official page-এ যাচাই করুন।"
    return {
        "restaurant": cfg["restaurant"],
        "city": cfg["city"],
        "area": cfg["area"],
        "type": otype,
        "title": clean_title(title, cfg["restaurant"] + " food offer"),
        "detail": detail[:320],
        "price": None if otype == "Discount" else
            (price if price is not None else price_in(detail)),
        "validFrom": valid_from,
        "validTo": valid_to,
        "conditions": conditions,
        "sourceUrl": source_url,
        "imageUrl": image_url,
        "logoDomain": cfg["logoDomain"],
        "lastChecked": checked,
        "isReal": True,
    }


def extract_offers(cfg, page_html, page_url, checked):
    """Offer statements actually stated in the fetched page text."""
    text = normalize(strip_tags(page_html))
    image = og_content(page_html, "image")
    offers, seen = [], set()

    def add(otype, title, detail, price=None):
        offer = make_offer(cfg, otype, title, detail, page_url, image,
                           checked, price)
        if not offer:
            return
        key = (otype, offer["price"],
               re.sub(r"\W+", "", offer["detail"].lower())[:70])
        if key not in seen:
            seen.add(key)
            offers.append(offer)

    # 1) BOGO / Pay-1-Eat-N statements near food wording.
    for m in BOGO_RE.finditer(text):
        detail = window(text, m.start(), m.end())
        if not FOOD_WORD.search(detail):
            continue
        if ROOM_RE.search(detail) and not re.search(
                r"buffet|dining|food|restaurant", detail, re.I):
            continue
        caps = re.search(r"([A-Z][A-Z &']{6,60}(?:BUFFET|FEAST|FESTIVAL|"
                         r"LUNCH|DINNER|BRUNCH))", detail)
        prefix = caps.group(1).title() if caps else (
            "Weekend Buffet" if re.search(r"weekend buffet", detail, re.I)
            else "Buffet" if "buffet" in detail.lower() else "")
        title = (prefix + " — " if prefix else "") + \
            re.sub(r"\s+", " ", m.group(1)).title()
        # B1G3 & B1G1 tiers in one statement = one offer.
        tier_key = re.sub(r"b1g\d|buy 1 get \d", "", detail.lower())
        tier_key = re.sub(r"\W+", "", tier_key)[:80]
        if tier_key in seen:
            continue
        seen.add(tier_key)
        add("BOGO", title, detail)

    # 2) % off/discount where the food wording follows the % (so room
    #    discounts like "20% OFF the rack rate. Buffet breakfast
    #    included" are excluded, "20% F&B discount" is kept).
    for m in PCT_RE.finditer(text):
        segment = text[m.start():m.start() + 60]
        if not re.search(r"off|discount", segment, re.I):
            continue
        food = FOOD_WORD.search(segment)
        if not food or ROOM_RE.search(segment[:food.start()]):
            continue
        if re.search(r"breakfast included|buffet breakfast included",
                     segment, re.I):
            continue  # room package, not a food discount
        detail = window(text, m.start(), m.end(), before=90, after=200)
        add("Discount",
            f"{m.group(1)}% Off — {food.group(0).title()}",
            detail)

    # 3) Priced buffet statements (not complimentary-with-room).
    for m in re.finditer(r"buffet", text, re.I):
        detail = window(text, m.start(), m.end(), before=120, after=220)
        if price_in(text[m.start():m.start() + 140]) is None:
            continue
        if re.search(r"complimentary|included with|free with", detail, re.I) \
                and not BOGO_RE.search(detail):
            continue
        if ROOM_RE.search(detail) and not re.search(
                r"per person|all[- ]inclusive|net", detail, re.I):
            continue
        if BOGO_RE.search(detail):
            continue  # already captured as BOGO above
        before_words = re.findall(r"[A-Z][A-Za-z]+",
                                  text[max(0, m.start() - 40):m.start()])
        title = " ".join(before_words[-2:] + ["Buffet"]) \
            if before_words else "Buffet Offer"
        add("Buffet", title, detail,
            price_in(text[m.start():m.start() + 160]))

    # 4) Priced platter / set menu / combo statements.
    for m in re.finditer(r"(platter|set menu|combo(?: meal)?)", text, re.I):
        detail = window(text, m.start(), m.end(), before=90, after=200)
        if price_in(detail) is None:
            continue
        name = re.search(r"([A-Z][A-Za-z' ]{2,40}?(?:Platter|Set Menu-\d+|"
                         r"Set Menu|Combo))", detail)
        add("Platter", name.group(1).strip() if name
            else m.group(1).title(), detail,
            price_in(text[m.start():m.start() + 200]))

    # 5) "Name | BDT 495/- (All inclusive) ..." priced set items
    #    (Seagull BBQ Blast style) on an offers page.
    if re.search(r"offer|bbq|blast|deal", page_url, re.I):
        for m in re.finditer(
                r"\|\s*BDT\s*([\d,]+)/-\s*\(All [Ii]nclusive\)", text):
            before = text[max(0, m.start() - 60):m.start()]
            words = re.findall(r"[A-Z][A-Za-z]+", before)
            name = " ".join(words[-3:]) if words else "BBQ Set"
            add("Platter", name,
                name + " " + text[m.start():m.end() + 120].strip(),
                int(m.group(1).replace(",", "")))

    # 6) Heading that itself is a buffet offer with a stated validity
    #    (Dhaka Regency "weekend buffet offer / Valid until ...").
    for head in re.findall(r"(?is)<h[1-4][^>]*>(.*?)</h[1-4]>", page_html):
        heading = normalize(strip_tags(head))
        if re.search(r"buffet", heading, re.I) and \
                re.search(r"offer", heading, re.I):
            detail = heading + ". " + text[:600]
            if validity(detail)[1]:
                add("Buffet", heading.title(), detail)
    slug = urllib.parse.urlparse(page_url).path.rstrip("/").split("/")[-1]
    if "buffet" in slug and "offer" in slug and validity(text)[1]:
        add("Buffet", slug.replace("-", " ").title(),
            slug.replace("-", " ") + ". " +
            text[max(0, text.lower().find("valid") - 60):
                 text.lower().find("valid") + 120])
    return offers


def find_offer_links(page_html, page_url, base_host, base_path="/"):
    links, seen = [], set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href)).split("#")[0]
        if url in seen or host_key(url) != base_host:
            continue
        if not LINK_HINT.search(url) or LINK_EXCLUDE.search(url):
            continue
        if base_path not in ("", "/") and \
                not urllib.parse.urlparse(url).path.startswith(base_path):
            continue  # e.g. amari.com/dhaka must not wander to /bangkok
        seen.add(url)
        links.append(url)
    return links


def collect_site(cfg, report):
    name = cfg["restaurant"]
    rep = report[name] = {"city": cfg["city"], "base": cfg["base"]}
    checked = now_dhaka().strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
    time.sleep(DELAY_SECONDS)
    robots = Robots(cfg["base"])
    rep["robots"] = robots.note
    offers, seen_keys = [], set()
    queue = list(cfg["pages"])
    visited = set()
    fetched = 0
    while queue and fetched < MAX_PAGES_PER_SITE:
        url = queue.pop(0)
        if url.rstrip("/") in visited:
            continue
        visited.add(url.rstrip("/"))
        if robots.allows(url) is False:
            rep.setdefault("robots_disallowed", []).append(url)
            continue
        time.sleep(DELAY_SECONDS)
        try:
            final_url, page = fetch(url)
        except Exception as exc:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: {type(exc).__name__} {exc}"[:160])
            continue
        fetched += 1
        if host_key(final_url) != host_key(cfg["base"]):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: redirected to unrelated host {host_key(final_url)}")
            continue
        text = strip_tags(page)
        if re.search(r"suspendedpage|account suspended", final_url + text, re.I):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: site suspended page")
            continue
        if len(text) < 200:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: little/no text in fetched HTML (JS-rendered?)")
            continue
        for offer in extract_offers(cfg, page, final_url, checked):
            pct = re.match(r"(\d+)%", offer["title"])
            if offer["type"] == "BOGO":
                # B1G3 & B1G1 tiers of one statement = one offer.
                key = ("BOGO", offer["price"], offer["sourceUrl"],
                       offer["title"].split("—")[0].strip().lower())
            else:
                key = (offer["type"],
                       pct.group(1) if pct else offer["price"],
                       "" if pct else
                       re.sub(r"\W+", "", offer["title"].lower()))
            if key not in seen_keys and len(offers) < MAX_OFFERS_PER_SITE:
                seen_keys.add(key)
                offers.append(offer)
        base_path = urllib.parse.urlparse(cfg["base"]).path
        discovered = [link for link in
                      find_offer_links(page, final_url,
                                       host_key(cfg["base"]), base_path)
                      if link not in queue and
                      link.rstrip("/") not in visited and
                      link.rstrip("/") != final_url.rstrip("/")][:6]
        # Offer/restaurant/dining detail pages first (order preserved),
        # ahead of already-queued generic pages.
        front = [l for l in discovered
                 if re.search(r"offer|restaurant|dining|bbq|blast|deal|promo", l, re.I)]
        back = [l for l in discovered if l not in front]
        queue = front + queue + back
    rep["pages_fetched"] = fetched
    rep["offers_extracted"] = len(offers)
    if offers:
        rep["status"] = f"worked: {len(offers)} offers"
    elif rep.get("robots_disallowed") and not fetched:
        rep["status"] = "robots.txt disallows offer paths (respected)"
    elif rep.get("fetch_errors") and not fetched:
        rep["status"] = "blocked/fetch failed or JS-rendered: " + \
            rep["fetch_errors"][0]
    elif rep.get("fetch_errors"):
        rep["status"] = ("no current food offers stated in fetched "
                         "official pages (some pages failed: " +
                         rep["fetch_errors"][0] + ")")
    else:
        rep["status"] = "no current food offers stated in fetched official pages"
    return offers


def collect_restaurants():
    report, all_offers = {}, []
    for cfg in SITES:
        try:
            all_offers.extend(collect_site(cfg, report))
        except Exception as exc:  # never let one site kill the run
            report.setdefault(cfg["restaurant"], {})["status"] = \
                f"error: {type(exc).__name__} {exc}"
            report[cfg["restaurant"]].setdefault("offers_extracted", 0)
    for skipped in SKIPPED_ROBOTS:
        report[skipped["restaurant"]] = {
            "city": skipped["city"], "offers_extracted": 0,
            "status": skipped["status"]}
    payload = {
        "generatedAt": now_dhaka().isoformat(),
        "note": "Real restaurant FOOD offers fetched from official "
                "restaurant/hotel websites; hotel room offers excluded. "
                "price/validFrom/validTo=null means the page did not "
                "state them. Facebook-only places are listed in "
                "../restaurant-list.csv as manual/permission candidates.",
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


def main():
    payload = collect_restaurants()
    print(json.dumps(payload["siteReport"], ensure_ascii=False, indent=2))
    print(f"\nTotal restaurant offers: {len(payload['offers'])} -> {OUT}")


if __name__ == "__main__":
    main()
