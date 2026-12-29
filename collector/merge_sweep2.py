#!/usr/bin/env python3
"""Merge missing_sweep2.json + missing_sweep2_mall.json into final
missing_sweep2.json {offers,tiles,report} with per-area counts and
notImported list; write audit note markdown."""
import json, re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
AREAS = ["Bashundhara City","Jamuna Future Park","Malibagh","Dhanmondi","Uttara",
         "Mirpur","Chattogram","Sylhet","Banani","Gulshan","Bailey Road",
         "New Market","Elephant Road","Rajshahi","Khulna","Online"]

# Manual NOT-imported candidates: found, popular, but excluded entirely.
# (name, popularity/website, discount evidence, area, why not imported, priority)
MANUAL_NOT_IMPORTED = [
 ("Walkar Footwear","walkarfootwear.com; RFL Group, 70 outlets stated","online sale prices on site","Dhaka-wide incl. Mirpur/Elephant Road","Already in registry: tile in more_offers.json + brand_audit.json; excluded as duplicate","— (already in)"),
 ("Clarks / Moochie","via Apex (apex4u.com)","Apex Fashion Fiesta prices stated","Jamuna Future Park / Bashundhara City","Sold through Apex which is already in directory; no separate BD shop/site","— (via Apex)"),
 ("Hush Puppies","via Bata (batabd.com)","Bata Eid collection stated","Jamuna Future Park","Sold through Bata already in directory","— (via Bata)"),
 ("MINISO Bangladesh","670K FB stated; franchise-minisobd.com","25% off flagship opening Feb 2025 (expired)","Jamuna Future Park / Bashundhara City / Uttara Centrepoint","Lifestyle/toys/beauty - outside fashion/gadget/kids/jewellery segments in this sweep","P1 if lifestyle segment added"),
 ("MusCari MarT","1.2M FB stated in screenshot","saree live-sale prices","Dhanmondi Shimanto Square","Scam-alert group post + mixed quality/behaviour complaints Dec 2026; verify legitimacy first","P1 verify-first"),
 ("Country Boy Lifestyle","920K FB stated","Winter Super Sale stated Jan 2025","Jamuna Future Park","In shop-list.csv exclusion list (not confirmed in 189 directory)","P1 check registry, add if absent"),
 ("Astorion","Jamuna tenant (EBL list)","unknown","Jamuna Future Park","In missing-shops.csv exclusion list","P2 check registry"),
 ("Manyavar Bangladesh","Jamuna tenant","unknown","Jamuna Future Park","In missing-shops.csv exclusion list","P2 check registry"),
 ("Khan Brothers","94K FB stated","follower discount stated","New Market / Gulshan","Official page handle/website unverified; do not guess URL","P2 verify link"),
 ("SNAP Outlet","snapoutletbd.com","claimed sale","Gulshan/Banani/Dhanmondi claimed","Site has placeholder text/sample products - not collectable, legitimacy unverified","P3 verify-first"),
 ("Ornate Jewellers","80K FB stated in screenshot","unknown","Mirpur-11.5 Rangdhanu","Fraud-alert group post found; verify first","P2 verify-first"),
 ("Closet Social","closetsocialbd.com","operator of Maria.B/Sapphire/Sana Safinaz","Jamuna / Uttara Centrepoint","Operator, not a shop; its 3 brands imported separately","—"),
 ("Studio Butterfly","wp.studiobutterfly.io","unknown","Sanmar Ocean City Chattogram / Dhanmondi","wp. subdomain looks like test/placeholder site; verify official site","P3 verify"),
 ("Inglot / The Body Shop / MAC","Jamuna tenants","unknown","Jamuna Future Park","Beauty segment - outside this sweep","P2 if beauty segment"),
 ("Books Kinokuniya","Centrepoint Uttara, opened Jun 2026 stated","unknown","Uttara Centrepoint","Books - outside segments","—"),
 ("Sarah Karim Couture","Centrepoint Uttara showroom 2026","unknown","Uttara Centrepoint","Website/FB handle unverified in search","P3 verify link"),
 ("Brand Club / Brand Embassy","old bank merchant list","20%/15% off (old list)","Jamuna Future Park / Bailey Road","Currency of listing unverified","P3 verify"),
 ("Anchol Sarees / New Afzal Sharee Ghor","Mouchak Market listing","unknown","Malibagh Mouchak / Bailey Road","No verified link","P3 verify link"),
 ("Demand Zone / Saree Ghor / Saree Delight / Labane / Sonai Boutique","named in Nov 2026 saree-brand comparison","unknown","Online/Dhaka","Websites/followers unverified","P3 verify"),
 ("Bishwo Rang","—","—","Dhaka","Old domain hijacked to gambling (audit note); never add until verified new domain","— do not add"),
]

def priority(note, status):
    m = re.search(r"([\d.]+)(M|K) FB", note or "")
    fol = 0
    if m:
        fol = float(m.group(1)) * (1000 if m.group(2) == "M" else 1)
    if fol >= 300: return "P1"
    if fol >= 50: return "P2"
    return "P3"

def main():
    a = json.loads((HERE / "missing_sweep2.json").read_text())
    b = json.loads((HERE / "missing_sweep2_mall.json").read_text())
    offers, seen = [], set()
    price_seen = Counter()
    for o in a["offers"] + b["offers"]:
        k = o["sourceUrl"].rstrip("/")
        if k in seen: continue
        seen.add(k)
        # cap identical price-pair spam per shop (e.g. Sandal 'n Shoe 6990->1490 x6)
        pk = (o["shopName"], o["oldPrice"], o["newPrice"])
        price_seen[pk] += 1
        if price_seen[pk] > 3: continue
        if o["shopName"] == "Sapphire Bangladesh":
            o["category"] = "Dress"
        if o["shopName"] == "Dhakaiaa Jamdani":
            o["category"] = "Saree"
        if o["shopName"] == "Warda BD":
            o["category"] = "Watch"
        if "hat" in o["title"].lower():
            o["category"] = "Accessories"
        if re.search(r"slip-on|loafer", o["title"], re.I):
            o["category"] = "Shoes"
        offers.append(o)
    # recount per-shop offers after capping
    oc = Counter(o["shopName"] for o in offers)
    for src in (a, b):
        for n, r in src["report"].items():
            r["offers"] = oc.get(n, 0)
    tiles, tnames = [], set()
    offer_shops = {o["shopName"] for o in offers}
    for t in a["tiles"] + b["tiles"]:
        if t["name"] in tnames or t["name"] in offer_shops: continue
        tnames.add(t["name"]); tiles.append(t)
    report = dict(a["report"]); report.update(b["report"])
    shops = set(report)
    # per-area counts (a shop counts in each of its areaTags)
    per_area = {}
    for area in AREAS:
        s = [n for n, r in report.items() if area in r.get("areaTags", [])]
        per_area[area] = {
            "shopsAdded": len(s),
            "shopsWithOffers": len([n for n in s if report[n]["offers"] > 0]),
            "offers": sum(report[n]["offers"] for n in s),
            "tiles": len([t for t in tiles if area in t.get("areaTags", [])]),
            "shops": sorted(s)}
    # notImported: tile-only (no offers imported) + manual excluded
    not_imported = []
    for n, r in sorted(report.items()):
        if r["offers"] == 0:
            why = r["status"]
            if "Facebook" in why: why = "FB-only/mall-list: no FB scraping, tile link-out only"
            elif "robots" in why or "skipped" in why or "disallow" in r.get("robots", ""):
                why = f"robots/blocked: {r['robots'][:140]}"
            else:
                why = "website fetched (robots ok) but no verifiable old>new+photo+deep-link in public pages (JS-rendered/single-price/no current sale)"
            not_imported.append({
                "name": n, "segment": r["segment"], "area": r["area"],
                "areaTags": r["areaTags"], "websiteOrFb": r["website"],
                "popularityDiscountEvidence": r["note"],
                "whyNotImportedWithOffers": why,
                "importedAs": "tile" if n in tnames else "not imported",
                "priority": priority(r["note"], r["status"])})
    for name, pop, disc, area, why, pri in MANUAL_NOT_IMPORTED:
        not_imported.append({
            "name": name, "segment": "fashion", "area": area, "areaTags": [],
            "websiteOrFb": pop, "popularityDiscountEvidence": f"{pop}; discount: {disc}",
            "whyNotImportedWithOffers": why, "importedAs": "not imported", "priority": pri})
    out = {
        "generatedAt": b.get("generatedAt") or a.get("generatedAt"),
        "note": ("Missing-shop sweep 2 + mall tenant sweep, 2026-12-29: additional verifiable popular shops NOT in "
                 "missing-shops-audit-2026-12-29.csv (100), current 189 directory, shop-list.csv, missing-shops.csv or "
                 "gadget-list.csv. Areas: Mirpur, Uttara, Dhanmondi, Banani, Gulshan, Bashundhara City, Jamuna Future Park, "
                 "New Market, Elephant Road, Bailey Road, Malibagh, Chattogram (Sanmar Ocean City + big malls), Sylhet big "
                 "malls, Rajshahi, Khulna. Robots respected, no bypass, no FB scraping (FB-only = tile). Offers = real "
                 "old>new + photo + deep link only, max 6/shop; tiles = honest no-discount link-out entries. "
                 "report.notImported = candidates not imported with offers (tile-only + excluded), with reason + priority."),
        "shopsChecked": len(shops),
        "offers": offers, "tiles": tiles,
        "report": {"perShop": report, "perArea": per_area,
                   "counts": {
                       "shopsAdded": len(shops),
                       "shopsWithOffers": len(offer_shops),
                       "offers": len(offers),
                       "tiles": len(tiles),
                       "offersBySegment": dict(Counter(o["segment"] for o in offers)),
                       "tilesBySegment": dict(Counter(t["segment"] for t in tiles)),
                       "shopsBySegment": dict(Counter(r["segment"] for r in report.values())),
                       "offersByCategory": dict(Counter(o["category"] for o in offers))},
                   "notImported": not_imported}}
    (HERE / "missing_sweep2.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(json.dumps(out["report"]["counts"], ensure_ascii=False, indent=1))
    for area, c in per_area.items():
        print(area, c["shopsAdded"], "shops,", c["shopsWithOffers"], "with offers,", c["offers"], "offers,", c["tiles"], "tiles")
    print("notImported entries:", len(not_imported))
    print("offers by shop:", Counter(o["shopName"] for o in offers))

if __name__ == "__main__":
    main()
