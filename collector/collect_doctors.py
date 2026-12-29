#!/usr/bin/env python3
"""
OfferKhuji BD — doctor/hospital directory collector (free, stdlib only).

Merges regional doctor files (original 4 + 4 expansion files) into
collector/doctors.json:

- Facilities deduped canonically: name variants (parentheses / comma /
  dash branch qualifiers, Centre/Center, Ltd/Limited, district-name
  suffixes, Popular/Ibn Sina/Labaid branch spellings) merge into one
  branch, while different branches in the same district (Popular
  Uttara Sector 4 vs 13, Labaid Barishal U-1 vs U-2, Delta Mirpur vs
  Uttara) stay separate. A shorter name merges into a branch-qualified
  name only when area/phone evidence agrees and the extra tokens are
  not type words (so Ibn Sina Diagnostic != Ibn Sina Hospital).
- Doctors merged by normalized name (titles stripped) + canonical
  specialty (Gynecology/Gynaecology, Paediatrics/Pediatrics,
  Medicine Specialist/Internal Medicine, Cardiologist/Cardiology...).
  Guard: same name+specialty records whose chambers are in disjoint
  divisions AND whose qualification token sets (generic MBBS/BCS etc.
  removed) are both present and disjoint are kept as separate people.
- Chambers combined and deduped by facility+district; a blank-schedule
  copy fills/merges with the scheduled copy instead of duplicating.
- Every facility/chamber gets district + division (all 64 districts
  mapped to 8 divisions) and a category: Government / Private /
  Diagnostic (government type or Sadar/district/upazila hospital =>
  Government unless the source type says Private; diagnostic-centre
  type/name without hospital => Diagnostic; otherwise Private).
- Personal mobile numbers (01[3-9]xxxxxxxx, incl. +880 form) are
  stripped from every phone field; only public facility/appointment
  numbers are published.
- District registry lists all 64 districts (honest zeros if any) with
  per-district and per-division doctor/facility/chamber stats.
- health_offers.json (verified diagnostic/card health discounts) is
  carried into the payload as healthOffers.

Then, unless --no-fetch, each unique official source URL is re-fetched
gently (robots.txt respected, ~1 req/s, honest UA) purely to refresh
lastChecked; a blocked/unreachable source keeps its previous date.

Doctors are a directory, NOT offers: never counted in the offer total.
Run: python3 collect_doctors.py [--no-fetch]
"""
import json
import re
import sys
import time
import urllib.parse
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGION_FILES = [
    "doctor_dhaka.json",
    "doctor_chattogram.json",
    "doctor_sylhet.json",
    "doctor_north.json",
    "doctor_exp_dhaka.json",
    "doctor_exp_south.json",
    "doctor_exp_north.json",
    "doctor_exp_east.json",
    "doctor_dochub_1.json",
    "doctor_dochub_2.json",
    "doctor_dochub_3.json",
    "doctor_major.json",
    "doctor_districts.json",
    "doctor_manual.json",
    "doctor_round3_a.json",
    "doctor_round3_b.json",
]
OUT = HERE / "doctors.json"
DHAKA = timezone(timedelta(hours=6))
DELAY_SECONDS = 1.0

DIVISIONS = {
    "Barishal": ["Barguna", "Barishal", "Bhola", "Jhalokati", "Patuakhali", "Pirojpur"],
    "Chattogram": ["Bandarban", "Brahmanbaria", "Chandpur", "Chattogram",
                   "Cox's Bazar", "Cumilla", "Feni", "Khagrachhari",
                   "Lakshmipur", "Noakhali", "Rangamati"],
    "Dhaka": ["Dhaka", "Faridpur", "Gazipur", "Gopalganj", "Kishoreganj",
              "Madaripur", "Manikganj", "Munshiganj", "Narayanganj",
              "Narsingdi", "Rajbari", "Shariatpur", "Tangail"],
    "Khulna": ["Bagerhat", "Chuadanga", "Jashore", "Jhenaidah", "Khulna",
               "Kushtia", "Magura", "Meherpur", "Narail", "Satkhira"],
    "Mymensingh": ["Jamalpur", "Mymensingh", "Netrokona", "Sherpur"],
    "Rajshahi": ["Bogura", "Chapainawabganj", "Joypurhat", "Naogaon",
                 "Natore", "Pabna", "Rajshahi", "Sirajganj"],
    "Rangpur": ["Dinajpur", "Gaibandha", "Kurigram", "Lalmonirhat",
                "Nilphamari", "Panchagarh", "Rangpur", "Thakurgaon"],
    "Sylhet": ["Habiganj", "Moulvibazar", "Sunamganj", "Sylhet"],
}
DISTRICT_DIVISION = {d: div for div, ds in DIVISIONS.items() for d in ds}
DISTRICT_ALIASES = {
    "chittagong": "Chattogram", "barisal": "Barishal", "jessore": "Jashore",
    "comilla": "Cumilla", "bogra": "Bogura", "cox bazar": "Cox's Bazar",
    "coxs bazar": "Cox's Bazar", "cox's bazar": "Cox's Bazar",
    "maulvibazar": "Moulvibazar", "moulvi bazar": "Moulvibazar",
    "chapai nawabganj": "Chapainawabganj", "chapainawabgonj": "Chapainawabganj",
    "jhalokathi": "Jhalokati", "narayangonj": "Narayanganj",
    "brahman baria": "Brahmanbaria", "khagrachari": "Khagrachhari",
    "lakshmipur": "Lakshmipur", "laxmipur": "Lakshmipur",
    "netrokona": "Netrokona", "sirajgonj": "Sirajganj",
    "thakurgaon": "Thakurgaon", "panchagar": "Panchagarh",
}
MOBILE_RE = re.compile(r"(?<!\d)(?:\+880[\s-]?|880[\s-]?|0)1[3-9]\d{8}(?!\d)")


def canonical_district(value):
    v = re.sub(r"\s+", " ", str(value or "").strip())
    if v in DISTRICT_DIVISION:
        return v
    return DISTRICT_ALIASES.get(v.lower(), v)


def strip_mobiles(phone):
    """Remove personal mobile numbers; keep public facility numbers."""
    if not phone:
        return phone
    cleaned = MOBILE_RE.sub("", str(phone))
    cleaned = re.sub(r"[\s,;/|]+$", "", re.sub(r"^[\s,;/|]+", "", cleaned.strip()))
    cleaned = re.sub(r"([,;/|])\s*([,;/|])", r"\1", cleaned)
    return cleaned.strip(" ,;/|")


def norm(value):
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def tokens(value):
    return re.findall(r"[a-z0-9]+", str(value or "").lower())


# ---------------------------------------------------------------- facilities
_GENERIC = {"the", "ltd", "limited", "plc", "branch", "centre", "center",
            "and", "consultation", "consultations"}
_TYPE_WORDS = {"hospital", "hospitals", "diagnostic", "diagnostics", "clinic",
               "medical", "college", "specialized", "specialised", "general",
               "cancer", "cardiac", "eye", "dental", "services", "service",
               "health", "care", "complex", "institute", "unit"}


def facility_tokens(name, district):
    """Canonical branch tokens for a facility name in a district."""
    text = str(name or "").lower()
    # Drop parenthetical former/alternate names and acronyms, keep branch
    # qualifiers: Mount Adora Hospital (Akhalia) -> ... akhalia, but
    # Continental Hospital PLC (formerly United Hospital) -> continental.
    def _paren(m):
        inner = m.group(1).strip()
        if (inner.startswith("formerly") or "hospital" in inner
                or "medical college" in inner or re.fullmatch(r"[a-z]{2,6}", inner)):
            return " "
        return " " + inner + " "
    text = re.sub(r"\(([^)]*)\)", _paren, text)
    text = text.replace("lab aid", "labaid").replace("ibne sina", "ibn sina")
    text = text.replace("banshree", "banasree").replace("narayangonj", "narayanganj").replace("barisal", "barishal")
    text = text.replace("chittagong", "chattogram").replace("comilla", "cumilla")
    text = text.replace("jessore", "jashore").replace("bogra", "bogura")
    toks = tokens(text)
    # unit-2 / u-2 / u2 -> u2 ; sector numbers stay
    merged, i = [], 0
    while i < len(toks):
        if toks[i] in ("u", "unit") and i + 1 < len(toks) and toks[i + 1].isdigit():
            merged.append("u" + toks[i + 1]); i += 2
        else:
            merged.append(toks[i]); i += 1
    district_toks = set(tokens(district)) | {"sadar"}
    out = []
    for t in merged:
        if t in _GENERIC or t in district_toks:
            continue
        out.append(t)
    # medical college hospital == medical college ; hospitals -> hospital
    out = ["hospital" if t == "hospitals" else t for t in out]
    if "college" in out and "hospital" in out:
        out = [t for t in out if t != "hospital"]
    return out


def facility_category(name, type_text):
    t = str(type_text or "").lower()
    n = str(name or "").lower()
    if "government" in t or "govt" in t:
        return "Government"
    if "private" not in t and ("sadar hospital" in n or "district hospital" in n
                               or "upazila health complex" in n
                               or "250 bed" in n or "250-bed" in n):
        return "Government"
    if "diagnostic" in t and "hospital" not in t:
        return "Diagnostic"
    if "diagnostic" in n and "hospital" not in n:
        return "Diagnostic"
    return "Private"


def _area_tokens(area, district):
    stop = {"road", "sarak", "street", "house", "holding", "floor", "near",
            "opposite", "beside", "sadar", "district", "upazila", "more",
            "bazar", "market", "para", "nagar"}
    return {t for t in tokens(area) if t not in stop
            and t not in set(tokens(district)) and not t.isdigit()}


def _phone_key(phone):
    return re.sub(r"\D", "", str(phone or ""))[-10:]


def _name_score(name):
    s = len(tokens(name))
    if "(" in str(name):
        s -= 3
    if "formerly" in str(name).lower():
        s -= 5
    return s


def merge_facilities(raw):
    """raw: list of hospital dicts -> merged facility list."""
    facilities = []
    for h in raw:
        district = canonical_district(h.get("district") or h.get("city"))
        rec = dict(h)
        rec["district"] = district
        rec["city"] = h.get("city") or district
        rec["division"] = DISTRICT_DIVISION.get(district, "")
        rec["phone"] = strip_mobiles(h.get("phone"))
        rec["_toks"] = facility_tokens(h.get("name"), district)
        rec["_types"] = [h.get("type")] if h.get("type") else []
        rec["sources"] = [h["source"]] if h.get("source") else []
        match = None
        for f in facilities:
            if f["district"] != district:
                continue
            a, b = set(f["_toks"]), set(rec["_toks"])
            if a == b:
                # Same canonical branch unless area+phone both prove two
                # different branches (e.g. same chain, two areas).
                area_a = _area_tokens(f.get("area"), district)
                area_b = _area_tokens(rec.get("area"), district)
                phone_a, phone_b = _phone_key(f.get("phone")), _phone_key(rec.get("phone"))
                if (area_a and area_b and not (area_a & area_b)
                        and phone_a and phone_b and phone_a != phone_b
                        and len(a) <= 3):
                    continue
                match = f; break
            # Shorter name into branch-qualified name, with evidence.
            if a < b or b < a:
                extra = (a ^ b)
                if extra & _TYPE_WORDS:
                    continue
                shorter, longer = (f, rec) if len(a) < len(b) else (rec, f)
                area_short = _area_tokens(shorter.get("area"), district)
                phone_a, phone_b = _phone_key(f.get("phone")), _phone_key(rec.get("phone"))
                if (extra & area_short) or (phone_a and phone_a == phone_b):
                    match = f; break
        if match is None:
            facilities.append(rec)
        else:
            if _name_score(rec.get("name")) > _name_score(match.get("name")):
                match["name"] = rec["name"]
                match["_toks"] = rec["_toks"]
            for field in ("area", "website", "phone", "source", "lastChecked", "type"):
                if rec.get(field) and (not match.get(field)
                                       or (field == "area" and len(str(rec[field])) > len(str(match[field])))):
                    match[field] = rec[field]
            match["_types"] += rec["_types"]
            for s in rec["sources"]:
                if s not in match["sources"]:
                    match["sources"].append(s)
    for f in facilities:
        f["category"] = facility_category(f.get("name"), " ".join(str(x) for x in f["_types"]))
        if not f.get("type"):
            f["type"] = f["category"]
        f.pop("_toks", None); f.pop("_types", None)
    return facilities


def match_facility(name, district, area, facilities_by_district):
    """Find merged facility for a chamber name, or None."""
    toks = set(facility_tokens(name, district))
    best = None
    for f in facilities_by_district.get(district, []):
        ftoks = set(facility_tokens(f.get("name"), district))
        if ftoks == toks:
            return f
        if ftoks and toks and (ftoks < toks or toks < ftoks) and not ((ftoks ^ toks) & _TYPE_WORDS):
            if best is None or len(ftoks) > len(set(facility_tokens(best.get("name"), district))):
                best = f
    return best


# ---------------------------------------------------------------- doctors
_TITLE_WORDS = {"prof", "professor", "dr", "doctor", "assistant", "associate",
                "brig", "gen", "retd", "mr", "mrs", "ms"}


def doctor_name_key(name):
    text = re.sub(r"\(([^)]*)\)", lambda m: " " if m.group(1).strip().lower() in
                  ("retd", "retd.") else " " + m.group(1) + " ", str(name or "").lower())
    norm_toks = ["md" if t in ("mohammad", "mohammed", "muhammad", "mohd") else t
                 for t in tokens(text)]
    return "".join(t for t in norm_toks if t not in _TITLE_WORDS)


# Bangla transliteration aliases for common Bangladeshi name tokens, so
# searching in Bangla (বিশ্বজিৎ, পলাশ, রহমান...) finds English-listed doctors.
_BANGLA_TOKENS = {
 "md":"মোঃ","mohammad":"মোহাম্মদ","mohammed":"মোহাম্মদ","muhammad":"মুহাম্মদ",
 "ahmed":"আহমেদ","ahmad":"আহমদ","rahman":"রহমান","islam":"ইসলাম","hossain":"হোসেন",
 "hussain":"হোসেন","hasan":"হাসান","khan":"খান","ali":"আলী","uddin":"উদ্দিন",
 "chowdhury":"চৌধুরী","sarkar":"সরকার","sarker":"সরকার","roy":"রায়","das":"দাস",
 "deb":"দেব","debnath":"দেবনাথ","pal":"পাল","saha":"সাহা","dutta":"দত্ত",
 "biswas":"বিশ্বাস","barua":"বড়ুয়া","chakraborty":"চক্রবর্তী","bhattacharjee":"ভট্টাচার্য",
 "banerjee":"ব্যানার্জি","mukherjee":"মুখার্জি","ghosh":"ঘোষ","sen":"সেন","kar":"কর",
 "nath":"নাথ","sharma":"শর্মা","singh":"সিংহ","singha":"সিংহ","akter":"আক্তার",
 "aktar":"আক্তার","begum":"বেগম","khatun":"খাতুন","sultana":"সুলতানা","nasrin":"নাসরিন",
 "fatema":"ফাতেমা","fatima":"ফাতিমা","ayesha":"আয়েশা","aisha":"আয়েশা","farhana":"ফারহানা",
 "sharmin":"শারমিন","taslima":"তাসলিমা","rumana":"রুমানা","shahana":"শাহানা",
 "rabeya":"রাবেয়া","salma":"সালমা","nazma":"নাজমা","shirin":"শিরিন","poly":"পলি",
 "poli":"পলি","rasmina":"রাসমিনা","naima":"নাঈমা","nayma":"নাঈমা","nayema":"নাঈমা","binte":"বিনতে","bintye":"বিনতে","bintur":"বিনতে","hassan":"হাসান",
 "binta":"বিনতে","abdullah":"আব্দুল্লাহ","abdul":"আব্দুল","baki":"বাকী","bakir":"বাকির",
 "bishwajit":"বিশ্বজিৎ","biswajit":"বিশ্বজিৎ","polash":"পলাশ","palash":"পলাশ",
 "ragib":"রাগিব","ahsan":"আহসান","al":"আল","tanvir":"তানভীর","syed":"সৈয়দ","sayed":"সৈয়দ","abul":"আবুল",
 "fayez":"ফয়েজ","faiz":"ফয়েজ","foyez":"ফয়েজ","kamrul":"কামরুল","kamal":"কামাল",
 "jamal":"জামাল","arif":"আরিফ","ashraf":"আশরাফ","azizul":"আজিজুল","aziz":"আজিজ",
 "habib":"হাবিব","habibur":"হাবিবুর","mizanur":"মিজানুর","mizan":"মিজান","shahidul":"শহিদুল",
 "shahid":"শহীদ","saiful":"সাইফুল","arifur":"আরিফুর","mahmud":"মাহমুদ","mahmood":"মাহমুদ",
 "mamun":"মামুন","rasel":"রাসেল","rashed":"রাশেদ","rakib":"রাকিব","sakib":"সাকিব",
 "sabbir":"সাব্বির","shakil":"শাকিল","shakib":"সাকিব","imran":"ইমরান","faruk":"ফারুক",
 "faruq":"ফারুক","omar":"ওমর","umar":"উমর","usman":"উসমান","ibrahim":"ইব্রাহিম",
 "ismail":"ইসমাইল","yusuf":"ইউসুফ","yousuf":"ইউসুফ","harun":"হারুন","anwar":"আনোয়ার",
 "akbar":"আকবর","alam":"আলম","alamin":"আলামিন","aminul":"আমিনুল","amin":"আমিন",
 "nur":"নূর","noor":"নূর","nurul":"নুরুল","shamsul":"শামসুল","shams":"শামস",
 "kazi":"কাজী","qazi":"কাজী","mir":"মীর","sheikh":"শেখ","shaikh":"শেখ","molla":"মোল্লা",
 "mollah":"মোল্লা","talukder":"তালুকদার","sikder":"সিকদার","howlader":"হাওলাদার",
 "patwary":"পাটোয়ারী","bhuiyan":"ভূঁইয়া","bhuiya":"ভূঁইয়া","mazumder":"মজুমদার",
 "majumder":"মজুমদার","khandaker":"খন্দকার","khondaker":"খন্দকার","dewans":"দেওয়ান",
 "dewan":"দেওয়ান","pramanik":"প্রামাণিক","mondal":"মণ্ডল","mandal":"মণ্ডল",
 "sarder":"সরদার","sardar":"সরদার","gazi":"গাজী","mridha":"মৃধা","akand":"আকন্দ",
 "shah":"শাহ","shahjahan":"শাহজাহান","jahangir":"জাহাঙ্গীর","alamgir":"আলমগীর",
 "humayun":"হুমায়ুন","kabir":"কবির","karim":"করিম","rahim":"রহিম","jalil":"জলিল",
 "khalil":"খলিল","rashid":"রশিদ","hamid":"হামিদ","majid":"মজিদ","wahid":"ওয়াহিদ",
 "sajjad":"সাজ্জাদ","sazzad":"সাজ্জাদ","towhid":"তৌহিদ","tauhid":"তৌহিদ","tawhid":"তৌহিদ",
 "mehedi":"মেহেদী","mehdi":"মেহেদী","hasib":"হাসিব","nasir":"নাসির","nasiruddin":"নাসিরউদ্দিন",
 "shafiul":"শফিউল","shafiqul":"শফিকুল","rafiqul":"রফিকুল","rafiq":"রফিক","shafiq":"শফিক",
 "atiqur":"আতিকুর","atiq":"আতিক","ashiqur":"আশিকুর","ashik":"আশিক","anwarul":"আনোয়ারুল",
 "enamul":"এনামুল","inamul":"ইনামুল","ekramul":"একরামুল","ikram":"ইকরাম",
 "zahirul":"জহিরুল","zahir":"জহির","zahidul":"জাহিদুল","zahid":"জাহিদ","jahid":"জাহিদ",
 "jahidul":"জাহিদুল","mahbub":"মাহবুব","mahbubur":"মাহবুবুর","maksud":"মাকসুদ",
 "masud":"মাসুদ","masood":"মাসুদ","masum":"মাসুম","masoom":"মাসুম","ariful":"আরিফুল",
 "shariful":"শরিফুল","sharif":"শরিফ","latif":"লতিফ","hanif":"হানিফ","munir":"মুনির",
 "monir":"মনির","monirul":"মনিরুল","munirul":"মুনিরুল","zaman":"জামান","zamanur":"জামানুর",
 "kumar":"কুমার","chandra":"চন্দ্র","kanti":"কান্তি","ranjan":"রঞ্জন","sanjay":"সঞ্জয়",
 "sanjib":"সঞ্জীব","sajib":"সজীব","rajib":"রাজীব","rajiv":"রাজীব","dipak":"দীপক",
 "deepak":"দীপক","dilip":"দিলীপ","pradip":"প্রদীপ","prodip":"প্রদীপ","sudipta":"সুদীপ্ত",
 "sudip":"সুদীপ","sushil":"সুশীল","sunil":"সুনীল","anil":"অনিল","ashok":"অশোক",
 "ashoke":"অশোক","asoke":"অশোক","tapan":"তপন","swapan":"স্বপন","suman":"সুমন",
 "sohel":"সোহেল","suhel":"সুহেল","rubel":"রুবেল","robel":"রুবেল","jewel":"জুয়েল",
 "jewell":"জুয়েল","liton":"লিটন","litun":"লিটন","mintu":"মিন্টু","pintu":"পিন্টু",
 "babu":"বাবু","babul":"বাবুল","dulal":"দুলাল","kajal":"কাজল","sajal":"সজল",
 "uttam":"উত্তম","gautam":"গৌতম","goutam":"গৌতম","subrata":"সুব্রত","subroto":"সুব্রত",
 "debabrata":"দেবব্রত","pranab":"প্রণব","pronab":"প্রণব","manoj":"মনোজ","manojit":"মনোজিৎ",
 "ranajit":"রণজিৎ","ranajita":"রণজিতা","suranjit":"সুরঞ্জিত","abhijit":"অভিজিৎ",
 "avijit":"অভিজিৎ","arijit":"অরিজিৎ","indrajit":"ইন্দ্রজিৎ","indrojit":"ইন্দ্রজিৎ",
 "satyajit":"সত্যজিৎ","debashish":"দেবাশীষ","debashis":"দেবাশীষ","ashish":"আশীষ",
 "ashis":"আশীষ","manash":"মানস","manas":"মানস","tapas":"তাপস","taposh":"তাপস",
 "utpal":"উৎপল","mrinal":"মৃণাল","shyamal":"শ্যামল","shamal":"শ্যামল","kamalendu":"কমলেন্দু",
 "nitai":"নিতাই","gopal":"গোপাল","govinda":"গোবিন্দ","gobinda":"গোবিন্দ","krishna":"কৃষ্ণ",
 "haridas":"হরিদাস","haripada":"হরিপদ","sree":"শ্রী","sri":"শ্রী","shree":"শ্রী",
 "begam":"বেগম","khatoon":"খাতুন","parvin":"পারভীন","parveen":"পারভীন","pervin":"পারভীন",
 "afroza":"আফরোজা","afrin":"আফরিন","afrose":"আফরোজ","jahan":"জাহান","jahanara":"জাহানারা",
 "roksana":"রোকসানা","roksanaa":"রোকসানা","rukhsana":"রুখসানা","shahnaz":"শাহনাজ",
 "shahina":"শাহিনা","shahida":"শাহিদা","shahinaa":"শাহিনা","kohinoor":"কোহিনূর",
 "kohinur":"কোহিনূর","dilruba":"দিলরুবা","dilara":"দিলারা","dilaram":"দিলারাম",
 "ferdousi":"ফেরদৌসী","ferdous":"ফেরদৌস","firdaus":"ফেরদৌস","firdous":"ফেরদৌস",
 "jannatul":"জান্নাতুল","jannat":"জান্নাত","marzia":"মারজিয়া","marzina":"মারজিনা",
 "marjana":"মারজানা","marjina":"মারজিনা","sabina":"সাবিনা","sabrina":"সাবরিনা",
 "samina":"সামিনা","samia":"সামিয়া","samira":"সামিরা","sadia":"সাদিয়া","sadiya":"সাদিয়া",
 "nadia":"নাদিয়া","nadiaa":"নাদিয়া","farida":"ফরিদা","farid":"ফরিদ","faridaa":"ফরিদা",
 "rashida":"রশিদা","rashidah":"রশিদা","hamida":"হামিদা","majida":"মজিদা",
 "wahida":"ওয়াহিদা","sajeda":"সাজেদা","sajida":"সাজিদা","abeda":"আবেদা",
 "abida":"আবিদা","anisa":"আনিসা","anisha":"আনিশা","anika":"আনিকা","anikaa":"আনিকা",
 "tanisha":"তানিশা","tanisa":"তানিসা","tania":"তানিয়া","taniya":"তানিয়া",
 "tahmina":"তাহমিনা","tahmina":"তাহমিনা","tahmida":"তাহমিদা","tahsin":"তাহসিন",
 "tasnim":"তাসনিম","tasneem":"তাসনিম","tasnia":"তাসনিয়া","tasniya":"তাসনিয়া",
 "ishrat":"ইশরাত","israt":"ইসরাত","nusrat":"নুসরাত","nusratjahan":"নুসরাত জাহান",
 "shamima":"শামিমা","shamim":"শামিম","shamimaa":"শামিমা","shimul":"শিমুল",
 "shilpi":"শিল্পী","shilpa":"শিল্পা","shila":"শিলা","shilaa":"শিলা","shilpi":"শিল্পী",
 "rekha":"রেখা","lekha":"লেখা","seema":"সীমা","sima":"সীমা","seemaa":"সীমা",
 "geeta":"গীতা","gita":"গীতা","geetaa":"গীতা","rita":"রীতা","ritaa":"রীতা",
 "mita":"মিতা","mitaa":"মিতা","smita":"স্মিতা","smitaa":"স্মিতা","kavita":"কবিতা",
 "kabita":"কবিতা","kabitaa":"কবিতা","savita":"সবিতা","sabita":"সবিতা",
 "anita":"অনিতা","anitaa":"অনিতা","sunita":"সুনিতা","sunitaa":"সুনিতা",
 "mamata":"মমতা","mamataa":"মমতা","mamta":"মমতা","sumita":"সুমিতা","sumitaa":"সুমিতা",
 "namita":"নমিতা","namitaa":"নমিতা","pramila":"প্রমিলা","pramilaa":"প্রমিলা",
 "urmila":"ঊর্মিলা","urmilaa":"ঊর্মিলা","sharmila":"শর্মিলা","sharmilaa":"শর্মিলা",
 "sushila":"সুশীলা","sushilaa":"সুশীলা","sushma":"সুষমা","sushmaa":"সুষমা",
 "pushpa":"পুষ্পা","pushpaa":"পুষ্পা","pushpita":"পুষ্পিতা","pushpitaa":"পুষ্পিতা",
}
def bangla_aliases(name):
    toks = [t for t in tokens(name) if t not in _TITLE_WORDS]
    out = []
    bangla = " ".join(_BANGLA_TOKENS.get(t, "") for t in toks).strip()
    bangla = re.sub(r"\s+", " ", bangla)
    if bangla:
        out.append(bangla)
    # English spelling variants
    variants = {"polash":"palash","palash":"polash","bishwajit":"biswajit",
                "biswajit":"bishwajit","fayez":"faiz","faiz":"fayez",
                "naima":"nayma","nayma":"naima","nayema":"naima","poly":"poli","poli":"poly",
                "binte":"bintye","bintye":"binte","bintur":"binte","ahsan":"hassan",
                "hassan":"ahsan","mohammad":"md","md":"mohammad"}
    for t in toks:
        if t in variants:
            out.append(" ".join(variants.get(x, x) for x in toks))
    return sorted(set(out))

def specialty_key(spec):
    s = " " + re.sub(r"[^a-z]+", " ", str(spec or "").lower()) + " "
    repl = [("gynaecology", "gynecology"), ("gynaecologist", "gynecology"),
            ("gynecologist", "gynecology"), ("obstetric", "obstetrics"),
            ("paediatrics", "pediatrics"), ("paediatric", "pediatric"),
            ("haematology", "hematology"), ("orthopaedic", "orthopedic"),
            ("orthopaedics", "orthopedics"), ("cardiologist", "cardiology"),
            ("neurologist", "neurology"), ("urologist", "urology"),
            ("dermatologist", "dermatology"), ("psychiatrist", "psychiatry"),
            ("endocrinologist", "endocrinology"),
            ("gastroenterologist", "gastroenterology"),
            ("hepatologist", "hepatology"), ("oncologist", "oncology"),
            ("nephrologist", "nephrology"), ("neurosurgeon", "neurosurgery"),
            ("dentist", "dentistry"), ("child specialist", "pediatrics"),
            ("medicine specialist", "medicine"), ("internal medicine", "medicine"),
            ("general medicine", "medicine"), ("orthopedic surgeon", "orthopedics"),
            ("general surgeon", "general surgery"), ("eye specialist", "ophthalmology"),
            ("kidney specialist", "nephrology"), ("cancer specialist", "oncology"),
            ("specialist", ""), ("surgeon", "surgery"), ("department", ""),
            ("dept", ""), ("consultant", ""), ("senior", ""), ("chief", "")]
    for a, b in repl:
        s = s.replace(" " + a + " ", " " + b + " " if b else " ")
    return re.sub(r"[^a-z0-9]+", "", s)


_SPECIALTY_GROUPS = [
    ("Cardiac Surgery", ["cardiac surgery", "cardiothoracic", "cardiac surgeon"]),
    ("Neurosurgery", ["neurosurgery", "neuro surgery", "neurosurgeon"]),
    ("Paediatric Surgery", ["pediatric surgery", "paediatric surgery"]),
    ("Plastic Surgery", ["plastic", "burn"]),
    ("Orthopedics", ["orthoped", "orthopaed", "trauma", "spine"]),
    ("ENT", ["ent", "ear nose", "otolaryngology", "head neck", "head-neck", "hns"]),
    ("Ophthalmology / Eye", ["ophthalm", "eye", "retina", "glaucoma", "phaco", "vitreo"]),
    ("Dentistry", ["dent", "maxillofacial", "oral"]),
    ("Gynecology & Obstetrics", ["gyne", "gynae", "obstet", "obs &", "infertility"]),
    ("Paediatrics / Child", ["paediatr", "pediatr", "child", "newborn", "neonat"]),
    ("Cardiology", ["cardio", "heart"]),
    ("Gastroenterology & Liver", ["gastro", "hepat", "liver"]),
    ("Nephrology / Kidney", ["nephro", "kidney"]),
    ("Neurology", ["neuro", "stroke"]),
    ("Urology", ["urolog"]),
    ("Dermatology / Skin", ["dermat", "skin", "venereal", "vd"]),
    ("Psychiatry / Mental Health", ["psychiatr", "mental", "psycholog"]),
    ("Endocrinology & Diabetes", ["endocrin", "diabet", "hormone", "thyroid"]),
    ("Oncology / Cancer", ["oncolog", "cancer", "radiation"]),
    ("Hematology", ["hematolog", "haematolog", "blood"]),
    ("Respiratory / Chest", ["respiratory", "chest", "pulmon", "asthma"]),
    ("Physical Medicine", ["physical medicine", "rehabilitation", "physiatrist", "rheumat"]),
    ("Radiology & Imaging", ["radiolog", "imaging", "nuclear medicine"]),
    ("Anesthesia", ["anesthes", "anaesthes", "pain medicine"]),
    ("General Surgery", ["surgery", "surgical", "laparoscop"]),
    ("Medicine", ["medicine", "internal"]),
]


def specialty_group(spec):
    s = str(spec or "").lower()
    for label, keys in _SPECIALTY_GROUPS:
        if any(k in s for k in keys):
            return label
    return "Other"


_QUAL_STOP = {"mbbs", "bds", "bcs", "health", "du", "dmc", "bsmmu", "university",
              "medical", "college", "hospital", "dhaka", "bangladesh", "and",
              "the", "in", "of", "professor", "assistant", "associate",
              "specialist", "consultant", "senior", "department", "dept"}


def qual_tokens(qual):
    return {t for t in tokens(qual) if len(t) >= 2 and t not in _QUAL_STOP
            and not t.isdigit()}


def _sched_key(days, time_text):
    d = re.sub(r"\b(only|every)\b", "", str(days or "").lower())
    d = norm(d)
    times = []
    for hh, mm, ap in re.findall(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", str(time_text or "").lower()):
        h = int(hh) % 12 + (12 if ap == "pm" else 0)
        times.append(f"{h:02d}:{mm or '00'}")
    t = "-".join(times) if times else norm(time_text)
    if t == "seedays":
        t = ""
    return (d, t)


def merge_doctors(raw, facilities):
    by_district = {}
    for f in facilities:
        by_district.setdefault(f["district"], []).append(f)
    groups = {}
    order = []
    for doc in raw:
        key = doctor_name_key(doc.get("name"))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(doc)
    doctors = []
    split_guard = 0
    for key in order:
        clusters = []  # each: merged doctor dict + _divisions + _quals
        for doc in groups[key]:
            chambers = []
            for c in doc.get("chambers", []) or []:
                district = canonical_district(c.get("district") or c.get("city"))
                if str(district).lower() in ("online", "virtual", ""):
                    district = ""
                fac = (match_facility(c.get("hospital"), district, c.get("area"), by_district)
                       if district else None)
                chamber = dict(c)
                if isinstance(chamber.get("days"), str):
                    chamber["days"] = [d.strip() for d in chamber["days"].split(",") if d.strip()]
                chamber["district"] = district
                chamber["city"] = c.get("city") or district
                chamber["division"] = DISTRICT_DIVISION.get(district, "")
                chamber["hospital"] = fac["name"] if fac else c.get("hospital")
                chamber["category"] = (fac["category"] if fac else
                                       facility_category(c.get("hospital"), ""))
                if not district and any(w in str(c.get("hospital") or "").lower()
                                        for w in ("virtual", "online", "telemedicine")):
                    chamber["category"] = "Virtual"
                chamber["phone"] = strip_mobiles(c.get("phone"))
                chamber["_fac_key"] = (norm(chamber["hospital"]) + "|" + norm(district))
                chambers.append(chamber)
            divisions = {c["division"] for c in chambers if c["division"]}
            quals = qual_tokens(doc.get("qualifications"))
            target = None
            for cl in clusters:
                far = bool(divisions and cl["_divisions"]
                           and not (divisions & cl["_divisions"]))
                conflict = bool(quals and cl["_quals"] and not (quals & cl["_quals"]))
                if far and conflict:
                    split_guard += 1
                    continue
                # Same name, different specialty group + disjoint quals +
                # no shared chamber => likely different people, split.
                spec_a = specialty_group(doc.get("specialty"))
                spec_b = specialty_group(cl.get("specialty"))
                shared_chamber = bool(
                    {c["_fac_key"] for c in chambers}
                    & {c["_fac_key"] for c in cl["chambers"]})
                qual_overlap = bool(quals and cl["_quals"] and (quals & cl["_quals"]))
                if (spec_a != spec_b and spec_a != "Other" and spec_b != "Other"
                        and not shared_chamber and not qual_overlap
                        and cl["chambers"] and chambers):
                    split_guard += 1
                    continue
                target = cl
                break
            if target is None:
                target = {"name": doc.get("name"), "specialty": doc.get("specialty"),
                          "qualifications": doc.get("qualifications"),
                          "experience": doc.get("experience"),
                          "designation": doc.get("designation"),
                          "_custom_aliases": list(doc.get("aliases") or []),
                          "chambers": [], "source": doc.get("source"),
                          "sources": [], "lastChecked": doc.get("lastChecked"),
                          "_divisions": set(), "_quals": set()}
                clusters.append(target)
                doctors.append(target)
            # Prefer the more descriptive specialty label.
            if len(str(doc.get("specialty") or "")) > len(str(target.get("specialty") or "")):
                target["specialty"] = doc.get("specialty")
            if len(str(doc.get("qualifications") or "")) > len(str(target.get("qualifications") or "")):
                target["qualifications"] = doc.get("qualifications")
            if doc.get("experience") and not target.get("experience"):
                target["experience"] = doc.get("experience")
            if doc.get("designation") and not target.get("designation"):
                target["designation"] = doc.get("designation")
            for a in doc.get("aliases") or []:
                if a not in target["_custom_aliases"]:
                    target["_custom_aliases"].append(a)
            if not target.get("source") and doc.get("source"):
                target["source"] = doc["source"]
            for s in [doc.get("source")] + list(doc.get("sources", []) or []):
                if s and s not in target["sources"]:
                    target["sources"].append(s)
            if str(doc.get("lastChecked") or "") > str(target.get("lastChecked") or ""):
                target["lastChecked"] = doc.get("lastChecked")
            target["_divisions"] |= divisions
            target["_quals"] |= quals
            for chamber in chambers:
                existing = None
                for e in target["chambers"]:
                    if e["_fac_key"] != chamber["_fac_key"]:
                        continue
                    sched_e = _sched_key(e.get("days"), e.get("time"))
                    sched_c = _sched_key(chamber.get("days"), chamber.get("time"))
                    if sched_e == sched_c or not any(sched_e) or not any(sched_c) or any(w in sched_e[0] and w in sched_c[0] for w in ("saturday","sunday","monday","tuesday","wednesday","thursday","friday")):
                        existing = e
                        break
                if existing is None:
                    target["chambers"].append(chamber)
                else:
                    for field in ("area", "days", "time", "phone", "city"):
                        if chamber.get(field) and not existing.get(field):
                            existing[field] = chamber[field]
                    if chamber.get("phone") and not existing.get("phone"):
                        existing["phone"] = chamber["phone"]
        # end records
    for d in doctors:
        d.pop("_divisions", None); d.pop("_quals", None)
        for c in d["chambers"]:
            c.pop("_fac_key", None)
        d["aliases"] = sorted(set(bangla_aliases(d.get("name"))) | set(d.pop("_custom_aliases", [])))
        d["specialtyGroup"] = specialty_group(d.get("specialty"))
        d["districts"] = sorted({c["district"] for c in d["chambers"] if c.get("district")})
        d["divisions"] = sorted({c["division"] for c in d["chambers"] if c.get("division")})
    return doctors, split_guard


def load_health_offers():
    path = HERE / "health_offers.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    offers = data if isinstance(data, list) else data.get("offers", [])
    for o in offers:
        if o.get("phone"):
            o["phone"] = strip_mobiles(o["phone"])
    return offers


def merge_regions():
    raw_hospitals, raw_doctors = [], []
    for filename in REGION_FILES:
        path = HERE / filename
        if not path.exists():
            print(f"doctor collector: {filename} missing, skipped")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            raw_doctors += data
        else:
            raw_hospitals += data.get("hospitals", [])
            raw_doctors += data.get("doctors", [])
    facilities = merge_facilities(raw_hospitals)
    doctors, split_guard = merge_doctors(raw_doctors, facilities)
    # Chamber locations cited by a doctor but absent from every facility
    # list still belong in the registry (honest type, doctor's source).
    by_district = {}
    for f in facilities:
        by_district.setdefault(f["district"], []).append(f)
    for doc in doctors:
        for c in doc["chambers"]:
            if not c.get("district"):
                continue
            if match_facility(c["hospital"], c["district"], c.get("area"), by_district):
                continue
            fac = {"name": c["hospital"], "city": c.get("city") or c["district"],
                   "district": c["district"], "division": c["division"],
                   "area": c.get("area"), "type": "Chamber location",
                   "category": c.get("category") or "Private",
                   "website": "", "phone": c.get("phone") or "",
                   "source": doc.get("source"), "sources": doc.get("sources", []),
                   "lastChecked": doc.get("lastChecked")}
            facilities.append(fac)
            by_district.setdefault(c["district"], []).append(fac)
    return facilities, doctors, split_guard


def refresh_last_checked(hospitals, doctors):
    sys.path.insert(0, str(HERE))
    from collect import Robots, fetch  # noqa: E402
    urls = []
    for record in hospitals + doctors:
        for url in [record.get("source")] + list(record.get("sources", [])):
            if url and url not in urls:
                urls.append(url)
    today = datetime.now(DHAKA).date().isoformat()
    # Cap refresh so a several-thousand-doctor directory cannot time out
    # the 6-hourly collector; rotate deterministically by date.
    if len(urls) > 250:
        import hashlib
        seed = today.encode()
        urls = sorted(urls, key=lambda u: hashlib.md5(seed + u.encode()).hexdigest())[:250]
    robots_by_host, refreshed = {}, set()
    report = {"checked": 0, "refreshed": 0, "robotsDisallowed": 0, "unreachable": 0}
    for url in urls:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https"):
            continue
        host = parsed.netloc.lower()
        if host not in robots_by_host:
            robots_by_host[host] = Robots(f"{parsed.scheme}://{host}/")
            time.sleep(DELAY_SECONDS)
        if robots_by_host[host].allows(url) is False:
            report["robotsDisallowed"] += 1
            continue
        report["checked"] += 1
        try:
            fetch(url)
        except Exception:
            report["unreachable"] += 1
            continue
        refreshed.add(url)
        report["refreshed"] += 1
        time.sleep(DELAY_SECONDS)
    for record in hospitals + doctors:
        cited = [record.get("source")] + list(record.get("sources", []))
        if any(url in refreshed for url in cited if url):
            record["lastChecked"] = today
    return report


def build_stats(facilities, doctors):
    districts = []
    for division, names in DIVISIONS.items():
        for name in names:
            facs = [f for f in facilities if f["district"] == name]
            docs = [d for d in doctors if name in d["districts"]]
            chambers = [c for d in doctors for c in d["chambers"] if c["district"] == name]
            districts.append({
                "district": name, "division": division,
                "doctors": len(docs), "facilities": len(facs),
                "chambers": len(chambers),
                "chambersWithSchedule": sum(1 for c in chambers if c.get("days") or c.get("time")),
                "government": sum(1 for f in facs if f["category"] == "Government"),
                "private": sum(1 for f in facs if f["category"] == "Private"),
                "diagnostic": sum(1 for f in facs if f["category"] == "Diagnostic"),
            })
    divisions = []
    for division, names in DIVISIONS.items():
        rows = [d for d in districts if d["division"] == division]
        divisions.append({
            "division": division, "districts": names,
            "doctors": len([d for d in doctors if division in d["divisions"]]),
            "facilities": sum(r["facilities"] for r in rows),
            "chambers": sum(r["chambers"] for r in rows),
            "chambersWithSchedule": sum(r["chambersWithSchedule"] for r in rows),
            "districtsCovered": sum(1 for r in rows if r["facilities"] or r["doctors"]),
        })
    all_chambers = [c for d in doctors for c in d["chambers"]]
    totals = {
        "hospitals": len(facilities), "facilities": len(facilities),
        "doctors": len(doctors), "chambers": len(all_chambers),
        "chambersWithSchedule": sum(1 for c in all_chambers if c.get("days") or c.get("time")),
        "doctorsWithSchedule": sum(1 for d in doctors
                                   if any(c.get("days") or c.get("time") for c in d["chambers"])),
        "districtsCovered": sum(1 for d in districts if d["facilities"] or d["doctors"]),
        "districtsTotal": 64, "divisions": 8,
        "cities": sorted({f["district"] for f in facilities if f.get("district") in DISTRICT_DIVISION}),
        "categories": dict(Counter(f["category"] for f in facilities)),
    }
    return districts, divisions, totals


def collect_doctors(fetch_sources=True):
    facilities, doctors, split_guard = merge_regions()
    report = {}
    if fetch_sources:
        try:
            report = refresh_last_checked(facilities, doctors)
        except Exception as exc:
            report = {"error": f"{type(exc).__name__}: {exc}"}
    districts, divisions, totals = build_stats(facilities, doctors)
    health = load_health_offers()
    totals["healthOffers"] = len(health)
    payload = {
        "generatedAt": datetime.now(DHAKA).isoformat(),
        "note": ("Doctor/hospital directory merged from official hospital "
                 "and diagnostic-centre pages (regional files: "
                 + ", ".join(REGION_FILES) + "). Facilities deduped "
                 "canonically by branch; doctors merged by name+canonical "
                 "specialty with chambers combined (same-name records in "
                 "disjoint divisions with disjoint qualifications kept "
                 "separate). All 64 districts mapped to 8 divisions. "
                 "Personal mobile numbers stripped. Directory only — "
                 "not offers, never counted in the offer total. "
                 "Schedules/phones are as published by the cited source; "
                 "call the facility to confirm before going."),
        "totals": totals,
        "districts": districts,
        "divisions": divisions,
        "healthOffers": health,
        "sameNameSplitGuard": split_guard,
        "sourceRefresh": report,
        "hospitals": facilities,
        "doctors": doctors,
    }
    def _strip_empty(obj):
        if isinstance(obj, dict):
            return {k: _strip_empty(v) for k, v in obj.items()
                    if v not in (None, "", [], {}) and not (k == "sources" and v == [obj.get("source")])}
        if isinstance(obj, list):
            return [_strip_empty(v) for v in obj]
        return obj
    OUT.write_text(json.dumps(_strip_empty(payload), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Split copies for the app fetch (single file exceeds push limits).
    _docs = payload.get("doctors", [])
    _n = (len(_docs) + 2) // 3
    for _i in range(3):
        _part = {"hospitals": payload.get("hospitals", []) if _i == 0 else [],
                 "doctors": _docs[_i * _n:(_i + 1) * _n],
                 "totals": payload.get("totals"), "districts": payload.get("districts"),
                 "divisions": payload.get("divisions"),
                 "healthOffers": payload.get("healthOffers", []) if _i == 0 else []}
        (HERE / f"doctors_part{_i + 1}.json").write_text(
            json.dumps(_strip_empty(_part), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = collect_doctors(fetch_sources="--no-fetch" not in sys.argv)
    t = result["totals"]
    print(f"Total: {t['doctors']} doctors, {t['facilities']} facilities, "
          f"{t['chambers']} chambers ({t['chambersWithSchedule']} with schedule), "
          f"{t['districtsCovered']}/64 districts, 8 divisions, "
          f"{t['healthOffers']} health offers -> {OUT}")
    for d in result["divisions"]:
        print(f"  {d['division']}: {d['doctors']} doctors, {d['facilities']} facilities, "
              f"{d['chambers']} chambers, {d['districtsCovered']}/{len(d['districts'])} districts")
    thin = sorted(result["districts"], key=lambda r: (r["doctors"], r["facilities"]))[:10]
    print("  thinnest:", ", ".join(f"{r['district']} ({r['doctors']}d/{r['facilities']}f)" for r in thin))
    if result["sourceRefresh"]:
        print(f"Source refresh: {result['sourceRefresh']}")
