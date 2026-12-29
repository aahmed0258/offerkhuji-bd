#!/usr/bin/env python3
"""Mall tenant sweep add-on: Jamuna Future Park, Bashundhara City, Uttara
markets (Centrepoint/Zam Zam/Amir/RAK), Chattogram Sanmar Ocean City + big
malls, Sylhet big malls, Malibagh Fortune/Mouchak, Dhanmondi Rapa/Shimanto,
Mirpur Sony Square, Bailey Road Center Point.
Reuses collect_missing_sweep2 robots/gentle extraction. Max 6 offers/shop.
FB-only = tile, no FB scraping. Output missing_sweep2_mall.json (merged later).
"""
import json, re, time, urllib.parse
from collections import Counter
from pathlib import Path
import collect_missing_sweep2 as base

HERE = Path(__file__).parent
# (name, segment, city, area, areaTags, website_or_FB, note)
S = [
 ("Live Shopping","fashion","Dhaka","Bashundhara City / Jamuna Future Park / Mirpur / Uttara / Chattogram / Sylhet / Rajshahi / Khulna",["Bashundhara City","Jamuna Future Park","Mirpur","Uttara","Chattogram","Sylhet","Rajshahi","Khulna"],"https://www.liveshopping.com.bd/","Mens fashion chain; 1.9M FB followers stated; 50% polo promo stated Jun 2026; outlets in 8 areas stated"),
 ("Brand Empire","fashion","Dhaka","Jamuna Future Park",["Jamuna Future Park","Banani"],"https://www.brandempirebd.com/","Premium international brands (Levi's/Nike/Puma/Adidas/Reebok/US Polo/Woodland) Jamuna shop 3C-042B; up to 40% off Levi's stated on site Dec 2026; Levi's official BD store also Banani/Jamuna via DBL"),
 ("Vogue by Prince","fashion","Dhaka","Jamuna Future Park / Bashundhara City / Bailey Road / Uttara Zam Zam / Mirpur Sony Square / Khulna",["Jamuna Future Park","Bashundhara City","Bailey Road","Uttara","Mirpur","Khulna"],"https://voguebyprince.com.bd/","Womens ethnic fashion; 310K FB followers stated; sale up to 40% stated 2026; many outlets stated on site"),
 ("Sultan Lifestyle","fashion","Dhaka","Jamuna Future Park (inside Splash) / Bashundhara City / Banani / Dhanmondi",["Jamuna Future Park","Bashundhara City","Banani","Dhanmondi"],"https://www.sultanlifestyle.com/","Mens panjabi/shirt/shoes; Splash Bangladesh online ordering via this site stated"),
 ("Nibir Fashion","fashion","Dhaka","Bashundhara City / Banani / Mirpur / Uttara / Chattogram / Gausia New Market",["Bashundhara City","Banani","Mirpur","Uttara","Chattogram","New Market"],"http://www.nibirfashion.com/","Womens bridal lehenga/saree/wedding dress; 1.8M FB followers stated"),
 ("Cloudy BD","fashion","Dhaka","Jamuna Future Park Level-3",["Jamuna Future Park"],"https://cloudybd.com/","Womens shoes/bags/dresses since 2022; 320K FB followers stated; Jamuna outlet opened late 2026, flat 40% opening offer stated"),
 ("Fashion For You","fashion","Dhaka","Jamuna Future Park / Gulshan Pink City",["Jamuna Future Park","Gulshan"],"https://fashionforyou.com.bd/","Premium Pakistani/Indian designer collections; 1.1M FB followers stated; BOGO offer stated Jul 2026"),
 ("Sapphire Bangladesh","fashion","Dhaka","Jamuna Future Park / Uttara Centrepoint",["Jamuna Future Park","Uttara"],"https://www.sapphirebgd.com/","Pakistani fashion label in BD via Closet Social; 130K FB followers stated; summer sale up to 40% stated Apr 2026"),
 ("Maria.B Bangladesh","fashion","Dhaka","Jamuna Future Park / Uttara Centrepoint / Gulshan Casablanca",["Jamuna Future Park","Uttara","Gulshan"],"https://www.mariabbd.com/","Pakistani designer label official BD stores via Closet Social, opened 2026 stated"),
 ("Sana Safinaz Bangladesh","fashion","Dhaka","Jamuna Future Park / Uttara Centrepoint",["Jamuna Future Park","Uttara"],"https://www.sanasafinazbd.com/","Pakistani designer label official BD stores via Closet Social; 110K FB followers stated"),
 ("Masculine","fashion","Dhaka","Bashundhara City",["Bashundhara City"],"https://masculine.com.bd/","Mens fashion; 210K FB followers stated; flat 50% online+outlet stated Jul 2026"),
 ("Westeen","fashion","Dhaka","Malibagh Fortune Shopping Mall, Mouchak",["Malibagh"],"http://westeen2006.com/","Mens smart-casual since 2006 stated; Fortune Mall Malibagh head office in directory"),
 ("Fusion Blu","fashion","Dhaka","Malibagh Fortune Shopping Mall, Mouchak",["Malibagh"],"http://www.fusion-blu.com/","Fashion label Fortune Mall Malibagh (LinkedIn listing)"),
 # FB / mall-list tiles
 ("Splash Bangladesh","fashion","Dhaka","Bashundhara City Level-8 / Jamuna Future Park Level-1",["Bashundhara City","Jamuna Future Park"],"FB:https://www.facebook.com/SplashBangladesh","International fast fashion; 1M FB followers stated; online ordering via sultanlifestyle.com stated - offers collected under Sultan Lifestyle, not duplicated here"),
 ("Milana","fashion","Dhaka","Jamuna Future Park Ground Floor",["Jamuna Future Park"],"FB:https://www.facebook.com/milainaofficial","Womens three-piece/Agha Noor; 1.4M FB followers stated; 40-50% off stated Jul 2026; stock-out complaints in comments"),
 ("Jotey","fashion","Dhaka","Bashundhara City / Jamuna Future Park",["Bashundhara City","Jamuna Future Park"],"FB:https://www.facebook.com/joteysharee","Exclusive saree/salwar kameez/sherwani house; 620K FB followers stated; FB Live selling Dec 2026 stated"),
 ("Exclusia","fashion","Dhaka","Gulshan Pink City / Uttara Centrepoint",["Gulshan","Uttara"],"FB:https://www.facebook.com/exclusiabangladesh","Womens curated ethnic since 2018; 420K FB followers stated; summer sale up to 70% in-store stated Jul 2026"),
 ("Foreign Collection Fashion House","fashion","Dhaka","Dhanmondi Rapa Plaza",["Dhanmondi"],"FB:https://www.facebook.com/Foreigncollectionbd","Ladies saree/dress Rapa Plaza Dhanmondi-27; 450K FB followers stated"),
 ("Sindon","fashion","Dhaka","Dhanmondi Rapa Plaza",["Dhanmondi"],"FB:https://www.facebook.com/sindonbd","Pakistani dress exclusive shop Rapa Plaza; 100K FB followers stated; up to 50% Oct 2026 stated (expired)"),
 ("BEAT","fashion","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Mens/womens clothing Jamuna; 290K FB followers stated; flat 70% Jamuna outlet stated Feb 2025; page handle verify before linking"),
 ("Grandeur","fashion","Dhaka","Jamuna Future Park Level-2",["Jamuna Future Park"],"FB:https://www.facebook.com/grssjfp","Womens kurta/saree boutique Jamuna (EBL merchant list); 50K FB followers stated"),
 ("Islamic Apparel BD","fashion","Dhaka","Bashundhara City Level-4",["Bashundhara City"],"FB:https://www.facebook.com/abayafatimaaisha","Abaya/modest clothing Bashundhara City shop-85 (place listing)"),
 ("Sports World","fashion","Dhaka","Jamuna Future Park Level-5",["Jamuna Future Park"],"FB:","Sportswear/fitness/shoes Jamuna Level-5, Reebok Cricket partnership stated 2025; link verify before adding"),
 ("Best Deal","fashion","Dhaka","Jamuna Future Park / Chattogram Sanmar Ocean City / Banglamotor",["Jamuna Future Park","Chattogram"],"FB:","Mens clothing chain outlets Jamuna/Sanmar/Banglamotor stated Dec 2026; website/page handle verify before linking"),
 ("Sultan Classic","fashion","Chattogram","Sanmar Ocean City / Finlay Square / Meridian Kohinoor City",["Chattogram"],"FB:","Mens panjabi/shirt/shoes Chattogram malls; 21K FB followers stated; page handle verify before linking"),
 ("Red Root","fashion","Chattogram","Sanmar Ocean City",["Chattogram"],"FB:","Clothing shop Sanmar Ocean City (mall listing Oct 2026); do not confuse with Mirpur redrootbd startup; link verify"),
 ("Irani Borka","fashion","Dhaka","Malibagh Fortune Shopping Mall, Mouchak",["Malibagh"],"FB:https://www.facebook.com/official.iraniborka","Abaya/borka house Fortune Mall Malibagh (directory listing)"),
 ("Handibazar","fashion","Dhaka","Jamuna Future Park Level-1",["Jamuna Future Park"],"FB:","Tenant in EBL Jamuna merchant list; category/link verify before adding"),
 ("Imranye","fashion","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Tenant in EBL Jamuna merchant list shop 3A-025; category/link verify before adding"),
 ("RG Lifestyle","fashion","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Tenant in EBL Jamuna merchant list shop 2A-33-35; link verify before adding"),
 ("Zebra Outfits","fashion","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Mens shirt/pant/shoes + ladies bags Jamuna; 27K FB followers stated; flat 30% shirts stated Sep 2026; page handle verify"),
 ("Gadget Zoo","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Electronics tenant Jamuna (mall directory Oct 2026); link verify before adding"),
 ("Express Gadget","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Mobile phone shop Jamuna/Progati Sarani (place listing); link verify before adding"),
 ("House of Tech","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Electronics tenant Jamuna (mall directory Oct 2026); link verify before adding"),
 ("Apple Park BD","gadget","Dhaka","Jamuna Future Park",["Jamuna Future Park"],"FB:","Electronics tenant Jamuna (mall directory Oct 2026); not Apple Gadgets (already in directory); link verify"),
 ("Aero Mans World","fashion","Sylhet","Al-Hamra Shopping City, Zindabazar, Sylhet",["Sylhet"],"FB:","Mens shirt/pant/panjabi Al-Hamra Sylhet (Sylhet directory); link verify before adding"),
 ("Gents Arts","fashion","Sylhet","Sylhet Millennium, Zindabazar",["Sylhet"],"FB:","Mens clothing Sylhet Millennium (Sylhet directory); link verify before adding"),
 ("Fashion Palace Sylhet","fashion","Sylhet","Blue Water Shopping City, Zindabazar, Sylhet",["Sylhet"],"FB:","Clothing Blue Water Sylhet (Sylhet directory); link verify before adding"),
 ("Dream Land","fashion","Dhaka","Malibagh Fortune Shopping Mall, Mouchak",["Malibagh"],"FB:","Men+kids fashion Fortune Mall Malibagh (directory listing); link verify before adding"),
 ("Monoroma","fashion","Dhaka","Malibagh Fortune Shopping Mall, Mouchak",["Malibagh"],"FB:","Saree/womens fashion Fortune Mall Malibagh (directory listing); link verify before adding"),
 ("Femela BD","fashion","Dhaka","Bailey Road Center Point",["Bailey Road"],"FB:","Womens clothing Bailey Road Center Point (mall listing, 100+ shops, kids wear focus); link verify"),
 ("Unique Footwears","fashion","Dhaka","Bailey Road Center Point",["Bailey Road"],"FB:","Shoe shop Bailey Road Center Point (mall listing); link verify before adding"),
 ("Astro Shoes","fashion","Dhaka","Bailey Road Center Point",["Bailey Road"],"FB:","Shoe shop Bailey Road Center Point (mall listing); link verify before adding"),
]

def main():
    existing_urls = set()
    for f in HERE.glob("*.json"):
        if f.name in ("missing_sweep2_mall.json",): continue
        try: d = json.loads(f.read_text())
        except Exception: continue
        if isinstance(d, dict):
            for o in d.get("offers", []):
                if o.get("sourceUrl"): existing_urls.add(o["sourceUrl"].rstrip("/"))
    offers, tiles, report = [], [], {}
    for name, seg, city, area, tags, baseurl, note in S:
        print(f"== {name} {baseurl}", flush=True)
        if baseurl.startswith("FB:"):
            link = baseurl[3:] or None
            tiles.append({"name": name, "segment": seg, "city": city, "area": area, "areaTags": tags,
                          "website": link,
                          "note": f"{note}. Facebook/mall-list only - no FB scraping; honest link-out tile, no offers extracted."})
            report[name] = {"website": link, "segment": seg, "city": city, "area": area, "areaTags": tags,
                            "robots": "not fetched (Facebook-only, no FB scraping)", "pagesFetched": [],
                            "offers": 0, "status": "tile only: Facebook/mall-list shop, link-out only", "note": note}
            continue
        rp, rnote = base.robots_for(baseurl); time.sleep(0.7)
        found, pages = [], []
        if rp == "BLOCK":
            report[name] = {"website": baseurl, "segment": seg, "city": city, "area": area, "areaTags": tags,
                            "robots": rnote, "pagesFetched": [], "offers": 0, "status": rnote, "note": note}
            tiles.append({"name": name, "segment": seg, "city": city, "area": area, "areaTags": tags,
                          "website": baseurl, "note": f"{note}. {rnote}; link-out tile only, no offers extracted."})
            continue
        try:
            if not base.allowed(rp, baseurl):
                raise PermissionError("robots disallows homepage")
            _, final, home = base.fetch(baseurl); pages.append(final); time.sleep(0.7)
            found += base.extract_cards(home, final)
            host = urllib.parse.urlparse(final).netloc
            cands = []
            for href in re.findall(r'href=["\']([^"\']+)["\']', home):
                u = urllib.parse.urljoin(final, base.H.unescape(href))
                pu = urllib.parse.urlparse(u)
                if pu.netloc != host: continue
                if re.search(r"sale|offer|discount|deal|clearance|promo", pu.path, re.I): cands.append(u)
                elif re.search(r"^/(shop|collections|products|category|product-category|brand)/?$", pu.path): cands.append(u)
            seen_u = set()
            for u in cands:
                u = u.split("#")[0]
                if u in seen_u or len(pages) >= 5: continue
                seen_u.add(u)
                if not base.allowed(rp, u): continue
                try:
                    _, fin, body = base.fetch(u); pages.append(fin); found += base.extract_cards(body, fin)
                except Exception as e:
                    print("  page err", u, type(e).__name__)
                time.sleep(0.7)
            if len(found) < 6:
                found += base.shopify_feed(baseurl, rp); time.sleep(0.7)
            if len(found) < 6:
                found += base.woo_feed(baseurl, rp); time.sleep(0.7)
        except PermissionError as e:
            rnote += f" | {e}"
        except Exception as e:
            rnote += f" | fetch failed: {type(e).__name__} {e}"[:200]
        uniq, seen = [], set()
        for title, old, new, url, img in found:
            key = url.rstrip("/")
            if key in seen or key in existing_urls: continue
            if not isinstance(old, int) or not isinstance(new, int): continue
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
                "category": base.category(seg, title),
                "title": f"{name} {title}" if not title.lower().startswith(name.lower()) else title,
                "oldPrice": old, "newPrice": new, "discountPercent": pct,
                "validFrom": None, "validTo": None, "sourceType": "Website",
                "sourceUrl": url, "imageUrl": img,
                "conditions": "দাম ও মেয়াদ shop-এর page-এ যাচাই করুন। +VAT প্রযোজ্য হতে পারে।",
                "lastChecked": base.CHECKED,
                "method": "mall-tenant sweep collector: robots-checked public page/feed, old>new price pair with photo + deep link",
                "isReal": True})
        status = f"worked: {len(capped)} offers" if capped else "no verifiable old>new discount with photo+deep link in fetched public pages (JS/single-price/blocked/no sale) - tile only"
        report[name] = {"website": baseurl, "segment": seg, "city": city, "area": area, "areaTags": tags,
                        "robots": rnote, "pagesFetched": pages, "offers": len(capped),
                        "status": status, "note": note}
        print(f"  -> {len(capped)} offers | {rnote[:120]}", flush=True)
        if not capped:
            tiles.append({"name": name, "segment": seg, "city": city, "area": area, "areaTags": tags,
                          "website": baseurl,
                          "note": f"{note}. Currently no verifiable discount collected ({status}); link-out tile - check website/Facebook for current offers."})
    out = {"generatedAt": base.CHECKED, "shopsChecked": len(S), "offers": offers, "tiles": tiles, "report": report}
    (HERE / "missing_sweep2_mall.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print("TOTAL shops", len(S), "offers", len(offers), Counter(o["shopName"] for o in offers))
    print("TOTAL tiles", len(tiles), [t["name"] for t in tiles])

if __name__ == "__main__":
    main()
