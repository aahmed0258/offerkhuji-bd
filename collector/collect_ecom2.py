#!/usr/bin/env python3
"""OfferKhuji BD ecom2: popular discounted items, lawful routes only.
Daraz/Pickaboo/Cartup/Rokomari: affiliate pending/programme -> campaign
link-out tiles only, NO scraped product prices (terms/robots).
PriyoShop: B2B retailer marketplace -> tile only. AjkerDeal: unreachable
2026-12-29 (robots connection closed) -> tile flagged do-not-render.
Othoba/Shajgoj: robots Allow /, no anti-scraping clause found 2026-12-29
(prior check) -> real old>new cards, deduped vs ALL collector/*.json.
Schema = ecom_gadget_offers.json + description (=listing title, no invented
specs) + campaignUrl/renderTile on tiles. Gentle ~1 req/s, robots first.
Run: python3 collect_ecom2.py -> ecom2.json
"""
import glob, json, re, time, urllib.error, urllib.parse, urllib.robotparser
from collections import Counter
from datetime import datetime
from pathlib import Path
import collect_ecom_gadget as base

HERE = Path(__file__).parent
OUT = HERE / "ecom2.json"
CAP = 24

TILES = [
 {"shopName":"Daraz","segment":"ecommerce","url":"https://www.daraz.com.bd/",
  "campaignUrl":"https://www.daraz.com.bd/","campaign":"1.1 sale (25 Dec-5 Jan per Daraz BD Instagram 2026-12-28; no official campaign URL verified, homepage link-out)",
  "categories":["Gadget","Clothing","Shoes","Samsung store","Home","Beauty"],
  "affiliateStatus":"programme exists; Iqbal's application pending (verification code did not arrive, postponed 2026-12-28)",
  "affiliateUrl":"https://www.daraz.com.bd/wow/i/bd/help-pages/daraz-affiliate-program",
  "lawfulRoute":"affiliate links only after approval; agreement bars quoting prices/deals without written approval - no scraped offers",
  "robots":"allows / except checkout/customer/cart/catalog etc. (read 2026-12-29)","collectOffers":False,"renderTile":True},
 {"shopName":"Pickaboo","segment":"ecommerce","url":"https://www.pickaboo.com/",
  "campaignUrl":"https://www.pickaboo.com/product/year-end-sale","campaign":"Year-End Sale up to 70% off + Nagad cashback (official campaign page, search-verified 2026-12-29; end date not stated)",
  "categories":["Gadget","Smartphone","Samsung","TV","Home Appliance"],
  "affiliateStatus":"Affiliate Partner Programme exists (unique code/link); apply via footer 'Pickaboo Affiliate'",
  "affiliateUrl":None,
  "lawfulRoute":"affiliate code/link only; terms bar reproducing/copying/exploiting site content commercially - campaign link-out only",
  "robots":"allows / for * except catalog/customer/checkout etc. (read 2026-12-29)","collectOffers":False,"renderTile":True},
 {"shopName":"Cartup","segment":"ecommerce","url":"https://cartup.com/",
  "campaignUrl":"https://blog.cartup.com/cartup-year-end-sale-2026/","campaign":"Year End Sale 21-31 Dec 2026, up to 60% flat discount (official Cartup blog)",
  "categories":["Gadget","Clothing","Shoes","Smartphone","Daily Essentials"],
  "affiliateStatus":"affiliate programme on Affise (cartup.affise.com) + footer join link",
  "affiliateUrl":"https://cartup.affise.com/",
  "lawfulRoute":"affiliate links only; terms prohibit commercial use/copying without express written consent - campaign link-out only",
  "robots":"allows / except cart/checkout/auth/search/query strings (read 2026-12-29)","collectOffers":False,"renderTile":True},
 {"shopName":"Rokomari","segment":"ecommerce","url":"https://www.rokomari.com/",
  "campaignUrl":"https://www.rokomari.com/","campaign":"Quick Deal / Today's Deal / Clearance on homepage (third-party report Dec 2026; not scraped)",
  "categories":["Books","Stationery","Electronics"],
  "affiliateStatus":"affiliate portal exists (affiliate.rokomari.io); rates in dashboard only",
  "affiliateUrl":"https://affiliate.rokomari.io/",
  "lawfulRoute":"affiliate links only; robots.txt fetch connection closed 2026-12-29 (403 on earlier check) - skipped, not bypassed",
  "robots":"unreachable (connection closed) 2026-12-29; 403 earlier same day","collectOffers":False,"renderTile":True},
 {"shopName":"PriyoShop","segment":"ecommerce","url":"https://priyoshop.com/",
  "campaignUrl":"https://priyoshop.com/","campaign":None,
  "categories":["B2B retailer sourcing"],
  "affiliateStatus":"no public consumer affiliate programme found",
  "affiliateUrl":None,
  "lawfulRoute":"B2B MSME retailer marketplace, not a consumer offer source - tile only, no consumer offers",
  "robots":"404 (no robots.txt) 2026-12-29","collectOffers":False,"renderTile":True},
 {"shopName":"AjkerDeal","segment":"ecommerce","url":"https://ajkerdeal.com/",
  "campaignUrl":None,"campaign":None,
  "categories":["Fashion","Electronics","Home"],
  "affiliateStatus":"no public affiliate programme verified; third-party reports claim shutdown in 2026 (unverified on official source)",
  "affiliateUrl":None,
  "lawfulRoute":"not collected: robots.txt connection closed 2026-12-29 - skipped, not bypassed; verify platform is alive before rendering any tile",
  "robots":"unreachable (connection closed) 2026-12-29","collectOffers":False,"renderTile":False},
]

SITES = [
 {"shopName":"Othoba","segment":"ecommerce","base":"https://othoba.com/",
  "listings":["https://othoba.com/campaign","https://othoba.com/special-weekly-offer?pagenumber=2",
   "https://othoba.com/special-weekly-offer?pagenumber=3","https://othoba.com/signature-deals","https://othoba.com/special-weekly-offer",
   "https://othoba.com/buy1-get1","https://othoba.com/beauty-personal-care-4",
   "https://othoba.com/home-appliances-6","https://othoba.com/kitchen-dining-4",
   "https://othoba.com/home-decor-7","https://othoba.com/"],
  "note":"robots Allow / (admin/search/API disallowed); no anti-scraping clause found; signature-deals covers TV/smartphone/men fashion/appliance"},
 {"shopName":"Shajgoj","segment":"ecommerce","base":"https://shop.shajgoj.com/",
  "listings":["https://shop.shajgoj.com/product-category/offers",
   "https://shop.shajgoj.com/product-category/men",
   "https://shop.shajgoj.com/product-category/tools-accessories",
   "https://shop.shajgoj.com/product-category/mom-baby",
   "https://shop.shajgoj.com/product-category/personal-care",
   "https://shop.shajgoj.com/product-category/k-beauty",
   "https://shop.shajgoj.com/product-category/jewellery",
   "https://shop.shajgoj.com/product-category/makeup",
   "https://shop.shajgoj.com/product-category/skin",
   "https://shop.shajgoj.com/product-category/hair"],
  "note":"robots Allow / (account/checkout/api disallowed); no anti-scraping clause found; beauty/men/baby/tools/jewellery"},
]

CAT_RULES = [
 ("Baby & Kids", r"\bbaby\b|\bkids\b|diaper|\btoy"),
 ("Jewellery & Accessories", r"earring|necklace|bracelet|jewellery|jewelry|\bring\b"),
 ("Home & Kitchen", r"shoe rack|detergent|bedsheet|\btowel\b|\bmop\b|cleaning liquid"),
 ("Shoes & Footwear", r"\bshoes?\b|sneaker|sandal|slipper|footwear|loafer|\bboots?\b"),
 ("Clothing & Fashion", r"\bshirt\b|panjabi|t-shirt|\bpants?\b|jeans|\bdress\b|saree|kurti|hoodie|jacket|wallet|sunglass"),
 ("Smartphone & Gadget", r"smartphone|mobile phone|galaxy|samsung|iphone|earbud|headphone|speaker|charger|power bank|gadget|smart watch|neckband"),
 ("Electronics & Appliance", r"\btv\b|television|fridge|refrigerator|washing machine|blender|rice cooker|induction cooker|\bcooker\b|kettle|\biron\b|\bfan\b|geyser|heater|\boven\b|air condition|water purifier|vacuum|electronics|air fryer|mixer grinder"),
 ("Grocery & Food", r"milk powder|\brice\s*\d|\btea\s*\d"),
 ("Beauty & Personal Care", r"shower gloves|\bwash\b|kumkumadi|\bhoop\b|trimmer|shaver|straightener|razor|lipstick|lip balm|lip therapy|makeup|mascara|foundation|serum|shampoo|conditioner|\bhair\b|\bskin\b|face wash|sunscreen|sun gel|relief sun|perfume|fragrance|\bsoap\b|shower gel|body wash|\blotion\b|kajal|eyeliner|moistur|toothpaste|olive oil|cotton pad|cosmetic|\btoner\b|cleanser|booster|essence|acne|niacinamide|\bcream\b|\bgel\b|tea tree|rice toner|rice water|loose powder"),
 ("Grocery & Food", r"\brice\b|milk powder|\btea\b|coffee|snack|grocery|honey|spice|biscuit|noodle"),
 ("Home & Kitchen", r"kitchen|home decor|dining|cookware|frying pan|storage box"),
]
SELECT_ORDER = ["Smartphone & Gadget","Electronics & Appliance","Clothing & Fashion",
 "Shoes & Footwear","Beauty & Personal Care","Home & Kitchen",
 "Jewellery & Accessories","Baby & Kids","Grocery & Food","E-commerce"]
def recategorize(o):
    t=o["title"].lower()
    for cat,pat in CAT_RULES:
        if re.search(pat,t): o["category"]=cat; break
    else: o["category"]="E-commerce"
    o["description"]=o["title"]
    return o

def known_urls():
    urls,counts=set(),{}
    for p in sorted(glob.glob(str(HERE/"*.json"))):
        if Path(p)==OUT: continue
        try:
            d=json.loads(Path(p).read_text(encoding="utf-8"))
            found={o["sourceUrl"] for o in d.get("offers",[]) if isinstance(o,dict) and o.get("sourceUrl")}
        except Exception: found=set()
        if found: counts[Path(p).name]=len(found); urls|=found
    return urls,counts

def select(offers,cap=CAP):
    # popular proxy: discount depth, round-robin category, brand cap 3, dup-title cap 2
    offers=sorted(offers,key=lambda x:(-x["discountPercent"],-x["newPrice"]))
    by={}
    for o in offers: by.setdefault(o["category"],[]).append(o)
    out,brand,title,catn= [],Counter(),Counter(),Counter()
    caps={'Beauty & Personal Care':12,'Electronics & Appliance':8,'Smartphone & Gadget':6,'Clothing & Fashion':6,'Shoes & Footwear':6,'Home & Kitchen':6}
    order=SELECT_ORDER
    while len(out)<cap and any(by.get(c) for c in order):
        progressed=False
        for c in order:
            while by.get(c) and len(out)<cap:
                o=by[c].pop(0); progressed=True
                tk=" ".join(o["title"].lower().split()[:4])
                if brand[o["brand"].lower()]>=4 or title[tk]>=2 or catn[c]>=caps.get(c,4): continue
                brand[o["brand"].lower()]+=1; title[tk]+=1; catn[c]+=1; out.append(o); break
        if not progressed: break
    return out

def collect():
    known,counts=known_urls(); report={}; all_offers=[]; overlap_total=0
    for t in TILES:
        report[t["shopName"]]={"status":"campaign/link-out tile only - offers not scraped","offers_extracted":0,
          "segment":"ecommerce","affiliateStatus":t["affiliateStatus"],"lawfulRoute":t["lawfulRoute"],
          "robots":t["robots"],"campaignUrl":t["campaignUrl"],"renderTile":t["renderTile"]}
    for site in SITES:
        shop,base_url=site["shopName"],site["base"]
        rep={"listings":site["listings"],"offers_extracted":0,"segment":"ecommerce","note":site["note"]}
        rp=urllib.robotparser.RobotFileParser()
        try:
            _,_,rb=base.fetch(urllib.parse.urljoin(base_url,"/robots.txt"))
            rp.parse(rb.splitlines()); rep["robots"]="rules read, Allow /"
        except Exception as e:
            rep["robots"]=f"fetch failed ({e}); skipped"; rep["status"]="blocked at robots - skipped"
            report[shop]=rep; continue
        time.sleep(1); found=[]
        for url in site["listings"]:
            if not rp.can_fetch(base.UA,url):
                rep.setdefault("robots_disallowed",[]).append(url); continue
            try: status,final,body=base.fetch(url)
            except Exception as e:
                rep.setdefault("fetch_errors",[]).append(f"{url}: {e}"); time.sleep(1); continue
            if "Just a moment" in body[:2000] or len(body)<1000:
                rep.setdefault("fetch_errors",[]).append(f"{url}: challenge/shell - not bypassed"); time.sleep(1); continue
            po=[recategorize(o) for o in base.parse_page(site,body)]
            rep.setdefault("pages",[]).append({"url":url,"finalUrl":final,"bytes":len(body),"offers_on_page":len(po)})
            found.extend(po); time.sleep(1)
        dedup={}
        for o in found: dedup.setdefault(o["sourceUrl"],o)
        overlap=sorted(u for u in dedup if u in known)
        fresh=[o for u,o in dedup.items() if u not in known]
        selected=select(fresh)
        rep.update({"offers_found_total":len(dedup),"overlap_with_existing":len(overlap),
                    "offers_extracted":len(selected),
                    "status":f"worked: {len(selected)} new offers" if selected else "no new verifiable offers"})
        if overlap: rep["overlap_urls_sample"]=overlap[:10]
        overlap_total+=len(overlap); report[shop]=rep; all_offers.extend(selected)
        print(shop,rep["status"],"found",len(dedup),"overlap",len(overlap))
    data={"generatedAt":datetime.now(base.DHAKA).isoformat(),
      "note":("Ecom2 popular discounted items. Daraz/Pickaboo/Cartup/Rokomari/PriyoShop/AjkerDeal are "
              "campaign/link-out platformTiles ONLY - no scraped product prices (affiliate pending/terms/robots/B2B/unreachable; "
              "see ecom2-research.md). Real cards only from Othoba/Shajgoj (robots Allow /, link-out), "
              "photo+description(=listing title)+old/new price+deep link, deduped vs all collector/*.json "
              f"incl. prior 16 Othoba/Shajgoj ({overlap_total} overlapping sourceUrls dropped). "
              "validFrom/validTo=null = not stated on listing page."),
      "existingUrlCounts":counts,"overlapExcluded":overlap_total,
      "platformTiles":TILES,"siteReport":report,"offers":all_offers}
    OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    print("TOTAL",len(all_offers),"offers",Counter(o['shopName'] for o in all_offers),
          Counter(o['category'] for o in all_offers),"tiles",len(TILES),"overlap",overlap_total,"->",OUT)
    return data

if __name__=="__main__": collect()
