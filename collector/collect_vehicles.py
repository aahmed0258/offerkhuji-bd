#!/usr/bin/env python3
"""
OfferKhuji BD — Vehicle Offers collector (free, Python stdlib only).

NEW segment: cars + bikes (petrol + electric) from official BD
distributor/manufacturer sites only:
  Bike: Yamaha (ACI Motors), Honda (Bangladesh Honda Ltd),
        Bajaj (Uttara Motors), TVS Auto BD, Hero (Niloy Motors),
        Runner Automobiles, Suzuki (Rancon Motorbikes)
  Electric Bike: Walton Takyon (Walton Plaza), Yadea (Runner)
  Car: Toyota (Navana), Mitsubishi (Rangs), Proton (Rancon Cars;
       PHP Automobiles sold Proton until 2024 and now sells
       Perodua, so Perodua/PHP is collected too), Kia (Meghna),
       Hyundai (Fair Technology), MG (Rancon British Motors),
       Chery (Asian Motorspex)

Rules (same as collect.py / collect_transport.py): robots.txt
checked first and respected, ~1 request/second, few pages per
brand, honest user-agent, no login/captcha/bot-challenge bypass,
no Facebook scraping. Blocked/JS-rendered sources are reported
as such. Only stated purchase offers are recorded: cashback,
discount/% off, free registration, EMI (0%/stated terms), or a
stated price cut (old vs offer price). Service/spare-parts
discounts, free servicing, warranty and plain list prices are
NOT offers. Prices/dates are recorded only if the page states
them — never invented or computed. Offers whose stated end date
has passed are dropped. Link-out only.

Note (verified by web search 2026-12-28): most BD bike/car
campaigns are announced on Facebook, not on the official
websites, so this segment may honestly yield few offers.

Writes vehicle_offers.json next to this file. Run standalone:
    python3 collect_vehicles.py
Exposes collect_vehicles() for parent integration into collect.py.
"""
import hashlib
import html
import json
import re
import time
import urllib.parse
from pathlib import Path

from collect import Robots, fetch, host_key, now_dhaka, strip_tags, DELAY_SECONDS
from collect_transport import validity, og_content, page_title, parse_dates

OUT = Path(__file__).with_name("vehicle_offers.json")
MAX_DETAIL_PAGES = 6
MAX_OFFERS_PER_BRAND = 12

# Official domains verified via web search 2026-12-28:
# yamahabd.com + acimotors-bd.com (ACI Motors, Yamaha distributor),
# bdhonda.com (Bangladesh Honda), uttaramotorsltd.com +
# bajajauto.com/en-bd (Uttara Motors, Bajaj), tvsabl.com +
# bangladesh.tvsmotor.com (TVS Auto BD), niloyhero.com (Niloy
# Motors, Hero; /zeropercent EMI page), runnerautomobiles.com,
# waltonplaza.com.bd e-bike list (Walton Takyon), yadearunner.com
# (Runner = Yadea sole distributor), suzuki.com.bd (Rancon
# Motorbikes), navanalimited.com (Navana/Toyota),
# mitsubishi-bd.com (Rangs), proton-bangladesh.com (Rancon Cars;
# PHP moved to Perodua), phpautomobiles.com (PHP/Perodua),
# kiabangladesh.com (Meghna Automobiles), hyundai-bd.com (Fair
# Technology), mgmotor.com.bd (Rancon British Motors),
# cherybd.com (Asian Motorspex).
PROVIDERS = [
    {"brand": "Yamaha", "source": "Yamaha Bangladesh (ACI Motors Ltd)",
     "type": "Bike", "base": "https://www.yamahabd.com/",
     "logoDomain": "yamahabd.com",
     "listings": ["https://www.yamahabd.com/",
                  "https://acimotors-bd.com/products"],
     "seeds": [], "allowHosts": ["yamahabd.com", "acimotors-bd.com"]},
    {"brand": "Honda", "source": "Bangladesh Honda Private Limited",
     "type": "Bike", "base": "https://www.bdhonda.com/",
     "logoDomain": "bdhonda.com",
     "listings": ["https://www.bdhonda.com/"], "seeds": []},
    {"brand": "Bajaj", "source": "Bajaj Bangladesh (Uttara Motors Ltd)",
     "type": "Bike", "base": "https://www.uttaramotorsltd.com/",
     "logoDomain": "uttaramotorsltd.com",
     "listings": ["https://www.uttaramotorsltd.com/",
                  "https://www.bajajauto.com/en-bd"],
     "seeds": [], "allowHosts": ["uttaramotorsltd.com", "bajajauto.com"]},
    {"brand": "TVS", "source": "TVS Auto Bangladesh Ltd",
     "type": "Bike", "base": "https://tvsabl.com/",
     "logoDomain": "tvsabl.com",
     "listings": ["https://tvsabl.com/",
                  "https://bangladesh.tvsmotor.com/"],
     "seeds": [], "allowHosts": ["tvsabl.com", "bangladesh.tvsmotor.com",
                                 "tvsmotor.com"]},
    {"brand": "Hero", "source": "Hero Bangladesh (Niloy Motors Ltd)",
     "type": "Bike", "base": "https://niloyhero.com/",
     "logoDomain": "niloyhero.com",
     "listings": ["https://niloyhero.com/"],
     "seeds": ["https://niloyhero.com/zeropercent"]},
    {"brand": "Runner", "source": "Runner Automobiles PLC",
     "type": "Bike", "base": "https://www.runnerautomobiles.com/",
     "logoDomain": "runnerautomobiles.com",
     "listings": ["https://www.runnerautomobiles.com/"], "seeds": []},
    {"brand": "Walton Takyon", "source": "Walton Plaza (Takyon E-Bike)",
     "type": "Electric Bike", "base": "https://www.waltonplaza.com.bd/",
     "logoDomain": "waltonplaza.com.bd",
     "listings": ["https://www.waltonplaza.com.bd/global-product/list/"
                  "e-bike?uid=C-JYG8YM&type=category"],
     "seeds": [], "productCards": True},
    {"brand": "Yadea", "source": "Yadea Bangladesh (Runner Automobiles)",
     "type": "Electric Bike", "base": "https://yadearunner.com/",
     "logoDomain": "yadearunner.com",
     "listings": ["https://yadearunner.com/",
                  "https://yadearunner.com/products"],
     "seeds": []},
    {"brand": "Suzuki", "source": "Suzuki Bangladesh (Rancon Motorbikes Ltd)",
     "type": "Bike", "base": "https://suzuki.com.bd/",
     "logoDomain": "suzuki.com.bd",
     "listings": ["https://suzuki.com.bd/"], "seeds": []},
    {"brand": "Toyota", "source": "Toyota Bangladesh (Navana Limited)",
     "type": "Car", "base": "https://navanalimited.com/",
     "logoDomain": "navanalimited.com",
     "listings": ["https://navanalimited.com/"], "seeds": []},
    {"brand": "Mitsubishi", "source": "Mitsubishi Motors Bangladesh (Rangs Ltd)",
     "type": "Car", "base": "https://mitsubishi-bd.com/",
     "logoDomain": "mitsubishi-bd.com",
     "listings": ["https://mitsubishi-bd.com/"], "seeds": []},
    {"brand": "Proton", "source": "Proton Bangladesh (Rancon Cars Ltd)",
     "type": "Car", "base": "https://www.proton-bangladesh.com/",
     "logoDomain": "proton-bangladesh.com",
     "listings": ["https://www.proton-bangladesh.com/"], "seeds": []},
    {"brand": "Perodua", "source": "Perodua Bangladesh (PHP Motors Ltd)",
     "type": "Car", "base": "https://www.phpautomobiles.com/",
     "logoDomain": "phpautomobiles.com",
     "listings": ["https://www.phpautomobiles.com/"], "seeds": []},
    {"brand": "Kia", "source": "Kia Bangladesh (Meghna Automobiles Ltd)",
     "type": "Car", "base": "https://www.kiabangladesh.com/",
     "logoDomain": "kiabangladesh.com",
     "listings": ["https://www.kiabangladesh.com/"], "seeds": []},
    {"brand": "Hyundai", "source": "Hyundai Bangladesh (Fair Technology Ltd)",
     "type": "Car", "base": "https://hyundai-bd.com/",
     "logoDomain": "hyundai-bd.com",
     "listings": ["https://hyundai-bd.com/"], "seeds": []},
    {"brand": "MG", "source": "MG Bangladesh (Rancon British Motors Ltd)",
     "type": "Car", "base": "https://mgmotor.com.bd/",
     "logoDomain": "mgmotor.com.bd",
     "listings": ["https://mgmotor.com.bd/"], "seeds": []},
    {"brand": "Chery", "source": "Chery Bangladesh (Asian Motorspex Ltd)",
     "type": "Car", "base": "https://www.cherybd.com/",
     "logoDomain": "cherybd.com",
     "listings": ["https://www.cherybd.com/"], "seeds": []},
]

# Strong purchase-offer signals only. Plain "offer"/"EMI" nav words
# are not enough on their own.
STRONG = re.compile(
    r"(cash[\s-]?back|ক্যাশব্যাক|\d+\s*%\s*(off|discount)|ছাড়|"
    r"free\s+(2\s*years?\s+)?registration|registration\s+free|"
    r"0\s*%\s*(interest|emi)|interest[\s-]?free|"
    r"(bdt|tk\.?|৳)\s*[\d,]+\s*(off|discount|cash[\s-]?back)|"
    r"discount\s+of\s+(bdt|tk\.?|৳)\s*[\d,]+|"
    r"offer\s+price|special\s+price|price\s+(cut|drop|reduced)|"
    r"mega\s+discount|exchange\s+(offer|bonus))", re.I)
EMI_TERMS = re.compile(
    r"(emi|installment|instalment|কিস্তি)[^.!]{0,80}"
    r"(\d+\s*(months?|মাস)|down\s*payment|bank|credit\s*card|0\s*%)|"
    r"(0\s*%|up\s*to\s*\d+\s*months?)[^.!]{0,60}(emi|installment)",
    re.I)
# After-sales noise: not a vehicle purchase offer.
EXCLUDE = re.compile(
    r"(service\s+(charge|campaign|discount|offer)|discount[^.!]{0,40}"
    r"(service|spare|parts|labour|labor|accessor)|"
    r"(spare\s*parts|labour|labor)[^.!]{0,40}(discount|off)|"
    r"free\s+(service|servicing|check[\s-]?up|delivery|installation)|"
    r"warranty|oil\s+change|ac\s+service)", re.I)
GENERIC = re.compile(
    r"^(home|about|contact|news|offers?|promotions?|models?|"
    r"book a test drive|find a dealer|showrooms?)\b", re.I)
LINK_HINT = re.compile(
    r"(offer|promo|campaign|cashback|discount|emi|fest|"
    r"zero[\s-]?percent|exchange|special)", re.I)


def money(text):
    return int(text.replace(",", "")) if text else None


def discount_text(blob):
    """Short stated discount phrase, copied from the page text."""
    patterns = [
        r"(up\s*to\s*)?(bdt|tk\.?|৳)\s*[\d,]+\s*cash[\s-]?back",
        r"cash[\s-]?back\s*(of\s*)?(up\s*to\s*)?(bdt|tk\.?|৳)\s*[\d,]+",
        r"(up\s*to\s*)?\d+\s*%\s*(off|discount)",
        r"(bdt|tk\.?|৳)\s*[\d,]+\s*(off|discount)",
        r"free\s+(2\s*years?\s+)?registration",
        r"0\s*%\s*(interest|emi)[^.!]{0,40}",
        r"interest[\s-]?free[^.!]{0,40}",
        r"exchange\s+(offer|bonus)[^.!]{0,40}",
        r"offer\s+price\s*(bdt|tk\.?|৳)?\s*[\d,]+",
        r"mega\s+discount",
        r"special\s+price",
        r"price\s+(cut|drop|reduced)",
    ]
    for pat in patterns:
        m = re.search(pat, blob, re.I)
        if m:
            return re.sub(r"\s+", " ", m.group(0)).strip(" -•|*")[:80]
    m = EMI_TERMS.search(blob)
    if m:
        return re.sub(r"\s+", " ", m.group(0)).strip(" -•|*")[:80]
    return None


def discount_percent(blob):
    m = re.search(r"(?:up\s*to\s*)?(\d{1,2})\s*%\s*(off|discount)",
                  blob, re.I)
    if m:
        pct = int(m.group(1))
        return pct if 1 <= pct <= 90 else None
    return None


def old_new_prices(blob):
    """(old, new) only when the page states both, old > new."""
    pairs = [
        # MSRP ৳ X ... ৳Y (Walton Plaza cards)
        r"MSRP\s*(?:৳|BDT|Tk\.?)?\s*([\d,]+)[^0-9]{0,60}?"
        r"(?:Save[^0-9]*[\d,]+[^0-9]{0,30})?(?:৳|BDT|Tk\.?)\s*([\d,]+)",
        # Regular price X ... Offer price Y
        r"(?:regular|previous|original|mrp|was)\s*price\s*[:\-]?\s*"
        r"(?:৳|BDT|Tk\.?)?\s*([\d,]+)[^.!]{0,90}?"
        r"(?:offer|special|discount(?:ed)?|now)\s*price\s*[:\-]?\s*"
        r"(?:৳|BDT|Tk\.?)?\s*([\d,]+)",
        # Offer price Y ... Regular price X
        r"(?:offer|special|discount(?:ed)?)\s*price\s*[:\-]?\s*"
        r"(?:৳|BDT|Tk\.?)?\s*([\d,]+)[^.!]{0,90}?"
        r"(?:regular|previous|original|mrp)\s*price\s*[:\-]?\s*"
        r"(?:৳|BDT|Tk\.?)?\s*([\d,]+)",
        # X crossed / now Y phrasing
        r"(?:৳|BDT|Tk\.?)\s*([\d,]+)\s*(?:down\s*from|instead\s*of|"
        r"reduced\s*from)[^0-9]{0,30}(?:৳|BDT|Tk\.?)?\s*([\d,]+)",
    ]
    for i, pat in enumerate(pairs):
        m = re.search(pat, blob, re.I)
        if not m:
            continue
        a, b = money(m.group(1)), money(m.group(2))
        old, new = (b, a) if i == 2 else (a, b)
        if i == 3:  # "Y down from X"
            old, new = b, a
        if old and new and 10000 <= new < old <= 50000000:
            return old, new
    return None, None


def snippet(text, limit=260):
    parts = [p.strip(" -•|*") for p in
             re.split(r"(?<=[.!।])\s+|\s{2,}", text)]
    for part in parts:
        if "?" in part:
            continue  # FAQ question, not the offer statement
        if 25 <= len(part) and (STRONG.search(part) or
                                EMI_TERMS.search(part)) and \
                not EXCLUDE.search(part) and not re.search(
                    r"terms|conditions apply|reserve the right|"
                    r"hotline|helpline|copyright|sign in|cookie",
                    part, re.I):
            return part[:limit].strip()
    return text[:limit].strip()


def slug_id(cfg, title, url):
    base = re.sub(r"[^a-z0-9]+", "-",
                  (cfg["brand"] + "-" + title).lower()).strip("-")[:70]
    digest = hashlib.sha1(url.encode()).hexdigest()[:6]
    return f"vehicle-{base}-{digest}"


def make_offer(cfg, title, detail_text, source_url, image_url, checked,
               old=None, new=None):
    title = re.sub(r"\s+", " ", title or "").strip(" -|")[:140]
    if len(title) < 8 or GENERIC.match(title):
        return None
    blob = title + ". " + detail_text
    if not (STRONG.search(blob) or EMI_TERMS.search(blob)):
        return None
    # Title itself must carry the offer, or the URL must be an
    # offer/campaign page — stops footer/nav EMI mentions on
    # ordinary model pages becoming "offers".
    if not (STRONG.search(title) or EMI_TERMS.search(title) or
            LINK_HINT.search(urllib.parse.urlparse(source_url).path)):
        return None
    if EXCLUDE.search(title):
        return None
    desc = snippet(detail_text)
    if EXCLUDE.search(desc) and not STRONG.search(title):
        return None
    if old is None and new is None:
        old, new = old_new_prices(blob)
    valid_from, valid_to = validity(detail_text)
    if valid_from and valid_to and valid_from > valid_to:
        valid_from = None
    if valid_to and valid_to < now_dhaka().date().isoformat():
        return None  # stated end date already passed
    # Stale seasonal pages stay online long after the campaign
    # (e.g. Bajaj "Eid Offer 2026", last updated 4 Mar 2026;
    # Hyundai Eid Stargazer post, 25 Feb 2026 — both still live
    # in Dec 2026 with no validity dates). If every date the
    # page states is >120 days old and no future validity is
    # stated, treat it as ended rather than current.
    stated = parse_dates(detail_text)
    if stated and not valid_to:
        from datetime import timedelta
        if max(stated) < now_dhaka().date() - timedelta(days=120):
            return None
    return {
        "id": slug_id(cfg, title, source_url),
        "segment": "vehicle",
        "type": cfg["type"],
        "brand": cfg["brand"],
        "provider": cfg["source"],
        "title": title,
        "description": desc,
        "detail": desc,
        "discountText": discount_text(blob),
        "discountPercent": discount_percent(blob),
        "oldPrice": old,
        "newPrice": new,
        "price": new,
        "validFrom": valid_from,
        "validTo": valid_to,
        "url": source_url,
        "sourceUrl": source_url,
        "imageUrl": image_url,
        "source": cfg["source"],
        "logoDomain": cfg["logoDomain"],
        "lastChecked": checked,
        "isReal": True,
    }


def find_offer_links(page_html, page_url, cfg):
    allowed = cfg.get("allowHosts") or [host_key(cfg["base"])]
    links, seen = [], set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href)).split("#")[0]
        host = host_key(url)
        if not any(host == a or host.endswith("." + a) for a in allowed):
            continue
        if url in seen or not LINK_HINT.search(
                urllib.parse.urlparse(url).path):
            continue
        if re.search(r"\.(pdf|jpg|jpeg|png|webp|zip|css|js)$", url, re.I) \
                or host.startswith("cdn."):
            continue
        seen.add(url)
        links.append(url)
    return links


def parse_walton_cards(cfg, page_html, page_url, checked):
    """Walton Plaza e-bike cards: MODEL ... % OFF MSRP ৳old
    Save ৳x (% OFF) ৳new, each linking to its product page."""
    offers = []
    # Map product slug -> deep link from anchors on the page.
    product_links = {}
    for href in re.findall(r'href=["\']([^"\']*/product/[^"\']+)["\']',
                           page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href))
        slug = urllib.parse.urlparse(url).path.rstrip("/").split("/")[-1]
        product_links.setdefault(slug, url)
    text = strip_tags(page_html)
    card = re.compile(
        r"([A-Z][A-Za-z0-9 .()\-]{2,40}?)\s+#?\s*"
        r"(?:Walton E-Bike|TAKYON E-Bike)\s+(\d{1,2})%\s*OFF\s+"
        r"MSRP\s*৳\s*([\d,]+)\s+Save:\s*৳([\d,]+)\s*\(\d{1,2}%\s*OFF\)\s*"
        r"৳\s*([\d,]+)", re.I)
    for m in card.finditer(text):
        model = re.sub(r"\s+", " ", m.group(1)).strip(" -#")
        # Drop leading category/filter words glued to the model name.
        model = re.sub(r"^.*?(TAKYON|FUSION|LEO)\b", r"\1", model,
                       flags=re.I)
        pct, old, new = int(m.group(2)), money(m.group(3)), money(m.group(5))
        if not model or not (new and old and new < old):
            continue
        # Deep link: product slug containing the model's last tokens.
        tokens = [t.lower() for t in re.findall(r"[a-z0-9]+", model)
                  if len(t) > 1]
        link = page_url
        for slug, url in product_links.items():
            if tokens and all(t in slug for t in tokens[-2:]):
                link = url
                break
        title = f"Walton Takyon {model} — {pct}% OFF"
        detail = (f"Walton Plaza online: {model} {pct}% OFF, "
                  f"MSRP ৳{old:,}, save ৳{money(m.group(4)):,}, "
                  f"offer price ৳{new:,}.")
        offer = make_offer(cfg, title, detail, link, None, checked,
                           old=old, new=new)
        if offer:
            offer["description"] = detail
            offer["detail"] = detail
            offers.append(offer)
        if len(offers) >= MAX_OFFERS_PER_BRAND:
            break
    return offers


def parse_page(cfg, page_html, page_url, checked):
    """Heading blocks on a listing/home page -> single-offer page."""
    offers = []
    image = og_content(page_html, "image")
    if cfg.get("productCards"):
        return parse_walton_cards(cfg, page_html, page_url, checked)
    chunks = re.split(r"(?is)<h[1-5][^>]*>", page_html)
    for chunk in chunks[1:]:
        head, _, rest = chunk.partition("</h")
        heading = strip_tags(head)
        text = re.sub(r"^\d+>\s*", "", strip_tags(rest[:1600]))
        if not heading or len(heading) > 110:
            continue
        if not (STRONG.search(heading) or EMI_TERMS.search(heading)):
            continue
        title = heading
        if heading.endswith("?") or re.match(
                r"(how|what|can|is|are|do|does)\b", heading, re.I):
            # FAQ heading: name the offer from the page title +
            # the stated discount phrase instead.
            page_name = re.split(r"\s*[|–—-]\s*",
                                 page_title(page_html))[0].strip()
            phrase = discount_text(heading + ". " + text)
            title = (f"{page_name} — {phrase}" if page_name and phrase
                     else heading)
        offer = make_offer(cfg, title, heading + ". " + text,
                           page_url, image, checked)
        if offer:
            offers.append(offer)
        if len(offers) >= MAX_OFFERS_PER_BRAND:
            break
    if offers:
        return offers
    # The page itself is one offer (only if its URL/title says so).
    text = strip_tags(page_html)
    title = re.split(r"\s*[|–—-]\s*[^|]{0,40}$",
                     page_title(page_html))[0].strip()
    offer = make_offer(cfg, title, text, page_url, image, checked)
    return [offer] if offer else []


def collect_provider(cfg, report):
    name = cfg["source"]
    rep = report[name] = {"brand": cfg["brand"], "type": cfg["type"],
                          "base": cfg["base"]}
    checked = now_dhaka().strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
    robots_by_host = {}

    def robots_for(url):
        host = host_key(url)
        if host not in robots_by_host:
            time.sleep(DELAY_SECONDS)
            robots_by_host[host] = Robots(url)
        return robots_by_host[host]

    offers, seen = [], set()

    def add(offer):
        if not offer:
            return
        key = (offer["title"].lower()[:70], offer["oldPrice"],
               offer["newPrice"])
        if key not in seen and len(offers) < MAX_OFFERS_PER_BRAND:
            seen.add(key)
            offers.append(offer)

    def safe_fetch(url):
        robots = robots_for(url)
        rep.setdefault("robots", {})[host_key(url)] = robots.note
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
        allowed = cfg.get("allowHosts") or [host_key(cfg["base"])]
        final_host = host_key(final_url)
        if not any(final_host == a or final_host.endswith("." + a)
                   for a in allowed):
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
        if len(strip_tags(page)) < 200:
            rep.setdefault("fetch_errors", []).append(
                f"{listing}: little/no text in fetched HTML (JS-rendered?)")
            continue
        for offer in parse_page(cfg, page, final_url, checked):
            add(offer)
        for link in find_offer_links(page, final_url, cfg):
            if link not in detail_urls and \
                    link.rstrip("/") != listing.rstrip("/"):
                detail_urls.append(link)
    rep["detail_pages_found"] = len(detail_urls)
    for url in detail_urls[:MAX_DETAIL_PAGES]:
        if len(offers) >= MAX_OFFERS_PER_BRAND:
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
        rep["status"] = ("no current stated purchase offers found in "
                         "fetched official pages (campaigns may be "
                         "Facebook-only)")
    return offers


def collect_vehicles():
    report, all_offers = {}, []
    for cfg in PROVIDERS:
        try:
            all_offers.extend(collect_provider(cfg, report))
        except Exception as exc:  # never let one brand kill the run
            report.setdefault(cfg["source"], {})["status"] = \
                f"error: {type(exc).__name__} {exc}"
            report[cfg["source"]].setdefault("offers_extracted", 0)
    payload = {
        "generatedAt": now_dhaka().isoformat(),
        "note": "Real vehicle (car/bike/electric bike) purchase offers "
                "fetched from official BD distributor sites; "
                "oldPrice/newPrice/validFrom/validTo=null means the "
                "page did not state it. Most BD vehicle campaigns are "
                "announced on Facebook only, so counts may be low. "
                "Proton is now Rancon Cars (PHP moved to Perodua).",
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


def main():
    payload = collect_vehicles()
    print(json.dumps(payload["siteReport"], ensure_ascii=False, indent=2))
    by_type = {}
    for offer in payload["offers"]:
        by_type[offer["type"]] = by_type.get(offer["type"], 0) + 1
    print(f"\nTotal vehicle offers: {len(payload['offers'])} "
          f"{by_type} -> {OUT}")


if __name__ == "__main__":
    main()
