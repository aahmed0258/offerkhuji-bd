"""Merge missing-shop part files into missing100.json (scheduled refresh).

Part collectors (collect_missing_suits.py, collect_missing_home_elec_furn.py,
collect_missing_sweep2.py, collect_mall_tenants.py) refresh their own JSON;
this merges them + the 100-shop audit parts, dedupes offers/tiles, and
ensures every audit-CSV shop stays present as an offer shop or honest tile.
"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = ["missing100_clothing.json", "missing100_jewel_kids_shoes.json",
         "missing100_gadget.json", "missing_sweep2.json",
         "missing_suits.json", "missing_home_elec_furn.json"]


def _seg(group):
    g = group.lower()
    if "jewel" in g: return "jewellery"
    if "kids" in g: return "kids"
    if any(x in g for x in ["gadget", "pc/", "phone", "camera", "apple"]):
        return "gadget"
    return "fashion"


def collect_missing100():
    offers, tiles, reports, notimp = [], [], {}, []
    for p in PARTS:
        path = os.path.join(HERE, p)
        if not os.path.exists(path):
            continue
        d = json.load(open(path, encoding="utf-8"))
        offers += d.get("offers", []); tiles += d.get("tiles", [])
        reports[p] = d.get("report", {})
        r = d.get("report", {})
        if isinstance(r, dict):
            notimp += r.get("notImported", []) or []
        notimp += d.get("notImported", []) or []
    seen, o2 = set(), []
    for o in offers:
        k = ((o.get("shopName") or "").lower(), " ".join((o.get("title") or "").lower().split()), o.get("newPrice"))  # variant dupes: same shop+title+price
        if k not in seen:
            seen.add(k); o2.append(o)
    tm = {}
    for t in tiles:
        if not t.get("name"):
            continue
        k = (t["name"].lower(), t.get("segment"))
        if k not in tm or (not tm[k].get("website") and t.get("website")):
            tm[k] = t
    tiles = list(tm.values())
    names = {o["shopName"].lower() for o in o2} | {t["name"].lower() for t in tiles}
    csv_path = os.path.join(HERE, "..", "missing-shops-audit-2026-12-29.csv")
    if os.path.exists(csv_path):
        for r in csv.DictReader(open(csv_path, encoding="utf-8")):
            if r["name"].lower() not in names and not any(
                    r["name"].lower() in n or n in r["name"].lower() for n in names):
                tiles.append({"name": r["name"], "segment": _seg(r["group"]),
                              "website": "", "area": r["area"],
                              "note": "Audit shop; no verifiable discount collected yet — honest tile."})
    payload = {"generatedAt": "2026-12-29", "offers": o2, "tiles": tiles,
               "reports": reports, "notImported": notimp}
    with open(os.path.join(HERE, "missing100.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    return payload


if __name__ == "__main__":
    p = collect_missing100()
    print(len(p["offers"]), "offers,", len(p["tiles"]), "tiles")
