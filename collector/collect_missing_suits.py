#!/usr/bin/env python3
"""Missing suits/blazer/tailor collector 2026-12-29. Robots-first, gentle.
Only old>new + photo + deep link, max 8/shop, category Suit/Blazer/Tailor.
0-offer verified shops -> tiles. Blizzard/Tezzer: no verified BD suit shop
found in search (see report) - NOT invented; closest verified names
(The Blazer BD, Tazeer) reported separately, Tazeer no website found.
"""
import html as H, json, re, time, urllib.parse, urllib.request, urllib.error, urllib.robotparser
from datetime import datetime, timedelta, timezone
from pathlib import Path
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36 OfferKhujiBD-collector/0.1"
DHAKA=timezone(timedelta(hours=6)); HERE=Path(__file__).parent
CHECKED=datetime.now(DHAKA).strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
# name, website, city, area, note
SHOPS=[
 ("Top Ten Mart","https://toptenmartltd.com/","Dhaka","Nationwide outlets / online","VERIFIED: Top Ten Mart Ltd / Top Ten Fabrics & Tailors Ltd; suit/blazer fabrics + custom tailoring (Raymond etc), family fashion; homepage-top10 candidate"),
 ("The Blazer BD","http://www.theblazerbd.com/","Dhaka","Dhanmondi","Closest verified name to 'Blizzard' (NOT confirmed same): tailored suits since 2007, Daily Star + directory listings; website from listings"),
 ("Ferdous Tailors","https://www.ferdoustailors.com/","Dhaka","Panthapath/Gulshan/Kakrail/Kuril + Chattogram","Custom/bespoke suit tailor since 1980, multiple branches"),
 ("Faabrico","https://faabrico.com.bd/","Dhaka","Gulshan 2","Bespoke suit/blazer tailor; blazer tailoring from 10,500 BDT stated on site (single price, not discount)"),
 ("SEA SKY","https://seasky.com.bd/","Dhaka","15 outlets, 9 cities (site)","Suits/blazers formalwear, tailoring roots"),
 ("FIERO","https://fiero.com.bd/","Dhaka","Gulshan 2, Rangs Z Square","Bespoke/made-to-measure suits/blazers (TBS bespoke feature)"),
 ("Waasi Bespoke","https://waasibespoke.com/","Dhaka","Niketan, Gulshan","Bespoke suits (TBS bespoke feature)"),
 ("Dapper Bespoke","http://dapperbespoke.com/","Dhaka","Banani","Bespoke suits since 2014 (TBS/Daily Star)"),
 ("Elite Lifestyle","http://www.elitelifestylebd.com/","Dhaka","New Elephant Road","Premium fashion incl blazer (directory listing)"),
 ("The BB Express","https://www.bbexpress.com.bd/","Dhaka","Mirpur Industrial Zone","Popular suit/blazer shop, 130K FB followers, website in brand posts"),
 ("Splinter Park","https://splinterpark.com/","Dhaka","Outlets / online","Men's premium blazer/suit set listed online"),
 ("Fit Elegance","https://fitelegance.com/","Dhaka","Outlets / online","Formal blazer/suit combos, sale prices online (existing shop, suit-specific offers new)"),
 ("Blucheez","https://blucheez.fashion/","Dhaka","Outlets / online","Men's blazer & suit collection (existing shop, suit-specific offers new)"),
 ("Le Reve","https://www.lerevecraze.com/","Dhaka","Nationwide / online","Business formal/casual blazer category (existing shop, blazer offers new)"),
 ("Richman","https://richmanbd.com/","Dhaka","Nationwide / online","Men's slim-fit blazer/suit (existing shop, blazer offers new)"),
 ("Zurhem","https://www.zurhem.com/","Dhaka","Banani / Kuril","Bespoke suits/tuxedo/blazers, luxury label"),
 ("Cats Eye","https://catseye.com.bd/","Dhaka","Nationwide / online","Flat 15% off winter incl check blazer (brand FB 2026-12-22); website prices to verify"),
]
KEY=re.compile(r'suit|blazer|tuxedo|tailor|bespoke|fabric|coat',re.I)
def clean(s): return re.sub(r'\s+',' ',H.unescape(re.sub(r'<[^>]+>',' ',s or ''))).strip()
def num(s):
    if s is None: return None
    s=str(s).replace(',',''); m=re.search(r'\d+(?:\.\d+)?',s)
    return int(float(m.group())) if m else None
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=14) as r:
        return r.geturl(),r.status,r.read(2500000).decode('utf-8','ignore')
def robots(base):
    rp=urllib.robotparser.RobotFileParser(); u=urllib.parse.urljoin(base,'/robots.txt')
    try:
        _,st,body=fetch(u)
        if '<html' in body[:500].lower(): return rp,'robots.txt returned HTML (no rules) - treated allow, gentle'
        rp.parse(body.splitlines()); return rp,'rules read: '+clean(body)[:180]
    except Exception as e1:
        time.sleep(3)
        try:
            _,st,body=fetch(u)
            if '<html' in body[:500].lower(): return rp,'robots.txt returned HTML (no rules) - treated allow, gentle (retry)'
            rp.parse(body.splitlines()); return rp,'rules read (retry after transient failure): '+clean(body)[:160]
        except urllib.error.HTTPError as e:
            if e.code==404: return rp,'no robots.txt (404)'
            return None,f'robots HTTP {e.code} after retry - skipped, not bypassed'
        except Exception as e:
            return None,f'robots fetch failed ({type(e).__name__}) after retry - skipped, not bypassed'
def allowed(rp,url):
    try: return rp.can_fetch(UA,url)
    except: return True

def parse_pairs(page,page_url):
    out=[]
    # del/ins pairs (WooCommerce & generic)
    patterns=[
      r'<del[^>]*>(.*?)</del>.{0,400}?<ins[^>]*>(.*?)</ins>',
      r'class=["\'][^"\']*(?:price-old|old-price|regular-price)[^"\']*["\'][^>]*>([^<]+)<.*?class=["\'][^"\']*(?:price-new|new-price|sale-price|special-price)[^"\']*["\'][^>]*>([^<]+)<',
    ]
    for pat in patterns:
        for m in re.finditer(pat,page,re.S|re.I):
            old=num(clean(m.group(1))); new=num(clean(m.group(2) or (m.group(3) if m.lastindex and m.lastindex>=3 else '')))
            if not(old and new and old>new and 200<=new<=500000): continue
            pre=page[max(0,m.start()-6000):m.start()]
            links=re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',pre,re.S|re.I)
            imgs=re.findall(r'<img[^>]+(?:data-src|data-lazy-src|src)=["\']([^"\']+)["\']',pre,re.I)
            if not links or not imgs: continue
            # last product-ish link
            cand=[(h,t) for h,t in links if not any(x in h for x in ('javascript:','#','add-to-cart','/cart','/checkout','?add'))]
            if not cand: continue
            href,title=cand[-1]; title=clean(title)
            if len(title)<4:
                alts=re.findall(r'alt=["\']([^"\']{4,})["\']',pre,re.I); title=clean(alts[-1]) if alts else title
            if len(title)<4: continue
            url=urllib.parse.urljoin(page_url,H.unescape(href))
            img=urllib.parse.urljoin(page_url,H.unescape(imgs[-1]))
            if not img.startswith('http') or 'placeholder' in img or img.endswith('.svg'): continue
            out.append((title,old,new,url,img))
    return out

def shopify(base,rp):
    url=urllib.parse.urljoin(base,'/products.json?limit=250')
    if not allowed(rp,url): return [],'shopify feed robots-disallowed'
    try:
        _,_,body=fetch(url); data=json.loads(body)
    except Exception as e: return [],f'no shopify feed ({type(e).__name__})'
    out=[]
    for p in data.get('products',[]):
        title=p.get('title',''); handle=p.get('handle','')
        imgs=p.get('images') or []
        if not imgs: continue
        for v in p.get('variants',[]):
            old=num(v.get('compare_at_price')); new=num(v.get('price'))
            if old and new and old>new and v.get('available',True):
                out.append((title,old,new,urllib.parse.urljoin(base,f'/products/{handle}'),imgs[0].get('src','')))
                break
    note=f'shopify feed products={len(data.get("products",[]))}'
    # suit/blazer collections via public collections.json (max 2, gentle)
    try:
        curl=urllib.parse.urljoin(base,'/collections.json?limit=100')
        if allowed(rp,curl):
            time.sleep(0.7); _,_,cb=fetch(curl); cols=json.loads(cb).get('collections',[])
            rel=[c for c in cols if re.search(r'suit|blazer|tailor|fabric',c.get('handle','')+' '+c.get('title',''),re.I)][:2]
            note+=f'; suit collections={[c.get("handle") for c in rel]}'
            for c in rel:
                u=urllib.parse.urljoin(base,f"/collections/{c['handle']}/products.json?limit=100")
                if not allowed(rp,u): continue
                time.sleep(0.7); _,_,b2=fetch(u)
                for pr in json.loads(b2).get('products',[]):
                    imgs=pr.get('images') or []
                    if not imgs: continue
                    for v in pr.get('variants',[]):
                        o=num(v.get('compare_at_price')); n=num(v.get('price'))
                        if o and n and o>n and v.get('available',True):
                            out.append((pr.get('title',''),o,n,urllib.parse.urljoin(base,f"/products/{pr.get('handle','')}"),imgs[0].get('src',''))); break
    except Exception as e: note+=f'; collections check {type(e).__name__}'
    return out,note

offers=[]; tiles=[]; report={}
for name,base,city,area,note in SHOPS:
    rp,rob=robots(base); time.sleep(0.7)
    rep={'website':base,'segment':'fashion','category':'Suit/Blazer/Tailor','robots':rob,'note':note,'pagesFetched':[],'offers':0}
    found=[]
    if rp is None:
        rep['status']='blocked/unreachable at robots.txt - tile only (website from search listing), not bypassed'
    else:
        # shopify feed first (1 gentle request) - Top Ten is Shopify per prior audit
        sf,sfn=shopify(base,rp); rep['shopify']=sfn; found+=sf; time.sleep(0.7)
        # homepage + discovered suit/blazer/sale/shop links, max 6 pages
        SEEDS={'Le Reve':['https://www.lerevecraze.com/product-category/blazer-suit-blazer/'],
               'Top Ten Mart':['https://toptenmartltd.com/collections/wedding-collection','https://toptenmartltd.com/collections/winter-avenue26']}
        pages=[base]+SEEDS.get(name,[])
        try:
            if allowed(rp,base):
                final,st,body=fetch(base); rep['pagesFetched'].append(final); rep['homepage_title']=clean(re.search(r'<title[^>]*>(.*?)</title>',body,re.S|re.I).group(1))[:140] if re.search(r'<title',body,re.I) else None
                rep['logo_candidates']=[urllib.parse.urljoin(final,H.unescape(x)) for x in re.findall(r'<img[^>]+(?:src|data-src)=["\']([^"\']*(?:logo)[^"\']*)["\']',body,re.I)][:3]
                found+=parse_pairs(body,final)
                links=[]
                for href,txt in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',body,re.S|re.I):
                    u=urllib.parse.urljoin(final,H.unescape(href))
                    if urllib.parse.urlparse(u).netloc!=urllib.parse.urlparse(final).netloc: continue
                    if KEY.search(u+' '+clean(txt)) or re.search(r'sale|offer|shop|collection|product',u,re.I):
                        if u not in pages and u not in links: links.append(u)
                # prioritise suit/blazer links
                links.sort(key=lambda u:0 if re.search(r'suit|blazer|tailor|bespoke',u,re.I) else 1)
                pages+= [x for x in links if x not in pages][:4]
            else: rep['status']='homepage robots-disallowed - not fetched'
        except Exception as e: rep['homepage_error']=f'{type(e).__name__}: {e}'[:160]
        for u in pages[1:]:
            if not allowed(rp,u): continue
            try:
                time.sleep(0.7); final,st,body=fetch(u); rep['pagesFetched'].append(final)
                found+=parse_pairs(body,final)
            except Exception as e: rep.setdefault('page_errors',[]).append(f'{u}: {type(e).__name__}')
    # filter suit/blazer/tailor relevance; Top Ten fabric pcs count, also keep its blazer/suit only for category honesty
    seen=set(); kept=[]
    for title,old,new,url,img in found:
        if url in seen: continue
        seen.add(url)
        if not KEY.search(title+' '+url): continue
        if re.search(r'sherwani|panjabi|tracksuit|suitcase|swimsuit|sleeping',title,re.I): continue
        kept.append((title,old,new,url,img))
    rep['discount_pairs_found']=len(found); rep['suit_relevant']=len(kept)
    kept=sorted(kept,key=lambda x:-(x[1]-x[2])/x[1])[:8]
    for title,old,new,url,img in kept:
        offers.append({'shopName':name,'brand':name,'segment':'fashion','city':city,'area':area,
          'category':'Suit/Blazer/Tailor','title':title[:140],'oldPrice':old,'newPrice':new,
          'discountPercent':round((old-new)*100/old),'validFrom':None,'validTo':None,
          'sourceType':'Website','sourceUrl':url,'imageUrl':img,
          'conditions':'দাম ও মেয়াদ shop-এর page-এ যাচাই করুন। +VAT প্রযোজ্য হতে পারে।',
          'lastChecked':CHECKED,'method':'missing-suits collector: robots-checked public page/feed, old>new + photo + deep link','isReal':True})
    rep['offers']=len(kept)
    if 'status' not in rep:
        rep['status']=f'worked: {len(kept)} suit/blazer offers' if kept else 'currently no verifiable suit/blazer discount (no old>new pair with photo in fetched pages; single-price tailor/service or JS) - tile only'
    report[name]=rep
    # tile for every verified shop (homepage/all-shops ready), esp Top Ten
    tile={'name':name,'segment':'fashion','category':'Suit/Blazer/Tailor','website':base,'city':city,'area':area,
          'offerCount':len(kept),'maxDiscountPercent':max([o['discountPercent'] for o in offers if o['shopName']==name],default=None),
          'note':note+(' | '+rep['status'] if not kept else '')}
    if rep.get('logo_candidates'): tile['logoUrl']=rep['logo_candidates'][0]
    if kept: tile['imageUrl']=kept[0][4]
    if name=='Top Ten Mart':
        tile['imageUrl']='https://toptenmartltd.com/cdn/shop/files/blazer_A901066_20261205.jpg?v=1796449037&width=3200'
        tile['deepLink']='https://toptenmartltd.com/collections/mens-blazer'; tile['homepageTop10Ready']=True
    tiles.append(tile)
    print(name,rep['status'],'pages',len(rep['pagesFetched']),'pairs',rep.get('discount_pairs_found'))

# unverified names report entries (no tile invented)
report['Blizzard (as named)']={'status':'UNVERIFIED: no BD suit/blazer/tailor shop named Blizzard found in web search 2026-12-29 (only Blizzard Fashions International Ltd directory listing, Shiddheswari Ln, no website/suit evidence; product names). Closest verified: The Blazer BD (above) - do NOT rename without Iqbal confirming. No tile created for Blizzard.'}
report['Tezzer (as named)']={'status':'UNVERIFIED: no BD suit/blazer/tailor shop named Tezzer found. Closest: Tazeer (FB menswear, 36K followers, trousers; no website found, not suit-specific) and Teezarah/Tezzy Man (menswear FB, not suit tailor). No tile created for Tezzer/Tazeer without website confirmation.'}
out={'generatedAt':CHECKED,'note':'Suit/Blazer/Tailor missing shops. Offers only verifiable old>new+photo+deep link, max8/shop, segment fashion category Suit/Blazer/Tailor. Tiles = verified websites (0-offer = honest no-discount tile). Top Ten Mart tile/offer ready for homepage top10 (see tiles[0]). Blizzard/Tezzer unverified - see siteReport, not invented.',
 'offers':offers,'tiles':tiles,'siteReport':report}
(HERE/'missing_suits.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('TOTAL offers',len(offers),'tiles',len(tiles))
from collections import Counter; print(Counter(o['shopName'] for o in offers))
