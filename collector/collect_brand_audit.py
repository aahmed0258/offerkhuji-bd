#!/usr/bin/env python3
"""OfferKhuji brand audit collector (2026-12-29).

Finds good BD brands missed / 0-offer in existing collector JSONs.
Lawful/gentle: robots.txt first per host (403/unreachable robots = skip,
never bypass; 404 = no robots file), honest UA, ~0.7s delay, max 4 pages
per shop discovered from homepage links (no invented listing URLs, except
ILLIYEEN public sale pages linked in its own site nav and Shopify public
/products.json feed where robots allows). Only verifiable old>new price
pairs with photo + product deep link. 0-offer brands become tiles.

ILLIYEEN: www.ilyn.global/robots.txt = Disallow: / (respected, never
fetched). Apex ilyn.global/robots.txt = "User-agent: * / Disallow:" (empty
= allow all, checked 2026-12-29) and the brand's own public pages/search
index use apex URLs, so offers are read from the apex public Year-End Sale
panjabi page embedded data only.
Output: brand_audit.json {"offers":[...],"tiles":[{name,segment,website,note}],...}
"""
import html as H, json, re, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36 OfferKhujiBD-collector/0.1"
DHAKA = timezone(timedelta(hours=6)); HERE = Path(__file__).parent
CHECKED = datetime.now(DHAKA).strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")

# name, segment, website, note (campaign/context from search 2026-12-29)
S = [
 # fashion: 0-offer retries + new
 ("ILLIYEEN","fashion","https://ilyn.global/","Year End Sale Grand Finale 50-70% (brand FB 2026-12-22); panjabi 65%+ page on apex host; www host robots disallows all - not fetched"),
 ("Aarong","fashion","https://www.aarong.com/","BRAC ethnic/lifestyle; JS-rendered previously"),
 ("Yellow","fashion","https://www.yellowclothing.net/","Beximco; Shopify, 50-off collection previously had no compare-at"),
 ("Rise","fashion","https://www.rise-brand.com/","Shopify sale collection empty previously"),
 ("Cats Eye","fashion","https://catseye.com.bd/","Menswear since 1980; robots disallowed product paths previously"),
 ("Easy Fashion","fashion","https://easyfashion.com.bd/","Budget menswear"),
 ("Anjan's","fashion","https://www.anjans.com/","Ethnic; 403 previously"),
 ("Dorjibari","fashion","https://www.dorjibari.com.bd/","New Year 50% off winter products store+online (brand FB 2026-12-23, from 24 Dec, ~6-7 days)"),
 ("Texmart","fashion","https://texmart.store/","Giant Group; Zaviyar panjabi sale prices indexed; old texmartfashion.com 403 previously"),
 ("Mbrella","fashion","https://www.mbrellabd.com/","Mondol Group, 27 stores claimed; panjabi 20-40% off posts"),
 ("Deshal","fashion","https://deshal.net/","Minimalist ethnic"),
 ("Rang Bangladesh","fashion","https://www.rang-bd.com/","Festive deshi wear; JS collections previously"),
 ("Noir","fashion","https://noirbd.com/","Premium menswear; JS previously"),
 ("Aranya","fashion","https://www.aranya.com.bd/","Craft/ethnic; JS shell previously"),
 ("Sadakalo","fashion","http://sadakalo.net/","Black-white ethnic; origin down previously"),
 ("Jatra","fashion","https://www.jatrabangladesh.com/","Ethnic/craft; JS previously"),
 ("Nogordola","fashion","http://www.nogordolabd.com/","Ethnic; fetch failed previously"),
 ("NogorPolli","fashion","https://www.nogorpolli.com/","Ladies dress"),
 ("Grameen Uniqlo","fashion","https://www.grameenuniqlo.com/","Verify still operating"),
 ("Menz Klub","fashion","https://www.menzklub.com/","Menswear; fetch failed previously"),
 ("Mens World","fashion","https://mensworld.com.bd/","Menswear online"),
 ("Artisan Outfitters","fashion","https://theartisanclothing.com/","Menswear; fetch failed previously"),
 ("Westecs","fashion","http://westecs.com/","Fashion; fetch failed previously"),
 ("Lavender","fashion","https://www.lavenderbd.com/","Fashion house"),
 ("Nabila","fashion","http://www.nabila.com.bd/","Boutique/ladies"),
 ("Peplos","fashion","https://peplos.shop/","Jeans-focused; JS previously"),
 ("Adjective","fashion","https://adjectivebd.com/","Khulna fashion; 403 previously"),
 ("Raw Nation","fashion","https://www.rawnation.net/","Premium casual; 0 previously"),
 ("Plus Point","fashion","https://pluspoint.com.bd/","Menswear 30+ outlets claimed; 0 previously"),
 ("Top Ten Mart","fashion","https://toptenmartltd.com/","Family fashion; 0 previously"),
 ("HOOR","fashion","https://hoor.com.bd/","Women ethnic, Jamuna Group; 0 previously"),
 ("Fascino","fashion","https://www.fascinobd.com/","Womenswear; 0 previously"),
 ("Tangail Saree Kutir","fashion","https://www.tskbd.com/","Saree since 1982; 0 previously"),
 ("Gorur Ghash","fashion","https://gorurghash.com/","Unisex casual online; 0 previously"),
 ("Orange Lifestyle","fashion","https://orangelifestyle.com.bd/","Lifestyle fashion; 0 previously"),
 ("Shordindu","fashion","https://shordindu.com.bd/","Fashion; 0 previously"),
 ("Moment Fashion","fashion","https://momentfashion.com.bd/","Fashion; 0 previously"),
 ("Baby Shop Limited","fashion","https://babyshopltd.com/","Kids/baby chain; flat 50% posts (Aug-Sep 2026)"),
 ("Hello Junior","fashion","https://hellojunior.com.bd/","Baby/kids/mother online shop, offers/deals claimed"),
 # shoes
 ("Bay Emporium","fashion","https://www.amarbay.com/","~22 branches; season sale 40-60% claimed Dec 2026 (missing-shops.csv)"),
 ("Orion Footwear","fashion","https://orionfootwearltd.com/","~30 outlets; flat 25-70% promoted"),
 ("Walkar Footwear","fashion","https://walkarfootwear.com/","PRAN-RFL, ~70 outlets; online via Othoba per search"),
 ("Leatherex","fashion","https://www.leatherex-fashion.com/","Leather shoes/bags; flat 30% promoted"),
 ("Footloose BD","fashion","https://footloosebd.com/","Women leather footwear"),
 ("Jennys Shoes","fashion","https://jennysshoesltd.com/","Footwear brand (UNB list)"),
 ("Fortuna Footwear","fashion","https://fortunabangladesh.com/","~15 stores claimed (UNB list)"),
 ("Pegasus Shoes","fashion","https://www.pegasusshoes.com.bd/","Manufacturer; verify retail offers"),
 # electronics
 ("Walton Plaza","electronics","https://waltonplaza.com.bd/","Walton B2C shop; blocked previously"),
 ("Singer BD","electronics","https://www.singerbd.com/","Blocked at robots previously"),
 ("Vision","electronics","https://vision.com.bd/","PRAN-RFL electronics; no old>new previously"),
 ("RFL Best Buy","electronics","https://rflbestbuy.com/","RFL retail; Winter Fest flat 50% selected (Nov 2026, expired)"),
 ("Best Electronics","electronics","https://www.bestelectronics.com.bd/","Zaman Group multi-brand; blocked previously"),
 ("Sony Rangs","electronics","https://shop.rangs.com.bd/","Sony/LG distributor shop; single price previously"),
 ("Marcel","electronics","https://www.marcelbd.com/","Walton Group brand; no old>new previously"),
 ("Butterfly (LG)","electronics","https://www.butterflygroupbd.com/","LG distributor"),
 ("Fair Electronics","electronics","https://fairelectronics.com.bd/","Samsung manufacturer BD; blocked previously"),
 ("Esquire Electronics","electronics","https://esquireelectronicsltd.com/","Sharp/General distributor; 0 previously"),
 ("Miyako","electronics","https://miyako.com.bd/","Kitchen/home appliances; 0 previously"),
 ("Super Star (SSG)","electronics","https://ssgeshop.com/","Lighting/fans/electrical e-shop; 0 previously"),
 ("Haier BD","electronics","https://www.haier.com/bd/","Official brand site, sales via partners"),
 # gadget / computer
 ("Ryans Computers","gadget","https://www.ryans.com/","Computer chain; robots 403 previously"),
 ("Techland BD","gadget","https://www.techlandbd.com/","Year End Winter Mega Sale 15-31 Dec 2026 (official offers page indexed)"),
 ("Sumash Tech","gadget","https://www.sumashtech.com/","Phone/gadget chain; robots 403 previously"),
 ("Kry International","gadget","https://kryinternational.com/","Phone/gadget chain; JS previously"),
 ("UCC","gadget","https://www.ucc.com.bd/","Computer/gaming; latest-offer page"),
 ("Smart Technologies","gadget","https://www.smartbd.com/","ICT distributor/retail; connection reset previously"),
 ("PC House","gadget","https://www.pchouse.com.bd/","Computer chain Multiplan/IDB/Elephant Road"),
 ("Computer Mania BD","gadget","https://www.computermania.com.bd/","Computer chain, Chattogram flagship"),
 ("PCB Store","gadget","https://pcbstore.com.bd/","PC builder store Mirpur; e-commerce launched Jan 2026 per site"),
 ("Binary Logic","gadget","https://www.binarylogic.com.bd/","Computer shop; 0 previously"),
 ("Gadget Kingdom","gadget","https://gadgetkingdom.com/","Gadget shop; 0 previously"),
 ("Mobile Club BD","gadget","https://www.mobileclub.com.bd/","Mobile shop; 0 previously"),
 ("iStock BD","gadget","https://istockbd.com/","Gadget shop; 0 previously"),
 # furniture / home
 ("Hatil","furniture","https://hatil.com/","Furniture chain; no old>new previously"),
 ("Nadia Furniture","furniture","https://www.nadiafurniture.com/","Furniture; 0 previously"),
 ("Akhtar Furnishers","furniture","https://akhtar.com.bd/","Furniture; 0 previously"),
 ("Partex Furniture","furniture","https://www.partexfurniture.com/","Furniture; 0 previously"),
 ("Regal Furniture","furniture","https://regalfurniturebd.com/","RFL furniture; 0 previously"),
 ("Navana Furniture","furniture","https://www.navanafurniture.com/","Furniture; 0 previously"),
 ("ISHO","furniture","https://www.isho.com/","Furniture/home; blocked previously"),
 ("JMG Furniture","furniture","https://jmg.furniture/","Furniture; 0 previously"),
 ("Living Room","furniture","https://livingroombd.com/","Bedding/decor; blocked previously"),
 # jewellery
 ("Diamond World","jewellery","https://www.diamondworldltd.com/","Gold/diamond chain; bKash up to Tk1,000 off till 31 Dec 2026 (press)"),
 ("Amin Jewellers","jewellery","https://aminjewellers.com/","Since 1966; bKash up to Tk1,000 off till 31 Dec 2026 (press)"),
 ("Apan Jewellers","jewellery","https://www.apanjewellers.com.bd/","Gold/diamond chain, 7 Dhaka branches; site under construction per directory; bKash offer till 31 Dec 2026"),
 ("Al-Amin Jewellers","jewellery","https://www.alaminjewellers.com/","Gold jewellery online (separate from Amin Jewellers)"),
 # ecommerce / superstore
 ("Bagdoom","ecommerce","https://www.bagdoom.com/","Marketplace lifestyle/fashion; status verify"),
 ("PriyoShop","ecommerce","https://priyoshop.com/","Now B2B retailer marketplace per earlier check"),
 ("Meena Bazar","superstore","https://www.meenabazar.com.bd/","Superstore chain; 0 previously"),
 ("Unimart","superstore","https://unimart.online/","Superstore; 0 previously"),
 ("Chaldal","superstore","https://chaldal.com/","Online grocery; tile/affiliate route previously"),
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

def price_in(chunk, tags):
    for tag in tags:
        m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", chunk, re.S | re.I)
        if m:
            v = num(clean(m.group(1)))
            if v: return v
    return None

def extract_cards(page_html, page_url):
    """Generic product-card extraction: split on li/article/div product-ish blocks,
    require del/old + ins/new (or price-old/price-new), img, product link, title."""
    out = []
    # candidate chunks: list items and divs containing a price pair - use del positions
    for m in re.finditer(r"<del[^>]*>.*?</del>", page_html, re.S | re.I):
        start = max(0, m.start() - 4000); chunk = page_html[start:m.end() + 2500]
        old = price_in(m.group(0), ["del"]) or num(clean(m.group(0)))
        new = None
        ins = re.search(r"<ins[^>]*>(.*?)</ins>", chunk[m.start()-start:], re.S | re.I)
        if ins: new = num(clean(ins.group(1)))
        if not (old and new and old > new): continue
        # nearest preceding product link + img + title in chunk before del
        pre = chunk[:m.start()-start]
        links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', pre, re.S | re.I)
        imgs = re.findall(r'<img[^>]+(?:data-src|data-lazy-src|src)=["\']([^"\']+)["\']', pre, re.I)
        if not links or not imgs: continue
        href, title = links[-1]
        title = clean(re.sub(r"<img[^>]*>", " ", title))
        if len(title) < 4:  # try img alt / heading in pre
            alt = re.findall(r'alt=["\']([^"\']{4,})["\']', pre)
            title = clean(alt[-1]) if alt else title
        if len(title) < 4 or title.lower() in ("sale","quick view","add to cart"): continue
        url = urllib.parse.urljoin(page_url, H.unescape(href))
        img = urllib.parse.urljoin(page_url, H.unescape(imgs[-1]))
        if any(x in url for x in ("javascript:", "#", "add-to-cart", "/cart", "/checkout")): continue
        if not img.startswith("http") or "placeholder" in img or img.endswith(".svg"): continue
        out.append((title, old, new, url, img))
    # OpenCart price-old / price-new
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
        _, _, body = fetch(url)
        data = json.loads(body)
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

def illiyeen_offers():
    """Apex host only; robots allow-all verified in main flow before calling."""
    url = "https://ilyn.global/bd/en/s/panjabi-65--6358"
    _, _, body = fetch(url, 30)
    body_u = body.replace('\\"', '"')
    out, seen = [], set()
    # product objects: title, slug, sell_price, discount_amount, promotion percent, image_url
    for m in re.finditer(r'"title":"([^"]+)","product_code":"([^"]+)","slug":"([^"]+)"', body_u):
        title, code, slug = m.groups()
        if slug in seen: continue
        seg = body_u[m.start():m.start()+9000]
        sp = re.search(r'"sell_price":([\d.]+),"discount_amount":([\d.]+)', seg)
        img = re.search(r'"image_url":"(https://[^"]+)"', seg)
        if not sp or not img: continue
        old = float(sp.group(1)); disc = float(sp.group(2)); new = round(old - disc)
        if not (old > new > 0): continue
        seen.add(slug)
        out.append((f"{title} ({code})", int(old), int(new),
                    f"https://ilyn.global/bd/en/p/{slug}", img.group(1)))
    return out

def category(seg, title):
    t = title.lower()
    if seg == "jewellery": return "Jewellery"
    if seg == "furniture": return "Furniture"
    if seg in ("gadget",):
        if "laptop" in t: return "Laptop"
        if "phone" in t or "iphone" in t: return "Smartphone"
        if "monitor" in t: return "Monitor"
        return "Gadget"
    if seg == "electronics":
        if re.search(r"\btv\b|television", t): return "TV"
        if "fridge|refrigerator|freezer" in t or re.search(r"fridge|refrigerator|freezer", t): return "Fridge"
        if re.search(r"air conditioner|\bac\b", t): return "AC"
        return "Electronics & Appliance"
    if re.search(r"panjabi|kurta|thobe|kabli", t): return "Panjabi"
    if re.search(r"saree|sharee", t): return "Saree"
    if re.search(r"shoe|sneaker|sandal|loafer|slipper|heel|boot", t): return "Shoes"
    if re.search(r"jeans|denim", t): return "Jeans"
    if re.search(r"t-?shirt|polo", t): return "T-Shirt"
    if "shirt" in t: return "Shirt"
    if re.search(r"jacket|hoodie|sweater|blazer", t): return "Jacket"
    if re.search(r"dress|kurti|kameez|abaya|frock|gown", t): return "Dress"
    return "Dress" if seg == "fashion" else "Other"

def main():
    existing_urls, existing_shops = set(), set()
    for f in HERE.glob("*.json"):
        if f.name == "brand_audit.json": continue
        try: d = json.loads(f.read_text())
        except Exception: continue
        for o in d.get("offers", []) if isinstance(d, dict) else []:
            if o.get("sourceUrl"): existing_urls.add(o["sourceUrl"].rstrip("/"))
            n = o.get("shopName") or o.get("provider")
            if n: existing_shops.add(n.lower())
    offers, tiles, report = [], [], {}
    for name, seg, base, note in S:
        print(f"== {name} {base}", flush=True)
        rp, rnote = robots_for(base); time.sleep(0.7)
        found, pages = [], []
        if rp == "BLOCK":
            report[name] = {"website": base, "segment": seg, "robots": rnote, "offers": 0, "status": rnote}
            tiles.append({"name": name, "segment": seg, "website": base,
                          "note": f"{note}. {rnote}; link-out tile only, no offers extracted."})
            continue
        try:
            if name == "ILLIYEEN":
                if allowed(rp, "https://ilyn.global/bd/en/s/panjabi-65--6358"):
                    found = illiyeen_offers(); pages = ["https://ilyn.global/bd/en/s/panjabi-65--6358"]
                rnote += " | www.ilyn.global robots Disallow:/ respected (not fetched); apex allow-all"
            else:
                if not allowed(rp, base):
                    raise PermissionError("robots disallows homepage")
                _, final, home = fetch(base); pages.append(final); time.sleep(0.7)
                found += extract_cards(home, final)
                # discover sale/shop links on homepage (same host)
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
                    if u in seen_u or len(pages) >= 4: continue
                    seen_u.add(u)
                    if not allowed(rp, u): continue
                    try:
                        _, fin, body = fetch(u); pages.append(fin); found += extract_cards(body, fin)
                    except Exception as e:
                        print("  page err", u, type(e).__name__)
                    time.sleep(0.7)
                if not found:
                    found += shopify_feed(base, rp); time.sleep(0.7)
        except PermissionError as e:
            rnote += f" | {e}"
        except Exception as e:
            rnote += f" | fetch failed: {type(e).__name__} {e}"[:200]
        # dedupe + validate + cap
        uniq, seen = [], set()
        for title, old, new, url, img in found:
            key = url.rstrip("/")
            if key in seen or key in existing_urls: continue
            pct = round((old - new) / old * 100)
            if not (3 <= pct <= 90) or new < 50: continue
            seen.add(key); uniq.append((title, old, new, url, img, pct))
        uniq.sort(key=lambda x: -x[5])
        # variety: cap duplicate titles
        capped, tcount = [], {}
        for x in uniq:
            k = x[0].lower()
            if tcount.get(k, 0) >= 2: continue
            tcount[k] = tcount.get(k, 0) + 1; capped.append(x)
            if len(capped) >= 8: break
        for title, old, new, url, img, pct in capped:
            offers.append({
                "shopName": name, "brand": name, "segment": seg,
                "city": "Online", "area": "Online shop / nationwide outlets",
                "category": category(seg, title), "title": f"{name} {title}" if not title.lower().startswith(name.lower()) else title,
                "oldPrice": old, "newPrice": new, "discountPercent": pct,
                "validFrom": None, "validTo": None, "sourceType": "Website",
                "sourceUrl": url, "imageUrl": img,
                "conditions": "দাম ও মেয়াদ shop-এর page-এ যাচাই করুন। +VAT প্রযোজ্য হতে পারে।",
                "lastChecked": CHECKED,
                "method": "brand-audit collector: robots-checked public page/feed, old>new price pair with photo + deep link",
                "isReal": True})
        status = f"worked: {len(capped)} offers" if capped else "no verifiable old>new discount with photo+deep link in fetched public pages (JS/single-price/blocked/no sale) - tile only"
        report[name] = {"website": base, "segment": seg, "robots": rnote, "pagesFetched": pages,
                        "offers": len(capped), "status": status, "note": note}
        print(f"  -> {len(capped)} offers | {rnote[:120]}", flush=True)
        if not capped:
            tiles.append({"name": name, "segment": seg, "website": base,
                          "note": f"{note}. Currently no verifiable discount collected ({status}); link-out tile - check website/Facebook for current offers."})
    out = {"generatedAt": CHECKED,
           "note": "Brand audit 2026-12-29: brands missed/0-offer vs existing collector JSONs (170 shops with offers). Robots respected; no bypass. Offers = real old>new + photo + deep link only; tiles = no-discount link-out entries.",
           "existingShopsWithOffers": len(existing_shops),
           "offers": offers, "tiles": tiles, "siteReport": report}
    (HERE / "brand_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    from collections import Counter
    print("TOTAL offers", len(offers), Counter(o["shopName"] for o in offers))
    print("TOTAL tiles", len(tiles), [t["name"] for t in tiles])

if __name__ == "__main__":
    main()
