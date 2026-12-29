#!/usr/bin/env python3
"""Missing Home/Electronics/Furniture sweep 2026-12-29. Robots-first, gentle,
max6 offers/shop, only old>new+photo+deep link. No bypass, no invented."""
import html as H, json, re, time, urllib.parse, urllib.request, urllib.error, urllib.robotparser, glob
from datetime import datetime, timedelta, timezone
from pathlib import Path
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36 OfferKhujiBD-collector/0.1"
DHAKA=timezone(timedelta(hours=6)); HERE=Path(__file__).parent
CHECKED=datetime.now(DHAKA).strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
# name, segment, website, area, note, keywords for link discovery
SHOPS=[
 # Furniture missing
 ("Hatim Furniture","furniture","https://hatimfurniturebd.com/","Nationwide outlets","340K FB; Wedding Festivibe up to 10% off till 31 Dec (FB 2026-12-03) - website prices to verify"),
 ("Opera Furniture","furniture","https://operafurniture.com.bd/","Mirpur, Dhaka","Est 2009, 100K FB, official site in brand posts"),
 ("HI-TECH Lifestyle & Furniture","furniture","https://www.hi-tech.com.bd/","Elephant Road, Dhaka","Listed in prior furniture research as verified, not attempted"),
 ("Legacy Furniture","furniture","https://legacyfurniturebd.com/","Gulshan/Chattogram","Est 1995, National Furniture Fair brand, 78K FB"),
 ("Ayoto Furniture","furniture","https://www.ayoto.com/","Dhaka","Modern European furniture crafted in BD, fair brand 2025/26"),
 ("Trendy Furniture","furniture","https://www.trendyfurnitureltd.com/","Dhaka","BD furniture brand site"),
 ("DesignAge Furniture","furniture","https://designage.com.bd/","Dhaka","Premium furniture BD site"),
 # Electronics subcat gaps: Oven=0, Kitchen/Washing thin in registry
 ("Gazi Home Appliance","electronics","https://gazihomeappliance.com/","Nationwide / Bijoy Nagar","Gazi Group; oven/air fryer/rice cooker/kitchen hood/gas stove - fills Oven/Kitchen"),
 ("TVH (TV Hut)","electronics","https://www.tvhut.com.bd/","Elephant Road, Dhaka / nationwide","Since 2017, 180K FB; TV/AC/fridge/washing/oven/kitchen"),
 ("Star Tech","electronics","https://www.startech.com.bd/","Nationwide","Existing gadget shop; appliance wing (TV/fridge/washing/oven/kitchen) not in electronics registry"),
 ("Enagor","electronics","https://enagor.com/","Online / nationwide","Electronics store, up to 18% off winter offer FB 2026-12-07; verify site identity on fetch"),
 ("Miyako","electronics","https://miyako.com.bd/","Nationwide","Existing 0-offer tile recheck; oven/kitchen specialist"),
 ("Vision","electronics","https://vision.com.bd/","Nationwide","Existing 0-offer tile recheck; TV/fridge/AC/washing/kitchen (PRAN-RFL)"),
 # Home & Decor / Lifestyle (no home segment in registry yet)
 ("Aarong Home","home","https://www.aarong.com/","Nationwide outlets / online","BRAC Aarong HOME/26 decor/bedding/lamp/ceramic; existing fashion tile, home wing new"),
 ("Jatra","home","https://www.jatrabangladesh.com/","Banani, Dhaka","Folk-art decor/home; site shows range, orders via FB/IG per guide"),
 ("Aranya","home","https://www.aranya.com.bd/","Banani, Dhaka / online","Natural-dye craft, kantha/home textiles"),
 ("Deshal","home","https://deshal.net/","Dhaka/Sylhet/Chattogram / online","Deshi lifestyle/decor"),
 ("RFL Best Buy","home","https://rflbestbuy.com/","Nationwide outlets","RFL houseware/kitchen/storage/decor; existing electronics tile, home wing new. NOT US Best Buy"),
 ("Living Room BD","home","https://livingroombd.com/","Online","Bedding/home-decor (bedsheets/comforters); existing furniture tile - belongs home"),
 ("Classical HomeTex","home","https://www.classicalhometex.com/","Online / nationwide","HOME TEX bedding, 110K FB"),
 ("Home Tex Bangladesh","home","https://www.hometexltd.com/","Elephant Road, Dhaka / online","Bedding/home textile; site FAQ says hometexltd.com is only official (hometexbd.com NOT imported - conflicting claim)"),
 ("KIAM Mart","home","https://kiammart.com/","Online / 64 districts","Official KIAM cookware/kitchenware online shop"),
 ("Monno Ceramic","home","https://monno-shop.com/","Banani/Elephant Road / online","Bone china/porcelain crockery, Shopify, 320K FB"),
 ("Shinepukur Ceramics","home","https://shinepukur.com/","Dhanmondi/Gulshan, Dhaka","BEXIMCO tableware/crockery leader, dealers nationwide"),
 ("Artisan Ceramics","home","https://artisan.com.bd/","Dhaka","Ceramic tableware manufacturer"),
 ("Bengal Fine Ceramics","home","https://bengalfineceramics.com/","Dhaka","Stoneware/tableware manufacturer"),
 ("Akij Tableware","home","https://akijbashir.com/","Dhaka","Akij tableware/ceramics (verify identity on fetch)"),
 ("Super Star (SSG)","home","https://ssgeshop.com/","Nationwide","Lighting/LED/fan; existing electronics tile, home-lighting recheck"),
 ("SmartDeal","home","https://smartdeal.com.bd/","Online / nationwide","Lighting/home electricals retailer (Super Star/SQ/Walton/MEP brands)"),
]
KEY={
 "furniture":re.compile(r'sofa|bed|chair|table|wardrobe|almirah|dining|furniture|sale|offer|discount|shop|product',re.I),
 "electronics":re.compile(r'\btv\b|television|fridge|refrigerator|freezer|\bac\b|air.?condition|oven|washing|kitchen|rice.?cooker|blender|air.?fryer|appliance|sale|offer|discount|shop|product',re.I),
 "home":re.compile(r'decor|home|lamp|light|bed|sheet|pillow|cushion|curtain|kitchen|cookware|crockery|ceramic|plate|dinner|mug|vase|sale|offer|discount|shop|product|collection',re.I),
}
def clean(s): return re.sub(r'\s+',' ',H.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip()
def num(s):
    if s is None: return None
    s=str(s).replace(',',''); m=re.search(r'\d+(?:\.\d+)?',s)
    return int(float(m.group())) if m else None
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'text/html,application/json'})
    with urllib.request.urlopen(req,timeout=25) as r:
        return r.geturl(),r.status,r.read(2500000).decode('utf-8','ignore')
def robots(base):
    rp=urllib.robotparser.RobotFileParser(); u=urllib.parse.urljoin(base,'/robots.txt')
    try:
        _,st,body=fetch(u)
        if '<html' in body[:500].lower(): return 'allow','robots.txt returned HTML (no rules) - treated allow, gentle'
        rp.parse(body.splitlines()); return rp,'rules read: '+clean(body)[:160]
    except urllib.error.HTTPError as e:
        if e.code==404: return 'allow','no robots.txt (404)'
        return None,f'robots HTTP {e.code} - skipped, not bypassed'
    except Exception as e:
        return None,f'robots fetch failed ({type(e).__name__}) - skipped, not bypassed'
def allowed(rp,url):
    if rp=='allow': return True
    try: return rp.can_fetch(UA,url)
    except: return True
def parse_pairs(page,page_url):
    out=[]
    patterns=[
      (r'<del[^>]*>(.*?)</del>.{0,500}?<ins[^>]*>(.*?)</ins>',1,2),
      (r'class=["\'][^"\']*(?:price-old|old-price|regular-price|price__regular|was-price|strike)[^"\']*["\'][^>]*>(.*?)</[^>]+>.{0,500}?class=["\'][^"\']*(?:price-new|new-price|sale-price|special-price|price__sale|current-price)[^"\']*["\'][^>]*>(.*?)</',1,2),
      # two taka amounts, old first (Gazi/Woo card style) - validated later by %/range
      (r'(?:৳|Tk\.?|BDT)(?:<!--.*?-->|\s)*([\d,]{3,}).{0,120}?(?:৳|Tk\.?|BDT)(?:<!--.*?-->|\s)*([\d,]{3,})',1,2),
    ]
    for pi,(pat,g1,g2) in enumerate(patterns):
        for m in re.finditer(pat,page,re.S|re.I):
            old=num(clean(m.group(g1))); new=num(clean(m.group(g2)))
            if not(old and new and old>new and 80<=new<=800000): continue
            disc=(old-new)*100/old
            if disc<2 or disc>85: continue
            if pi==2:
                ctx=page[max(0,m.start()-800):m.end()+800]
                if not re.search(r'%|off|sale|discount|del|strike|old',ctx,re.I): continue
            pre=page[max(0,m.start()-7000):m.start()]
            links=re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',pre,re.S|re.I)
            imgs=re.findall(r'<img[^>]+(?:data-src|data-lazy-src|src)=["\']([^"\']+)["\']',pre,re.I)
            if not links or not imgs: continue
            cand=[(h,t) for h,t in links if not any(x in h for x in ('javascript:','#','add-to-cart','/cart','/checkout','?add','/login','/account','product-category','/category/','/collections/'))]
            if not cand: continue
            href,title=cand[-1]; title=clean(title)
            if len(title)<4:
                alts=re.findall(r'alt=["\']([^"\']{4,})["\']',pre,re.I); title=clean(alts[-1]) if alts else title
            if len(title)<4: continue
            url=urllib.parse.urljoin(page_url,H.unescape(href))
            img=urllib.parse.urljoin(page_url,H.unescape(imgs[-1]))
            if not img.startswith('http') or 'placeholder' in img.lower() or img.lower().endswith('.svg'): continue
            if urllib.parse.urlparse(url).netloc!=urllib.parse.urlparse(page_url).netloc: continue
            out.append((title[:160],old,new,url,img))
    return out
def shopify(base,rp):
    url=urllib.parse.urljoin(base,'/products.json?limit=250')
    if not allowed(rp,url): return [],'shopify feed robots-disallowed'
    try:
        _,_,body=fetch(url); data=json.loads(body)
        if not isinstance(data,dict) or 'products' not in data: return [],'no shopify feed'
    except Exception as e: return [],f'no shopify feed ({type(e).__name__})'
    out=[]
    for p in data.get('products',[]):
        imgs=p.get('images') or []
        if not imgs: continue
        for v in p.get('variants',[]):
            old=num(v.get('compare_at_price')); new=num(v.get('price'))
            if old and new and old>new and v.get('available',True):
                out.append((p.get('title','')[:160],old,new,urllib.parse.urljoin(base,f"/products/{p.get('handle','')}"),imgs[0].get('src',''))); break
    return out,f"shopify feed products={len(data.get('products',[]))} discounted={len(out)}"
def category(seg,title,url):
    t=(title+' '+url).lower()
    if seg=='electronics':
        if re.search(r'oven|microwave|air.?fryer',t): return 'Oven'
        if re.search(r'washing',t): return 'Washing Machine'
        if re.search(r'fridge|refrigerator|freezer',t): return 'Fridge'
        if re.search(r'\bac\b|air.?condition|split',t): return 'AC'
        if re.search(r'\btv\b|television',t): return 'TV'
        if re.search(r'kitchen|rice|blender|kettle|cooker|hood|stove|mixer|grinder|toaster|geyser|fan|flask',t): return 'Kitchen'
        return 'Other'
    if seg=='furniture':
        if re.search(r'sofa|divan|recliner',t): return 'Sofa'
        if re.search(r'wardrobe|almirah|cupboard',t): return 'Wardrobe'
        if re.search(r'chair|stool',t): return 'Chair'
        if re.search(r'table|desk',t): return 'Table'
        if re.search(r'\bbed\b|bedroom',t): return 'Bed'
        return 'Other'
    # home
    if re.search(r'lamp|light|led|bulb',t): return 'Lighting'
    if re.search(r'bed ?sheet|bedsheet|bed cover|pillow|comforter|quilt|blanket|curtain|towel|mattress|বেডশিট|বালিশ',t): return 'Bedding'
    if re.search(r'kitchen|cookware|karai|frypan|pressure cooker|hotpot|gas stove|knife|chopping|storage|container|nonstick',t): return 'Kitchenware'
    if re.search(r'plate|dinner|ceramic|crockery|mug|cup|saucer|bowl|tea set|tableware|tumbler|glass set',t): return 'Crockery'
    return 'Decor'
# existing dedupe
existing_urls=set(); existing_shops=set()
for f in glob.glob(str(HERE/'*.json')):
    if 'missing_home_elec_furn' in f: continue
    try:d=json.load(open(f))
    except:continue
    off=d.get('offers',[]) if isinstance(d,dict) else []
    for o in off:
        if isinstance(o,dict):
            if o.get('sourceUrl'): existing_urls.add(o['sourceUrl'].rstrip('/'))
            if o.get('shopName'): existing_shops.add(o['shopName'].lower())
offers=[]; tiles=[]; report={}
for name,seg,base,area,note in SHOPS:
    rp,rob=robots(base); time.sleep(0.7)
    rep={'website':base,'segment':seg,'robots':rob,'note':note,'pagesFetched':[],'offers':0,'alreadyInRegistry':name.lower() in existing_shops}
    found=[]
    if rp is None:
        rep['status']='blocked/unreachable at robots.txt - tile only (website from search listing), not bypassed'
    else:
        sf,sfn=shopify(base,rp); rep['shopify']=sfn; found+=sf; time.sleep(0.7)
        pages=[base]
        # seed appliance path for Star Tech (discovered in search result, same domain)
        if 'startech' in base: pages.append('https://www.startech.com.bd/appliance')
        try:
            if allowed(rp,base):
                final,st,body=fetch(base); rep['pagesFetched'].append(final)
                rep['homepage_title']=clean(re.search(r'<title[^>]*>(.*?)</title>',body,re.S|re.I).group(1))[:140] if re.search(r'<title',body,re.I) else None
                rep['logo_candidates']=[urllib.parse.urljoin(final,H.unescape(x)) for x in re.findall(r'<img[^>]+(?:src|data-src)=["\']([^"\']*(?:logo)[^"\']*)["\']',body,re.I)][:3]
                found+=parse_pairs(body,final)
                links=[]
                for href,txt in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',body,re.S|re.I):
                    u=urllib.parse.urljoin(final,H.unescape(href))
                    if urllib.parse.urlparse(u).netloc!=urllib.parse.urlparse(final).netloc: continue
                    if KEY[seg].search(u+' '+clean(txt)):
                        if u not in pages and u not in links: links.append(u)
                links.sort(key=lambda u:0 if re.search(r'sale|offer|discount|oven|washing|kitchen|decor|bedding|crockery|sofa',u,re.I) else 1)
                pages+=links[:4]
            else: rep['status']='homepage robots-disallowed - not fetched'
        except Exception as e: rep['homepage_error']=f'{type(e).__name__}: {e}'[:160]
        for u in pages[1:6]:
            if not allowed(rp,u): continue
            try:
                time.sleep(0.7); final,st,body=fetch(u); rep['pagesFetched'].append(final)
                found+=parse_pairs(body,final)
            except Exception as e: rep.setdefault('page_errors',[]).append(f'{u}: {type(e).__name__}')
    seen=set(); kept=[]
    for title,old,new,url,img in found:
        vkey=(name.lower(),' '.join(title.lower().split()),new)
        if url.rstrip('/') in seen or vkey in seen or url.rstrip('/') in existing_urls: continue
        seen.add(url.rstrip('/')); seen.add(vkey)
        if seg=='furniture' and re.search(r'mattress|bed ?sheet|pillow|curtain|table ?lamp',title,re.I): continue
        if seg=='electronics' and (category(seg,title,url)=='Other' or re.search(r'router|lnb|antenna|cable',title,re.I)): continue
        if seg=='home' and re.search(r'\b(saree|panjabi|shirt|dress|shoe|phone|laptop)\b',title,re.I): continue
        kept.append((title,old,new,url,img))
    rep['discount_pairs_found']=len(found); rep['relevant_new']=len(kept)
    # diverse by category, max6
    kept_sorted=sorted(kept,key=lambda x:-(x[1]-x[2])/x[1])
    bycat={}
    for item in kept_sorted: bycat.setdefault(category(seg,item[0],item[3]),[]).append(item)
    selected=[]; 
    while len(selected)<6 and any(bycat.values()):
        for c in list(bycat):
            if bycat[c] and len(selected)<6: selected.append(bycat[c].pop(0))
    for title,old,new,url,img in selected:
        offers.append({'shopName':name,'brand':name,'segment':seg,'city':'Online','area':area,
          'category':category(seg,title,url),'title':title,'oldPrice':old,'newPrice':new,
          'discountPercent':round((old-new)*100/old),'validFrom':None,'validTo':None,
          'sourceType':'Website','sourceUrl':url,'imageUrl':img,
          'conditions':'দাম ও মেয়াদ shop-এর page-এ যাচাই করুন। +VAT প্রযোজ্য হতে পারে।',
          'lastChecked':CHECKED,'method':'missing-home-elec-furn collector: robots-checked public page/feed, old>new + photo + deep link','isReal':True})
    rep['offers']=len(selected)
    if 'status' not in rep:
        rep['status']=f'worked: {len(selected)} offers' if selected else 'currently no verifiable discount (no old>new pair with photo in fetched pages; single-price/JS/no sale) - honest tile only'
    report[name]=rep
    tile={'name':name,'segment':seg,'category':category(seg,name+' '+note,base),'website':base,'city':'Online','area':area,
          'offerCount':len(selected),'maxDiscountPercent':max([o['discountPercent'] for o in offers if o['shopName']==name],default=None),
          'note':note+(' | '+rep['status'] if not selected else '')}
    if rep.get('logo_candidates'): tile['logoUrl']=rep['logo_candidates'][0]
    if selected: tile['imageUrl']=selected[0][4]
    tiles.append(tile)
    print(name,seg,rep['status'],'pages',len(rep['pagesFetched']),'pairs',rep.get('discount_pairs_found'),rep.get('homepage_title'))
not_imported=[
 {"name":"JYSK","segment":"home","reason":"NOT in Bangladesh: no BD store/website found; JYSK areas served = Europe/Caucasus/Kuwait/UAE/Vietnam/Canada/Uruguay/Morocco etc (Wikipedia/LinkedIn 49 countries, BD absent). No tile invented."},
 {"name":"IKEA","segment":"home","reason":"No verified IKEA Bangladesh store/website found in sweep - not imported (verify before adding)."},
 {"name":"Kaaruj / Paakhi Home / Daybreak","segment":"home","reason":"Named in home-decor guide (jute lamps / bedding) but official BD website domain not verified in search - not imported, do not guess URL."},
 {"name":"Sharif Melamine","segment":"home","reason":"Kitchenware/melamine brand sold via retailers; official shop website not verified - not imported."},
 {"name":"Prestige Bangladesh (official)","segment":"home","reason":"Prestige cookware sold via Rokomari/retailers; official BD shop website not verified - not imported."},
 {"name":"Hometexbd.com","segment":"home","reason":"Conflicting official claim: hometexltd.com FAQ says it is the only official Home Tex site - hometexbd.com not imported to avoid duplicate/confusion."},
 {"name":"Konka / Hisense / TCL (BD official shops)","segment":"electronics","reason":"Brands sold via TVH/Pickaboo/Transcom etc; standalone verified BD official shop not confirmed in sweep - offers via retailers above, no brand tile invented."},
 {"name":"Walton Plaza / Singer BD / Samsung BD / Best Electronics / Butterfly","segment":"electronics","reason":"Already tiles in registry; prior run robots/homepage 403 blocked - not re-bypassed in this sweep."},
 {"name":"Otobi / Brothers / Transcom / Minister / Jamuna / Electra etc","segment":"furniture/electronics","reason":"Already have offers in registry - excluded from new offers (dedupe by sourceUrl), not re-imported."},
]
out={'generatedAt':CHECKED,
 'note':'Category completeness sweep: Furniture missing + Electronics TV/Fridge/AC/Oven/Washing/Kitchen (registry Oven=0, Kitchen/Washing thin) + new Home & Decor/Lifestyle segment (decor/lighting/bedding/kitchenware/crockery; no home segment existed). Offers only verifiable old>new+photo+deep link, max6/shop, segment electronics|furniture|home. Tiles=verified websites, 0-offer=honest no-discount. JYSK verified NOT in BD - see notImported.',
 'offers':offers,'tiles':tiles,'report':report,'notImported':not_imported}
(HERE/'missing_home_elec_furn.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('TOTAL offers',len(offers),'tiles',len(tiles))
from collections import Counter; print(Counter((o['segment'],o['category']) for o in offers)); print(Counter(o['shopName'] for o in offers))
