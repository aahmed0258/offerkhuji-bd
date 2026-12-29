# Doctor wing — Chattogram, Cox's Bazar, Cumilla, Feni

Date checked: 2026-12-29. Output: `doctor_chattogram.json`
Schema: `{"hospitals":[{name,city,area,type,website,phone,source,lastChecked}],"doctors":[{name,specialty,qualifications,chambers:[{hospital,city,area,days,time,phone}],source,lastChecked}]}`

## Counts

| City | Hospitals | Doctors |
|---|---|---|
| Chattogram | 5 | 26 |
| Cox's Bazar | 3 | 13 |
| Cumilla | 3 | 15 |
| Feni | 3 | 11 |
| **Total** | **14** | **65** |

30 of 65 doctors have a stated chamber schedule (days and/or time). All other
`days`/`time` fields are left empty — never inferred from general OPD hours.

## Method / rules applied

- Sources are hospital official websites and public doctor directories only.
  Google Maps was not scraped; place/address snippets that appear inside
  search results were not used as a source.
- Gentle fetch: a small number of public pages read via search/text fetch;
  no bulk crawling, no bypassing blocks.
- No personal mobiles. Parkview and Max official pages list individual
  serial/contact mobiles — these were **excluded**; chamber phone is the
  hospital hotline instead (Parkview +8809610-818888). Where no public
  hospital/appointment number could be verified (Max, Cox's Bazar Medical
  College & Hospital, Feni Care), `phone` is empty.
- Appointment/hotline numbers kept are published hospital numbers:
  Evercare 10663, Apollo Imperial 09610-847847, CMOSH 09610800999,
  Fouad Al-Khateeb 09640-122122, Moon +88 09678 770 121,
  Eastern (labelled "Hospital" on its official board page) +8801733559488,
  Cumilla Medical College Hospital landline 081-65401 (DGHS registry),
  Concept Feni 09652-865540, Feni Sadar landline 02337734069 (DGHS registry),
  Union Hospital appointment +8801404051811 (public directory).
- Qualifications/specialty only where the source states them; otherwise empty.
  Concept Hospital Feni publishes schedules in Bangla — translated literally.
- App was not edited.

## Sources by hospital

### Chattogram
- Evercare Hospital Chattogram (official): https://www.evercarebd.com/en/chattogram/doctors/all and https://www.evercarebd.com/en/chattogram/specialities/internal-medicine — 7 doctors, no individual schedules published on these pages.
- Parkview Hospital Limited (official): https://parkview.com.bd/our-consultant-doctors/ — 10 doctors with stated days/times; individual serial mobiles omitted.
- Apollo Imperial Hospitals (official): https://aihlbd.org/best-medicine-specialist-chittagong/ — 6 internal-medicine doctors with qualifications; page says individual consultants keep their own schedules, so days/time left empty.
- Max Hospital & Diagnostics Ltd. (official): https://maxhospitalbd.com/nephrology/ — 3 nephrology names from official page/search extract; qualifications and schedules not in extracted text, left empty. Individual contact numbers on Max department pages omitted.
- Chattogram Maa-O-Shishu Hospital (official): https://www.cmoshbd.org/ — hospital entry only (Agrabad, hotline 10613 / 09610800999); no doctor roster extracted from official site.

### Cox's Bazar
- Fouad Al-Khateeb Hospital (official hospital entry): https://www.fouadhospitalbd.com/ — official site confirms address/hotline/60 doctors but no named roster in fetched text. Doctor schedules from public directory: https://ratekom.com/fouad-al-khateeb-hospital-doctor-list-appointment-number/ (8 doctors).
- Cox's Bazar Medical College & Hospital: doctors from public directory https://doctlab.com/doctors/hospital/coxs-bazar-medical-college-hospital (4 doctors, qualifications stated, no schedules). Official college site http://coxmc.edu.bd. Third-party phone numbers conflicted, so phone left empty.
- Union Hospital, Cox's Bazar: https://doctorbangladesh.bd/union-hospital-coxs-bazar and doctor page https://doctorbangladesh.bd/doctors/dr-h-m-kaiser (1 doctor, Thu/Fri schedule).

### Cumilla
- Moon Hospital Limited (official individual doctor pages under https://www.moonhospitalltd.com/doctors/…) — 8 doctors with qualifications; no schedules in extracted text, left empty.
- Eastern Medical College & Hospital (official): https://www.emccomilla.com/board_of_directors.html — 4 doctors with department/qualifications; no chamber schedules.
- Cumilla Medical College Hospital: hospital identity/phone from DGHS Facility Registry https://hrm.dghs.gov.bd/public/facility-registry/facilities/862/profile ; doctors from public directory https://doctlab.com/doctors/hospital/cumilla-medical-college-hospital (3 doctors).

### Feni
- Concept Hospital (official): https://hospital.conceptfeni.com/ (via https://conceptfeni.com/) — 6 doctors with Bangla schedules, translated; qualifications not shown on homepage, left empty. Hotline 09652-865540, Trunk Road (Cumilla Bus Stand).
- Feni 250 Bed District Sadar Hospital: DGHS Facility Registry https://hrm.dghs.gov.bd/public/facility-registry/facilities/948/profile — hospital entry only, landline 02337734069; facility mobile in registry not copied (could be personal/official-duty mobile).
- Feni Care Hospital: public directory https://www.healthclubfeni.com/en/consultants/hospital/feni-care-hospital — 5 doctors with schedules (Bangla, translated); directory hotline belongs to the platform, so hospital phone left empty. Duplicate listing of Dr. Kamrun Nahar (Roli) on that page counted once.

## Caveats / next steps

- Directory-sourced schedules (Fouad, Feni Care, Union) and rosters
  (Cox's Bazar Medical College, Cumilla Medical College) can go stale —
  confirm by hospital hotline before publishing prominently.
- Evercare/Apollo/Moon/Eastern doctors have no schedule in this file because
  the fetched official pages did not state individual days/times; individual
  profile pages may carry them and could be added in a follow-up pass.
- CMOSH and Feni Sadar are hospital-only entries until an official/public
  doctor roster is verified.
- Name spellings follow the cited source (e.g. "Dr. Suman Sen" per RateKom;
  other pages spell Sumon Sen — verify before merging with other datasets).
