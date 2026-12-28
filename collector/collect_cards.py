#!/usr/bin/env python3
"""
OfferKhuji BD — Card & MFS offers collector (free, Python stdlib only).

Collects real current offers from official provider pages only:
bKash, Nagad (+Nagad Islamic), Upay, Rocket/DBBL, BRAC Bank, City Bank
(Amex), EBL, Standard Chartered BD, LankaBangla, Prime Bank, MTB, UCB,
Pubali, Islami Bank, NRB Bank. HSBC BD retail banking is being wound
down (benefits discontinued) — reported, not collected.

Rules (same as collect.py): robots.txt checked first and respected,
~1 request/second, few pages per provider, honest user-agent, no
login/captcha/bot-challenge bypass. Blocked/JS-rendered sources are
reported as such. Every offer comes from a page actually fetched;
sourceUrl is the exact official offer/listing page. Validity dates
recorded only if the page states them — never invented. Offers whose
stated end date has passed are dropped.

Writes card_offers.json next to this file. Run standalone:
    python3 collect_cards.py
collect.py also calls collect_cards() so the existing GitHub Actions
workflow (which runs collect.py) refreshes both files.
"""
import html
import json
import re
import time
import urllib.parse
from datetime import date, datetime
from pathlib import Path

from collect import Robots, fetch, host_key, now_dhaka, strip_tags, DELAY_SECONDS

OUT = Path(__file__).with_name("card_offers.json")
MAX_DETAIL_PAGES = 10
MAX_OFFERS_PER_PROVIDER = 14
MAX_BLOCKS_PER_LISTING = 12

# Official domains/URLs verified via web search 2026-12-28 (search
# results from bkash.com, nagad.com.bd, nagadislamic.com.bd, upaybd.com,
# bracbank.com, citybankplc.com, ebl.com.bd, sc.com/bd + av.sc.com,
# lankabangla.com, primebank.com.bd, mutualtrustbank.com, ucb.com.bd,
# pubalibangla.com, islamibankbd.com, nrbbankbd.com).
# mode "detail": listing pages -> offer detail links -> parse each.
# mode "blocks": listing page itself contains many merchant offers.
PROVIDERS = [
    {"provider": "bKash", "kind": "MFS", "base": "https://www.bkash.com/",
     "logoDomain": "bkash.com", "mode": "detail",
     "listings": ["https://www.bkash.com/en"],
     "seeds": ["https://www.bkash.com/en/campaign/mr-vol-drive-campaign-nov26",
               "https://www.bkash.com/en/page/friday-add-money",
               "https://www.bkash.com/en/campaign/ngo-new-user-campaign-oct26",
               "https://www.bkash.com/en/page/student-account-welcome-pack-details"],
     "linkPattern": r"bkash\.com/(en|bn)/(campaign|page)/"},
    {"provider": "Nagad", "kind": "MFS", "base": "https://nagad.com.bd/",
     "logoDomain": "nagad.com.bd", "mode": "detail",
     "listings": ["https://nagad.com.bd/en/"],
     "seeds": ["https://nagad.com.bd/en/campaign/?offer=lakh-taka-rewards-on-add-money-from-mastercard"],
     "linkPattern": r"nagad\.com\.bd/[^\"']*(campaign|offer)"},
    {"provider": "Nagad Islamic", "kind": "MFS", "base": "https://nagadislamic.com.bd/",
     "logoDomain": "nagadislamic.com.bd", "mode": "detail",
     "listings": ["https://nagadislamic.com.bd/en/offer/"],
     "seeds": ["https://nagadislamic.com.bd/en/offer/up-to-bdt-200-cashback-as-gift-at-meena-bazar/",
               "https://nagadislamic.com.bd/en/offer/up-to-bdt-100-cashback-as-gift-on-diu-fees/"],
     "linkPattern": r"nagadislamic\.com\.bd/en/offer/[^/]+/"},
    {"provider": "Upay", "kind": "MFS", "base": "https://www.upaybd.com/",
     "logoDomain": "upaybd.com", "mode": "detail",
     "listings": ["https://www.upaybd.com/"],
     "seeds": ["https://www.upaybd.com/Latest-offer/ucb-upay-prepaid-card"],
     "linkPattern": r"upaybd\.com/[^\"']*(offer|Offer)"},
    {"provider": "Rocket (DBBL)", "kind": "MFS", "base": "https://www.dutchbanglabank.com/",
     "logoDomain": "dutchbanglabank.com", "mode": "detail",
     "listings": ["https://www.dutchbanglabank.com/"],
     "seeds": [],
     "linkPattern": r"dutchbanglabank\.com/[^\"']*(offer|discount|campaign)"},
    {"provider": "BRAC Bank", "kind": "Bank Card", "base": "https://www.bracbank.com/",
     "logoDomain": "bracbank.com", "mode": "detail",
     "listings": ["https://www.bracbank.com/en"],
     "seeds": ["https://www.bracbank.com/en/page/enjoy-buy-one-get-three-free-at-radisson-blu-chattogram-bay-view-with-selected-brac-bank-cards"],
     "linkPattern": r"bracbank\.com/(en|bn)/page/[^\"']*(offer|discount|bogo|buy-one|cashback)"},
    {"provider": "City Bank (Amex)", "kind": "Bank Card", "base": "https://www.citybankplc.com/",
     "logoDomain": "citybankplc.com", "mode": "blocks",
     "listings": ["https://www.citybankplc.com/edm/special-bogo-buffet-partners/",
                  "https://islamic.citybankplc.com/cards/the-city-islamic-gold-american-express-card"],
     "seeds": [], "linkPattern": r"$^"},
    {"provider": "EBL", "kind": "Bank Card", "base": "https://ebl.com.bd/",
     "logoDomain": "ebl.com.bd", "mode": "blocks",
     "listings": ["https://www.ebl.com.bd/retail/ebl-discount-partners",
                  "https://ebl.com.bd/retail/eblcard/visa-infinite-credit-card"],
     "seeds": [], "linkPattern": r"$^"},
    {"provider": "Standard Chartered", "kind": "Bank Card", "base": "https://av.sc.com/",
     "logoDomain": "sc.com", "mode": "blocks",
     "listings": ["https://av.sc.com/bd/edm/dining-offers/",
                  "https://av.sc.com/bd/edm/hotels-and-resorts/"],
     "seeds": [], "linkPattern": r"$^"},
    {"provider": "LankaBangla", "kind": "Bank Card", "base": "https://www.lankabangla.com/",
     "logoDomain": "lankabangla.com", "mode": "detail",
     "listings": ["https://www.lankabangla.com/test-cards/"],
     "seeds": [],
     "linkPattern": r"lankabangla\.com/[^\"']*(offer|discount|cashback)"},
    {"provider": "Prime Bank", "kind": "Bank Card", "base": "https://primebank.com.bd/",
     "logoDomain": "primebank.com.bd", "mode": "blocks",
     "listings": ["https://primebank.com.bd/victory-month-offers-2026/",
                  "https://www.primebank.com.bd/wedding-offers-2026/"],
     "seeds": [], "linkPattern": r"$^"},
    {"provider": "MTB", "kind": "Bank Card", "base": "https://www.mutualtrustbank.com/",
     "logoDomain": "mutualtrustbank.com", "mode": "blocks",
     "listings": ["https://www.mutualtrustbank.com/cards/mtb-delight/"],
     "seeds": [], "linkPattern": r"$^"},
    {"provider": "UCB", "kind": "Bank Card", "base": "https://www.ucb.com.bd/",
     "logoDomain": "ucb.com.bd", "mode": "detail",
     "listings": ["https://www.ucb.com.bd/cards/important-information"],
     "seeds": ["https://www.ucb.com.bd/cards/visa-platinum-card"],
     "linkPattern": r"ucb\.com\.bd/[^\"']*(offer|discount|cashback|bogo)"},
    {"provider": "Pubali Bank", "kind": "Bank Card", "base": "https://new.pubalibangla.com/",
     "logoDomain": "pubalibangla.com", "mode": "detail",
     "listings": ["https://new.pubalibangla.com/"],
     "seeds": ["https://new.pubalibangla.com/NewsDetails?ID=692c2d7334147"],
     "linkPattern": r"pubalibangla\.com/[^\"']*(offer|discount|NewsDetails)"},
    {"provider": "Islami Bank", "kind": "Bank Card", "base": "https://www.islamibankbd.com/",
     "logoDomain": "islamibankbd.com", "mode": "blocks",
     "listings": ["https://www.islamibankbd.com/offer/bogo"],
     "seeds": [], "linkPattern": r"$^"},
    {"provider": "NRB Bank", "kind": "Bank Card", "base": "https://www.nrbbankbd.com/",
     "logoDomain": "nrbbankbd.com", "mode": "detail",
     "listings": ["https://www.nrbbankbd.com/"],
     "seeds": ["https://www.nrbbankbd.com/christmas-new-year-bogo-offer/",
               "https://www.nrbbankbd.com/shop-online-unlock-rewards/",
               "https://www.nrbbankbd.com/december-offer/"],
     "linkPattern": r"nrbbankbd\.com/[^\"']*(offer|bogo|discount|cashback|rewards)"},
]

MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
MONTHS.update({m[:3]: n for m, n in list(MONTHS.items())})
DATE_RE = re.compile(
    r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})")
DATE_RE2 = re.compile(
    r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})")
OFFER_HINT = re.compile(
    r"(%\s*(off|discount|cashback)?|cashback|buy\s*1\s*get|bogo|b1g\d|"
    r"complimentary buffet|ছাড়|ক্যাশব্যাক|discount)", re.I)
EXPIRED_HINT = re.compile(r"(ramadan|eid[-\s]ul[-\s](fitr|adha))\s*2026", re.I)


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
    """(validFrom, validTo) ISO strings or None; only stated dates."""
    low = text.lower()
    valid_from = valid_to = None
    # "16th to 31st December 2026" / "1 December 2026 to 16 January 2027"
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s*(?:to|-|–|—)\s*"
                  r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})", text)
    if m and MONTHS.get(m.group(3).lower()):
        mon, yr = MONTHS[m.group(3).lower()], int(m.group(4))
        try:
            valid_from = date(yr, mon, int(m.group(1))).isoformat()
            valid_to = date(yr, mon, int(m.group(2))).isoformat()
            return valid_from, valid_to
        except ValueError:
            pass
    # "valid from 01 December 2026 to 16 January 2027" etc.
    m = re.search(r"(?:valid|campaign|offer)[^.!]{0,60}?from\s+"
                  r"(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4})"
                  r"\s+(?:to|till|until|-|–)\s+"
                  r"(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4})",
                  text, re.I)
    if m:
        d1, d2 = parse_dates(m.group(1)), parse_dates(m.group(2))
        if d1 and d2 and d1[0] <= d2[0]:
            return d1[0].isoformat(), d2[0].isoformat()
    dates = parse_dates(text)
    if not dates:
        return None, None
    # Prefer a date near validity wording.
    for kw in ("valid till", "valid until", "valid to", "till", "until",
               "validity", "expires", "offer valid", "campaign period",
               "valid from"):
        idx = low.find(kw)
        if idx >= 0:
            near = parse_dates(text[idx:idx + 160])
            if near:
                if kw == "valid from" and len(near) >= 2 and near[0] <= near[-1]:
                    return near[0].isoformat(), near[-1].isoformat()
                valid_to = max(near).isoformat()
                break
    if valid_to is None and dates:
        # Only trust bare dates if some validity word exists on page.
        if re.search(r"valid|till|until|expires|campaign", low):
            valid_to = max(dates).isoformat()
    return valid_from, valid_to


def classify_type(text):
    low = text.lower()
    if re.search(r"buy\s*1\s*get|bogo|b1g\d|complimentary buffet|pay 1 eat", low):
        return "BOGO"
    if "cashback" in low or "ক্যাশব্যাক" in low or "earn-back" in low:
        return "Cashback"
    if "%" in low or "discount" in low or "ছাড়" in low:
        return "Discount"
    return "Offer"


def classify_category(text):
    low = text.lower()
    rules = [
        ("Dining", r"buffet|restaurant|dining|dinner|lunch|cafe|coffee|food|iftar"),
        ("Jewellery", r"jewel|diamond|gold|nakshatra"),
        ("Travel", r"flight|air ticket|hotel|resort|travel|airlines"),
        ("Grocery", r"grocery|superstore|meena bazar|agora|shwapno|unimart"),
        ("Shopping", r"shopping|fashion|clothing|lifestyle|online shop|e-?commerce"),
        ("Health", r"hospital|health|diagnostic|pharmacy|patholog"),
        ("Recharge", r"recharge|top[-\s]?up"),
        ("Add Money", r"add money"),
        ("Education", r"tuition|fees|university|course|education"),
        ("Gadget", r"mobile|electronics|computer|gadget|telecom|accessories"),
    ]
    for name, pat in rules:
        if re.search(pat, low):
            return name
    return "Other"


def og_content(page_html, prop):
    m = re.search(r'<meta[^>]+property=["\']og:%s["\'][^>]+content=["\']([^"\']+)["\']' % prop,
                  page_html, re.I) or re.search(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:%s["\']' % prop,
        page_html, re.I)
    return html.unescape(m.group(1)).strip() if m else None


def page_title(page_html):
    t = og_content(page_html, "title")
    if t and len(t) >= 8:
        return re.sub(r"\s+", " ", t).strip()
    m = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", page_html)
    if m:
        return strip_tags(m.group(1))
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", page_html)
    return strip_tags(m.group(1)) if m else ""


def snippet(text, limit=220):
    """First sentence-ish chunk that actually states an offer."""
    parts = re.split(r"(?<=[.!।])\s+|\s{2,}", text)
    for part in parts:
        part = part.strip(" -•|")
        if 25 <= len(part) and OFFER_HINT.search(part) and \
                not re.search(r"terms|conditions apply|reserve the right|"
                              r"call center|helpline", part, re.I):
            return part[:limit].strip()
    return text[:limit].strip()


def make_offer(cfg, title, detail_text, source_url, image_url, checked):
    title = re.sub(r"\s+", " ", title).strip(" -|")[:140]
    if len(title) < 4:
        return None
    blob = title + " " + detail_text
    if not re.search(r"%|cashback|buy\s*1\s*get|bogo|b1g\d|"
                     r"complimentary buffet|pay 1 eat|ছাড়|ক্যাশব্যাক", blob, re.I):
        return None
    if EXPIRED_HINT.search(blob):
        return None
    valid_from, valid_to = validity(detail_text)
    if valid_from and valid_to and valid_from > valid_to:
        valid_from = None
    if valid_to and valid_to < date.today().isoformat():
        return None  # stated end date already passed
    return {
        "provider": cfg["provider"],
        "kind": cfg["kind"],
        "logoDomain": cfg["logoDomain"],
        "cardName": cfg["provider"] + (" Card" if cfg["kind"] == "Bank Card" else ""),
        "title": title,
        "merchant": "",
        "category": classify_category(blob),
        "type": classify_type(blob),
        "detail": snippet(detail_text),
        "validFrom": valid_from,
        "validTo": valid_to,
        "conditions": "শর্ত ও মেয়াদ official page-এ যাচাই করুন।",
        "sourceUrl": source_url,
        "imageUrl": image_url,
        "lastChecked": checked,
        "isReal": True,
    }


def find_links(page_html, page_url, pattern):
    links, seen = [], set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href))
        url = url.split("#")[0]
        if url in seen or not re.search(pattern, url, re.I):
            continue
        if re.search(r"\.(pdf|jpg|jpeg|png|zip|css|js)$", url, re.I):
            continue
        seen.add(url)
        links.append(url)
    return links


def parse_blocks(cfg, page_html, page_url, checked):
    """Merchant offers listed on one page: heading + following text."""
    offers = []
    # Split on headings; each chunk = merchant + offer text.
    chunks = re.split(r"(?is)<h[234][^>]*>", page_html)
    page_valid_from, page_valid_to = validity(strip_tags(page_html))
    for chunk in chunks[1:]:
        head, _, rest = chunk.partition("</h")
        merchant = strip_tags(head)
        text = re.sub(r"^\d+>\s*", "", strip_tags(rest[:2500]))
        if not merchant or len(merchant) > 70 or not OFFER_HINT.search(text[:400]):
            continue
        if re.search(r"^(lifestyle|gifts|restaurants|venues|jewellery|shopping|"
                     r"health|dining|hotels?|offers?|categories|overview)$",
                     merchant, re.I):
            continue
        offer = make_offer(cfg, merchant + " — " + snippet(text, 90),
                           text, page_url, og_content(page_html, "image"),
                           checked)
        if offer:
            offer["merchant"] = merchant
            if not offer["validTo"] and page_valid_to:
                offer["validFrom"], offer["validTo"] = page_valid_from, page_valid_to
                if offer["validTo"] < date.today().isoformat():
                    continue
            offers.append(offer)
        if len(offers) >= MAX_OFFERS_PER_PROVIDER:
            break
    if not offers:
        text = strip_tags(page_html)
        for m in re.finditer(r"Name:\s*(.{3,60}?)\s+Offer:\s*(.{5,80}?)"
                             r"(?=\s+(?:Eligibility|Duration|Price|Name):|$)", text):
            offer = make_offer(cfg, m.group(1).strip() + " — " + m.group(2).strip(),
                               text[m.start():m.start() + 600], page_url,
                               og_content(page_html, "image"), checked)
            if offer:
                offer["merchant"] = m.group(1).strip()
                offers.append(offer)
            if len(offers) >= MAX_OFFERS_PER_PROVIDER:
                break
    # Table rows (MTB Delight style): <tr><td>Merchant</td><td>Offer</td>
    if not offers:
        for row in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", page_html):
            cells = [strip_tags(c) for c in
                     re.findall(r"(?is)<td[^>]*>(.*?)</td>", row)]
            cells = [c for c in cells if c]
            if len(cells) < 2 or not OFFER_HINT.search(" ".join(cells)):
                continue
            merchant = cells[0][:70]
            offer = make_offer(cfg, merchant + " — " + cells[1][:90],
                               " ".join(cells), page_url, None, checked)
            if offer:
                offer["merchant"] = merchant
                offers.append(offer)
            if len(offers) >= MAX_OFFERS_PER_PROVIDER:
                break
    return offers


def collect_provider(cfg, report):
    name = cfg["provider"]
    rep = report[name] = {"kind": cfg["kind"], "base": cfg["base"]}
    checked = now_dhaka().strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
    time.sleep(DELAY_SECONDS)
    robots = Robots(cfg["base"])
    rep["robots"] = robots.note
    offers, seen_titles = [], set()

    def add(offer):
        if offer and offer["title"].lower() not in seen_titles and \
                len(offers) < MAX_OFFERS_PER_PROVIDER:
            seen_titles.add(offer["title"].lower())
            offers.append(offer)

    def safe_fetch(url):
        if robots.allows(url) is False:
            rep.setdefault("robots_disallowed", []).append(url)
            return None, None
        time.sleep(DELAY_SECONDS)
        try:
            final_url, text = fetch(url)
        except Exception as exc:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: {type(exc).__name__} {exc}"[:160])
            return None, None
        if host_key(final_url) != host_key(url) and \
                host_key(final_url) not in (host_key(cfg["base"]),):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: redirected to unrelated host {host_key(final_url)}")
            return None, None
        return final_url, text

    detail_urls = list(cfg.get("seeds") or [])
    for listing in cfg["listings"]:
        final_url, page = safe_fetch(listing)
        if page is None:
            continue
        if cfg["mode"] == "blocks":
            for offer in parse_blocks(cfg, page, final_url, checked)[:MAX_BLOCKS_PER_LISTING]:
                add(offer)
            # A blocks page may itself be a single-offer page too.
            if not offers:
                add(make_offer(cfg, page_title(page), strip_tags(page),
                               final_url, og_content(page, "image"), checked))
        else:
            for link in find_links(page, final_url, cfg["linkPattern"]):
                if link not in detail_urls and link.rstrip("/") != listing.rstrip("/"):
                    detail_urls.append(link)
    rep["detail_pages_found"] = len(detail_urls)
    for url in detail_urls[:MAX_DETAIL_PAGES]:
        if len(offers) >= MAX_OFFERS_PER_PROVIDER:
            break
        final_url, page = safe_fetch(url)
        if page is None:
            continue
        text = strip_tags(page)
        if len(text) < 200:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: little/no text in fetched HTML (JS-rendered?)")
            continue
        title = page_title(page)
        if len(title) < 8:  # slug fallback, e.g. Nagad Islamic pages
            slug = urllib.parse.urlparse(final_url).path.rstrip("/").split("/")[-1]
            title = slug.replace("-", " ").strip().title()
        add(make_offer(cfg, title, text, final_url,
                       og_content(page, "image"), checked))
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


def collect_cards():
    report, all_offers = {}, []
    for cfg in PROVIDERS:
        try:
            all_offers.extend(collect_provider(cfg, report))
        except Exception as exc:  # never let one provider kill the run
            report.setdefault(cfg["provider"], {})["status"] = \
                f"error: {type(exc).__name__} {exc}"
            report[cfg["provider"]].setdefault("offers_extracted", 0)
    report["HSBC Bangladesh"] = {
        "kind": "Bank Card", "offers_extracted": 0,
        "status": "skipped: HSBC retail banking in Bangladesh is being "
                  "wound down; card benefits discontinued (official notice)",
    }
    payload = {
        "generatedAt": now_dhaka().isoformat(),
        "note": "Real card/MFS offers fetched from official provider pages; "
                "validFrom/validTo=null means the page did not state dates.",
        "providerReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


def main():
    payload = collect_cards()
    print(json.dumps(payload["providerReport"], ensure_ascii=False, indent=2))
    print(f"\nTotal card/MFS offers: {len(payload['offers'])} -> {OUT}")


if __name__ == "__main__":
    main()
