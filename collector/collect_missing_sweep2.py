#!/usr/bin/env python3
"""OfferKhuji missing-shop sweep 2 (2026-12-29).

Second deeper sweep beyond missing-shops-audit-2026-12-29.csv (100) and the
current 189-shop directory (also excluding shop-list.csv / missing-shops.csv /
gadget-list.csv names). Areas: Mirpur, Uttara, Dhanmondi, Banani, Gulshan,
Bashundhara City, Jamuna Future Park, New Market, Elephant Road, Bailey Road,
Chattogram, Sylhet, Rajshahi, Khulna. Categories: clothing/shoes/kids/
jewellery/gadget/export/non-brand popular with website or large FB.

Lawful/gentle: robots.txt first per host (403/unreachable robots = skip,
never bypass; 404 = no robots file), honest UA, ~0.7s delay, max 5 pages
per shop discovered from homepage links + Shopify public /products.json +
WooCommerce public Store API on_sale feed where robots allows.
Only verifiable old>new price pairs with photo + product deep link, max 6/shop.
Facebook-only shops are NEVER scraped: honest link-out tiles only.
Output: missing_sweep2.json {offers, tiles, report, ...}
Schema matches brand_audit.json offers/tiles, plus city/area/areaTags.
"""
import html as H, json, re, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36 OfferKhujiBD-collector/0.1"
DHAKA = timezone(timedelta(hours=6)); HERE = Path(__file__).parent
CHECKED = datetime.now(DHAKA).strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")

# (name, segment, city, area, areaTags, website_or_fb_link, note)
# website starting with "FB:" = Facebook-only tile, never fetched.
S = [
 # ---- fashion: website shops ----
 ("Dhakaiaa Jamdani","fashion","Dhaka","Jatrabari / Gauchia + online",["New Market","Online"],"https://dhakaiaajamdani.com/","Jamdani/katan saree maker-retailer; 2.4M FB followers stated in search 2026-12-29; wholesale+retail"),
 ("SHELAI","fashion","Dhaka","Banani / Gulshan / Dhanmondi / Mirpur-12",["Banani","Gulshan","Dhanmondi","Mirpur"],"https://shelai.com.bd/","Pakistani lawn/dress house since 2008; 820K FB followers stated; 4 outlets stated"),
 ("Choose Your Choice (CYC)","fashion","Dhaka","Mirpur-10 / Uttara / Gulshan Police Plaza / Chattogram Sanmar",["Mirpur","Uttara","Gulshan","Chattogram"],"https://chooseyourchoicebd.com/","Women kurti sets, made in BD; 520K FB followers stated; outlets Dhaka/Chattogram/Feni stated"),
 ("Masuda Borka Collection","fashion","Dhaka","Uttara / Bashundhara City",["Uttara","Bashundhara City"],"https://masudaborkacollection.com.bd/","Modest borka/hijab/abaya; 520K FB followers stated"),
 ("SIWAK","fashion","Dhaka","Bashundhara City / Bailey Road / Uttara / Dhanmondi / Mirpur-2 / Chattogram / Rajshahi",["Bashundhara City","Bailey Road","Uttara","Dhanmondi","Mirpur","Chattogram","Rajshahi"],"https://www.siwaklifestyle.com/","Mens panjabi/shirt/polo since 2015; showrooms Dhaka/Chattogram/Rajshahi/Cumilla stated on site"),
 ("Spark Gear","fashion","Dhaka","Gulshan / Dhanmondi / Banani / Sylhet / Rajshahi / Khulna",["Gulshan","Dhanmondi","Banani","Sylhet","Rajshahi","Khulna"],"https://sparkgear.com.bd/","Family clothing chain since 2008; nationwide outlets stated on site; site has dummy $ template prices - BDT pairs only accepted"),
 ("Celebrations","fashion","Dhaka","Gulshan Pink City / Bashundhara City / Jamuna Future Park / Uttara / Dhanmondi / Bailey Road / Chattogram Afmi",["Gulshan","Bashundhara City","Jamuna Future Park","Uttara","Dhanmondi","Bailey Road","Chattogram"],"https://www.celebrations.com.bd/","Ladies bag/shoe/clothing/jewellery lifestyle brand since 2002; 10+ outlets stated"),
 ("Dressy Dale","fashion","Dhaka","Gulshan / Banani / Dhanmondi",["Gulshan","Banani","Dhanmondi"],"http://www.dressi-dale.com/","Ladies fashion; outlets Rupayan Golden Age Gulshan, UAE Moitry Banani, Orchard Point Dhanmondi stated in directory"),
 ("Rajasthan","fashion","Dhaka","Dhanmondi / Bashundhara City / Uttara / Chattogram / Sylhet Zindabazar",["Dhanmondi","Bashundhara City","Uttara","Chattogram","Sylhet"],"https://rajasthanfamily.co/","Mens ethnic sherwani/panjabi since 2011, 20+ showrooms claimed; 200K FB followers stated; online 7% off stated Dec 2026"),
 ("Mustafa Mart","fashion","Dhaka","Bashundhara City / Uttara Centrepoint / Chattogram",["Bashundhara City","Uttara","Chattogram"],"https://mustafamart.com.bd/","Imported fashion/lifestyle department store; 200K FB followers stated"),
 ("Better One","fashion","Dhaka","Mirpur-10",["Mirpur"],"https://www.betteronebd.com/","Export denim/shirt/t-shirt menswear; 120K-260K FB followers stated (two pages); quality complaints in comments - verify before featuring"),
 ("SkyLar","fashion","Dhaka","Mirpur-10 Paris Road",["Mirpur"],"https://skylarbd.com/","Export-quality men/women clothing, own factory claimed; 110K FB followers stated"),
 ("Lifestyle Fashion","fashion","Dhaka","New Market Bonolota",["New Market"],"https://mylifestyle.shop/","Saree/ladies fashion New Market; 150K FB followers stated"),
 ("Casual Polo","fashion","Dhaka","Mohammadpur + online",["Online"],"https://www.casualpolostore.com/","Export-quality men+kids polo/t-shirt since 2014; flat 40% COD offer stated Oct 2026; 22K FB"),
 ("SMUG","fashion","Dhaka","Tejgaon + online",["Online"],"https://smugbd.com/","Export-quality polo/t-shirt men+kids; clearance prices on Rokomari stated"),
 ("Abaya and Gown","fashion","Dhaka","Gulshan Police Plaza / Panthapath / Khilgaon",["Gulshan"],"https://abayaandgown.com/","Abaya/borka/hijab/gown modest fashion; 3 outlets stated"),
 ("Finesse Lifestyle","fashion","Sylhet","Sylhet City Center, Zindabazar",["Sylhet"],"https://www.finesse.com.bd/","Clothing brand store Sylhet; cargo/t-shirt/shirt/dress"),
 ("Warda BD","fashion","Dhaka","Online",["Online"],"https://wardabd.com/","Panjabi/watch/gadget online store; panjabi up to 28% off stated on site"),
 ("Togor & Tweed","fashion","Dhaka","Online",["Online"],"https://togorandtweed.com/","Men/women panjabi/shirt/kurti online; popularity not stated - verify"),
 ("ZERO NINE","fashion","Dhaka","Dhaka showroom + online",["Online"],"https://www.zeronineglobal.com/","Mens clothing; sale up to 55% stated Dec 2026; 13K FB followers stated"),
 ("Wholesale Club","fashion","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"https://wholesaleclubltd.com/","Jamuna Group hypermarket (fashion/toys/electronics/grocery); 260K FB followers stated"),
 ("I Buy Secrets","fashion","Dhaka","Jamuna Future Park Wholesale Club",["Jamuna Future Park"],"https://www.ibuysecrets.com/","Innerwear destination; 250K FB followers stated"),
 ("Nabarupa","fashion","Khulna","New Market Road, Khulna",["Khulna"],"http://nabarupa.com/","Clothing/footwear store Khulna New Market area (place listing)"),
 ("Khulna Enterprise","fashion","Khulna","KDA New Market, Khulna",["Khulna"],"https://khulnanet24.com/","Ladies salwar kameez/three-piece; 'one of biggest showrooms in Khulna division' claimed in listing"),
 ("ZNR Export Fashion House","fashion","Dhaka","Uttara Sector-9",["Uttara"],"https://znrfashionhouse.com/","Export shirt/pant/jeans retail+wholesale Uttara; 16K FB followers stated"),
 # ---- shoes (fashion segment) ----
 ("Sandal 'n Shoe","fashion","Dhaka","Online",["Online"],"https://www.sandalnshoe.com/","Women/men shoes multi-brand (Moochie/Scholl/Red Tape/Bay/Bata); sale prices stated on site"),
 ("Kixxen","fashion","Dhaka","Online",["Online"],"https://kixxen.com/","Mens genuine leather shoes/loafers/boots online; sale prices stated on site"),
 ("BlackBole","fashion","Chattogram","Chattogram / Dhaka + online",["Chattogram","Online"],"https://blackbole.top/","Men/women/kids shoes 437 styles stated; try-on in Chattogram & Dhaka stated; deep discounts - verify authenticity claims"),
 # ---- fashion: Facebook-only tiles (no scraping) ----
 ("Vermilion","fashion","Dhaka","Dhanmondi / Mirpur-1 / Bailey Road",["Dhanmondi","Mirpur","Bailey Road"],"FB:https://www.facebook.com/vermiliongetdressed","Heritage saree/panjabi/dress/kurti; 190K FB; flat 50% outlet sale Oct-Nov 2026 stated (expired)"),
 ("AZ Midway Shop","fashion","Dhaka","Bailey Road Capital Siraj Center",["Bailey Road"],"FB:https://www.facebook.com/AZMidwayShop","Ladies saree/dress material; 190K FB followers stated"),
 ("Libaas Ethnic Wear","fashion","Chattogram","Sanmar Ocean City / Afmi Plaza",["Chattogram"],"FB:https://www.facebook.com/Libaas.pvt.ltd","Mens premium panjabi Chattogram malls; 16K FB followers stated"),
 ("Outfit Uttara","fashion","Dhaka","Uttara Sector-15",["Uttara"],"FB:","Export polo/shirt Uttara; 34K FB followers stated; page handle verify before linking"),
 ("Dhaka Export","fashion","Dhaka","Uttara Diabari / Mirpur",["Uttara","Mirpur"],"FB:","Export jeans/shirt/suit/kids; 24K FB followers stated; page handle verify before linking"),
 ("Sweater Mart Export House","fashion","Dhaka","Uttara Sector-12",["Uttara"],"FB:","Export mens shirt/jeans/trouser Uttara; 34K FB followers stated; page handle verify before linking"),
 ("Nijer Style Shop","fashion","Dhaka","Mirpur-10",["Mirpur"],"FB:","Budget mens shirt cart/shop Mirpur-10 metro; 37K FB followers stated; page handle verify before linking"),
 ("Fabulous Mega Mall","fashion","Sylhet","East Zindabazar, Sylhet",["Sylhet"],"FB:","Premium mens wear/jacket/sneakers Sylhet; 100K FB followers stated; page handle verify before linking"),
 ("B2B (Sylhet)","fashion","Sylhet","Millennium Shopping City, Zindabazar, Sylhet",["Sylhet"],"FB:https://www.facebook.com/B2B.9899","Mens t-shirt/jersey/shoes Sylhet; 130K FB followers stated; mixed quality comments - verify"),
 ("Paikari Bazar Brand Shop","fashion","Sylhet","East Zindabazar, Sylhet",["Sylhet"],"FB:","Family salwar kameez/panjabi/shoes Sylhet; 53K FB followers stated; page handle verify before linking"),
 ("Dubai Borka Fashion","fashion","Sylhet","Blue Water Shopping City, Zindabazar, Sylhet",["Sylhet"],"FB:https://www.facebook.com/dubaiborkafashionbd","Borka/abaya/hijab/gown; Sylhet outlet stated"),
 ("Fashion Mela Khulna","fashion","Khulna","KDA New Market, Khulna",["Khulna"],"FB:https://www.facebook.com/FashionMelakhl/","Ladies three-piece/abaya/lehenga Khulna; 15K FB followers stated"),
 ("Srizon's Outlook","fashion","Khulna","Baitun Nur Shopping Center, Khulna",["Khulna"],"FB:https://www.facebook.com/srizonsoutlook","Women/men fashion boutique Khulna (place listing, 4.7 rating stated)"),
 ("Selim Fashion House","fashion","Rajshahi","Shaheb Bazar, Rajshahi",["Rajshahi"],"FB:https://www.facebook.com/108575880871489/","Clothing shop Shaheb Bazar Rajshahi (directory listing)"),
 ("Peerless King of Dress","fashion","Rajshahi","RDA Market Shaheb Bazar, Rajshahi",["Rajshahi"],"FB:https://www.facebook.com/101345452096225/","Clothing shop RDA Market Rajshahi (directory listing)"),
 ("Tilottoma","fashion","Rajshahi","Shaheb Bazar Zero Point, Rajshahi",["Rajshahi"],"FB:https://www.facebook.com/1538163646486353/","Clothing shop Shaheb Bazar Rajshahi (directory listing)"),
 ("New Lalita Sharees","fashion","Dhaka","New Market Shop 31/32",["New Market"],"FB:","Saree shop Dhaka New Market; 37K FB followers stated; follower discount stated; page handle verify"),
 ("Adhara Srishti (অধরা সৃষ্টি)","fashion","Dhaka","New Market / Bonolota Kacha Bazar",["New Market"],"FB:","Saree boutique New Market; 130K FB followers stated; page handle verify before linking"),
 ("Rakhee Shoes","fashion","Dhaka","New Elephant Road, Bata Signal",["Elephant Road"],"FB:https://www.facebook.com/106925897721533/","Shoe shop Elephant Road (directory listing)"),
 ("StepUp Footwear","fashion","Dhaka","Elephant Road",["Elephant Road"],"FB:","Womens footwear; 246K FB followers stated in screenshot; fraud-alert post found - verify legitimacy/page before linking"),
 ("Style Echo","fashion","Dhaka","Bashundhara City",["Bashundhara City"],"FB:","Clothing shop in Bashundhara City bank partner list; link verify before adding"),
 # ---- kids ----
 ("Shoishob","kids","Dhaka","Jamuna Future Park / Bashundhara City / Bailey Road / Uttara Zam Zam",["Jamuna Future Park","Bashundhara City","Bailey Road","Uttara"],"https://shoishob.com.bd/","Kids fashion newborn-15y, 40+ stores claimed (Daily Star); 130K FB; Puja/pre-winter sale up to 60% stated Oct 2026"),
 ("Monowa Mart","kids","Dhaka","New Market City Complex",["New Market"],"https://monowamart.com/","Premium baby shop New Market; clothes/shoes/toys/gear; FB monowamart stated"),
 ("KIZZU BABY","kids","Dhaka","New Super Market, New Market",["New Market"],"FB:","Kids wear New Market shop 64; 12K FB followers stated; page handle verify before linking"),
 ("Mother's Mirror","kids","Dhaka","Bashundhara City",["Bashundhara City"],"FB:","Kids Islamic clothing by Masuda Borka Collection; 10K FB followers stated; page link verify"),
 ("Baby Blue or Pink Bird","kids","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Kids shop in Jamuna Future Park bank partner list; link verify before adding"),
 # ---- jewellery ----
 ("PC Chandra Jewellers","jewellery","Dhaka","Bashundhara City Level-7",["Bashundhara City"],"FB:https://www.facebook.com/pcchandrajewellers","Gold jewellery Bashundhara City; 70K FB followers stated"),
 ("Sharif Jewellers","jewellery","Dhaka","Bashundhara City Level-7",["Bashundhara City"],"FB:","Gold/silver jewellery Bashundhara City; 23K FB followers stated; page handle verify before linking"),
 ("Senco Jewellers","jewellery","Dhaka","Bashundhara City",["Bashundhara City"],"FB:https://www.facebook.com/sencoinbashundhara","Jewellery Bashundhara City since 1998 stated (LinkedIn); in City Bank partner list"),
 ("BC Sen Jewellers","jewellery","Dhaka","Pink City, Gulshan-2",["Gulshan"],"FB:https://www.facebook.com/bcsenbd","Gold bridal jewellery Pink City Gulshan; small current page, older 55K page also found - verify official page"),
 ("Kallyan Jewellers","jewellery","Dhaka","Pink City, Gulshan",["Gulshan"],"FB:","Jewellery Pink City Gulshan (place + bank partner list); link verify before adding"),
 ("Rajanigandha Jewellers","jewellery","Dhaka","Bashundhara City",["Bashundhara City"],"FB:","Jewellery in Bashundhara City bank partner list; link verify before adding"),
 ("Alankar Niketan","jewellery","Dhaka","Bashundhara City",["Bashundhara City"],"FB:","Jewellery in Bashundhara City bank partner list; link verify before adding"),
 ("Diamond Garden","jewellery","Dhaka","Bashundhara City",["Bashundhara City"],"FB:","Diamond jewellery in Bashundhara City bank partner list; link verify before adding"),
 ("New Heaven Jewellers","jewellery","Sylhet","Al Hamra Shopping City, Zindabazar, Sylhet",["Sylhet"],"FB:https://app.digitalvisitingcardbd.com/prodip-kumar-roy","Gold/silver jewellery Sylhet Al Hamra (place listing)"),
 ("Angarupa Jewellers","jewellery","Dhaka","Mouchak Market, Bailey Road area",["Bailey Road"],"FB:","Jewellery Mouchak Market (mall listing); link verify before adding"),
 # ---- gadget: website ----
 ("Nexus","gadget","Dhaka","Multiplan Elephant Road / BCS IDB Agargaon",["Elephant Road"],"https://www.nexus.com.bd/","PC/gaming/tech retailer Multiplan+BCS; 62K FB followers stated"),
 ("Tech World BD","gadget","Dhaka","Multiplan Centre, Elephant Road",["Elephant Road"],"https://techworld-bd.com/","Laptop/PC/gadget Multiplan; Dec PC-build gift/cash voucher stated on site"),
 ("Tech Mania BD","gadget","Dhaka","Multiplan Centre, Elephant Road",["Elephant Road"],"https://www.techmaniabd.com/","Computer shop Multiplan (BCS member list)"),
 ("Tech Link","gadget","Dhaka","Elephant Road",["Elephant Road"],"https://www.techlink.com.bd/","Computer shop Elephant Road (BCS member list)"),
 ("Gadgets Planet","gadget","Dhaka","Bashundhara City / Jamuna Future Park / Rajshahi Saheb Bazar",["Bashundhara City","Jamuna Future Park","Rajshahi"],"https://gadgetsplanetbd.com/","Laptop/gadget outlets Bashundhara/Jamuna/Rajshahi stated; City Bank FlexiBuy partner"),
 ("Khan Gadget","gadget","Rajshahi","Rajshahi",["Rajshahi"],"https://www.khangadget.com/","Laptop/gadget Rajshahi since 2012 claimed; 120K-150K FB followers stated"),
 ("SA Computers Rajshahi","gadget","Rajshahi","New Market, Rajshahi",["Rajshahi"],"https://www.sacomputersbd.com/","PC/laptop Rajshahi New Market; also sa-computers.com in ads - verify canonical domain"),
 ("Computer Village Agrabad","gadget","Chattogram","Agrabad, Chattogram",["Chattogram"],"https://computervillage.net/","Laptop/PC/networking Agrabad since 1998 claimed; distinct from Dhaka Computer Village in directory"),
 ("Khadin","gadget","Dhaka","Online",["Online"],"https://www.khadin.com/","Smart gadget online; up to 40% off stated Oct 2026; 19K FB followers stated"),
 # ---- gadget: FB / mall-list tiles ----
 ("Gadget 3","gadget","Dhaka","Jamuna Future Park Level-4",["Jamuna Future Park"],"FB:https://www.facebook.com/Gadget3Official","Phone/gadget Jamuna Future Park; multiple FB pages listed - verify official"),
 ("Flash Gadget Gang","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Mobile shop Jamuna Future Park (place + bank partner list); link verify before adding"),
 ("Phone Village","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Phone shop in Jamuna Future Park bank partner list; link verify before adding"),
 ("Mobile Park BD","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Mobile shop in Jamuna Future Park bank partner list; link verify before adding"),
 ("iStore (Jamuna)","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Apple/phone shop in Jamuna Future Park bank partner list; not iStock BD; link verify before adding"),
 ("Apple Tech BD","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Phone shop in Jamuna Future Park bank partner list; link verify before adding"),
 ("Kazi Gadget House","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Gadget shop in Jamuna Future Park bank partner list; link verify before adding"),
 ("Exchange Pro","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Phone exchange shop in Jamuna Future Park bank partner list; link verify before adding"),
 ("Decent Computer Shop","gadget","Chattogram","Central Shopping Complex, Chattogram",["Chattogram"],"FB:https://www.facebook.com/decentcomputerbdctg/","Computer/CCTV/laptop Chattogram (place listing)"),
 ("Smart Shop (gadget)","gadget","Dhaka","Online",["Online"],"FB:","Smartwatch/earbuds online; 110K FB followers stated; page handle verify before linking"),
]

def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.url, r.read(5_000_000).decode("utf-8", "ignore")

def robots_for(base):
    p = urllib.parse.urlparse(base)
    rurl = f"{p.scheme}://{p.netloc}/robots.txt"
    try:
        _, _, body = fetch(rurl, 15)
    except urllib.error.HTTPError as e:
        if e.code == 404: return None, "no robots.txt (404)"
        return "BLOCK", f"robots.txt HTTP {e.code} - skipped, not bypassed"
    except Exception as e:
        return "BLOCK", f"robots.txt unreachable ({type(e).__name__}) - skipped, not bypassed"
    if "<html" in body[:200].lower():
        return "BLOCK", "robots.txt returned HTML (challenge/parked?) - skipped, not bypassed"
    rp = urllib.robotparser.RobotFileParser(); rp.parse(body.splitlines())
    return rp, "robots read: " + re.sub(r"\s+", " ", body.strip())[:160]

def allowed(rp, url):
    return True if rp is None else rp.can_fetch(UA, url)

def num(s):
    if s is None: return None
    s = re.sub(r"[^\d.]", "", str(s).replace(",", ""))
    try:
        v = float(s); return int(v) if v == int(v) else v
    except Exception: return None

def clean(t):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()[:170]

def extract_cards(page_html, page_url):
    out = []
    for m in re.finditer(r"<del[^>]*>.*?</del>", page_html, re.S | re.I):
        start = max(0, m.start() - 4000); chunk = page_html[start:m.end() + 2500]
        old = num(clean(m.group(0)))
        ins = re.search(r"<ins[^>]*>(.*?)</ins>", chunk[m.start()-start:], re.S | re.I)
        new = num(clean(ins.group(1))) if ins else None
        if not (old and new and old > new): continue
        pre = chunk[:m.start()-start]
        links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', pre, re.S | re.I)
        imgs = re.findall(r'<img[^>]+(?:data-src|data-lazy-src|src)=["\']([^"\']+)["\']', pre, re.I)
        if not links or not imgs: continue
        href, title = links[-1]
        title = clean(re.sub(r"<img[^>]*>", " ", title))
        if len(title) < 4:
            alt = re.findall(r'alt=["\']([^"\']{4,})["\']', pre)
            title = clean(alt[-1]) if alt else title
        if len(title) < 4 or title.lower() in ("sale","quick view","add to cart"): continue
        url = urllib.parse.urljoin(page_url, H.unescape(href))
        img = urllib.parse.urljoin(page_url, H.unescape(imgs[-1]))
        if any(x in url for x in ("javascript:", "#", "add-to-cart", "/cart", "/checkout")): continue
        if not img.startswith("http") or "placeholder" in img or img.endswith(".svg"): continue
        out.append((title, old, new, url, img))
    for m in re.finditer(r'class=["\'][^"\']*price-old[^"\']*["\'][^>]*>([^<]+)<.*?class=["\'][^"\']*price-new[^"\']*["\'][^>]*>([^<]+)<', page_html, re.S | re.I):
        old, new = num(m.group(1)), num(m.group(2))
        if not (old and new and old > new): continue
        pre = page_html[max(0, m.start()-4000):m.start()]
        links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', pre, re.S | re.I)
        imgs = re.findall(r'<img[^>]+(?:data-src|src)=["\']([^"\']+)["\']', pre, re.I)
        if not links or not imgs: continue
        href, title = links[-1]; title = clean(re.sub(r"<img[^>]*>", " ", title))
        if len(title) < 4:
            alt = re.findall(r'alt=["\']([^"\']{4,})["\']', pre); title = clean(alt[-1]) if alt else title
        if len(title) < 4: continue
        out.append((title, old, new, urllib.parse.urljoin(page_url, H.unescape(href)),
                    urllib.parse.urljoin(page_url, H.unescape(imgs[-1]))))
    return out

def shopify_feed(base, rp):
    url = urllib.parse.urljoin(base, "/products.json?limit=100")
    if not allowed(rp, url): return []
    try:
        _, _, body = fetch(url); data = json.loads(body)
    except Exception:
        return []
    out = []
    for p in data.get("products", []):
        for v in p.get("variants", []):
            old, new = num(v.get("compare_at_price")), num(v.get("price"))
            if old and new and old > new and v.get("available", True):
                img = (p.get("images") or [{}])[0].get("src", "")
                if img:
                    out.append((clean(p.get("title")), old, new,
                                urllib.parse.urljoin(base, f"/products/{p.get('handle')}"), img))
                break
    return out

def woo_feed(base, rp):
    url = urllib.parse.urljoin(base, "/wp-json/wc/store/v1/products?on_sale=true&per_page=50")
    if not allowed(rp, url): return []
    try:
        _, _, body = fetch(url); data = json.loads(body)
    except Exception:
        return []
    if not isinstance(data, list): return []
    out = []
    for p in data:
        prices = p.get("prices") or {}
        minor = prices.get("currency_minor_unit", 2)
        try:
            old = int(prices.get("regular_price")) / (10 ** minor)
            new = int(prices.get("sale_price") or prices.get("price")) / (10 ** minor)
        except Exception:
            continue
        old = int(old) if old == int(old) else old
        new = int(new) if new == int(new) else new
        img = ((p.get("images") or [{}])[0].get("src") or "")
        if old and new and old > new and img and p.get("permalink"):
            out.append((clean(p.get("name")), old, new, p["permalink"], img))
    return out

def category(seg, title):
    t = title.lower()
    if seg == "jewellery": return "Jewellery"
    if seg == "kids":
        if re.search(r"shoe|sandal|sneaker", t): return "Kids Shoes"
        return "Kids Clothing"
    if seg == "gadget":
        if "laptop" in t: return "Laptop"
        if "phone" in t or "iphone" in t: return "Smartphone"
        if "monitor" in t: return "Monitor"
        if re.search(r"earbud|headphone|speaker|watch|power ?bank", t): return "Gadget Accessories"
        return "Gadget"
    if re.search(r"panjabi|kurta|thobe|kabli|sherwani|koti", t): return "Panjabi"
    if re.search(r"saree|sharee|jamdani|katan|benaroshi", t): return "Saree"
    if re.search(r"shoe|sneaker|sandal|loafer|slipper|heel|boot|mule", t): return "Shoes"
    if re.search(r"abaya|borka|hijab|niqab|khimar", t): return "Modest Fashion"
    if re.search(r"jeans|denim", t): return "Jeans"
    if re.search(r"t-?shirt|polo", t): return "T-Shirt"
    if "shirt" in t: return "Shirt"
    if re.search(r"jacket|hoodie|sweater|blazer", t): return "Jacket"
    if re.search(r"bag|clutch|purse", t): return "Bag"
    if re.search(r"dress|kurti|kameez|frock|gown|lehenga|three|3 ?piece|2 ?piece|lawn", t): return "Dress"
    return "Dress"

def main():
    existing_urls = set()
    for f in HERE.glob("*.json"):
        if f.name == "missing_sweep2.json": continue
        try: d = json.loads(f.read_text())
        except Exception: continue
        for o in d.get("offers", []) if isinstance(d, dict) else []:
            if o.get("sourceUrl"): existing_urls.add(o["sourceUrl"].rstrip("/"))
    offers, tiles, report = [], [], {}
    for name, seg, city, area, tags, base, note in S:
        print(f"== {name} {base}", flush=True)
        if base.startswith("FB:"):
            link = base[3:] or None
            tiles.append({"name": name, "segment": seg, "city": city, "area": area, "areaTags": tags,
                          "website": link,
                          "note": f"{note}. Facebook/mall-list only - no FB scraping; honest link-out tile, no offers extracted."})
            report[name] = {"website": link, "segment": seg, "city": city, "area": area, "areaTags": tags,
                            "robots": "not fetched (Facebook-only, no FB scraping)", "pagesFetched": [],
                            "offers": 0, "status": "tile only: Facebook/mall-list shop, link-out only", "note": note}
            continue
        rp, rnote = robots_for(base); time.sleep(0.7)
        found, pages = [], []
        if rp == "BLOCK":
            report[name] = {"website": base, "segment": seg, "city": city, "area": area, "areaTags": tags,
                            "robots": rnote, "pagesFetched": [], "offers": 0, "status": rnote, "note": note}
            tiles.append({"name": name, "segment": seg, "city": city, "area": area, "areaTags": tags,
                          "website": base, "note": f"{note}. {rnote}; link-out tile only, no offers extracted."})
            continue
        try:
            if not allowed(rp, base):
                raise PermissionError("robots disallows homepage")
            _, final, home = fetch(base); pages.append(final); time.sleep(0.7)
            found += extract_cards(home, final)
            host = urllib.parse.urlparse(final).netloc
            cands = []
            for href in re.findall(r'href=["\']([^"\']+)["\']', home):
                u = urllib.parse.urljoin(final, H.unescape(href))
                pu = urllib.parse.urlparse(u)
                if pu.netloc != host: continue
                if re.search(r"sale|offer|discount|deal|clearance|promo", pu.path, re.I): cands.append(u)
                elif re.search(r"^/(shop|collections|products|category|product-category)/?$", pu.path): cands.append(u)
            seen_u = set()
            for u in cands:
                u = u.split("#")[0]
                if u in seen_u or len(pages) >= 5: continue
                seen_u.add(u)
                if not allowed(rp, u): continue
                try:
                    _, fin, body = fetch(u); pages.append(fin); found += extract_cards(body, fin)
                except Exception as e:
                    print("  page err", u, type(e).__name__)
                time.sleep(0.7)
            if len(found) < 6:
                found += shopify_feed(base, rp); time.sleep(0.7)
            if len(found) < 6:
                found += woo_feed(base, rp); time.sleep(0.7)
        except PermissionError as e:
            rnote += f" | {e}"
        except Exception as e:
            rnote += f" | fetch failed: {type(e).__name__} {e}"[:200]
        uniq, seen = [], set()
        for title, old, new, url, img in found:
            key = url.rstrip("/")
            if key in seen or key in existing_urls: continue
            if not isinstance(old, int) or not isinstance(new, int): continue  # reject $99.99-style dummy/template prices
            pct = round((old - new) / old * 100)
            if not (3 <= pct <= 90) or new < 50 or old > 500000: continue
            if re.search(r"sample|demo product|placeholder|lorem", title, re.I): continue
            seen.add(key); uniq.append((title, old, new, url, img, pct))
        uniq.sort(key=lambda x: -x[5])
        capped, tcount = [], {}
        for x in uniq:
            k = x[0].lower()
            if tcount.get(k, 0) >= 2: continue
            tcount[k] = tcount.get(k, 0) + 1; capped.append(x)
            if len(capped) >= 6: break
        for title, old, new, url, img, pct in capped:
            offers.append({
                "shopName": name, "brand": name, "segment": seg,
                "city": city, "area": area, "areaTags": tags,
                "category": category(seg, title),
                "title": f"{name} {title}" if not title.lower().startswith(name.lower()) else title,
                "oldPrice": old, "newPrice": new, "discountPercent": pct,
                "validFrom": None, "validTo": None, "sourceType": "Website",
                "sourceUrl": url, "imageUrl": img,
                "conditions": "দাম ও মেয়াদ shop-এর page-এ যাচাই করুন। +VAT প্রযোজ্য হতে পারে।",
                "lastChecked": CHECKED,
                "method": "missing-sweep2 collector: robots-checked public page/feed, old>new price pair with photo + deep link",
                "isReal": True})
        status = f"worked: {len(capped)} offers" if capped else "no verifiable old>new discount with photo+deep link in fetched public pages (JS/single-price/blocked/no sale) - tile only"
        report[name] = {"website": base, "segment": seg, "city": city, "area": area, "areaTags": tags,
                        "robots": rnote, "pagesFetched": pages, "offers": len(capped),
                        "status": status, "note": note}
        print(f"  -> {len(capped)} offers | {rnote[:120]}", flush=True)
        if not capped:
            tiles.append({"name": name, "segment": seg, "city": city, "area": area, "areaTags": tags,
                          "website": base,
                          "note": f"{note}. Currently no verifiable discount collected ({status}); link-out tile - check website/Facebook for current offers."})
    out = {"generatedAt": CHECKED,
           "note": "Missing-shop sweep 2, 2026-12-29: additional verifiable popular shops NOT in missing-shops-audit-2026-12-29.csv (100), current 189 directory, shop-list.csv, missing-shops.csv or gadget-list.csv. Robots respected; no bypass; no FB scraping (FB-only = tile). Offers = real old>new + photo + deep link only, max 6/shop; tiles = honest no-discount link-out entries. Followers/discount claims only where search stated, in report notes.",
           "shopsChecked": len(S),
           "offers": offers, "tiles": tiles, "report": report}
    (HERE / "missing_sweep2.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print("TOTAL shops", len(S), "offers", len(offers), Counter(o["shopName"] for o in offers))
    print("TOTAL tiles", len(tiles), [t["name"] for t in tiles])
    print("offers by segment", Counter(o["segment"] for o in offers))
    print("tiles by segment", Counter(t["segment"] for t in tiles))

if __name__ == "__main__":
    main()
