#!/usr/bin/env python3
"""
OfferKhuji BD — Transport Offers collector (free, Python stdlib only).

Collects real current transport offers from official provider pages
only: airlines (Biman, US-Bangla, Novoair, Air Astra), bus (Shohoz,
Green Line, Hanif, Ena, bdtickets), train (Bangladesh Railway),
ship/launch (Karnafuly Cruise Line / Karnafuly Express, Baro Awlia,
Bay One, BIWTC), ride (Pathao, Uber BD) and OTAs (ShareTrip,
GoZayaan, Trip.com). Flight Expert shut down in Aug 2025 (reported
in search results 2026-12-28) — reported, not collected.

Rules (same as collect.py / collect_cards.py): robots.txt checked
first and respected, ~1 request/second, few pages per provider,
honest user-agent, no login/captcha/bot-challenge bypass, no
Facebook scraping. Blocked/JS-rendered sources are reported as
such. Every offer comes from a page actually fetched; sourceUrl is
the exact official offer/listing page. Fares, discount percents and
validity dates are recorded only if the page states them — never
invented. Offers whose stated end date has passed are dropped.
Link-out only: clicking an offer goes to the provider's own page.

Writes transport_offers.json next to this file. Run standalone:
    python3 collect_transport.py
Exposes collect_transport() for parent integration into collect.py.
"""
import html
import json
import re
import time
import urllib.parse
from datetime import date
from pathlib import Path

from collect import Robots, fetch, host_key, now_dhaka, strip_tags, DELAY_SECONDS

OUT = Path(__file__).with_name("transport_offers.json")
MAX_DETAIL_PAGES = 8
MAX_OFFERS_PER_PROVIDER = 10

# Official domains/seed URLs verified via web search 2026-12-28:
# biman-airlines.com/travel-updates (7% BGFLY365 notice listed),
# usbair.com, flynovoair.com/offers/web_offer, airastra.com/
# offers-and-deals, shohoz.com, greenlinebd.com,
# hanifenterprisebd.com, enatransport.net, bdtickets.com,
# railway.gov.bd, karnafulycruiseline.com, karnafulyexpress.com.bd,
# baroawlia.com.bd, bayone.com.bd/details.html, biwtc.gov.bd,
# pathao.com/blog/pathao-fest-2026/, uber.com/bd/en/uber-one/,
# sharetrip.net/promotions/*, gozayaan.com/campaign/*, trip.com.
PROVIDERS = [
    # --- Flight ---
    {"provider": "Biman Bangladesh Airlines", "type": "Flight",
     "base": "https://www.biman-airlines.com/",
     "logoDomain": "biman-airlines.com",
     "listings": ["https://www.biman-airlines.com/travel-updates"],
     "seeds": [], "linkPattern": r"biman-airlines\.com/(news-details|travel)"},
    {"provider": "US-Bangla Airlines", "type": "Flight",
     "base": "https://www.usbair.com/", "logoDomain": "usbair.com",
     "listings": ["https://www.usbair.com/"], "seeds": [],
     "linkPattern": r"usbair\.com/[^\"']*(offer|promo|deal|campaign)"},
    {"provider": "Novoair", "type": "Flight",
     "base": "https://www.flynovoair.com/", "logoDomain": "flynovoair.com",
     "listings": ["https://www.flynovoair.com/"],
     "seeds": ["https://www.flynovoair.com/offers/web_offer"],
     "linkPattern": r"flynovoair\.com/offers/"},
    {"provider": "Air Astra", "type": "Flight",
     "base": "https://airastra.com/", "logoDomain": "airastra.com",
     "listings": ["https://airastra.com/offers-and-deals"],
     "seeds": [], "linkPattern": r"airastra\.com/[^\"']*(offer|deal)"},
    # --- Bus ---
    {"provider": "Shohoz", "type": "Bus",
     "base": "https://www.shohoz.com/", "logoDomain": "shohoz.com",
     "listings": ["https://www.shohoz.com/"], "seeds": [],
     "linkPattern": r"shohoz\.com/[^\"']*(offer|deal|promo)"},
    {"provider": "Green Line Paribahan", "type": "Bus",
     "base": "https://greenlinebd.com/", "logoDomain": "greenlinebd.com",
     "listings": ["https://greenlinebd.com/"], "seeds": [],
     "linkPattern": r"greenlinebd\.com/[^\"']*(offer|discount|promo)"},
    {"provider": "Hanif Enterprise", "type": "Bus",
     "base": "https://hanifenterprisebd.com/",
     "logoDomain": "hanifenterprisebd.com",
     "listings": ["https://hanifenterprisebd.com/"], "seeds": [],
     "linkPattern": r"hanifenterprisebd\.com/[^\"']*(offer|discount|promo)"},
    {"provider": "Ena Transport", "type": "Bus",
     "base": "https://enatransport.net/", "logoDomain": "enatransport.net",
     "listings": ["https://enatransport.net/"], "seeds": [],
     "linkPattern": r"enatransport\.net/[^\"']*(offer|discount|promo)"},
    {"provider": "bdtickets", "type": "Bus",
     "base": "https://www.bdtickets.com/", "logoDomain": "bdtickets.com",
     "listings": ["https://www.bdtickets.com/"], "seeds": [],
     "linkPattern": r"bdtickets\.com/[^\"']*(offer|deal|promo)"},
    # --- Train ---
    {"provider": "Bangladesh Railway", "type": "Train",
     "base": "https://railway.gov.bd/", "logoDomain": "railway.gov.bd",
     "listings": ["https://railway.gov.bd/"], "seeds": [],
     "linkPattern": r"railway\.gov\.bd/[^\"']*(offer|discount|notice)"},
    # --- Ship / launch (fare mode: official season fare = price) ---
    {"provider": "Karnafuly Cruise Line", "type": "Ship", "fare": True,
     "base": "https://karnafulycruiseline.com/",
     "logoDomain": "karnafulycruiseline.com",
     "listings": ["https://karnafulycruiseline.com/"], "seeds": [],
     "linkPattern": r"$^"},
    {"provider": "MV Karnafuly Express", "type": "Ship", "fare": True,
     "base": "http://karnafulyexpress.com.bd/",
     "logoDomain": "karnafulyexpress.com.bd",
     "listings": ["http://karnafulyexpress.com.bd/"], "seeds": [],
     "linkPattern": r"$^"},
    {"provider": "MV Baro Awlia", "type": "Ship", "fare": True,
     "base": "https://baroawlia.com.bd/", "logoDomain": "baroawlia.com.bd",
     "listings": ["https://baroawlia.com.bd/"], "seeds": [],
     "linkPattern": r"$^"},
    {"provider": "MV Bay One", "type": "Ship", "fare": True,
     "base": "https://bayone.com.bd/", "logoDomain": "bayone.com.bd",
     "listings": ["https://bayone.com.bd/details.html"], "seeds": [],
     "linkPattern": r"$^"},
    {"provider": "BIWTC", "type": "Ship",
     "base": "https://biwtc.gov.bd/", "logoDomain": "biwtc.gov.bd",
     "listings": ["https://biwtc.gov.bd/"], "seeds": [],
     "linkPattern": r"biwtc\.gov\.bd/[^\"']*(offer|discount|fare)"},
    # --- Ride ---
    {"provider": "Pathao", "type": "Ride",
     "base": "https://pathao.com/", "logoDomain": "pathao.com",
     "listings": ["https://pathao.com/"],
     "seeds": ["https://pathao.com/blog/pathao-fest-2026/"],
     "linkPattern": r"pathao\.com/(bn/)?blog/[^\"']*(offer|fest|discount|promo)"},
    {"provider": "Uber Bangladesh", "type": "Ride",
     "base": "https://www.uber.com/", "logoDomain": "uber.com",
     "listings": [],
     "seeds": ["https://www.uber.com/bd/en/uber-one/"],
     "linkPattern": r"$^"},
    # --- OTA ---
    {"provider": "ShareTrip", "type": "OTA",
     "base": "https://sharetrip.net/", "logoDomain": "sharetrip.net",
     "listings": ["https://sharetrip.net/"],
     "seeds": ["https://sharetrip.net/promotions/Bkash-cashback-1126",
               "https://sharetrip.net/promotions/CBC-12-26",
               "https://sharetrip.net/promotions/RobiElite",
               "https://sharetrip.net/promotions/nagad-domestic",
               "https://sharetrip.net/promotions/Meghna-Bank-EMI-Offer"],
     "linkPattern": r"sharetrip\.net/promotions/[^\"']+"},
    {"provider": "GoZayaan", "type": "OTA",
     "base": "https://gozayaan.com/", "logoDomain": "gozayaan.com",
     "listings": ["https://gozayaan.com/"],
     "seeds": ["https://gozayaan.com/campaign/id/746",
               "https://gozayaan.com/campaign/id/734",
               "https://gozayaan.com/campaign/id/644",
               "https://gozayaan.com/campaign/id/724",
               "https://gozayaan.com/campaign/wings-to-china"],
     "linkPattern": r"gozayaan\.com/campaign/[^\"']+"},
    {"provider": "Trip.com", "type": "OTA",
     "base": "https://www.trip.com/", "logoDomain": "trip.com",
     "listings": ["https://www.trip.com/"], "seeds": [],
     "linkPattern": r"trip\.com/[^\"']*(deal|offer|promo)"},
]

MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
MONTHS.update({m[:3]: n for m, n in list(MONTHS.items())})
DATE_RE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})")
DATE_RE2 = re.compile(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})")
OFFER_HINT = re.compile(
    r"(\d+\s*%\s*(off|discount|savings?|cashback|back)?|cashback|"
    r"(bdt|tk\.?|৳)\s*[\d,]+\s*(off|discount|cashback)|"
    r"discount|promo\s*code|coupon|special savings|best rate|"
    r"ছাড়|ক্যাশব্যাক)", re.I)
GENERIC_TITLE = re.compile(
    r"(super app|book air tickets, hotels|deals, promo|"
    r"latest deals & discounts on tickets|offers you may like)", re.I)
# Non-transport noise on OTA/airline pages (shop, hotels-only, dining).
EXCLUDE = re.compile(
    r"(shareTrip shop|lifestyle product|free delivery & installation|"
    r"boarding pass privilege|hotel bookings? for|domestic hotel|food orders?|courier|parcel deliveries|"
    r"international hotel|room rate|restaurant|buffet)", re.I)
TRANSPORT_WORD = re.compile(
    r"(flight|air ticket|airline|base fare|bus|train|ship|launch|"
    r"ride|bike|car|cng|ticket|travel|journey|trip|fare)", re.I)


def parse_dates(text):
    found = []
    for m in DATE_RE.finditer(text):
        mon = MONTHS.get(m.group(2).lower())
        if mon:
            try:
                found.append(date(int(m.group(3)), mon, int(m.group(1))))
            except ValueError:
                pass
    for m in DATE_RE2.finditer(text):
        mon = MONTHS.get(m.group(1).lower())
        if mon:
            try:
                found.append(date(int(m.group(3)), mon, int(m.group(2))))
            except ValueError:
                pass
    return found


def validity(text):
    """(validFrom, validTo) ISO or None; only dates the page states.

    A month/day range with no year (e.g. Pathao Fest "15 November to
    15 December") is read as the current year so an ended campaign
    is dropped instead of shown forever."""
    low = text.lower()
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s*(?:to|-|–|—)\s*"
                  r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", text)
    if m and MONTHS.get(m.group(3).lower()):
        mon, yr = MONTHS[m.group(3).lower()], int(m.group(4))
        try:
            return (date(yr, mon, int(m.group(1))).isoformat(),
                    date(yr, mon, int(m.group(2))).isoformat())
        except ValueError:
            pass
    m = re.search(r"(?:valid|campaign|offer|period|run)[^.!]{0,80}?from\s+"
                  r"(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4})"
                  r"\s+(?:to|till|until|-|–)\s+"
                  r"(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4})",
                  text, re.I)
    if m:
        d1, d2 = parse_dates(m.group(1)), parse_dates(m.group(2))
        if d1 and d2 and d1[0] <= d2[0]:
            return d1[0].isoformat(), d2[0].isoformat()
    # "30 November - 31 January, 2027" (year only on the end date)
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3,9})\s*(?:-|–|to)\s*"
                  r"(\d{1,2})\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", text)
    if m and MONTHS.get(m.group(2).lower()) and MONTHS.get(m.group(4).lower()):
        yr = int(m.group(5))
        try:
            end = date(yr, MONTHS[m.group(4).lower()], int(m.group(3)))
            start = date(yr, MONTHS[m.group(2).lower()], int(m.group(1)))
            if start > end:
                start = date(yr - 1, start.month, start.day)
            return start.isoformat(), end.isoformat()
        except ValueError:
            pass
    for kw in ("valid till", "valid until", "valid to", "till", "until",
               "validity", "expires", "offer valid", "campaign period",
               "book by", "valid from"):
        idx = low.find(kw)
        if idx >= 0:
            near = parse_dates(text[idx:idx + 180])
            if near:
                if kw == "valid from" and len(near) >= 2 and near[0] <= near[-1]:
                    return near[0].isoformat(), near[-1].isoformat()
                return None, max(near).isoformat()
    dates = parse_dates(text)
    if dates and re.search(r"valid|till|until|expires|campaign", low):
        return None, max(dates).isoformat()
    # No year stated: "from November 15 to December 15" etc.
    parts = None
    m = re.search(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?\s+"
                  r"(?:to|-|–)\s+([A-Za-z]{3,9})\.?\s+(\d{1,2})", text)
    if m:
        parts = (m.group(1), m.group(2), m.group(3), m.group(4))
    else:
        m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?\s+"
                      r"(?:to|-|–)\s+(\d{1,2})(?:st|nd|rd|th)?\s+"
                      r"([A-Za-z]{3,9})", text)
        if m:
            parts = (m.group(2), m.group(1), m.group(4), m.group(3))
    if parts:
        mon1, mon2 = MONTHS.get(parts[0].lower()), MONTHS.get(parts[2].lower())
        if mon1 and mon2:
            yr = now_dhaka().year
            try:
                return (date(yr, mon1, int(parts[1])).isoformat(),
                        date(yr, mon2, int(parts[3])).isoformat())
            except ValueError:
                pass
    return None, None


def og_content(page_html, prop):
    m = re.search(r'<meta[^>]+property=["\']og:%s["\'][^>]+content=["\']([^"\']+)["\']' % prop,
                  page_html, re.I) or re.search(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:%s["\']' % prop,
        page_html, re.I)
    if not m:
        return None
    url = html.unescape(m.group(1)).strip()
    return url if url.startswith("https://") else None


def page_title(page_html):
    m = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", page_html)
    if m and len(strip_tags(m.group(1))) >= 8:
        return strip_tags(m.group(1))
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
                  page_html, re.I)
    if m:
        return re.sub(r"\s+", " ", html.unescape(m.group(1))).strip()
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", page_html)
    return strip_tags(m.group(1)) if m else ""


def snippet(text, limit=240):
    parts = [p.strip(" -•|*") for p in re.split(r"(?<=[.!।])\s+|\s{2,}", text)]
    strong = re.compile(r"(\d+\s*%|cashback|(bdt|tk\.?|৳)\s*[\d,]+\s*"
                        r"(off|discount))", re.I)
    for pattern in (strong, OFFER_HINT):
        for part in parts:
            if 25 <= len(part) and pattern.search(part) and \
                    not re.search(r"terms|conditions apply|reserve the right|"
                                  r"hotline|helpline|copyright|sign in|"
                                  r"gift card", part, re.I):
                return part[:limit].strip()
    return text[:limit].strip()


def discount_percent(blob):
    m = re.search(r"(?:up to\s*)?(\d{1,2})\s*%\s*"
                  r"(off|discount|savings?|cashback|back)", blob, re.I) or \
        re.search(r"(?:save|discount of|flat|enjoy|get|earn)\s*(?:up to\s*)?"
                  r"(\d{1,2})\s*%", blob, re.I) or \
        re.search(r"(\d{1,2})\s*%\s*discount", blob, re.I)
    if m:
        pct = int(m.group(1))
        return pct if 1 <= pct <= 90 else None
    return None


def route_of(blob):
    low = blob.lower()
    if "cox" in low and "saint martin" in low:
        return "Cox's Bazar – Saint Martin"
    if "chattogram" in low and "saint martin" in low:
        return "Chattogram – Saint Martin"
    m = re.search(r"\b(Dhaka|Chattogram|Cox's Bazar|Sylhet|Khulna|Rajshahi|"
                  r"Barishal|Kolkata|Bangkok|Singapore|Kuala Lumpur|Dubai|"
                  r"London|Beijing)\s*(?:to|-|–|—)\s*"
                  r"(Dhaka|Chattogram|Cox's Bazar|Sylhet|Khulna|Rajshahi|"
                  r"Barishal|Kolkata|Bangkok|Singapore|Kuala Lumpur|Dubai|"
                  r"London|Beijing|China)\b", blob, re.I)
    if m:
        return f"{m.group(1).title()} – {m.group(2).title()}"
    if "domestic" in low and "international" in low:
        return "Domestic & international flights"
    if "domestic" in low:
        return "Domestic flights"
    if "international" in low or "int'l" in low:
        return "International flights"
    if "all sectors" in low or "all routes" in low:
        return "All routes"
    return None


def conditions_of(text):
    for part in re.split(r"(?<=[.!।])\s+", text):
        if 25 <= len(part) <= 240 and re.search(
                r"promo code|coupon code|blackout|eligible|cardholder|"
                r"bkash|nagad|base fare|minimum purchase|terms", part, re.I) \
                and not re.search(r"reserve the right|copyright", part, re.I):
            return part.strip(" -•|*")
    return "শর্ত ও মেয়াদ official page-এ যাচাই করুন।"


def make_offer(cfg, title, detail_text, source_url, image_url, checked,
               price=None):
    title = re.sub(r"\s+", " ", title or "").strip(" -|")[:140]
    if len(title) < 6 or GENERIC_TITLE.search(title):
        return None
    if re.match(r"(how|what|fill|select|input|step|frequently|search)\b",
                title, re.I):
        return None
    if not OFFER_HINT.search(title) and not (
            len(title) >= 25 and TRANSPORT_WORD.search(title)):
        return None
    blob = title + " " + detail_text
    if EXCLUDE.search(title) and not re.search(r"flight|air ticket", title, re.I):
        return None
    if price is None and not OFFER_HINT.search(title + " " + snippet(detail_text)):
        return None
    if price is None:
        m = re.search(r"(?:BDT|Tk\.?)\s*([\d,]+)\s*/\s*month", detail_text, re.I)
        if m:
            price = int(m.group(1).replace(",", ""))
    if not TRANSPORT_WORD.search(blob):
        return None
    valid_from, valid_to = validity(detail_text)
    if valid_from and valid_to and valid_from > valid_to:
        valid_from = None
    if valid_to and valid_to < now_dhaka().date().isoformat():
        return None  # stated end date already passed
    return {
        "provider": cfg["provider"],
        "type": cfg["type"],
        "title": title,
        "detail": snippet(detail_text),
        "route": route_of(blob),
        "price": price,
        "discountPercent": discount_percent(blob),
        "validFrom": valid_from,
        "validTo": valid_to,
        "conditions": conditions_of(detail_text),
        "sourceUrl": source_url,
        "imageUrl": image_url,
        "logoDomain": cfg["logoDomain"],
        "lastChecked": checked,
        "isReal": True,
    }


def find_links(page_html, page_url, pattern):
    links, seen = [], set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href)).split("#")[0]
        url = urllib.parse.quote(url, safe=":/?&=#%+@,;~")
        if url in seen or not re.search(pattern, url, re.I):
            continue
        if re.search(r"\.(pdf|jpg|jpeg|png|zip|css|js)$", url, re.I) or \
                re.search(r"/(css|js|assets|widget-assets|category)/", url, re.I):
            continue
        seen.add(url)
        links.append(url)
    return links


def parse_page(cfg, page_html, page_url, checked):
    """Rows (Biman notices) -> heading blocks -> single-offer page."""
    offers = []
    image = og_content(page_html, "image")
    # 1) Table rows that state an offer (e.g. Biman travel-updates).
    for row in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", page_html):
        cells = [strip_tags(c) for c in
                 re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", row)]
        cells = [c for c in cells if c]
        joined = " ".join(cells)
        if len(cells) < 2 or not OFFER_HINT.search(joined):
            continue
        title = max(cells, key=len)[:140]
        offer = make_offer(cfg, title, joined, page_url, image, checked)
        if offer:
            offers.append(offer)
        if len(offers) >= MAX_OFFERS_PER_PROVIDER:
            return offers
    if offers:
        return offers
    # 2) Heading blocks (Air Astra offers page style).
    chunks = re.split(r"(?is)<h[2345][^>]*>", page_html)
    for chunk in chunks[1:]:
        head, _, rest = chunk.partition("</h")
        heading = strip_tags(head)
        text = re.sub(r"^\d+>\s*", "", strip_tags(rest[:1800]))
        if not heading or len(heading) > 90 or not OFFER_HINT.search(heading):
            continue
        if re.search(r"^(offers?|deals?|overview|hotline|contact|"
                     r"how to avail|terms)", heading, re.I):
            continue
        offer = make_offer(cfg, heading, heading + ". " + text,
                           page_url, image, checked)
        if offer and offer["price"] is None:
            m = re.search(r"(?:BDT|Tk\.?)\s*([\d,]+)\s*/\s*month",
                          strip_tags(page_html), re.I)
            if m:
                offer["price"] = int(m.group(1).replace(",", ""))
        if offer and not offer["validTo"]:
            pf, pt = validity(strip_tags(page_html))
            if pt and pt < now_dhaka().date().isoformat():
                continue  # whole campaign page has ended
            offer["validFrom"], offer["validTo"] = pf, pt
        if offer:
            offers.append(offer)
        if len(offers) >= MAX_OFFERS_PER_PROVIDER:
            break
    if offers:
        return offers
    # 3) The page itself is one offer (ShareTrip/GoZayaan/Novoair...).
    text = strip_tags(page_html)
    title = page_title(page_html)
    if GENERIC_TITLE.search(title):  # e.g. ShareTrip generic <title>
        for m in re.findall(r"(?is)<h[12][^>]*>(.*?)</h[12]>", page_html):
            cand = strip_tags(m)
            if len(cand) >= 12 and not GENERIC_TITLE.search(cand) and \
                    not re.match(r"(book now|travel now|offers)", cand, re.I):
                title = cand
                break
    title = re.split(r"\s*[|–—-]\s*(ShareTrip|GoZayaan|NOVOAIR|Air Astra|"
                     r"Biman|US-Bangla|Pathao|Uber).*$", title,
                     flags=re.I)[0].strip()
    offer = make_offer(cfg, title, text, page_url, image, checked)
    return [offer] if offer else []


def parse_ship_fare(cfg, page_html, page_url, checked):
    """Official Saint Martin ship fare: cheapest stated round trip."""
    text = strip_tags(page_html)
    prices = []
    for m in re.finditer(r"(?:৳|BDT|Tk\.?)\s*([\d,]+)\s*Round Trip", text, re.I):
        prices.append(int(m.group(1).replace(",", "")))
    for m in re.finditer(r"Round trip price is\s*([\d,]+)\s*taka", text, re.I):
        prices.append(int(m.group(1).replace(",", "")))
    prices = [p for p in prices if 500 <= p <= 100000]
    if not prices:
        return []
    price = min(prices)
    route = route_of(text) or "Cox's Bazar – Saint Martin"
    title = f"{cfg['provider']} — {route} round trip from ৳{price:,}"
    detail = (f"Official ticket price page: round-trip fares from "
              f"৳{price:,} on the {route} route. Seat/cabin classes "
              f"and schedule on the official page.")
    offer = make_offer(cfg, title, detail + " " + text[:600],
                       page_url, og_content(page_html, "image"),
                       checked, price=price)
    if offer:
        offer["detail"] = detail
        offer["discountPercent"] = None
        offer["route"] = route
        return [offer]
    return []


def collect_provider(cfg, report):
    name = cfg["provider"]
    rep = report[name] = {"type": cfg["type"], "base": cfg["base"]}
    checked = now_dhaka().strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
    time.sleep(DELAY_SECONDS)
    robots = Robots(cfg["base"])
    rep["robots"] = robots.note
    offers, seen = [], set()

    def add(offer):
        if not offer:
            return
        key = (offer["title"].lower()[:70], offer["discountPercent"],
               offer["price"])
        if key not in seen and len(offers) < MAX_OFFERS_PER_PROVIDER:
            seen.add(key)
            offers.append(offer)

    def safe_fetch(url):
        if robots.allows(url) is False:
            rep.setdefault("robots_disallowed", []).append(url)
            return None, None
        time.sleep(DELAY_SECONDS)
        try:
            final_url, text = fetch(url)
        except Exception:
            time.sleep(DELAY_SECONDS * 2)  # one gentle retry
            try:
                final_url, text = fetch(url)
            except Exception as exc:
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: {type(exc).__name__} {exc}"[:160])
                return None, None
        base_host = host_key(cfg["base"])
        final_host = host_key(final_url)
        if final_host != base_host and not final_host.endswith("." + base_host):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: redirected to unrelated host {final_host}")
            return None, None
        if re.search(r"just a moment|attention required|verify you are human",
                     strip_tags(text)[:400], re.I):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: bot-challenge page (not bypassed)")
            return None, None
        return final_url, text

    detail_urls = list(cfg.get("seeds") or [])
    for listing in cfg["listings"]:
        final_url, page = safe_fetch(listing)
        if page is None:
            continue
        if cfg.get("fare"):
            for offer in parse_ship_fare(cfg, page, final_url, checked):
                add(offer)
            continue
        # A listing page may itself carry offers (Biman/Air Astra).
        for offer in parse_page(cfg, page, final_url, checked):
            add(offer)
        for link in find_links(page, final_url, cfg["linkPattern"]):
            if link not in detail_urls and \
                    link.rstrip("/") != listing.rstrip("/"):
                detail_urls.append(link)
    rep["detail_pages_found"] = len(detail_urls)
    for url in detail_urls[:MAX_DETAIL_PAGES]:
        if len(offers) >= MAX_OFFERS_PER_PROVIDER:
            break
        final_url, page = safe_fetch(url)
        if page is None:
            continue
        if len(strip_tags(page)) < 200:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: little/no text in fetched HTML (JS-rendered?)")
            continue
        for offer in parse_page(cfg, page, final_url, checked):
            add(offer)
    rep["offers_extracted"] = len(offers)
    if offers:
        rep["status"] = f"worked: {len(offers)} offers"
    elif rep.get("robots_disallowed") and not rep.get("fetch_errors"):
        rep["status"] = "robots.txt disallows offer paths (respected)"
    elif rep.get("fetch_errors"):
        rep["status"] = "blocked/fetch failed or JS-rendered: " + \
            rep["fetch_errors"][0]
    else:
        rep["status"] = "no current offers found in fetched official pages"
    return offers


def collect_transport():
    report, all_offers = {}, []
    for cfg in PROVIDERS:
        try:
            all_offers.extend(collect_provider(cfg, report))
        except Exception as exc:  # never let one provider kill the run
            report.setdefault(cfg["provider"], {})["status"] = \
                f"error: {type(exc).__name__} {exc}"
            report[cfg["provider"]].setdefault("offers_extracted", 0)
    report["Flight Expert"] = {
        "type": "OTA", "offers_extracted": 0,
        "status": "skipped: shut down Aug 2025 (search results "
                  "2026-12-28); not collected",
    }
    report["Atlantic Cruise"] = {
        "type": "Ship", "offers_extracted": 0,
        "status": "skipped: no verified official operator website "
                  "found (only ticket agents); see transport-list.csv",
    }
    payload = {
        "generatedAt": now_dhaka().isoformat(),
        "note": "Real transport offers fetched from official provider "
                "pages; price/discountPercent/validFrom/validTo=null "
                "means the page did not state it. Ship price = "
                "cheapest stated official round-trip fare.",
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


def main():
    payload = collect_transport()
    print(json.dumps(payload["siteReport"], ensure_ascii=False, indent=2))
    print(f"\nTotal transport offers: {len(payload['offers'])} -> {OUT}")


if __name__ == "__main__":
    main()
