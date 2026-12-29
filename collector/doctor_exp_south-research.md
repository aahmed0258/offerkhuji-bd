# Doctor expansion B — Chattogram, Khulna, Barishal divisions (all districts)

Date checked: 2026-12-29. Output: `doctor_exp_south.json`
Schema: `{"hospitals":[{name,city,district,area,type,website,phone,source,lastChecked}],"doctors":[{name,specialty,qualifications,chambers:[{hospital,city,district,area,days,time,phone}],source,lastChecked}]}`
(city = district town, kept for compatibility with existing doctor files; district field added to every hospital and chamber.)

## Counts — 112 facilities, 253 doctors, 50 with stated chamber days/time

| District | Facilities | Doctors |
|---|---|---|
| Chattogram | 8 | 38 |
| Cox's Bazar | 4 | 13 |
| Cumilla | 4 | 15 |
| Feni | 3 | 11 |
| Noakhali | 4 | 15 |
| Lakshmipur | 4 | 14 |
| Chandpur | 4 | 9 |
| Brahmanbaria | 4 | 9 |
| Rangamati | 4 | 8 |
| Khagrachhari | 4 | 4 |
| Bandarban | 4 | 4 |
| Khulna | 5 | 11 |
| Jashore | 4 | 12 |
| Satkhira | 4 | 8 |
| Bagerhat | 4 | 5 |
| Kushtia | 4 | 8 |
| Chuadanga | 4 | 2 |
| Meherpur | 4 | 9 |
| Jhenaidah | 4 | 4 |
| Magura | 4 | 8 |
| Narail | 4 | 5 |
| Barishal | 5 | 10 |
| Bhola | 4 | 13 |
| Patuakhali | 4 | 8 |
| Pirojpur | 3 | 3 |
| Jhalokati | 4 | 2 |
| Barguna | 4 | 5 |

Every one of the 27 districts has at least a government sadar/medical-college
facility registry entry plus private hospital/clinic/diagnostic entries.
No district is at 0 doctors; thinnest are Chuadanga (2) and Jhalokati (2).

## Method / rules applied

- Base: existing `doctor_chattogram.json` (Chattogram, Cox's Bazar, Cumilla,
  Feni — 14 facilities / 65 doctors, official hospital sites + public
  directories, see `doctor-chattogram-research.md`) carried in with district
  field added, then expanded. Note for merger: those 14/65 will dedupe
  against the existing regional file by name+city / name+specialty.
- New districts: government sadar/medical-college hospital + top private
  hospital/clinic/diagnostic lab per district, from official pages where
  available (DGHS facility registry / DGHS district-hospital list, hospital
  sites) and otherwise public doctor directories (DoctorBDinfo, MediGhor,
  HealthCareBD, DoctorBangladesh, DaktarLink, DoctLab, Doctor Talika,
  JessoreInfo summarising Ibn Sina/Queens published rosters, Deho/Shasthya
  DGHS-registry facility lists). Google Maps was not scraped; place/address
  snippets inside search results were not used as a source.
- Doctors/specialty/qualifications/days/time only where the cited source
  states them; otherwise empty — never inferred from general OPD hours.
- No personal mobiles. Chamber/hospital phone is only a published hospital
  hotline (096xx/106xx) or landline where verified; otherwise empty.
  Directory booking numbers (e.g. Doctor Talika, Khulna Doctors Hub) and
  individual serial mobiles were excluded. Two numbers carried from the
  earlier Chattogram file are labelled hospital/appointment numbers by their
  sources (Union Hospital Cox's Bazar, Eastern Medical College Cumilla) —
  re-verify before prominent display.
- Doctors deduped by name+specialty with chambers combined (e.g. a visiting
  consultant listed in two districts keeps both chambers).

## Gaps / caveats

- Chuadanga (2 doctors) and Jhalokati (2): public directories are thin/masked
  (HealthCareBD hides chamber names); facility registry is complete but
  doctor rosters need a follow-up pass on facility Facebook/official pages.
- Khagrachhari (4), Bandarban (4), Jhenaidah (4), Pirojpur (3): same —
  hill-district and small-district rosters are sparsely published; several
  registry facilities (Cure/Parkside Khagrachhari, Metro Bandarban, Al Amin
  Jhenaidah, Ma Diagnostic Pirojpur, Queens/Popular Magura, Ballavpur
  Mission Meherpur, ABC Diagnostic Rangamati, South Apollo Barishal,
  Gazi/Khulna City medical colleges, 250-bed general hospitals in
  Khulna/Jashore/Kushtia/Barishal) are honest registry entries with
  0 doctors in this pass rather than invented rosters.
- Directory-sourced rosters/schedules can go stale and occasionally conflict
  (e.g. same name listed with different specialties in Bhola vs Patuakhali
  kept as separate entries as published). Confirm by hospital phone before
  going — UI should keep that warning.
- Khulna Doctors Hub area pages were used only for facility existence in
  Chuadanga/Meherpur/Jhenaidah/Magura/Narail where nothing better surfaced;
  its generic "100+ doctors" claims were not used.
- Govt facility identity/phone for several sadar hospitals comes from the
  DGHS district-hospital list (older PDF) where no current official page
  surfaced; landlines may have changed.

## Sources used (unique)

- http://hospitaldghs.gov.bd/wp-content/uploads/2019/12/District-Hospital.pdf
- http://ratings.com.bd/doctor/dr-md-sajjadul-amin-chowdhury/
- http://ratings.com.bd/doctor/dr-shahana-rahman/
- http://ratings.com.bd/gynecology-doctors-in-lakshmipur-where-they-see-patients-december-2026/
- http://ratings.com.bd/medicine-doctors-in-brahmanbaria-where-they-see-patients-december-2026/
- https://DoctorBDinfo.com/hospital/labaid-diagnostic-magura/print
- https://DoctorBDinfo.com/hospital/padma-diagnostic-center-lakshmipur/print
- https://DoctorBDinfo.com/hospital/patuakhali-medical-college-and-hospital/print
- https://DoctorBDinfo.com/hospital/popular-diagnostic-noakhali/print
- https://aihlbd.org/best-medicine-specialist-chittagong/
- https://alldoctorkhulna.com/doctors-in-narail
- https://care.sammx.com/hospitals/khulna-medical-college/
- https://daktarachen.com/en/doctor/156
- https://daktarachen.com/en/doctor/location/patuakhali
- https://daktarachen.com/en/doctor/location/satkhira/3
- https://daktarlist.com/hospital/cmch-doctor-list-contact
- https://deho.ai/facilities/in/bandarban
- https://deho.ai/facilities/in/jhalakathi
- https://deho.ai/facilities/in/khagrachhari
- https://dochub.bd/directory-doctors?page=105
- https://dochub.bd/find-doctors?page=6&directory_page=164
- https://doctlab.com/doctors/hospital/coxs-bazar-medical-college-hospital
- https://doctlab.com/doctors/hospital/cumilla-medical-college-hospital
- https://doctlab.com/doctors/hospital/khulna-medical-college-hospital
- https://doctlab.com/doctors/hospital/popular-diagnostic-center-barisal
- https://doctorbangladesh.bd/doctors-bagerhat
- https://doctorbangladesh.bd/doctors-jashore
- https://doctorbangladesh.bd/doctors-satkhira
- https://doctorbangladesh.bd/doctors/dr-h-m-kaiser
- https://doctorbangladesh.bd/kushtia-medical-college-hospital
- https://doctorbangladesh.bd/kushtia-medical-college-hospital?specialty=dermatologist
- https://doctorbangladesh.bd/rangamati-medical-college-hospital?specialty=cardiology-heart-diseases-hypertension-rheumatic-fever-specialist
- https://doctorbangladesh.bd/rangamati-medical-college-hospital?specialty=medicine-specialist
- https://doctorbangladesh.bd/rangamati-medical-college-hospital?specialty=orthopedic-surgeon
- https://doctorbangladesh.bd/union-hospital-coxs-bazar
- https://doctors24.bd/doctors/brahmanbaria/all
- https://doctors24.bd/doctors/chandpur/all
- https://doctors24.bd/doctors/kushtia/all?page=2
- https://doctors24.bd/doctors/kushtia/all?page=3
- https://doctors24.bd/hospital/khulna-medical-college-hospital
- https://doctors24.bd/hospital/sher-e-bangla-medical-college-hospital-barishal
- https://doctortalika.com/hospital/bhola-square-hospital-and-diagnostic-center
- https://doctortalika.com/hospital/digital-diagnostic-center-bhola-sadar
- https://hospital.conceptfeni.com/
- https://hrm.dghs.gov.bd/public/facility-registry/facilities/1043/profile?tab=detailed-information
- https://hrm.dghs.gov.bd/public/facility-registry/facilities/667/profile
- https://hrm.dghs.gov.bd/public/facility-registry/facilities/862/profile
- https://hrm.dghs.gov.bd/public/facility-registry/facilities/948/profile
- https://hrm.dghs.gov.bd/public/facility-registry/facilities/995/profile
- https://jessoreinfo.com/best-liver-specialist-in-jessore/
- https://jessoreinfo.com/best-medicine-doctor-in-jessore/
- https://jessoreinfo.com/best-shishu-doctor-in-jessore/
- https://khulnadoctorshub.com/area/chuadanga/chuadanga-sadar
- https://khulnadoctorshub.com/area/jhenaidah/jhenaidah-sadar
- https://khulnadoctorshub.com/area/magura-sadar
- https://khulnadoctorshub.com/area/meherpur/meherpur-sadar
- https://khulnadoctorshub.com/area/narail/narail-sadar
- https://khulnadoctorshub.com/diagnostic-centers/magura-popular-diagnostic-center-magura-sadar-magura
- https://khulnadoctorshub.com/hospital/250-bed-district-sadar-hospital-meherpur
- https://khulnadoctorshub.com/hospital/jashore-medical-college-hospital
- https://khulnadoctorshub.com/hospital/life-care-d-lab-hospital-meherpur
- https://khulnadoctorshub.com/hospital/magura-queens-hospital-magura-sadar-magura
- https://maxhospitalbd.com/nephrology/
- https://medexly.com/doctors/dr-musfiqur-rahaman-shahed-otolaryngologist-bangladesh/
- https://medighor.com/en/doctors/?district=barisal&page=3
- https://medighor.com/en/doctors/?district=noakhali
- https://medighor.com/en/hospitals/faridgonj-diabetic-center-general-hospital/
- https://medighor.com/en/hospitals/labaid-limited-diagnostics-magura/
- https://medighor.com/en/hospitals/popular-diagnostic-centre-ltd-khulna/
- https://medighor.com/en/hospitals/rahat-anwar-hospital-barisal/
- https://parkview.com.bd/our-consultant-doctors/
- https://rajdoctors.com/barisal/clinic/ma-diagnostic/
- https://ratekom.com/fouad-al-khateeb-hospital-doctor-list-appointment-number/
- https://ratings.com.bd/doctor/dr-sheikh-jalish-mahmud-ratul/
- https://shasthya.com/en/health-facilities?division=Chittagong&district=Khagrachhari&page=2
- https://www.cmoshbd.org/
- https://www.ctgmhpl.com/doctors
- https://www.daktarachen.com/en/doctor/location/jashore/4
- https://www.daktarlink.com/specialty/general-surgery/brahmanbaria
- https://www.daktarlink.com/specialty/medicine/brahmanbaria
- https://www.daktarlink.com/specialty/medicine/chandpur
- https://www.daktarlink.com/specialty/medicine/noakhali
- https://www.doctorsfindbd.com/en/hospitals/khulna-medical-college
- https://www.doctorsfindbd.com/en/hospitals/sher-e-bangla-medical-college-hospital
- https://www.emccomilla.com/board_of_directors.html
- https://www.evercarebd.com/en/chattogram/doctors/all
- https://www.evercarebd.com/en/chattogram/specialities/internal-medicine
- https://www.facebook.com/Alokpirojpur/posts/pfbid0pD7HSXDiPuVKPnzVEjzoW5FG6uy77T9bHTGRjKX928JHVUAamk1XzUXYXzRSjZeDl
- https://www.facebook.com/hasan.sabbir.102/posts/pfbid02WKJqYqkftFfL2SWHnFFUiXediuK4CFCsKugfKD5qHHWoiF9qvQKtbdBpMJDLcLb4l
- https://www.facebook.com/momtaj.khatun.883983/posts/pfbid02k3ySUkRaUqPSny7EDTgXscVTe3nSmVyJUQ8xEeK39yeBQ249eaUcxu7AHWso5ianl
- https://www.facebook.com/permalink.php?story_fbid=pfbid02F5ZC687tTh2cfc9WXAxTKufUgeM6CNJk9P6XjJ9b765nyMLAYqQ1L9CHmFiztQ3hl&id=61580859126246
- https://www.fouadhospitalbd.com/
- https://www.healthcarebd.com/dr/dr-dipankar-tanchangya-ent/
- https://www.healthcarebd.com/dr/dr-md-hossain-ahmed/
- https://www.healthcarebd.com/dr/dr-md-rokib-sadi/
- https://www.healthcarebd.com/endocrinologist-in-jhalakathi/
- https://www.healthcarebd.com/find-a-doctor/?pg=738&specialty&city&area&gender&dr_name&product_count=96
- https://www.healthcarebd.com/find-a-doctor/?specialty=cardiology&city=barguna
- https://www.healthcarebd.com/find-a-doctor/?specialty=physical-medicine-rehabilitation&city=barguna&pg=1
- https://www.healthcarebd.com/institution/doctors-care-clinic-hospital/
- https://www.healthcarebd.com/institution/habib-medical-centre/
- https://www.healthcarebd.com/institution/healthcare-hospital-khagrachhari/
- https://www.healthcarebd.com/institution/khagrachhari-sadar-hospital/
- https://www.healthcarebd.com/institution/life-care-clinic-diagnostic-centre-barguna/
- https://www.healthcarebd.com/institution/medilab-medical-services-narail/
- https://www.healthcarebd.com/institution/pirojpur-zilla-sadar-hospital/
- https://www.healthcarebd.com/institution/sadar-hospital-jhenaidah/
- https://www.healthcarebd.com/institution/samata-diagnostic-center-jhenaidah/
- https://www.healthcarebd.com/medicine-specialist-in-narail/
- https://www.healthcarebd.com/neurologist-in-patuakhali/
- https://www.healthclubfeni.com/en/consultants/hospital/feni-care-hospital
- https://www.moonhospitalltd.com/doctors/6908406870938742f19f0b91
- https://www.moonhospitalltd.com/doctors/6909f31b70938742f19f385f
- https://www.moonhospitalltd.com/doctors/690b21a670938742f19f56d5
- https://www.moonhospitalltd.com/doctors/690ee08770938742f19fc64e
- https://www.moonhospitalltd.com/doctors/690ef53f70938742f19fc853
- https://www.moonhospitalltd.com/doctors/691c06b79584c4c1465aba3e
- https://www.moonhospitalltd.com/doctors/6a7b1c1981e7b85af5ee22dc
- https://www.moonhospitalltd.com/doctors/6b19415353ee078f52b29429
