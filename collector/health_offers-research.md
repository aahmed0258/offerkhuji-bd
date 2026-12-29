# Health discounts research — 2026-12-29 (Asia/Dhaka)

Output: `health_offers.json` — 23 verified offers, official provider/bank/Visa websites or official PDFs only. Expired excluded. Facebook-only and aggregator-only claims are listed below as leads, NOT in the JSON (same convention as services.json Thyrocare tile).

## Iqbal's 'ইবিসি তে ২৫% ছাড় সবসময়' — verdict

Most likely **Ibn Sina (ইবনে সিনা)**, not EBL: Ibn Sina Trust's official site states verbatim **"All test cost 25% less (always)"** (ibnsinatrust.com/neurosurgery.php, Advantages list). The word "always" = সবসময় matches exactly. No end date stated.
- EBL check: EBL's official Health & Beauty partner page lists partners (Bangladesh Specialized, Epic, Thyrocare, Labaid, Square, United Healthcare/Medix, BRAC Healthcare, Asgar Ali, Mount Adora, Omnicare, DocTime etc.) but the fetched official page text gives **no percentages**. Aggregators claim EBL 25% at Bangladesh Specialized (OPD pathology), Thyrocare lab tests, Epic radiology etc. — NOT verified on ebl.com.bd text, so excluded. Only EBL % verified on official site: Lavender co-brand Labaid 15%/10%/10%.
- UCB alternative (ইউসিবি mis-heard): UCB official PDF has 25% at AMZ Hospital lab tests, valid until further notice — included, but "always" wording still points to Ibn Sina.

## Diagnostic providers checked (official sites)

- **Popular Diagnostic**: official site promotes health packages, no package price/discount in fetched official text. Old FB Primary Package ৳6,480→৳4,515 had comments price increased — excluded (already tile in services.json).
- **Ibn Sina**: 25% less always (above) + 21 official packages ৳2,150–17,300 vs original rates (Basic ৳8,620→5,750). Included.
- **Labaid**: no %/package price on labaidgroup.com fetched; Visa BD 15%/10% to 2027-01-14 included. Corporate/MoU discounts in news excluded.
- **Square**: no public static official package price/discount found (matches services.json tile). City Amex Platinum BDT 15,000 Square checkup savings included as card offer.
- **Evercare**: official package prices exist (e.g. Physical Fitness ৳6,000, Executive ৳18,000) with no stated % — price-only, excluded from discount list. Visa commercial packages 25/27/32% included.
- **United/Continental**: United Healthcare Visa 20/10/5% included. Continental package prices only via third parties — excluded.
- **Medinova**: Hajj package ৳2,100 on official FB (2026-12-04), no website % — lead only. Third-party "25% list" excluded.
- **Chevron (Chattogram)**: no official-site discount found; Chhaya subscription up to 30% is a paid third-party card — excluded.
- **Epic (Chattogram)**: official package price pairs Basic ৳9,030→5,500, Liver ৳10,120→6,200 — included. No validity stated.
- **Thyrocare BD**: Winter Essential 65% ৳10,000→3,499 + free home collection on official FB 2026-12-13, no clear validity, no website offer — lead only (Shustho offers expired 2026-11-30, excluded).

## Bank card health offers checked

Verified & included: EBL Lavender-Labaid; City Amex Platinum welcome; BRAC (BRAC Healthcare 20%, Ascent 50% x2 — all expiring 2026-12-31; Universal 10% to 2028); MTB (Bangladesh Specialized 25/15, Asgar Ali, Praava — no validity on pages); UCB PDF (AMZ 25%, Asgar Ali, Apollo Imperial 12%, Medix 20/10 — "until further notice", PDF looks older, confirm; other rows in PDF have scrambled name/discount mapping in text extraction, deliberately not assigned); Islami Bank PDF (Islami Bank Hospital 40/35, Ibn Sina 30% — no validity stated, stacking with Ibn Sina 25% not stated); SCB Assurance up to 35%.
Not verified on official website (leads only): Prime (United Healthcare 20/10/5 in news; HDCL/Ascent MoUs, no % on primebank.com.bd), DBBL (complimentary checkup for Signature/World via third parties), Pubali (United up to 20% in news; Ascent 50% to 2026-12-31 on official FB), HSBC (retail wind-down; no health % found), LankaBangla (up to 50% endorsed hospitals + diabetes packages to 2026-12-31, Ascent 50% to 2027-02-28 — official FB only).

## MFS

- bKash: official bkash.com "Payment Means bKash" page confirms healthcare offers till 2026-12-31 but fetched text gives no amount/code. Aggregators report H2 (৳100 off, min ৳2,000, up to ৳200) and H3 codes till 2026-12-31 — not in JSON until amount verified on bkash.com/Offer Finder. Earlier bKash healthcare campaigns (May/Jul) expired.
- Nagad: no current health cashback/discount found on nagad.com.bd.

## Existing files

- card_offers.json health hits (15): mostly Union Bank list (Labaid Cancer 25/10, Evercare up to 55% checkup, etc.), Padma, Shimanto, NCC — no validity dates, source is bank list page; not duplicated here except where independently verified above. Union Bank Square ৳8,999/5% and Medinova 10% also seen on unionbank.com.bd search snippet.
- services.json health: Evercare/United/Labaid/Praava Visa offers + Popular/Square/Thyrocare tiles. Visa three duplicated here for standalone health list; Praava Visa package expires 2026-12-31 (in services.json, not duplicated).

## Cautions for app copy

- Several offers expire 2026-12-31 (BRAC x3) — auto-hide after that date.
- "No validity stated" entries (MTB, Islami, UCB, EBL Lavender, Ibn Sina, Epic, City, SCB) must show "confirm before paying" — never present as guaranteed/always except Ibn Sina's own "always" wording, still with confirm note.
- Do not claim Ibn Sina 25% + Islami 30% stacking.
