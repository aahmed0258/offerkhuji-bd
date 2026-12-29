# Doctor wing — North (Rajshahi, Bogura, Rangpur) research

Date checked: 2026-12-29
Output: `doctor_north.json` — 9 hospitals (3 per city), 52 doctors
(Rajshahi 20, Bogura 16, Rangpur 16).

## Rules applied
- Sources: hospital/medical-college official websites first; public doctor
  directories only where the official site has no usable doctor list
  (Shaheed Ziaur Rahman via DaktarList, Rangpur Community and part of Prime
  via Doctors24). No Google Maps data used.
- No personal mobile numbers: mobile-format numbers were dropped even when
  an official site published them as hotlines (Barind, Prime phone left
  blank). Only landlines / 096 hotlines kept.
- Gentle fetching: individual pages via search/open only, no bulk crawl,
  no repeated hammering of any host.
- Never invent: qualifications, days and times left blank (`""`) wherever the
  source page did not state them. Only 2 doctors have verified visiting
  time/days (Prime Medical College official profile PDFs).

## Hospitals
| City | Hospital | Area | Type | Source |
|---|---|---|---|---|
| Rajshahi | Rajshahi Medical College Hospital | Laxmipur | Government | rmc.edu.bd/our-faculties (phone 02588857150), rmch.gov.bd |
| Rajshahi | Barind Medical College & Hospital | Choto Bongram, Chandrima | Private | bmc.edu.bd |
| Rajshahi | Islami Bank Medical College Hospital | Nowdapara, Sopura | Private | ibmchr.com (hotline 09601561000) |
| Bogura | Shaheed Ziaur Rahman Medical College & Hospital | Silimpur | Government | daktarlist.com hospital page; official site szmc.gov.bd |
| Bogura | TMSS Medical College & Rafatullah Community Hospital | Rangpur Road, Thengamara | Private | tmcrch.com, tmcrch.com/home/doctors |
| Bogura | Popular Diagnostic Centre Ltd. (Bogura) | Thanthania, Sherpur Road | Private diagnostic/consultation | bangladeshdoctor.com directory; populardiagnostic.com |
| Rangpur | Rangpur Medical College Hospital | Dhap | Government | rpmc.edu.bd/hospital, /internal-medicine, /general-surgery |
| Rangpur | Rangpur Community Medical College Hospital | Medical East Gate | Private | rcmch.com.bd/contact-us.php (reception 02589966365) |
| Rangpur | Prime Medical College Hospital | Pirjabad, Badargonj Road | Private | pmcbd.org/web |

## Doctors by source
- Rajshahi Medical College (12): official "Our Faculties" page — name,
  qualification and department as published. Note: that page may be dated;
  some entries say "served as". Flagged for re-verification before launch.
- Barind (6): official homepage consultant cards — specialty only,
  qualifications not shown, left blank.
- Islami Bank (2): official doctor-profile pages with qualifications.
- TMSS (8): official doctors page by department — qualifications not shown,
  left blank.
- Shaheed Ziaur Rahman (8): DaktarList public directory — name,
  qualification, specialty. Chamber days/time not extracted (directory
  shows only day initials), left blank.
- Rangpur Medical College (6): official Internal Medicine and General
  Surgery department directories — qualifications blank on source.
- Rangpur Community (6): Doctors24 public directory with qualifications;
  hospital contact cross-checked on official rcmch.com.bd.
- Prime (4): 2 from official pmcbd.org profile PDFs (with visiting hours,
  except Friday), 2 from Doctors24 directory.

## Gaps / cautions
- Popular Diagnostic Bogura listed as a hospital entry (consultation centre)
  but no doctors attached yet — its roster needs its own pass.
- Visiting days/times missing for 50/52 doctors; do not display a schedule
  in the app until verified per doctor.
- Faculty lists (RMC, RpMC) prove affiliation, not private chamber hours;
  chamber = hospital itself in this dataset.
- Re-check RMC faculty currency and SZMCH/RCMC directory entries with the
  hospitals before publishing; directories can lag transfers/retirements.
