# Brand audit research — OfferKhuji BD (2026-12-29)

## Scope / method

- Existing state checked first: 998 offers across collector/*.json (app stated 1,018), 170 distinct shops/providers with offers, 255 additional names already attempted with 0 offers in siteReports/tiles. Audit candidates = good BD brands with websites that were missed entirely or attempted-but-0 (so absent from the app as offers), across fashion/shoes, electronics, gadget/computer, furniture, jewellery, beauty/eyewear, kids, e-commerce/superstore. 95 brands audited in total.
- Lawful/gentle: robots.txt first per host; 403/unreachable robots = skip (tile only), never bypassed; honest UA; ~0.7s delay; max 4 pages/shop discovered from homepage sale/shop links (no invented listing URLs), plus public Shopify /products.json where robots allows. Offers only where a real old>new price pair + photo + product deep link was verifiable; otherwise a no-discount link tile. Duplicate sourceUrls vs all existing collector JSONs excluded (0 duplicates in final file).
- Collector: collect_brand_audit.py (+ supplement pass for Texmart public sale page, Emart embedded saleProducts, OpticoBD; Moment Fashion category-level prices were removed to a tile because they had no product deep links).
- Result: **42 offers from 7 brands** + **88 tiles**. App not edited.

## ILLIYEEN (specific ask)

- Brand FB (2.4M followers): Year End Sale Grand Finale 50-70% in stores+online, posted 2026-12-22; earlier Victory Week 55%+ ended 9 Dec. Site nav: Year End Sale -> 'Panjabi 65% +' and 'Thobe 70% +'.
- Robots: `https://www.ilyn.global/robots.txt` = `User-agent: * / Disallow: /` — respected, www host never fetched. Apex `https://ilyn.global/robots.txt` = `User-agent: * / Disallow:` (empty = allow all, checked 2026-12-29), and the brand's own public/indexed URLs use the apex host (e.g. ilyn.global/bd/en/s/premium-panjabi). Lawful public offer page used: https://ilyn.global/bd/en/s/panjabi-65--6358 (linked in site nav/footer).
- Embedded public data on that page gives sell_price, discount_amount and promotion % per product (54 panjabis in category). 8 offers taken, e.g. Legends Panjabi 4,950 -> 1,499 (70%), Sahara Panjabi 9,950 -> 2,999 (70%), Velvet Edition Sahara 9,450 -> 2,999 (68%). Deep links https://ilyn.global/bd/en/p/<slug> spot-checked HTTP 200 with matching title. No www fetch, no API, no bypass. If Iqbal/parent prefers zero reliance on the apex/www robots difference, downgrade ILLIYEEN to a tile linking https://ilyn.global/bd/en/c/year-end-sale-5935 — data is structured to allow that.

## Offers collected

| Brand | Segment | Offers | Example |
|---|---|---|---|
| ILLIYEEN | fashion | 8 | ILLIYEEN Legends Panjabi (LB262068) — ৳4,950 -> ৳1,499 (70%) |
| Peplos | fashion | 8 | Peplos Cuban Unisex Shirt 001 Grape — ৳1,050 -> ৳600 (43%) |
| Texmart | fashion | 8 | Texmart Zaviyar Premium Panjabi (25083 Mauve) — ৳3,450 -> ৳2,415 (30%) |
| OpticoBD | fashion | 7 | OpticoBD Miu Miu Frosted White Transparent Wood Texture Eyeglasses — ৳999 -> ৳799 (20%) |
| Emart Skincare | beauty | 5 | Emart Skincare Neutrogena T/Gel 2-In-1 Anti Dandruff Shampoo & Conditioner 250ml — ৳2,390 -> ৳2,090 (13%) |
| Dorjibari | fashion | 4 | Dorjibari Coat:Semi Fit_Solid-Slub_108#1 — ৳4,590 -> ৳2,295 (50%) |
| iStock BD | gadget | 2 | iStock BD iPhone 15 — ৳87,000 -> ৳81,990 (6%) |

Notes: Dorjibari winter 50% (brand FB 2026-12-23, from 24 Dec ~6-7 days, store+online) matches collected coat/sweater/jacket pairs. Texmart Zaviyar/Occult panjabi 30-50% from its public man-sale page. Peplos jeans/shirts, OpticoBD eyewear, Emart skincare, iStock BD Apple products are new/missed shops with real pairs.

## Tiles (no verifiable discount collected — link-out only)

Reasons are per-brand in brand_audit.json siteReport; summary by segment: fashion 44, electronics 13, gadget 12, furniture 9, jewellery 4, ecommerce 2, superstore 3, beauty 1.

Big names that remain tile-only and why (not invented): Aarong/Yellow/Rise/Easy Fashion/Deshal/Rang/Noir/Aranya/Jatra (JS-rendered or no compare-at/old-new in fetched HTML/feed); Cats Eye, Sadakalo, Nogordola, Grameen Uniqlo, Menz Klub, Artisan, Westecs, Adjective, Leatherex, Footloose, Pegasus, Walton, Singer, Best Electronics, Butterfly, Haier, Techland, Sumash, Smart Technologies, PC House, Bagdoom, Chaldal (robots/fetch blocked or unreachable — skipped, not bypassed); Ryans (robots now Allow:/ but homepage HTTP 403 to collector); Mbrella/Bay/Hello Junior/Baby Shop (JS shell, no price pairs; Mbrella panjabi 20-40% and Baby Shop flat-50% are FB-post claims only); Walton/Singer/Vision/RFL Best Buy/Sony Rangs/Marcel/Fair/Esquire/Miyako/SSG (single price / JS / blocked); furniture chains Hatil/Nadia/Akhtar/Partex/Regal/Navana/ISHO/JMG/Living Room (no old>new pairs); jewellery Diamond World/Amin/Apan/Al-Amin (no priced old>new online; bKash up-to-৳1,000-off till 31 Dec 2026 per press is in tile notes; Apan site 'Coming Soon'); Meena Bazar/Unimart/PriyoShop (no pairs / B2B).

| Tile | Segment | Website |
|---|---|---|
| Flora Beauty | beauty | https://florabeauty.com.bd/ |
| Bagdoom | ecommerce | https://www.bagdoom.com/ |
| PriyoShop | ecommerce | https://priyoshop.com/ |
| Best Electronics | electronics | https://www.bestelectronics.com.bd/ |
| Butterfly (LG) | electronics | https://www.butterflygroupbd.com/ |
| Esquire Electronics | electronics | https://esquireelectronicsltd.com/ |
| Fair Electronics | electronics | https://fairelectronics.com.bd/ |
| Haier BD | electronics | https://www.haier.com/bd/ |
| Marcel | electronics | https://www.marcelbd.com/ |
| Miyako | electronics | https://miyako.com.bd/ |
| RFL Best Buy | electronics | https://rflbestbuy.com/ |
| Singer BD | electronics | https://www.singerbd.com/ |
| Sony Rangs | electronics | https://shop.rangs.com.bd/ |
| Super Star (SSG) | electronics | https://ssgeshop.com/ |
| Vision | electronics | https://vision.com.bd/ |
| Walton Plaza | electronics | https://waltonplaza.com.bd/ |
| Aarong | fashion | https://www.aarong.com/ |
| Adjective | fashion | https://adjectivebd.com/ |
| Anjan's | fashion | https://www.anjans.com/ |
| Aranya | fashion | https://www.aranya.com.bd/ |
| Artisan Outfitters | fashion | https://theartisanclothing.com/ |
| Baby Shop Limited | fashion | https://babyshopltd.com/ |
| Bay Emporium | fashion | https://www.amarbay.com/ |
| Cats Eye | fashion | https://catseye.com.bd/ |
| Deshal | fashion | https://deshal.net/ |
| Easy Fashion | fashion | https://easyfashion.com.bd/ |
| Fascino | fashion | https://www.fascinobd.com/ |
| Footloose BD | fashion | https://footloosebd.com/ |
| Fortuna Footwear | fashion | https://fortunabangladesh.com/ |
| Gorur Ghash | fashion | https://gorurghash.com/ |
| Grameen Uniqlo | fashion | https://www.grameenuniqlo.com/ |
| Hello Junior | fashion | https://hellojunior.com.bd/ |
| HOOR | fashion | https://hoor.com.bd/ |
| Jatra | fashion | https://www.jatrabangladesh.com/ |
| Jennys Shoes | fashion | https://jennysshoesltd.com/ |
| Lavender | fashion | https://www.lavenderbd.com/ |
| Leatherex | fashion | https://www.leatherex-fashion.com/ |
| Mbrella | fashion | https://www.mbrellabd.com/ |
| Mens World | fashion | https://mensworld.com.bd/ |
| Menz Klub | fashion | https://www.menzklub.com/ |
| Moment Fashion | fashion | https://momentfashion.com.bd/ |
| Nabila | fashion | http://www.nabila.com.bd/ |
| Nine Optic | fashion | https://nineoptic.com/ |
| Nogordola | fashion | http://www.nogordolabd.com/ |
| NogorPolli | fashion | https://www.nogorpolli.com/ |
| Noir | fashion | https://noirbd.com/ |
| Orange Lifestyle | fashion | https://orangelifestyle.com.bd/ |
| Orion Footwear | fashion | https://orionfootwearltd.com/ |
| Pegasus Shoes | fashion | https://www.pegasusshoes.com.bd/ |
| Plus Point | fashion | https://pluspoint.com.bd/ |
| Rang Bangladesh | fashion | https://www.rang-bd.com/ |
| Raw Nation | fashion | https://www.rawnation.net/ |
| Rise | fashion | https://www.rise-brand.com/ |
| Sadakalo | fashion | http://sadakalo.net/ |
| Shordindu | fashion | https://shordindu.com.bd/ |
| Tangail Saree Kutir | fashion | https://www.tskbd.com/ |
| Top Ten Mart | fashion | https://toptenmartltd.com/ |
| Walkar Footwear | fashion | https://walkarfootwear.com/ |
| Westecs | fashion | http://westecs.com/ |
| Yellow | fashion | https://www.yellowclothing.net/ |
| Akhtar Furnishers | furniture | https://akhtar.com.bd/ |
| Hatil | furniture | https://hatil.com/ |
| ISHO | furniture | https://www.isho.com/ |
| JMG Furniture | furniture | https://jmg.furniture/ |
| Living Room | furniture | https://livingroombd.com/ |
| Nadia Furniture | furniture | https://www.nadiafurniture.com/ |
| Navana Furniture | furniture | https://www.navanafurniture.com/ |
| Partex Furniture | furniture | https://www.partexfurniture.com/ |
| Regal Furniture | furniture | https://regalfurniturebd.com/ |
| Binary Logic | gadget | https://www.binarylogic.com.bd/ |
| Computer Mania BD | gadget | https://www.computermania.com.bd/ |
| Gadget Kingdom | gadget | https://gadgetkingdom.com/ |
| Kry International | gadget | https://kryinternational.com/ |
| Mobile Club BD | gadget | https://www.mobileclub.com.bd/ |
| PC House | gadget | https://www.pchouse.com.bd/ |
| PCB Store | gadget | https://pcbstore.com.bd/ |
| Ryans Computers | gadget | https://www.ryans.com/ |
| Smart Technologies | gadget | https://www.smartbd.com/ |
| Sumash Tech | gadget | https://www.sumashtech.com/ |
| Techland BD | gadget | https://www.techlandbd.com/ |
| UCC | gadget | https://www.ucc.com.bd/ |
| Al-Amin Jewellers | jewellery | https://www.alaminjewellers.com/ |
| Amin Jewellers | jewellery | https://aminjewellers.com/ |
| Apan Jewellers | jewellery | https://www.apanjewellers.com.bd/ |
| Diamond World | jewellery | https://www.diamondworldltd.com/ |
| Chaldal | superstore | https://chaldal.com/ |
| Meena Bazar | superstore | https://www.meenabazar.com.bd/ |
| Unimart | superstore | https://unimart.online/ |

## Excluded / not added (honest gaps)

- Bishwo Rang: domain previously found redirecting to unrelated gambling host — do not use. Bibiana: domain conflict (bibiana.com.bd vs bibianabd.com) unverified — FB/permission route. Skechers BD / US Polo Assn / The Body Shop BD / Bio-Xin / Sopura Silk: bKash year-end participants (press, till 31 Dec 2026) but no verified BD e-commerce website found in this pass — card/MFS segment or merchant-submit, not scraped. Miniso BD: stores/FB, franchise site only, no priced BD shop found. Daraz/Pickaboo/Cartup/Rokomari/AjkerDeal: already platform tiles/affiliate route in ecom files — not duplicated. Iris beauty: only a subdomain (mehjad.iris.com.bd) indexed, main domain unverified — skipped.
- 'ALL' caveat: this is a systematic audit of known good BD brands (95) against the existing 170-shop list, not a literal census of every BD shop; FB/IG-only sellers still need permission/merchant-submit per project model.

## Files
- brand_audit.json: {offers:[42, same schema as offers.json + segment], tiles:[88 {name,segment,website,note}], siteReport per brand}.
- collect_brand_audit.py: reproducible collector. App (index.html) not edited.
