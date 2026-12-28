#!/usr/bin/env python3
"""
OfferKhuji BD — Resort & Hotel Stay Offers collector (free, stdlib only).

Separate segment: tourist resort / hotel offers — BOTH stay offers
(room discounts, stay packages, staycations, cottages) AND hotel
restaurant/dining offers (BOGO, buffet, set menu, % off food at the
hotel's own restaurants, labelled type Dining). Standalone
restaurants are a separate segment (collect_restaurants.py). Places: Cox's Bazar,
Sajek, Saint Martin, Kuakata, Sreemangal, Bandarban, Rangamati,
Sylhet, Chattogram, Dhaka staycation, Khulna/Sundarbans, Barishal,
Rajshahi, Feni (see ../resort-list.csv, incl. Facebook-only candidates).

Rules (same as collect.py / collect_cards.py): robots.txt checked
first and respected, ~1 request/second, few pages per property,
honest user-agent, no login/captcha/bot-challenge bypass, no
Facebook scraping. Blocked / JS-rendered / image-only-offer sources
are reported as such, never worked around. Every offer comes from a
page actually fetched; sourceUrl is the exact official page.
Validity dates are recorded only when the page states them (a stated
day+month with no year is read in the current season); offers whose
stated end date has passed are dropped. Regular room tariffs with no
discount/package framing are not offers. Types are normalized to
Stay / Dining / Package (former Room Discount/Cottage/Staycation
all map to Stay).

Writes resort_offers.json next to this file. Run standalone:
    python3 collect_resorts.py
Exposes collect_resorts() for the parent collector to integrate.
"""
import html
import json
import re
import time
import unicodedata
import urllib.parse
from datetime import date, timedelta
from pathlib import Path

from collect import Robots, fetch, host_key, now_dhaka, strip_tags, DELAY_SECONDS

OUT = Path(__file__).with_name("resort_offers.json")
MAX_PAGES_PER_PROPERTY = 6
MAX_OFFERS_PER_PROPERTY = 8

# Official domains verified via web search 2026-12-28 (property sites /
# their own posts): sayeman.com + sayemanresort.com, oceanparadisehotel.com,
# seapearlcoxsbazar.com, mermaidbeachresort.net, deraresort.com,
# hotelfantasy.com.bd, seamoonresort.com, elmarena.com, sikderresort.com,
# hotelkhanpalace.com, grandsultanresort.com, thepalacelife.com,
# dusairesorts.com, bhawalresort.com, sarahresort.com, meghpunji.com,
# grandsylhet.com, sairuresort.com, aronnok.com, cityinnltd.com,
# tigergardenhotel.com, hotelgrandparkbarisal.com, grandriverviewbd.com,
# radissonhotels.com, panpacific.com. hoteldmore.com and
# hotel-amin.com/offers were probed/allowed earlier (parent note).
# Seeds are the properties' own offer/package pages found in their
# navigation or search results; offer/package links on fetched pages
# are also followed (same host, or a listed sibling host).
PROPERTIES = [
    # --- Cox's Bazar ---
    {"property": "Sayeman Beach Resort", "place": "Cox's Bazar",
     "area": "Marine Drive, Kolatoli", "base": "https://www.sayeman.com/",
     "logoDomain": "sayeman.com",
     "seeds": ["https://sayemanresort.com/special-offer-package-deal-dicount-honeymoon-couple-family-low-rate-best-rate/"],
     "hosts": ["sayeman.com", "sayemanresort.com", "sayemanheritage.com"]},
    {"property": "Ocean Paradise Hotel & Resort", "place": "Cox's Bazar",
     "area": "Hotel Motel Zone, Kolatoli",
     "base": "https://www.oceanparadisehotel.com/",
     "logoDomain": "oceanparadisehotel.com", "seeds": []},
    {"property": "Sea Pearl Beach Resort & Spa", "place": "Cox's Bazar",
     "area": "Inani Beach, Ukhia", "base": "https://seapearlcoxsbazar.com/",
     "logoDomain": "seapearlcoxsbazar.com", "seeds": []},
    {"property": "Mermaid Beach Resort", "place": "Cox's Bazar",
     "area": "Pechar Dwip, Marine Drive",
     "base": "https://mermaidbeachresort.net/",
     "logoDomain": "mermaidbeachresort.net", "seeds": []},
    {"property": "DERA Resort", "place": "Cox's Bazar",
     "area": "Inani, Ukhia", "base": "https://www.deraresort.com/",
     "logoDomain": "deraresort.com",
     "seeds": ["https://www.deraresort.com/offers-promotions"]},
    {"property": "Hotel Amin International", "place": "Cox's Bazar",
     "area": "Kolatoli", "base": "https://hotel-amin.com/",
     "logoDomain": "hotel-amin.com",
     "seeds": ["https://hotel-amin.com/offers",
               "https://hotel-amin.com/offer/winter-new-year-offers"]},
    {"property": "D'More Hotels & Resorts", "place": "Cox's Bazar",
     "area": "Multiple properties (incl. Hotel The Cox Today)",
     "base": "https://hoteldmore.com/", "logoDomain": "hoteldmore.com",
     "seeds": []},
    # --- Saint Martin ---
    {"property": "Fantasy Hotel & Resort", "place": "Saint Martin",
     "area": "Delpara", "base": "https://www.hotelfantasy.com.bd/",
     "logoDomain": "hotelfantasy.com.bd",
     "seeds": ["https://www.hotelfantasy.com.bd/en/offers"]},
    {"property": "Sea Moon Resort", "place": "Saint Martin",
     "area": "West Beach", "base": "https://seamoonresort.com/",
     "logoDomain": "seamoonresort.com", "seeds": []},
    {"property": "El Marena Eco Resort", "place": "Saint Martin",
     "area": "Dakhinpara, near Chera Dip", "base": "https://elmarena.com/",
     "logoDomain": "elmarena.com",
     "seeds": ["https://elmarena.com/en/blog/el-marena-new-year-offer/"]},
    # --- Kuakata ---
    {"property": "Sikder Resort & Villas", "place": "Kuakata",
     "area": "Opposite Eco Park, Kalapara",
     "base": "https://www.sikderresort.com/",
     "logoDomain": "sikderresort.com", "seeds": []},
    {"property": "Hotel Khan Palace", "place": "Kuakata",
     "area": "Kuakata Sea Beach Road", "base": "https://hotelkhanpalace.com/",
     "logoDomain": "hotelkhanpalace.com", "seeds": []},
    # --- Sreemangal / Sylhet region ---
    {"property": "Grand Sultan Tea Resort & Golf", "place": "Sreemangal",
     "area": "Radhanagar", "base": "https://grandsultanresort.com/",
     "logoDomain": "grandsultanresort.com",
     "seeds": ["https://grandsultanresort.com/special-offers/"]},
    {"property": "DuSai Resort & Spa", "place": "Sreemangal",
     "area": "Niteshwar, Giashnagar, Moulvibazar",
     "base": "https://www.dusairesorts.com/",
     "logoDomain": "dusairesorts.com",
     "seeds": ["https://www.dusairesorts.com/packages"]},
    {"property": "The Palace Luxury Resort", "place": "Sylhet",
     "area": "Putijuri, Bahubal, Habiganj",
     "base": "https://www.thepalacelife.com/",
     "logoDomain": "thepalacelife.com",
     "seeds": ["https://www.thepalacelife.com/offers.php"]},
    {"property": "Grand Sylhet Hotel & Resort", "place": "Sylhet",
     "area": "Airport Road, Khadimnagar",
     "base": "https://www.grandsylhet.com/",
     "logoDomain": "grandsylhet.com",
     "seeds": ["https://grandsylhet.com/special-offers/"]},
    # --- Sajek / Bandarban / Rangamati ---
    {"property": "Meghpunji Resort", "place": "Sajek",
     "area": "Ruilui Para", "base": "https://www.meghpunji.com/",
     "logoDomain": "meghpunji.com",
     "seeds": ["https://www.meghpunji.com/page/packages"]},
    {"property": "SAIRU Hill Resorts", "place": "Bandarban",
     "area": "Chimbuk Road, Y Junction", "base": "https://sairuresort.com/",
     "logoDomain": "sairuresort.com", "seeds": []},
    {"property": "Aronnak Holiday Resort", "place": "Rangamati",
     "area": "Kaptai Lake, Cantonment area",
     "base": "http://www.aronnok.com/", "logoDomain": "aronnok.com",
     "seeds": []},
    # --- Dhaka staycation / Gazipur ---
    {"property": "Radisson Blu Dhaka Water Garden", "place": "Dhaka",
     "area": "Airport Road, Dhaka Cantonment",
     "base": "https://www.radissonhotels.com/en-us/hotels/radisson-blu-dhaka",
     "logoDomain": "radissonhotels.com",
     "pathContains": ["radisson-blu-dhaka"], "seeds": []},
    {"property": "Pan Pacific Sonargaon Dhaka", "place": "Dhaka",
     "area": "Kazi Nazrul Islam Avenue, Karwan Bazar",
     "base": "https://www.panpacific.com/en/hotels-and-resorts/pp-dhaka.html",
     "logoDomain": "panpacific.com", "pathContains": ["pp-dhaka"],
     "seeds": []},
    {"property": "Bhawal Resort & Spa", "place": "Dhaka",
     "area": "Naljani, Gazipur", "base": "https://www.bhawalresort.com/",
     "logoDomain": "bhawalresort.com", "seeds": []},
    {"property": "Sarah Resort", "place": "Dhaka",
     "area": "Bhawal Rajabari, Gazipur", "base": "https://www.sarahresort.com/",
     "logoDomain": "sarahresort.com", "seeds": []},
    # --- Chattogram ---
    {"property": "Radisson Blu Chattogram Bay View", "place": "Chattogram",
     "area": "SS Khaled Road, Lalkhan Bazar",
     "base": "https://www.radissonhotels.com/en-us/hotels/radisson-blu-chattogram",
     "logoDomain": "radissonhotels.com",
     "pathContains": ["radisson-blu-chattogram"], "seeds": []},
    # --- Khulna / Sundarbans gateway ---
    {"property": "City Inn Limited", "place": "Khulna",
     "area": "KDA Avenue (Sundarbans gateway)",
     "base": "https://cityinnltd.com/", "logoDomain": "cityinnltd.com",
     "seeds": []},
    {"property": "Tiger Garden International Hotel", "place": "Khulna",
     "area": "Shib Bari More, KDA Avenue (Sundarbans gateway)",
     "base": "https://www.tigergardenhotel.com/",
     "logoDomain": "tigergardenhotel.com", "seeds": []},
    # --- Barishal / Rajshahi ---
    {"property": "Hotel Grand Park Barishal", "place": "Barishal",
     "area": "Bell's Park, Band Road",
     "base": "https://hotelgrandparkbarisal.com/",
     "logoDomain": "hotelgrandparkbarisal.com",
     "seeds": ["https://hotelgrandparkbarisal.com/offers/"]},
    {"property": "Grand River View Hotel", "place": "Rajshahi",
     "area": "Kazihata", "base": "https://grandriverviewbd.com/",
     "logoDomain": "grandriverviewbd.com",
     "seeds": ["https://grandriverviewbd.com/Home/Blog"]},
    # --- expansion 2026-12-28: all-Bangladesh hotels/resorts with
    # websites; official domains verified via web search that day:
    # ihg.com (InterContinental/Crowne Plaza/Holiday Inn Dhaka),
    # marriott.com (Westin/Sheraton/Le Meridien/Renaissance Dhaka),
    # amari.com/dhaka, sixseasonshotel.com, sarinahotel.com,
    # longbeachsuitesbd.com, ascottdhaka.com, ascottpalace.com,
    # lakeshorehotel.com.bd, dhakaregency.com, bestwestern.com
    # (Maple Leaf/Runway Dhaka), platinumhotels.com.bd,
    # hotelgrace21.com, peninsulactg.com, agrabadhotel.com,
    # wellparkbd.com, hotelsaintmartin.com.bd, longbeachhotelbd.com,
    # seagullhotelbd.com, ramadacoxsbazarkolatoli.com,
    # bwheritagehotel.com, praasadparadise.com.bd, tearesortbd.com,
    # roseviewhotel.com, noorjahangrand.com, hotelstarpacific.com,
    # nazimgarh.com, shuktararetreat.com, bluemarineholidays.com,
    # snstwinbeach.com, greenpeakresort.com, meghbaribd.com,
    # hotelgoldenpalacefeni.com. Royal Tulip Cox's Bazar is now
    # Sea Pearl (already above). Nilanjana Rangamati is Facebook-only
    # (see resort-list.csv), so no collector entry. ---
    # Dhaka city hotels (stay + hotel dining)
    {"property": "InterContinental Dhaka", "place": "Dhaka",
     "area": "1 Minto Road, Ramna",
     "base": "https://www.ihg.com/intercontinental/hotels/us/en/dhaka/dachb/hoteldetail",
     "logoDomain": "ihg.com", "pathContains": ["/dachb/"],
     "seeds": ["https://www.ihg.com/intercontinental/hotels/us/en/dhaka/dachb/hoteldetail/hotel-offers",
               "https://www.ihg.com/intercontinental/hotels/us/en/dhaka/dachb/hoteldetail/dining"]},
    {"property": "The Westin Dhaka", "place": "Dhaka",
     "area": "Main Gulshan Avenue, Gulshan-2",
     "base": "https://www.marriott.com/en-us/hotels/dacwi-the-westin-dhaka/overview/",
     "logoDomain": "marriott.com", "pathContains": ["dacwi"],
     "seeds": ["https://www.marriott.com/en-us/hotels/dacwi-the-westin-dhaka/dining/"]},
    {"property": "Sheraton Dhaka", "place": "Dhaka",
     "area": "44 Kemal Ataturk Avenue, Banani",
     "base": "https://www.marriott.com/en-us/hotels/dacsi-sheraton-dhaka/overview/",
     "logoDomain": "marriott.com", "pathContains": ["dacsi"],
     "seeds": ["https://www.marriott.com/en-us/hotels/dacsi-sheraton-dhaka/dining/"]},
    {"property": "Le Meridien Dhaka", "place": "Dhaka",
     "area": "79/A Airport Road, Nikunja 2",
     "base": "https://www.marriott.com/en-us/hotels/dacmd-le-meridien-dhaka/overview/",
     "logoDomain": "marriott.com", "pathContains": ["dacmd"], "seeds": []},
    {"property": "Crowne Plaza Dhaka Gulshan", "place": "Dhaka",
     "area": "6A North Avenue, Gulshan-2",
     "base": "https://www.ihg.com/crowneplaza/hotels/us/en/dhaka/daccr/hoteldetail",
     "logoDomain": "ihg.com", "pathContains": ["/daccr/"],
     "seeds": ["https://www.ihg.com/crowneplaza/hotels/gb/en/dhaka/daccr/hoteldetail/dining"]},
    {"property": "Crowne Plaza Dhaka Airport", "place": "Dhaka",
     "area": "Civil Aviation Plot, Dhaka-Mymensingh Highway, Kurmitola",
     "base": "https://www.ihg.com/crowneplaza/hotels/us/en/dhaka/dacrp/hoteldetail",
     "logoDomain": "ihg.com", "pathContains": ["/dacrp/"],
     "seeds": ["https://www.ihg.com/crowneplaza/hotels/us/en/dhaka/dacrp/hoteldetail/hotel-offers",
               "https://www.ihg.com/crowneplaza/hotels/gb/en/dhaka/dacrp/hoteldetail/dining"]},
    {"property": "Holiday Inn Dhaka City Centre", "place": "Dhaka",
     "area": "23 Shahid Tajuddin Ahmed Sharani, Tejgaon",
     "base": "https://www.ihg.com/holidayinn/hotels/us/en/dhaka/dachi/hoteldetail",
     "logoDomain": "ihg.com", "pathContains": ["/dachi/"], "seeds": []},
    {"property": "Six Seasons Hotel", "place": "Dhaka",
     "area": "House 19, Road 96, Gulshan-2",
     "base": "https://sixseasonshotel.com/",
     "logoDomain": "sixseasonshotel.com", "seeds": []},
    {"property": "Amari Dhaka", "place": "Dhaka",
     "area": "47 Road 41, Gulshan-2", "base": "https://www.amari.com/dhaka",
     "logoDomain": "amari.com", "pathContains": ["/dhaka"],
     "seeds": ["https://www.amari.com/dhaka/special-offers"]},
    {"property": "Renaissance Dhaka Gulshan Hotel", "place": "Dhaka",
     "area": "78 Gulshan Avenue",
     "base": "https://www.marriott.com/en-us/hotels/dacbr-renaissance-dhaka-gulshan-hotel/overview/",
     "logoDomain": "marriott.com", "pathContains": ["dacbr"],
     "seeds": ["https://www.marriott.com/offers/stay-longer-and-save-at-renaissance-dhaka-off-184166/dacbr-renaissance-dhaka-gulshan-hotel"]},
    {"property": "Hotel Sarina Dhaka", "place": "Dhaka",
     "area": "Plot 27, Road 17, Banani", "base": "https://sarinahotel.com/",
     "logoDomain": "sarinahotel.com",
     "seeds": ["https://www.sarinahotel.com/offers/restaurants-bar/",
               "https://www.sarinahotel.com/offers/rooms-suites/"]},
    {"property": "Long Beach Suites Dhaka", "place": "Dhaka",
     "area": "Plot 4G, Road 104, Gulshan-2",
     "base": "https://www.longbeachsuitesbd.com/dhaka",
     "logoDomain": "longbeachsuitesbd.com", "seeds": []},
    {"property": "Ascott The Residence Dhaka", "place": "Dhaka",
     "area": "House 13, Road 8, Baridhara Diplomatic Zone",
     "base": "https://www.ascottdhaka.com/",
     "logoDomain": "ascottdhaka.com", "seeds": []},
    {"property": "Ascott Palace Dhaka", "place": "Dhaka",
     "area": "House 14, Road 6, Baridhara Diplomatic Zone",
     "base": "https://ascottpalace.com/",
     "logoDomain": "ascottpalace.com", "seeds": []},
    {"property": "Lakeshore Hotel & Apartments", "place": "Dhaka",
     "area": "House 46, Road 41, Gulshan-2",
     "base": "https://lakeshorehotel.com.bd/",
     "logoDomain": "lakeshorehotel.com.bd", "seeds": []},
    {"property": "Dhaka Regency Hotel & Resort", "place": "Dhaka",
     "area": "Airport Road, Nikunja 2",
     "base": "https://www.dhakaregency.com/",
     "logoDomain": "dhakaregency.com", "seeds": []},
    {"property": "Best Western Plus Maple Leaf", "place": "Dhaka",
     "area": "Plot 1/B, Road 1, Sector 1, Uttara",
     "base": "https://www.bestwestern.com/en-us/book/hotel/76803",
     "logoDomain": "bestwestern.com", "pathContains": ["76803"], "seeds": []},
    {"property": "Best Western Plus Runway", "place": "Dhaka",
     "area": "Plot 1C-2C, Road 17-18, Kabi Farooq Sharoni (airport)",
     "base": "https://www.bestwestern.com/en-us/book/hotel/79802",
     "logoDomain": "bestwestern.com", "pathContains": ["79802"], "seeds": []},
    {"property": "Platinum Grand & Platinum Residence", "place": "Dhaka",
     "area": "Banani Road 11 / Uttara Sector 4",
     "base": "https://platinumhotels.com.bd/",
     "logoDomain": "platinumhotels.com.bd",
     "seeds": ["https://platinumhotels.com.bd/restaurant"]},
    {"property": "Grace 21 Smart Hotel", "place": "Dhaka",
     "area": "House 1 & 3, Road 21, Nikunja 2",
     "base": "https://www.hotelgrace21.com/",
     "logoDomain": "hotelgrace21.com", "seeds": []},
    {"property": "Megh Bari Resort", "place": "Dhaka",
     "area": "Nagarvella, Kaliganj, Gazipur",
     "base": "https://www.meghbaribd.com/",
     "logoDomain": "meghbaribd.com", "seeds": []},
    # Chattogram city hotels
    {"property": "The Peninsula Chittagong", "place": "Chattogram",
     "area": "486/B CDA Avenue, O.R. Nizam Road, GEC",
     "base": "https://www.peninsulactg.com/",
     "logoDomain": "peninsulactg.com", "seeds": []},
    {"property": "Hotel Agrabad", "place": "Chattogram",
     "area": "Sabder Ali Road, Agrabad C/A",
     "base": "http://agrabadhotel.com/en/",
     "logoDomain": "agrabadhotel.com", "seeds": []},
    {"property": "Well Park Residence", "place": "Chattogram",
     "area": "Road 1, Plot 2, O.R. Nizam Road",
     "base": "https://wellparkbd.com/", "logoDomain": "wellparkbd.com",
     "seeds": []},
    {"property": "Hotel Saint Martin Limited", "place": "Chattogram",
     "area": "25-33 Sheikh Mujib Road, Agrabad C/A",
     "base": "http://www.hotelsaintmartin.com.bd/",
     "logoDomain": "hotelsaintmartin.com.bd", "seeds": []},
    # Cox's Bazar additions
    {"property": "Long Beach Hotel Cox's Bazar", "place": "Cox's Bazar",
     "area": "14 Kolatoli, Hotel-Motel Zone",
     "base": "https://longbeachhotelbd.com/",
     "logoDomain": "longbeachhotelbd.com", "seeds": []},
    {"property": "Seagull Hotels Ltd", "place": "Cox's Bazar",
     "area": "Plot 6-8, Hotel-Motel Zone, Sea Beach",
     "base": "https://seagullhotelbd.com/",
     "logoDomain": "seagullhotelbd.com", "seeds": [],
     "hosts": ["seagullhotelbd.com", "seagullhotelsltd.com"]},
    {"property": "Ramada by Wyndham Cox's Bazar Kolatoli Beach",
     "place": "Cox's Bazar", "area": "Marine Drive, Kolatoli",
     "base": "https://www.ramadacoxsbazarkolatoli.com/",
     "logoDomain": "ramadacoxsbazarkolatoli.com",
     "seeds": ["https://ramadacoxsbazarkolatoli.com/category/offers/",
               "https://www.wyndhamhotels.com/ramada/coxs-bazar-bangladesh/ramada-coxs-bazar-kolatoli-beach"],
     "hosts": ["ramadacoxsbazarkolatoli.com", "wyndhamhotels.com"],
     "pathContains": ["ramadacoxsbazarkolatoli.com",
                      "ramada-coxs-bazar-kolatoli-beach"]},
    {"property": "Best Western Heritage", "place": "Cox's Bazar",
     "area": "173-1 Bypass Road, Kolatoli Circle",
     "base": "https://bwheritagehotel.com/",
     "logoDomain": "bwheritagehotel.com", "seeds": []},
    {"property": "Praasad Paradise Hotel & Resort", "place": "Cox's Bazar",
     "area": "Sugandha Beach Road",
     "base": "https://www.praasadparadise.com.bd/",
     "logoDomain": "praasadparadise.com.bd", "seeds": []},
    # Sylhet / Sreemangal additions
    {"property": "Tea Resort & Museum", "place": "Sreemangal",
     "area": "Bhanugach Road (Bangladesh Tea Board)",
     "base": "https://tearesortbd.com/", "logoDomain": "tearesortbd.com",
     "seeds": []},
    {"property": "Rose View Hotel", "place": "Sylhet",
     "area": "Rose View Complex, Bishwa Road, Shahjalal Uposhohor",
     "base": "https://www.roseviewhotel.com/",
     "logoDomain": "roseviewhotel.com", "seeds": []},
    {"property": "Hotel Noorjahan Grand", "place": "Sylhet",
     "area": "Waves 1, Dargah Gate", "base": "https://noorjahangrand.com/",
     "logoDomain": "noorjahangrand.com", "seeds": []},
    {"property": "Hotel Star Pacific", "place": "Sylhet",
     "area": "982 East Dargah Gate",
     "base": "https://www.hotelstarpacific.com/",
     "logoDomain": "hotelstarpacific.com", "seeds": []},
    {"property": "Nazimgarh Resort", "place": "Sylhet",
     "area": "Khadimnagar (Sylhet City / Lalakhal)",
     "base": "https://www.nazimgarh.com/", "logoDomain": "nazimgarh.com",
     "seeds": ["https://www.nazimgarh.com/nazimgarh-sylhet-city/offers/"]},
    {"property": "Shuktara Nature Retreat", "place": "Sylhet",
     "area": "Uddin Hills, Khadimnagar",
     "base": "https://www.shuktararetreat.com/",
     "logoDomain": "shuktararetreat.com", "seeds": []},
    # Saint Martin / Bandarban additions
    {"property": "Blue Marine Resort", "place": "Saint Martin",
     "area": "Delpara, near ferry ghat",
     "base": "http://www.bluemarineholidays.com/",
     "logoDomain": "bluemarineholidays.com", "seeds": []},
    {"property": "Sun & Sand Twin Beach Resort", "place": "Saint Martin",
     "area": "Golachipa, Marine Park",
     "base": "https://www.snstwinbeach.com/",
     "logoDomain": "snstwinbeach.com", "seeds": []},
    {"property": "Green Peak Resort", "place": "Bandarban",
     "area": "Raicha, Meghla (opposite TTC)",
     "base": "https://greenpeakresort.com/",
     "logoDomain": "greenpeakresort.com", "seeds": []},
    # Feni
    {"property": "Hotel Golden Palace Feni", "place": "Feni",
     "area": "306 Shahid Shahidullah Kaiser Road",
     "base": "https://www.hotelgoldenpalacefeni.com/",
     "logoDomain": "hotelgoldenpalacefeni.com", "seeds": []},
    # --- Group A/B district towns 2026-12-28 (Iqbal priority):
    # official domains verified via web search that day:
    # grandpalacebd.com/rangpur, hotelnazgarden.com,
    # hotelgrandnoor.com.bd, hotelelitepalace.com.bd,
    # oasishotelcumilla.com, hotelvalentinobd.com,
    # hotelcityplazabd.com, hotelamirbd.com.
    # Teknaf/Kushtia/Magura: no verified official hotel website
    # found (Facebook/OTA listings only) — no collector entry. ---
    {"property": "Grand Palace Hotel & Resorts Rangpur", "place": "Rangpur",
     "area": "G.L. Roy Road, Rangpur",
     "base": "https://grandpalacebd.com/rangpur",
     "logoDomain": "grandpalacebd.com", "pathContains": ["rangpur"],
     "seeds": []},
    {"property": "Hotel Naz Garden", "place": "Bogura",
     "area": "Bogura City Bypass, Silimpur",
     "base": "https://www.hotelnazgarden.com/",
     "logoDomain": "hotelnazgarden.com", "seeds": []},
    {"property": "Hotel Grand Noor", "place": "Dinajpur",
     "area": "Nur Tower, Munshipara, Dinajpur",
     "base": "https://hotelgrandnoor.com.bd/",
     "logoDomain": "hotelgrandnoor.com.bd", "seeds": []},
    {"property": "Hotel Elite Palace Cumilla", "place": "Cumilla",
     "area": "214 Jhautola, Cumilla",
     "base": "https://www.hotelelitepalace.com.bd/",
     "logoDomain": "hotelelitepalace.com.bd", "seeds": []},
    {"property": "Oasis Hotel Cumilla", "place": "Cumilla",
     "area": "931 Laksham Road, Cumilla",
     "base": "https://www.oasishotelcumilla.com/",
     "logoDomain": "oasishotelcumilla.com", "seeds": []},
    {"property": "Hotel Valentino", "place": "Noakhali",
     "area": "Maijdee Court, Noakhali",
     "base": "https://www.hotelvalentinobd.com/",
     "logoDomain": "hotelvalentinobd.com", "seeds": []},
    {"property": "Hotel City Plaza International", "place": "Jashore",
     "area": "Hatkhola Road, Jashore",
     "base": "https://hotelcityplazabd.com/",
     "logoDomain": "hotelcityplazabd.com", "seeds": []},
    {"property": "Hotel Amir International", "place": "Mymensingh",
     "area": "Station Road, Mymensingh",
     "base": "https://www.hotelamirbd.com/",
     "logoDomain": "hotelamirbd.com", "seeds": []},
]

MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
MONTHS.update({m[:3]: n for m, n in list(MONTHS.items())})
AMOUNT_RE = re.compile(r"(?:BDT|Tk\.?|TK\.?|৳)\s*([\d,]{3,})", re.I)
PCT_RE = re.compile(r"(\d{1,3})\s*%\s*(?:off|discount)", re.I)
STAY_RE = re.compile(r"room|stay|night|cottage|villa|suite|package|booking|"
                     r"tariff|rent|accommodation|resort|hotel", re.I)
NON_STAY_RE = re.compile(r"dining|restaurant|spa|laundry|buffet|food|"
                         r"banquet|conference|wedding hall|cineplex|salon", re.I)


def _month(name):
    name = name.lower().strip(".")
    if name in MONTHS:
        return MONTHS[name]
    for full, num in MONTHS.items():  # tolerate typos e.g. "Decemeber"
        if len(name) >= 3 and full.startswith(name[:3]):
            return num
    return None


def _mkdate(year, mon, day):
    try:
        return date(year, mon, day)
    except (ValueError, TypeError):
        return None


def _season_date(mon, day, today):
    """Stated day+month, no year: read in the current season."""
    d = _mkdate(today.year, mon, day)
    if d and d < today - timedelta(days=60):
        d = _mkdate(today.year + 1, mon, day)
    return d


def _valid_till(t, today):
    m = re.search(r"(?:valid|validity|book by|offer ends|price valid)"
                  r"[^.!]{0,30}?(?:till|until|up to|to|by)?\s*"
                  r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([A-Za-z]{3,9})"
                  r"(?:'(\d{2})|\.?,?\s+(\d{4}))?", t, re.I)
    if m and _month(m.group(2)):
        mon, day = _month(m.group(2)), int(m.group(1))
        if m.group(3):
            d = _mkdate(2000 + int(m.group(3)), mon, day)
        elif m.group(4):
            d = _mkdate(int(m.group(4)), mon, day)
        else:
            d = _season_date(mon, day, today)
        if d:
            return None, d.isoformat()
    return None, None


def parse_validity(text, today, prefer_till=False):
    """(validFrom, validTo) ISO or None — only dates the page states."""
    t = re.sub(r"\s+", " ", text)
    # "Eligible dates: 07/02/2027 - 07/03/2027" (IHG gb locale,
    # DD/MM/YYYY; the us page shows the same range as 2/7-3/7/2027)
    m = re.search(r"(?:eligible dates|valid stay dates|stay dates)"
                  r"[^0-9]{0,20}(\d{1,2})/(\d{1,2})/(\d{4})\s*[-–—]\s*"
                  r"(\d{1,2})/(\d{1,2})/(\d{4})", t, re.I)
    if m:
        d1 = _mkdate(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        d2 = _mkdate(int(m.group(6)), int(m.group(5)), int(m.group(4)))
        if d1 and d2 and d1 <= d2:
            return d1.isoformat(), d2.isoformat()
    # "September 01, 2026 - August 31, 2027" / "valid till January 15, 2027"
    m = re.search(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})"
                  r"\s*(?:to|-|–|—)\s*([A-Za-z]{3,9})\.?\s+"
                  r"(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", t, re.I)
    if m and _month(m.group(1)) and _month(m.group(4)):
        d1 = _mkdate(int(m.group(3)), _month(m.group(1)), int(m.group(2)))
        d2 = _mkdate(int(m.group(6)), _month(m.group(4)), int(m.group(5)))
        if d1 and d2 and d1 <= d2:
            return d1.isoformat(), d2.isoformat()
    m = re.search(r"(?:valid|validity|offer valid|book by|offer ends)"
                  r"[^.!]{0,30}?(?:till|until|up to|to|by)?\s*"
                  r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})",
                  t, re.I)
    if m and _month(m.group(1)):
        d = _mkdate(int(m.group(3)), _month(m.group(1)), int(m.group(2)))
        if d:
            return None, d.isoformat()
    if prefer_till:
        vf, vt = _valid_till(t, today)
        if vt:
            return vf, vt
    # "from 1 January to 28 February 2027" / "01 December, 2026 - 31 January, 2027"
    m = re.search(r"(\d{1,2})\s*(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s*(\d{4})?"
                  r"\s*(?:to|-|–|—)\s*(\d{1,2})\s*(?:st|nd|rd|th)?\s+"
                  r"([A-Za-z]{3,9})\.?,?\s*(\d{4})", t, re.I)
    if m and _month(m.group(2)) and _month(m.group(5)):
        y2 = int(m.group(6))
        y1 = int(m.group(3)) if m.group(3) else (
            y2 - 1 if _month(m.group(2)) > _month(m.group(5)) else y2)
        d1 = _mkdate(y1, _month(m.group(2)), int(m.group(1)))
        d2 = _mkdate(y2, _month(m.group(5)), int(m.group(4)))
        if d1 and d2 and d1 <= d2:
            return d1.isoformat(), d2.isoformat()
    m = re.search(r"(\d{1,2})\s*(?:st|nd|rd|th)?\s+to\s+(\d{1,2})"
                  r"\s*(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})",
                  t, re.I)
    if m and _month(m.group(3)):
        d1 = _mkdate(int(m.group(4)), _month(m.group(3)), int(m.group(1)))
        d2 = _mkdate(int(m.group(4)), _month(m.group(3)), int(m.group(2)))
        if d1 and d2 and d1 <= d2:
            return d1.isoformat(), d2.isoformat()
    # "10 Dec – 3 Jan 2027" (short months)
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})\.?\s*(?:-|–|—)\s*"
                  r"(\d{1,2})\s+([A-Za-z]{3})\.?\s+(\d{4})", t)
    if m and _month(m.group(2)) and _month(m.group(4)):
        y2 = int(m.group(5))
        y1 = y2 - 1 if _month(m.group(2)) > _month(m.group(4)) else y2
        d1 = _mkdate(y1, _month(m.group(2)), int(m.group(1)))
        d2 = _mkdate(y2, _month(m.group(4)), int(m.group(3)))
        if d1 and d2 and d1 <= d2:
            return d1.isoformat(), d2.isoformat()
    # "valid till/until/up to 31st January 2027" / "30th of December'26"
    m = re.search(r"(?:valid|validity|book by|offer ends|price valid)"
                  r"[^.!]{0,30}?(?:till|until|up to|to|by)?\s*"
                  r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([A-Za-z]{3,9})"
                  r"(?:'(\d{2})|\.?,?\s+(\d{4}))?", t, re.I)
    if m and _month(m.group(2)):
        mon, day = _month(m.group(2)), int(m.group(1))
        if m.group(3):
            d = _mkdate(2000 + int(m.group(3)), mon, day)
        elif m.group(4):
            d = _mkdate(int(m.group(4)), mon, day)
        else:
            d = _season_date(mon, day, today)
        if d:
            return None, d.isoformat()
    # "December 2026 20% OFF" — month-stated seasonal discount
    m = re.search(r"\b(January|February|March|April|May|June|July|August|"
                  r"September|October|November|December)\s+(\d{4})\s+"
                  r"\d{1,3}\s*%\s*off", t, re.I)
    if m:
        mon, yr = _month(m.group(1)), int(m.group(2))
        first = _mkdate(yr, mon, 1)
        nxt = _mkdate(yr + (mon == 12), mon % 12 + 1, 1)
        if first and nxt:
            return first.isoformat(), (nxt - timedelta(days=1)).isoformat()
    return None, None


_DIGITS = {ord(c): str(i % 10) for i, c in enumerate(
    "০১২৩৪৫৬৭৮৯𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵")}


def normalize_digits(text):
    # NFKC folds mathematical-bold letters/digits (𝐁𝐃𝐓 𝟏𝟎,𝟎𝟎𝟎) to ASCII;
    # translate covers Bengali digits.
    return unicodedata.normalize("NFKC", text).translate(_DIGITS)


def amounts(text):
    out = []
    for raw in AMOUNT_RE.findall(text) + re.findall(
            r"([\d,]{3,})\s*(?:BDT|Tk\.?)(?![A-Za-z])", text):
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            continue
        if 500 <= value <= 500000:
            out.append(int(value) if value == int(value) else value)
    return out


DINING_RE = re.compile(
    r"buffet|bogo|buy\s*1\s*get|buy one get|dine\s*\d+\s*pay|"
    r"set menu|a\s*la\s*carte|dining|restaurant|food\s*&\s*beverage|"
    r"f&b|iftar|sehri|suhoor|brunch", re.I)


def classify_type(title, detail, price=None, pct=None):
    """Normalized types only: Stay / Dining / Package."""
    blob = (title + " " + detail).lower()
    if re.search(r"package|honeymoon|wedding|bonanza|full.?board|"
                 r"half.?board|staycation", blob) and not re.search(
                     r"buffet|set menu|dining offer", title.lower()):
        return "Package"
    if DINING_RE.search(title) or (
            DINING_RE.search(blob) and not re.search(
                r"room|stay|night|cottage|villa|suite|accommodation",
                title.lower())):
        return "Dining"
    if price is not None and pct is None and re.search(
            r"escape|getaway|retreat", title.lower()):
        return "Package"
    return "Stay"


def og_image(page_html, page_url):
    m = re.search(r'<meta[^>]+property=["\']og:image(?::secure_url)?["\']'
                  r'[^>]+content=["\']([^"\']+)', page_html, re.I) or re.search(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image',
        page_html, re.I)
    if not m:
        return None
    url = urllib.parse.urljoin(page_url, html.unescape(m.group(1)).strip())
    if url.startswith("http://"):
        url = "https://" + url[7:]
    if not url.startswith("https://") or re.search(
            r"logo|favicon|icon|placeholder|\.svg(\?|$)", url, re.I):
        return None
    return url


def conditions_from(text):
    notes = []
    for pat in (r"[^.!]{0,90}blackout[^.!]{0,90}",
                r"[^.!]{0,90}member[^.!]{0,90}",
                r"[^.!]{0,90}advance deposit[^.!]{0,90}",
                r"[^.!]{0,60}terms (?:&|and) conditions apply[^.!]{0,40}",
                r"[^.!]{0,60}t\s*&\s*c appl\w+[^.!]{0,40}"):
        m = re.search(pat, text, re.I)
        if m:
            note = re.sub(r"\s+", " ", m.group(0)).strip(" -•|")
            if 10 <= len(note) <= 200 and note not in notes:
                notes.append(note)
    base = "শর্ত ও মেয়াদ official page-এ যাচাই করুন।"
    return (base + " " + "; ".join(notes[:2]))[:320]


def make_offer(cfg, title, detail, price, price_note, pct, valid_from,
               valid_to, source_url, image_url, checked, today,
               offer_type=None):
    title = re.sub(r"\s+", " ", title or "").strip(" -|•")[:140]
    detail = re.sub(r"\s+", " ", detail or "").strip()[:300]
    if len(title) < 4 or (price is None and pct is None
                          and not price_note):
        return None
    if valid_to and valid_to < today.isoformat():
        return None  # stated end date already passed
    _tm = re.search(r"\b(January|February|March|April|May|June|July|"
                    r"August|September|October|November|December)\b",
                    title, re.I)
    if _tm and not re.search(r"20\d\d", title):
        _mon = _month(_tm.group(1))
        if _mon and 1 <= today.month - _mon <= 6:
            return None  # named month already passed this season
    if valid_from and valid_to and valid_from > valid_to:
        valid_from = None
    return {
        "property": cfg["property"],
        "place": cfg["place"],
        "area": cfg["area"],
        "type": offer_type or classify_type(title, detail, price, pct),
        "title": title,
        "detail": detail,
        "price": price,
        "priceNote": price_note,
        "discountPercent": pct,
        "validFrom": valid_from,
        "validTo": valid_to,
        "conditions": conditions_from(title + ". " + detail),
        "sourceUrl": source_url,
        "imageUrl": image_url,
        "logoDomain": cfg["logoDomain"],
        "lastChecked": checked,
        "isReal": True,
    }


def heading_blocks(page_html):
    """(heading, following text) pairs from h1-h4 segmentation."""
    blocks = []
    for chunk in re.split(r"(?is)<h[1-4][^>]*>", page_html)[1:]:
        head, _, rest = chunk.partition("</h")
        heading = normalize_digits(strip_tags(head))
        text = normalize_digits(re.sub(r"^\d+>\s*", "", strip_tags(rest[:30000])))
        if heading and len(heading) <= 120:
            blocks.append((heading, text[:2000]))
    return blocks


def extract_from_page(cfg, page_html, page_url, checked, today, fallback_validity):
    """Real stay offers stated in the fetched page text. No invention:
    an offer needs a stated % discount or a stated package price."""
    text = normalize_digits(strip_tags(page_html))
    image = og_image(page_html, page_url)
    offers = []
    page_vf, page_vt = parse_validity(text, today)
    if page_vt is None and fallback_validity:
        page_vf, page_vt = fallback_validity

    def add(title, detail, price, note, pct, vf="page", vt="page",
            offer_type=None):
        offer = make_offer(cfg, title, detail, price, note, pct,
                           page_vf if vf == "page" else vf,
                           page_vt if vt == "page" else vt,
                           page_url, image, checked, today, offer_type)
        if offer:
            offers.append(offer)

    # --- targeted room/package price rows stated on offer pages ---
    # Hotel Amin cards: "Save up to 41% Super Deluxe Couple ... From TK 2,925
    # / night TK 5,000 Sun – Wed 35% off + 10% extra ..."
    for m in re.finditer(r"Save up to (\d{1,3})%\s+(.{3,40}?)\s+Up to \d+ adults"
                         r".{0,60}?From TK ([\d,]+) / night TK ([\d,]+)", text):
        add(f"Winter & New Year offer — {m.group(2).strip()}",
            f"From TK {m.group(3)}/night (rack TK {m.group(4)}), buffet "
            f"breakfast included; save up to {m.group(1)}% booking online.",
            int(m.group(3).replace(",", "")),
            f"from BDT {m.group(3)}/night, breakfast included",
            int(m.group(1)), offer_type="Stay")
    # El Marena cottages: "Duplex cottage ... ৳4,000 a night instead of
    # ৳10,000. That's 60% off"
    for m in re.finditer(r"(Duplex|Single) cottage[^.]{0,90}?৳\s*([\d,]+) a night"
                         r" instead of ৳\s*([\d,]+)\. That's (\d{1,3})% off", text):
        add(f"New Year special — {m.group(1)} cottage {m.group(4)}% off",
            f"{m.group(1)} cottage ৳{m.group(2)}/night instead of "
            f"৳{m.group(3)} ({m.group(4)}% off), whole cottage per night.",
            int(m.group(2).replace(",", "")),
            f"BDT {m.group(2)}/night (regular BDT {m.group(3)})",
            int(m.group(4)), offer_type="Stay")
    # Grand Sultan room rows: "King Deluxe (2 persons) ... Total payable
    # BDT 18,000"
    for m in re.finditer(r"([A-Z][A-Za-z ]{3,30}?\((?:\d) persons?\))"
                         r".{0,500}?Total payable BDT ([\d,]+)", text):
        label = re.sub(r"^(BOOK NOW|Autumn Escape|Winter Escape)\s+", "",
                       m.group(1).strip())
        add(f"Special offer — {label}",
            f"{label} with breakfast included; total payable "
            f"BDT {m.group(2)} on the official special-offer page.",
            int(m.group(2).replace(",", "")),
            f"BDT {m.group(2)} total payable, breakfast included", None,
            offer_type="Stay")
    # Palace-style rows, segmented by the nearest preceding "valid till":
    # "Tower Building- BDT 21,999 net per room/night (One-night stay)"
    valid_marks = [(m.start(), parse_validity(m.group(0), today))
                   for m in re.finditer(
                       r"valid till[^.!]{0,40}", text, re.I)]
    for m in re.finditer(r"([A-Z][A-Za-z ]{2,30}?)(?:-|:)\s*BDT ([\d,]+) net "
                         r"per (?:room/night|night/room)"
                         r"(?:\s*\(([^)]{3,40})\))?", text):
        label = m.group(1).strip()
        if "additional" in text[max(0, m.start() - 30):m.start()].lower():
            continue
        vf = vt = None
        for pos, (mvf, mvt) in valid_marks:
            if pos < m.start():
                vf, vt = mvf, mvt
        stay = f" ({m.group(3)})" if m.group(3) else ""
        add(f"Stay offer — {label}{stay}",
            f"{label}: BDT {m.group(2)} net per room/night{stay}, "
            f"meals/activities as stated on the official offers page.",
            int(m.group(2).replace(",", "")),
            f"BDT {m.group(2)} net/room/night", None, vf, vt, "Stay")
    # Mermaid packages: "Honeymoon Package Two Nights Package Price Garden
    # Bungalow BDT 40,000" / "Full Board Package Price starts from ৳15,000"
    m = re.search(r"Honeymoon Package Two Nights Package Price "
                  r"(.{3,30}?) BDT ([\d,]+)", text)
    if m:
        add("Honeymoon Package (2 nights)",
            f"Two-nights honeymoon package from BDT {m.group(2)} "
            f"({m.group(1).strip()}); higher categories listed on page.",
            int(m.group(2).replace(",", "")),
            f"from BDT {m.group(2)} for 2 nights", None,
            offer_type="Package")
    m = re.search(r"Full Board Package Price starts from ৳\s*([\d,]+)", text)
    if m:
        add("Full Board Package",
            "Full board package (accommodation, food, swimming pool, "
            f"kayak ride) starts from ৳{m.group(1)}.",
            int(m.group(1).replace(",", "")),
            f"from BDT {m.group(1)}", None, offer_type="Package")
    # Meghpunji couple cottage package + stated cottage rent/validity
    if re.search(r"Couple Package \(for 2\)", text):
        rent = re.search(r"Tarasha\s+(\d{3,})\s+(\d{3,})", text)
        if rent:
            add("Couple Cottage Package (1 night 2 days, for 2)",
                "Eco couple cottage with complimentary breakfast, welcome "
                "drinks, tea and mineral water; cottage rent "
                f"BDT {rent.group(1)}/night as stated on the packages page.",
                int(rent.group(1)), f"BDT {rent.group(1)}/night", None,
                offer_type="Package")
    # Sea Moon monthly seasonal discounts: "December 2026 20% OFF"
    for m in re.finditer(r"\b(January|February|March|April|May|June|July|"
                         r"August|September|October|November|December) "
                         r"(\d{4}) (\d{1,3})% OFF", text):
        vf, vt = parse_validity(m.group(0) + " off", today)
        add(f"{m.group(1)} {m.group(2)} seasonal {m.group(3)}% off",
            f"{m.group(3)}% off each night of stay in {m.group(1)} "
            f"{m.group(2)}; select dates to see the correct total.",
            None, None, int(m.group(3)), vf, vt, "Stay")
    # Khan Palace direct-booking first-stay discount
    m = re.search(r"Enjoy (\d{1,3})% off your first[^.!]{0,80}book directly",
                  text, re.I)
    if m:
        add(f"{m.group(1)}% off first stay (direct booking)",
            f"Enjoy {m.group(1)}% off your first seaside escape when you "
            "book directly with the hotel.", None, None, int(m.group(1)),
            offer_type="Stay")
    # Dusai Winter Escape table: first room row amounts, "from" = row minimum
    m = re.search(r"Winter Escape.{0,200}?Valid from[^A-Z]{0,60}", text, re.I)
    row = re.search(r"(Superior King/Twin)((?:\s*৳\s*[\d,]+){3,})", text)
    if m and row:
        row_amounts = [int(a.replace(",", "")) for a in
                       re.findall(r"৳\s*([\d,]+)", row.group(2))]
        if row_amounts:
            add("Winter Escape package",
                "Winter Escape stay package (breakfast & dinner / full "
                f"board options); {row.group(1)} from BDT "
                f"{min(row_amounts):,} net as stated in the rate table.",
                min(row_amounts),
                f"from BDT {min(row_amounts):,} net/night", None,
                offer_type="Package")

    # D'More loyalty: "Up to 60% Off Exclusive Room Discounts Unlock
    # exclusive member-only room discounts of 40% to 60% ..."
    m = re.search(r"Up to (\d{1,3})% Off[^.]{0,90}room discounts of "
                  r"(\d{1,3})% to (\d{1,3})%", text, re.I)
    if m:
        add(f"Up to {m.group(1)}% off room discounts (loyalty members)",
            f"Member-only room discounts of {m.group(2)}% to {m.group(3)}% "
            "depending on season and travel dates at participating "
            "D'More hotels and resorts.", None, None, int(m.group(1)),
            offer_type="Stay")

    # Dining cards where price precedes title (Hotel Sarina):
    # "Starts from ৳ 9,200.00 Buffet Dinner | B1G3 ... View Details"
    for m in re.finditer(r"Starts from (?:৳|BDT|Tk\.?)\s*([\d,]+)(?:\.00)?\s+"
                         r"((?:Buffet|Romantic|Set Menu)[^|]{0,60}?"
                         r"(?:\|[^V]{0,40}?)?)\s*View Details", text):
        add(m.group(2).strip(" |"), m.group(0)[:220],
            int(m.group(1).replace(",", "")),
            f"from BDT {m.group(1)}", None, offer_type="Dining")

    # --- sentence-level offers (hotel dining + room % anywhere) ---
    # Dining: BOGO / buy-1-get-N / dine-N-pay-1 on buffet or dining,
    # % off food/dining/buffet/a-la-carte, priced buffet / set menu.
    # Stay: % off room/stay/accommodation/rack rate. Only sentences
    # actually stated on the fetched official page; spa/laundry/
    # banquet-venue-only sentences are excluded.
    sentences = [x.strip() for x in re.split(r"(?<=[.!])\s+|\s*[|•]\s*",
                                            text) if 12 <= len(x.strip()) <= 260]
    for sent in sentences:
        low = sent.lower()
        if re.search(r"spa|laundry|salon|banquet|conference|wedding hall|"
                     r"venue rent|hall rent|fitness|gym membership", low) \
                and not re.search(r"buffet|dining|restaurant|room|stay",
                                  low):
            continue
        vf_s, vt_s = parse_validity(sent, today, prefer_till=True)
        if vf_s is None and vt_s is None:
            vf_s, vt_s = page_vf, page_vt
        sent_prices = amounts(sent)
        sent_price = sent_prices[0] if sent_prices else None
        def sent_title(fallback):
            m0 = re.search(r"buy\s*(?:1|one)|\bbogo\b|dine\s*\d|"
                           r"\d{1,3}\s*%|buffet|set menu|enjoy|avail|"
                           r"get\s+\d", sent, re.I)
            t0 = sent[m0.start():] if m0 else sent
            return t0 if len(t0) <= 110 else fallback
        bogo = re.search(r"buy\s*(?:1|one)\s*get\s*(\d|one|two|three|four)"
                         r"|\bbogo\b|dine\s*(\d)\s*pay\s*1|"
                         r"pay\s*1\s*(?:eat|dine)\s*(\d)", low)
        if bogo and re.search(r"buffet|dining|restaurant|food|lunch|"
                              r"dinner|brunch|breakfast|iftar|sehri|"
                              r"a\s*la\s*carte|menu", low):
            title = sent_title("Hotel dining BOGO offer — " +
                               ("buffet" if "buffet" in low else "dining"))
            add(title, sent, sent_price,
                f"BDT {sent_price:,} net/person" if sent_price else
                "BOGO - see official page", None, vf_s, vt_s, "Dining")
            continue
        pct_m = PCT_RE.search(sent)
        if pct_m:
            pct_v = int(pct_m.group(1))
            if 3 <= pct_v <= 90 and re.search(
                    r"off|discount", low):
                if re.search(r"dining|food|buffet|restaurant|"
                             r"a\s*la\s*carte|f&b|menu", low) and \
                        not re.search(r"room|stay|accommodation|rack",
                                      low):
                    add(sent_title(f"{pct_v}% off hotel dining"),
                        sent, sent_price,
                        f"BDT {sent_price:,}" if sent_price else None,
                        pct_v, vf_s, vt_s, "Dining")
                    continue
                if re.search(r"room|stay|accommodation|rack rate|"
                             r"booking|night", low) and \
                        not re.search(r"dining|food|buffet|restaurant",
                                      low):
                    add(sent_title(f"{pct_v}% off room/stay"),
                        sent, None, None, pct_v, vf_s, vt_s, "Stay")
                    continue
        # priced buffet / set menu at the hotel restaurant
        if sent_price and 500 <= sent_price <= 30000 and re.search(
                r"buffet (?:lunch|dinner|brunch|breakfast|iftar)|"
                r"set menu", low) and re.search(
                r"net|per person|per head|only|at (?:bdt|tk|৳)|"
                r"(?:bdt|tk|৳)\s*[\d,]+\s*(?:net|per)", low):
            kind = "Set menu" if "set menu" in low else "Buffet"
            add(sent_title(f"{kind} BDT {sent_price:,} net/person"),
                sent, sent_price, f"BDT {sent_price:,} net/person",
                None, vf_s, vt_s, "Dining")

    # Whole-text dining-% scan: "Up to 30% Off Dining & Spa" style
    # fragments that sentence splitting misses.
    for m in PCT_RE.finditer(text):
        window = text[max(0, m.start() - 90):m.end() + 90]
        after = text[m.end():m.end() + 60]
        # The % must belong to dining itself: keyword close after (or
        # just before) it, and not "% off spa/stay/room/night" or a
        # stay rate with "buffet breakfast included" nearby.
        if re.search(r"^\s*(?:off|discount)?\s*(?:on\s+)?"
                     r"(?:spa|stay|room|night|accommodation|laundry)",
                     after, re.I) or re.search(
                r"buffet[^.]{0,30}included", after, re.I):
            continue
        if (re.search(r"dining|food|buffet|restaurant|a\s*la\s*carte",
                      after[:45], re.I) or re.search(
                r"dining|food|restaurant|a\s*la\s*carte",
                text[max(0, m.start() - 35):m.start()], re.I)) \
                and not re.search(
                r"room|stay|accommodation|rack",
                text[max(0, m.start() - 40):m.start()], re.I):
            pct_v = int(m.group(1))
            if 3 <= pct_v <= 90:
                add(f"{pct_v}% off hotel dining",
                    re.sub(r"\s+", " ", window).strip(),
                    None, None, pct_v, offer_type="Dining")

    # --- generic heading blocks (Fantasy, D'More, Grand Park, ...) ---
    generic_headings = {"offers", "about the offer", "in this package",
                        "package includes", "how to book",
                        "questions and answers", "special offers",
                        "exclusive offers & packages", "exclusive offers & perks"}
    for heading, block in heading_blocks(page_html):
        blob = heading + " " + block
        if re.search(r"day[- ]long|day tour", heading, re.I):
            continue  # not an overnight stay offer
        heading_dining = bool(DINING_RE.search(heading)) and not \
            re.search(r"package|stay|room", heading, re.I)
        if re.search(r"spa|laundry|salon|banquet|conference|"
                     r"wedding hall|cineplex", heading, re.I) and \
                not heading_dining:
            continue
        pcts = [int(p) for p in PCT_RE.findall(blob)]
        pct = max(pcts) if pcts else None
        prices = amounts(block)
        price = prices[0] if prices else None
        is_package = bool(re.search(
            r"package|escape|staycation|honeymoon|wedding|bonanza|special|"
            r"getaway|retreat|offer", heading, re.I))
        title = heading
        if heading.lower() in generic_headings:
            sentence = next((x.strip() for x in
                             re.split(r"(?<=[.!])\s+", block)
                             if PCT_RE.search(x) and STAY_RE.search(x)), None)
            if not sentence:
                continue
            if len(sentence) > 80:
                continue
            title = sentence
        vf, vt = parse_validity(blob[:700], today, prefer_till=True)
        if re.match(r"offer valid", heading, re.I):
            named = re.search(r"\b(Winter Escape|Summer Escape|"
                              r"Monsoon Escape|Eid[^.]{0,30}Package|"
                              r"[^.]{0,40}Package)\b", text)
            if named:
                title = named.group(1).strip()
        if heading_dining:
            if block.lstrip().lower().startswith("view details starts from"):
                continue  # price-before-title card, handled above
            # Hotel-restaurant heading: BOGO / % / priced buffet only.
            head_pcts = [int(x) for x in PCT_RE.findall(heading)]
            if head_pcts or price or re.search(
                    r"buy\s*(?:1|one)\s*get|\bbogo\b", blob, re.I):
                add(title, block[:260], price,
                    f"BDT {price:,} net/person" if price else
                    "BOGO - see official page",
                    max(head_pcts) if head_pcts else None,
                    vf, vt, "Dining")
            continue
        stay_pct = [int(p) for p in PCT_RE.findall(
            heading + " " + " ".join(
                x for x in re.split(r"[.!]", block)
                if STAY_RE.search(x) and not NON_STAY_RE.search(x)))] \
            if pct and STAY_RE.search(blob) else []
        if stay_pct:
            detail = next((x.strip() for x in
                           re.split(r"(?<=[.!])\s+", block)
                           if PCT_RE.search(x)), block[:220])
            add(title, detail, None, None, max(stay_pct), vf, vt)
        elif is_package and price and STAY_RE.search(blob) and \
                heading.lower() not in generic_headings:
            # % only if it is about the stay (not laundry/dining perks)
            add(title, block[:260], price, f"BDT {price:,}",
                max(stay_pct) if stay_pct else None, vf, vt)
        elif is_package and vt and re.search(
                r"special rate|complimentary breakfast|package includes|"
                r"includes|offer", block, re.I):
            # Dated package stated without price/% (e.g. Grand Sultan
            # Winter Escape, IHG Ramadan offer): price honestly null.
            add(title, block[:260], None,
                "special rate - see official page", None, vf, vt)
    # Drop undated duplicates of a dated offer at the same price
    offers = [o for o in offers if not (
        o["validTo"] is None and o["price"] is not None and any(
            other is not o and other["price"] == o["price"]
            and other["validTo"] for other in offers))]
    # Dedupe within page by title+price+pct
    seen, unique = set(), []
    for offer in offers:
        key = (offer["title"].lower(), offer["price"],
               offer["discountPercent"], offer["type"])
        if key not in seen:
            seen.add(key)
            unique.append(offer)
    return unique, (page_vf, page_vt) if page_vt else None


def find_offer_links(page_html, page_url, allowed_hosts,
                     path_contains=None):
    links, seen = [], set()
    for href, inner in re.findall(r'href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',
                                  page_html, re.I | re.S):
        url = urllib.parse.urljoin(page_url, html.unescape(href)).split("#")[0]
        label = strip_tags(inner)
        if url in seen or host_key(url) not in allowed_hosts:
            continue
        if path_contains and not any(x in url for x in path_contains):
            continue  # chain site: never follow to another property
        if re.search(r"\.(pdf|jpg|jpeg|png|webp|zip|css|js|ico)$", url, re.I):
            continue
        if re.search(r"/bn/|success|payment|checkout", url, re.I):
            continue
        if re.search(r"/rooms?/?$", urllib.parse.urlparse(url).path, re.I) \
                and not re.search(r"offer|package", url, re.I):
            continue
        if re.search(r"offer|package|promotion|deal|discount|staycation|"
                     r"dining|restaurant|buffet|brunch",
                     url + " " + label, re.I):
            seen.add(url)
            links.append(url)
    return links


def collect_property(cfg, report):
    name = cfg["property"]
    rep = report[name] = {"place": cfg["place"], "base": cfg["base"]}
    checked = now_dhaka().strftime("%Y-%m-%d %H:%M (Asia/Dhaka)")
    today = now_dhaka().date()
    allowed_hosts = set(cfg.get("hosts") or [host_key(cfg["base"])])
    robots_by_host = {}

    def robots_for(url):
        host = host_key(url)
        if host not in robots_by_host:
            time.sleep(DELAY_SECONDS)
            robots_by_host[host] = Robots(url)
        return robots_by_host[host]

    offers, seen_keys = [], set()
    queue = list(cfg.get("seeds") or []) + [cfg["base"]]
    visited, fallback_validity = [], None
    while queue and len(visited) < MAX_PAGES_PER_PROPERTY:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.append(url)
        robots = robots_for(url)
        rep.setdefault("robots", robots.note)
        if robots.allows(url) is False:
            rep.setdefault("robots_disallowed", []).append(url)
            continue
        time.sleep(DELAY_SECONDS)
        try:
            try:
                final_url, page = fetch(url)
            except Exception as first_exc:
                if "RemoteDisconnected" not in type(first_exc).__name__ \
                        and "URLError" not in type(first_exc).__name__:
                    raise
                time.sleep(3)  # one gentle retry on a dropped connection
                final_url, page = fetch(url)
        except Exception as exc:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: {type(exc).__name__} {exc}"[:160])
            continue
        if cfg.get("pathContains") and not any(
                x in final_url for x in cfg["pathContains"]):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: redirected outside this property's pages "
                f"({final_url[:90]})")
            continue
        if host_key(final_url) not in allowed_hosts:
            rep.setdefault("fetch_errors", []).append(
                f"{url}: redirected to unrelated host {host_key(final_url)}")
            continue
        title_m = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
        if title_m and re.search(r"one moment|just a moment|attention "
                                 r"required|verify you are human",
                                 strip_tags(title_m.group(1)), re.I):
            rep.setdefault("fetch_errors", []).append(
                f"{url}: bot-challenge page (not bypassed)")
            continue
        text_len = len(strip_tags(page))
        rep.setdefault("pages_fetched", []).append(
            {"url": final_url, "text_chars": text_len})
        page_offers, page_validity = extract_from_page(
            cfg, page, final_url, checked, today, fallback_validity)
        if page_validity and fallback_validity is None:
            fallback_validity = page_validity
        for offer in page_offers:
            if len(offers) >= MAX_OFFERS_PER_PROPERTY:
                break
            dup = None
            for existing in offers:
                same_title = existing["title"].lower() == offer["title"].lower()
                same_terms = (
                    existing["type"] == offer["type"]
                    and offer["discountPercent"] is not None
                    and existing["discountPercent"] == offer["discountPercent"]
                    and (existing["price"] == offer["price"]
                         or existing["price"] is None
                         or offer["price"] is None)
                    and (existing["validTo"] == offer["validTo"]
                         or existing["validTo"] is None
                         or offer["validTo"] is None)
                    and not (re.search(r"january|february|march|april|may|"
                                       r"june|july|august|september|october|"
                                       r"november|december",
                                       existing["title"], re.I)
                             and re.search(r"january|february|march|april|"
                                           r"may|june|july|august|september|"
                                           r"october|november|december",
                                           offer["title"], re.I)
                             and existing["title"].lower()
                             != offer["title"].lower()))
                same_priced = (
                    offer["type"] == "Dining"
                    and existing["type"] == offer["type"]
                    and offer["price"] is not None
                    and existing["price"] == offer["price"]
                    and existing["discountPercent"]
                    == offer["discountPercent"]
                    and (existing["validTo"] == offer["validTo"]
                         or existing["validTo"] is None
                         or offer["validTo"] is None))
                if same_title or same_terms or same_priced:
                    dup = existing
                    break
            if dup is None:
                offers.append(offer)
            elif (dup["validTo"] is None and offer["validTo"]) or \
                    (dup["validFrom"] is None and offer["validFrom"]
                     and dup["validTo"] == offer["validTo"]):
                dup.update(offer)  # keep the copy with stated validity
        for link in find_offer_links(page, final_url, allowed_hosts,
                                     cfg.get("pathContains")):
            if link not in visited and link not in queue:
                queue.append(link)
    rep["offers_extracted"] = len(offers)
    if offers:
        rep["status"] = f"worked: {len(offers)} offers"
    elif rep.get("robots_disallowed") and not rep.get("pages_fetched"):
        rep["status"] = "robots.txt disallows the site paths (respected)"
    elif rep.get("fetch_errors") and not rep.get("pages_fetched"):
        rep["status"] = "blocked/fetch failed: " + rep["fetch_errors"][0]
    elif rep.get("pages_fetched") and max(
            p["text_chars"] for p in rep["pages_fetched"]) < 300:
        rep["status"] = ("little/no text in fetched HTML "
                         "(JS-rendered or empty page)")
    else:
        rep["status"] = ("no verifiable stay/dining offer in fetched official "
                         "pages (no stated % discount or package price; "
                         "offers may be image-only or on Facebook)")
    return offers


def collect_resorts():
    report, all_offers = {}, []
    for cfg in PROPERTIES:
        try:
            all_offers.extend(collect_property(cfg, report))
        except Exception as exc:  # never let one property kill the run
            report.setdefault(cfg["property"], {})["status"] = (
                f"error: {type(exc).__name__} {exc}")
            report[cfg["property"]].setdefault("offers_extracted", 0)
    payload = {
        "generatedAt": now_dhaka().isoformat(),
        "note": "Real resort/hotel stay + hotel dining offers (types "
                "Stay/Dining/Package) fetched from official "
                "property websites only (link-out, no Facebook scraping). "
                "validFrom/validTo=null means the page did not state "
                "validity dates; expired stated offers are dropped.",
        "siteReport": report,
        "offers": all_offers,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    return payload


def main():
    payload = collect_resorts()
    print(json.dumps(payload["siteReport"], ensure_ascii=False, indent=2))
    print(f"\nTotal resort/hotel stay+dining offers: {len(payload['offers'])} -> {OUT}")


if __name__ == "__main__":
    main()
