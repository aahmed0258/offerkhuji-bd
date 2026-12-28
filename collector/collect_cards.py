#!/usr/bin/env python3
"""
OfferKhuji BD — Card & MFS offers collector (free, Python stdlib only).

Collects real current offers from official provider pages only:
bKash, Nagad (+Nagad Islamic), Upay, Rocket/DBBL, and every Bangladeshi
bank with an official web presence — private commercial, Islami,
state-owned/specialised and foreign-bank branches (see PROVIDERS).
HSBC BD retail banking is being wound down (benefits discontinued)
and no official Citibank BD retail offers site was found — both are
reported, not collected. Note: EXIM, First Security Islami, Social
Islami, Union and Global Islami were merged into Sammilito Islami
Bank PLC (effective Jan 2026); their sites were still live when
checked, so they are collected alongside Sammilito itself.

Rules (same as collect.py): robots.txt checked first and respected,
~1 request/second, few pages per provider, honest user-agent, no
login/captcha/bot-challenge bypass. Blocked/JS-rendered sources are
reported as such. Every offer comes from a page actually fetched;
sourceUrl is the exact official offer/listing page. Validity dates
recorded only if the page states them — never invented. Offers whose
stated end date has passed are dropped.

Writes card_offers.json next to this file (after every provider, so
a long run is never lost). Run standalone:
    python3 collect_cards.py                 # all providers
    python3 collect_cards.py "IFIC Bank" ... # subset, merged in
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
# mode "auto": blocks on the listing page(s) plus offer-link discovery
#   from the bank's own site (used where no specific offers page was
#   verified; the homepage is the listing and links are discovered,
#   never guessed). Optional cfg keys: headingLevels (default "234";
#   some banks list merchants under h5/h6), preferTable (merchant
#   table page), pageValidity (one campaign validity for all rows),
#   allowHosts (official alternate/sub domains), maxDetail.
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
     "seeds": [], "linkPattern": r"$^", "pageValidity": True},
    {"provider": "LankaBangla", "kind": "Bank Card", "base": "https://www.lankabangla.com/",
     "logoDomain": "lankabangla.com", "mode": "detail",
     "listings": ["https://www.lankabangla.com/test-cards/"],
     "seeds": [],
     "linkPattern": r"lankabangla\.com/[^\"']*(offer|discount|cashback)"},
    {"provider": "Prime Bank", "kind": "Bank Card", "base": "https://primebank.com.bd/",
     "logoDomain": "primebank.com.bd", "mode": "blocks",
     "listings": ["https://primebank.com.bd/victory-month-offers-2026/",
                  "https://www.primebank.com.bd/wedding-offers-2026/"],
     "seeds": [], "linkPattern": r"$^", "pageValidity": True},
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

# --- All other Bangladeshi banks -------------------------------------
# Official domains/offer pages verified via web search 2026-12-28.
# Where a specific offers page was found it is the listing; otherwise
# the homepage is the listing and offer links are discovered from the
# bank's own navigation (mode "auto") — URLs are never invented.
GENERIC_LINK = r"(offer|discount|cashback|bogo|campaign|partner)"


def _bank(name, base, mode="auto", listings=None, pattern=GENERIC_LINK,
          seeds=None, **extra):
    cfg = {"provider": name, "kind": "Bank Card", "base": base,
           "logoDomain": host_key(base), "mode": mode,
           "listings": listings or [base], "seeds": seeds or [],
           "linkPattern": pattern}
    cfg.update(extra)
    return cfg


PROVIDERS += [
    # Private commercial banks
    _bank("Dutch-Bangla Bank", "https://www.dutchbanglabank.com/"),
    _bank("Bank Asia", "https://www.bankasia-bd.com/", mode="blocks",
          listings=["https://www.bankasia-bd.com/winter-lifestyle-campaign-2026",
                    "https://bankasia-bd.com/Elite"],
          preferTable=True, pageValidity=True),
    _bank("Dhaka Bank", "https://dhakabank.com.bd/", mode="blocks",
          listings=["https://dhakabank.com.bd/iab-co-branded-mastercard-world/"]),
    _bank("Southeast Bank", "https://southeastbank.com.bd/",
          allowHosts=["cards.southeastbank.com.bd"]),
    _bank("IFIC Bank", "https://ificbank.com.bd/", mode="blocks",
          listings=["https://ificbank.com.bd/discount-offers"],
          preferTable=True),
    _bank("AB Bank", "https://abbl.com/"),
    _bank("Jamuna Bank", "https://jamunabankbd.com/",
          seeds=["https://jamunabankbd.com/visa-pcc/"]),
    _bank("Mercantile Bank", "https://mblbd.com/"),
    _bank("ONE Bank", "https://card.onebank.com.bd/", mode="blocks",
          listings=["https://card.onebank.com.bd/one-december-2026/"],
          logoDomain="onebank.com.bd"),
    _bank("Premier Bank", "https://thepremierbankplc.com/", mode="blocks",
          listings=["https://thepremierbankplc.com/discount-partners/"],
          preferTable=True, allowHosts=["premierbankltd.com"]),
    _bank("Shahjalal Islami Bank", "https://sjiblbd.com/", mode="blocks",
          listings=["https://sjiblbd.com/disp.php"], preferTable=True),
    _bank("Social Islami Bank", "https://www.siblbd.com/",
          listings=["https://www.siblbd.com/retail-cards/Special-Offers"]),
    _bank("Al-Arafah Islami Bank", "https://www.aibl.com.bd/", mode="blocks",
          listings=["https://www.aibl.com.bd/cardoffers/",
                    "https://www.aibl.com.bd/card-discount-offers/"]),
    _bank("EXIM Bank", "https://www.eximbankbd.com/"),
    _bank("First Security Islami Bank", "https://fsibplc.com/",
          allowHosts=["fsiblbd.com"]),
    _bank("Union Bank", "https://www.unionbank.com.bd/", mode="blocks",
          listings=["https://www.unionbank.com.bd/discount-offer",
                    "https://www.unionbank.com.bd/ebanking/atm-banking"],
          preferTable=True),
    _bank("Global Islami Bank", "https://www.globalislamibankbd.com/",
          listings=["https://www.globalislamibankbd.com/gib-card-offers/",
                    "https://www.globalislamibankbd.com/"],
          headingLevels="5"),
    _bank("NRBC Bank", "https://nrbcommercialbank.com/",
          seeds=["https://www.nrbcommercialbank.com/cards/all/auto_xpress"]),
    _bank("Modhumoti Bank", "https://modhumotibankplc.com/"),
    _bank("Meghna Bank", "https://meghnabank.com.bd/"),
    _bank("Midland Bank", "https://www.midlandbankbd.net/"),
    _bank("Padma Bank", "https://www.padmabankbd.com/", mode="blocks",
          listings=["https://www.padmabankbd.com/discount-partner"],
          headingLevels="5"),
    _bank("SBAC Bank", "https://www.sbacbank.com/", mode="blocks",
          listings=["https://www.sbacbank.com/cards/discount-partners"],
          headingLevels="6"),
    _bank("Shimanto Bank", "https://www.shimantobank.com/",
          listings=["https://www.shimantobank.com/card-offer/hotel-and-resort",
                    "https://www.shimantobank.com/"],
          pattern=r"(card-offer|offer|discount|cashback|bogo|partner)",
          headingLevels="5"),
    _bank("Trust Bank", "https://www.tblbd.com/",
          listings=["https://www.tblbd.com/partners/?offer=10152",
                    "https://www.tblbd.com/"]),
    _bank("Community Bank", "https://www.communitybankbd.com/",
          listings=["https://www.communitybankbd.com/credit-card/"],
          headingLevels="5"),
    _bank("Bengal Commercial Bank", "https://www.bgcb.com.bd/"),
    _bank("Citizens Bank", "https://www.citizensbankbd.com/",
          listings=["https://www.citizensbankbd.com/cards/credit-card",
                    "https://www.citizensbankbd.com/"]),
    _bank("ICB Islamic Bank", "https://www.icbislamic-bd.com/"),
    _bank("Uttara Bank", "https://uttarabank-bd.com/"),
    _bank("National Bank", "https://www.nblbd.com/",
          pattern=r"(existing-offers|offer|discount|cashback|campaign|partner)",
          seeds=["https://www.nblbd.com/products/existing-offers-details/"
                 "national-bank--offer-with-get-up-to-25-off-foodpanda"]),
    _bank("NCC Bank", "https://www.nccbank.com.bd/",
          seeds=["https://www.nccbank.com.bd/NccbCards/creditCardMasterTitanium"]),
    # State-owned / specialised banks
    _bank("Sonali Bank", "https://www.sonalibank.com.bd/"),
    _bank("Janata Bank", "https://www.janatabank-bd.com/"),
    _bank("Agrani Bank", "https://www.agranibank.org/"),
    _bank("Rupali Bank", "https://rupalibank.com.bd/"),
    _bank("BASIC Bank", "https://www.basicbanklimited.com/",
          allowHosts=["basicbankplc.com"]),
    _bank("Bangladesh Krishi Bank", "https://www.krishibank.org.bd/",
          allowHosts=["krishibank.gov.bd"]),
    _bank("Bangladesh Commerce Bank", "https://bcblbd.com/"),
    _bank("Rajshahi Krishi Unnayan Bank", "https://www.rakub.org.bd/"),
    _bank("Probashi Kallyan Bank", "https://www.pkb.gov.bd/"),
    _bank("Ansar-VDP Unnayan Bank", "https://ansarvdpbank.gov.bd/"),
    _bank("Bangladesh Development Bank", "https://www.bdbl.com.bd/"),
    _bank("Sammilito Islami Bank", "https://sammilitobankbd.com/"),
    # Foreign banks operating in Bangladesh
    _bank("Woori Bank", "https://bd.wooribank.com/",
          allowHosts=["go.wooribank.com"]),
    _bank("State Bank of India", "https://bd.statebank/",
          allowHosts=["sbibd.com"]),
    _bank("Habib Bank", "https://www.globalhbl.com/",
          listings=["https://www.globalhbl.com/Bangladesh/"],
          pattern=r"bangladesh[^\"']*(offer|discount|cashback|campaign)"),
    _bank("National Bank of Pakistan", "https://nbp-bd.com/",
          allowHosts=["nbp.com.pk"]),
    _bank("Commercial Bank of Ceylon", "https://www.combank.net.bd/",
          listings=["https://www.combank.net.bd/en/"]),
    _bank("Bank Alfalah", "https://www.bankalfalah.com/",
          listings=["https://www.bankalfalah.com/bd/"],
          pattern=r"/bd/[^\"']*(offer|discount|cashback|campaign)"),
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
    r"(%\s*(off|discount|cashback)?|cashback|buy[-\s]?(1|one)[-\s]?get|bogo|b1g\d|"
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
    if re.search(r"buy[-\s]?(1|one)[-\s]?get|bogo|b1g\d|complimentary buffet|pay 1 eat", low):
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
    title = re.sub(r"<[^>]*>?", " ", title)
    title = re.sub(r"\s+", " ", title).strip(" -|")[:140]
    if len(title) < 4:
        return None
    blob = title + " " + detail_text
    if not re.search(r"%|cashback|buy[-\s]?(1|one)[-\s]?get|bogo|b1g\d|"
                     r"complimentary buffet|pay 1 eat|ছাড়|ক্যাশব্যাক", blob, re.I):
        return None
    if EXPIRED_HINT.search(blob):
        return None
    if date.today().month in (11, 12, 1, 2) and \
            re.search(r"\bpuja\b", blob, re.I):
        return None  # Durga Puja campaign, season already over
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


def find_links(page_html, page_url, pattern, allow_hosts=()):
    """Offer links on the bank's own site only (never social/external)."""
    page_host = host_key(page_url)
    links, seen = [], set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', page_html, re.I):
        url = urllib.parse.urljoin(page_url, html.unescape(href))
        url = url.split("#")[0]
        if url in seen or not re.search(pattern, url, re.I):
            continue
        host = host_key(url)
        if host != page_host and not host.endswith("." + page_host) and \
                host not in allow_hosts:
            continue
        if re.search(r"\.(pdf|jpg|jpeg|png|zip|css|js|xlsx?|docx?|pptx?|csv|xml)$",
                     url, re.I):
            continue
        if re.search(r"login|signin|apply-online|career|branch-locator|"
                     r"atm-locator|privacy|terms-and-conditions|"
                     r"fees-and-charges|emi-partner|/emi(/|-)", url, re.I):
            continue
        seen.add(url)
        links.append(url)

    def priority(url):
        if re.search(r"discount-partner|card-offer|special-offer|"
                     r"existing-offers|/offers?(/|$|\?)", url, re.I):
            return 0
        if re.search(r"offer|discount|cashback|bogo", url, re.I):
            return 1
        return 2
    return sorted(links, key=priority)


GENERIC_HEAD = re.compile(
    r"^(lifestyle|gifts|restaurants|venues|jewellery|shopping|health|"
    r"dining|hotels?|offers?|categories|overview|home|about( us)?|"
    r"products?|services?|news|notice|careers?|contact( us)?|login|"
    r"apply( now)?|features?|benefits?|quick links?|important links?|"
    r"discount partners?|special offers?|card offers?|partners?|"
    r"hotel (and|&) resorts?|others|accessibility.*|cards?|calculator|"
    r"about.*|our .*|(deposit|loan|retail|investment) products?:?|"
    r"financial reports|corporate governance|important links|"
    r"rates (&|and) charges|school banking|alternate banking|"
    r"other services|lifestyle benefits|buffet|trade business)$", re.I)
# Card-feature headings whose % is a fee/interest rate, not an offer.
FEATURE_HEAD = re.compile(
    r"interest rate|annual fee|supplementary|lounge|\bemi\b|"
    r"fund transfer|reward points?|credit limit|eligibility|"
    r"fees (and|&) charges|terms (and|&) conditions|atm withdrawal|"
    r"cash withdrawal|remittance|উদ্বোধন|inaugurat|signing ceremony|"
    r"press release|branch opening", re.I)


def _heading_offers(cfg, page_html, page_url, checked):
    """Merchant offers as heading + following text. Heading level is
    per-provider: most banks use h2-h4, some list merchants in h5/h6."""
    offers = []
    levels = cfg.get("headingLevels", "234")
    chunks = re.split(r"(?is)<h[%s][^>]*>" % levels, page_html)
    page_valid_from, page_valid_to = validity(strip_tags(page_html))
    items = []
    for chunk in chunks[1:]:
        head, _, rest = chunk.partition("</h")
        items.append((strip_tags(head),
                      re.sub(r"^\d+>\s*", "", strip_tags(rest)[:2500])))
    for i, (merchant, text) in enumerate(items):
        # Merchant heading immediately followed by an offer heading
        # (Dhaka Bank: <h3 class=name>Kiva Han</h3><h3>10%</h3>).
        if not OFFER_HINT.search(text[:400]) and i + 1 < len(items) and \
                OFFER_HINT.search(items[i + 1][0]):
            text = items[i + 1][0] + " " + items[i + 1][1]
        if not merchant or len(merchant) > 70 or \
                re.fullmatch(r"[\d\s%.,-]+", merchant) or \
                not OFFER_HINT.search(text[:400]):
            continue
        if GENERIC_HEAD.match(merchant) or FEATURE_HEAD.search(merchant):
            continue
        low = text[:500].lower()
        if "only for employees" in low or "employees only" in low:
            continue
        if ("interest rate" in low[:200] or "emi" in low[:200]) and \
                not re.search(r"discount|cashback|bogo|% off|buy 1 get",
                              low[:400]):
            continue
        first_pct = re.search(r"(\d+(?:\.\d+)?)\s*%", text[:60])
        if first_pct and float(first_pct.group(1)) == 0 and not re.search(
                r"discount|cashback|bogo|\boff\b", low[:80]):
            continue  # bare 0% is EMI/interest, not a discount
        offer = make_offer(cfg, merchant + " — " + snippet(text, 90),
                           text, page_url, og_content(page_html, "image"),
                           checked)
        if offer:
            offer["merchant"] = merchant
            if not offer["validTo"] and page_valid_to and \
                    cfg.get("pageValidity"):
                offer["validFrom"], offer["validTo"] = page_valid_from, page_valid_to
                if offer["validTo"] < date.today().isoformat():
                    continue
            offers.append(offer)
        if len(offers) >= MAX_OFFERS_PER_PROVIDER:
            break
    return offers


def _name_offer_pairs(cfg, page_html, page_url, checked):
    offers = []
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
    return offers


def _table_offers(cfg, page_html, page_url, checked):
    """Merchant table rows: [serial?] Merchant | Offer | Duration | ...
    A short cell that is just a date is that row's stated end date."""
    offers = []
    page_valid_from, page_valid_to = validity(strip_tags(page_html))
    for row in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", page_html):
        cells = [strip_tags(c) for c in
                 re.findall(r"(?is)<td[^>]*>(.*?)</td>", row)]
        cells = [c for c in cells if c]
        if cells and re.fullmatch(r"\d{1,3}\.?|sl\.?|#", cells[0], re.I):
            cells = cells[1:]
        if len(cells) < 2 or not OFFER_HINT.search(" ".join(cells)):
            continue
        merchant = cells[0][:70]
        if len(cells) >= 4 and re.search(
                r"lifestyle|dining|healthcare|travel|shopping|"
                r"entertainment|automobile|hotel|restaurant|jewellery|"
                r"education|grocery", cells[0], re.I) and \
                OFFER_HINT.search(cells[2]):
            merchant = cells[1][:70]
        if GENERIC_HEAD.match(merchant) or FEATURE_HEAD.search(merchant) or \
                re.search(r"merchant name|partner name|discount partners|"
                          r"overall discount", merchant, re.I):
            continue
        if "only for employees" in " ".join(cells).lower():
            continue
        suffix = next((c for c in cells[1:]
                       if re.search(r"%|bogo|cashback|buy 1 get|discount",
                                    c, re.I)), cells[1])
        if re.fullmatch(r"0\s*%", suffix) and not re.search(
                r"discount|cashback|bogo|\boff\b",
                " ".join(cells).lower()):
            continue  # bare 0% table row is EMI/interest
        offer = make_offer(cfg, merchant + " — " + suffix[:90],
                           " ".join(cells), page_url, None, checked)
        if not offer:
            continue
        offer["merchant"] = merchant
        for cell in cells[1:]:
            if len(cell) <= 30:
                dates = parse_dates(cell)
                if dates:
                    offer["validTo"] = max(dates).isoformat()
                    break
        if not offer["validTo"] and cfg.get("pageValidity") and page_valid_to:
            offer["validFrom"], offer["validTo"] = page_valid_from, page_valid_to
        if offer["validTo"] and offer["validTo"] < date.today().isoformat():
            continue  # row's stated end date already passed
        offers.append(offer)
        if len(offers) >= MAX_OFFERS_PER_PROVIDER:
            break
    return offers


def parse_blocks(cfg, page_html, page_url, checked):
    """Merchant offers listed on one page."""
    if cfg.get("preferTable"):
        offers = _table_offers(cfg, page_html, page_url, checked)
        if len(offers) >= 3:
            return offers
        return offers + _heading_offers(cfg, page_html, page_url, checked)
    offers = _heading_offers(cfg, page_html, page_url, checked)
    if not offers:
        offers = _name_offer_pairs(cfg, page_html, page_url, checked)
    if not offers:
        offers = _table_offers(cfg, page_html, page_url, checked)
    return offers


def collect_provider(cfg, report):
    name = cfg["provider"]
    rep = report[name] = {"kind": cfg["kind"], "base": cfg["base"],
                          "mode": cfg["mode"]}
    checked = now_dhaka().strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
    time.sleep(DELAY_SECONDS)
    robots = Robots(cfg["base"])
    rep["robots"] = robots.note
    offers, seen_titles, seen_merchants = [], set(), set()

    def add(offer):
        if not offer or len(offers) >= MAX_OFFERS_PER_PROVIDER:
            return
        if offer["title"].lower() in seen_titles:
            return
        merchant_key = (offer["merchant"].lower(), offer["type"])
        if len(offer["merchant"]) > 3 and merchant_key in seen_merchants:
            return
        seen_titles.add(offer["title"].lower())
        seen_merchants.add(merchant_key)
        offers.append(offer)

    def safe_fetch(url):
        if robots.allows(url) is False:
            rep.setdefault("robots_disallowed", []).append(url)
            return None, None
        time.sleep(DELAY_SECONDS)
        try:
            final_url, text = fetch(url)
        except Exception as exc:
            # One gentle retry for dropped connections (many BD bank
            # sites reset the first connection); never for 403s.
            if type(exc).__name__ not in ("RemoteDisconnected",
                                          "IncompleteRead",
                                          "ConnectionResetError"):
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: {type(exc).__name__} {exc}"[:160])
                return None, None
            time.sleep(3)
            try:
                final_url, text = fetch(url)
            except Exception as exc2:
                rep.setdefault("fetch_errors", []).append(
                    f"{url}: {type(exc2).__name__} {exc2} "
                    f"(after one retry)"[:160])
                return None, None
        # Soft bot-wall pages (HTTP 200 with a sorry/captcha notice):
        # report as blocked, never try to get around them.
        plain = strip_tags(text)
        if len(plain) < 1500 and re.search(
                r"we'?re so sorry|access denied|attention required|"
                r"just a moment|verify you are human|are you a robot|"
                r"captcha|request blocked", plain[:800], re.I):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: bot-wall/block page served (not bypassed)")
            return None, None
        if host_key(final_url) != host_key(url) and \
                host_key(final_url) != host_key(cfg["base"]) and \
                host_key(final_url) not in cfg.get("allowHosts", ()) and \
                not host_key(final_url).endswith("." + host_key(cfg["base"])):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: redirected to unrelated host {host_key(final_url)}")
            return None, None
        return final_url, text

    # (url, allow_blocks): seeds are single-offer pages; links discovered
    # in auto mode may be merchant-list pages, so blocks are tried first.
    detail_urls = [(u, False) for u in cfg.get("seeds") or []]
    for listing in cfg["listings"]:
        final_url, page = safe_fetch(listing)
        if page is None:
            continue
        if cfg["mode"] in ("blocks", "auto"):
            for offer in parse_blocks(cfg, page, final_url, checked)[:MAX_BLOCKS_PER_LISTING]:
                add(offer)
            # A blocks page may itself be a single-offer page too
            # (never the homepage: its title/text are generic).
            if not offers and cfg["mode"] == "blocks" and \
                    urllib.parse.urlparse(final_url).path.strip("/"):
                add(make_offer(cfg, page_title(page), strip_tags(page),
                               final_url, og_content(page, "image"), checked))
        if cfg["mode"] in ("detail", "auto"):
            for link in find_links(page, final_url, cfg["linkPattern"],
                                   cfg.get("allowHosts", ())):
                if link.rstrip("/") != listing.rstrip("/") and \
                        link not in [u for u, _ in detail_urls]:
                    detail_urls.append((link, cfg["mode"] == "auto"))
    rep["detail_pages_found"] = len(detail_urls)
    max_detail = cfg.get("maxDetail",
                         5 if cfg["mode"] == "auto" else MAX_DETAIL_PAGES)
    fetched = 0
    for url, allow_blocks in detail_urls:
        if len(offers) >= MAX_OFFERS_PER_PROVIDER or fetched >= max_detail:
            break
        if cfg["mode"] == "auto" and len(offers) >= 8:
            break  # listing already gave a full merchant list
        fetched += 1
        final_url, page = safe_fetch(url)
        if page is None:
            continue
        text = strip_tags(page)
        if len(text) < 200:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: little/no text in fetched HTML (JS-rendered?)")
            continue
        if allow_blocks:
            blocks = parse_blocks(cfg, page, final_url, checked)
            if len(blocks) >= 2:
                for offer in blocks[:MAX_BLOCKS_PER_LISTING]:
                    add(offer)
                continue
        title = page_title(page)
        if len(title) < 8:  # slug fallback, e.g. Nagad Islamic pages
            slug = urllib.parse.urlparse(final_url).path.rstrip("/").split("/")[-1]
            title = slug.replace("-", " ").strip().title()
        if FEATURE_HEAD.search(title) or GENERIC_HEAD.match(title.strip()):
            continue
        if re.fullmatch(r"(welcome to )?" + re.escape(cfg["provider"]) +
                        r"( plc| limited| ltd\.?)?", title.strip(), re.I):
            continue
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


SKIPPED = {
    "HSBC Bangladesh": {
        "kind": "Bank Card", "offers_extracted": 0,
        "status": "skipped: HSBC retail banking in Bangladesh is being "
                  "wound down; card benefits discontinued (official notice)",
    },
    "Citibank N.A. Bangladesh": {
        "kind": "Bank Card", "offers_extracted": 0,
        "status": "skipped: no official Citibank Bangladesh retail "
                  "card/offers site found via web search 2026-12-28",
    },
}


def _write_payload(report, offers):
    order = {c["provider"]: i for i, c in enumerate(PROVIDERS)}
    offers = sorted(offers, key=lambda o: order.get(o["provider"], 999))
    ordered_report = {name: report[name] for name in order
                      if name in report}
    for name, rep in report.items():
        ordered_report.setdefault(name, rep)
    payload = {
        "generatedAt": now_dhaka().isoformat(),
        "note": "Real card/MFS offers fetched from official provider pages; "
                "validFrom/validTo=null means the page did not state dates.",
        "providerReport": ordered_report,
        "offers": offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


def collect_cards(only=None):
    """Collect all providers, or only the named ones (merged into the
    existing card_offers.json, replacing those providers). Results are
    written after every provider so a long run is never lost."""
    providers = [c for c in PROVIDERS if not only or c["provider"] in only]
    report, all_offers = {}, []
    if only and OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
            names = {c["provider"] for c in providers}
            report = {k: v for k, v in old.get("providerReport", {}).items()
                      if k not in names}
            all_offers = [o for o in old.get("offers", [])
                          if o.get("provider") not in names]
        except Exception:
            report, all_offers = {}, []
    report.update(SKIPPED)
    payload = None
    for cfg in providers:
        started = time.time()
        try:
            found = collect_provider(cfg, report)
            all_offers.extend(found)
            print(f"[cards] {cfg['provider']}: {len(found)} offers "
                  f"({time.time() - started:.0f}s)", flush=True)
        except Exception as exc:  # never let one provider kill the run
            report.setdefault(cfg["provider"], {})["status"] = \
                f"error: {type(exc).__name__} {exc}"
            report[cfg["provider"]].setdefault("offers_extracted", 0)
            print(f"[cards] {cfg['provider']}: ERROR {exc}", flush=True)
        payload = _write_payload(report, all_offers)
    return payload


def main(argv=None):
    import sys
    names = argv if argv is not None else sys.argv[1:]
    known = {c["provider"] for c in PROVIDERS}
    unknown = [n for n in names if n not in known]
    if unknown:
        raise SystemExit(f"unknown provider(s): {unknown}\n"
                         f"known: {sorted(known)}")
    payload = collect_cards(only=set(names) or None)
    print(json.dumps(payload["providerReport"], ensure_ascii=False, indent=2))
    print(f"\nTotal card/MFS offers: {len(payload['offers'])} -> {OUT}")


if __name__ == "__main__":
    main()
