# Review 6: the uncertain band, as written

`field/review6_uncertain_band.csv`, 194 lines. Labels drafted by the automated process, confirmed by the user on 24 Dec 2026 with the D48 exceptions; the draft columns keep what the user saw. D46: these labels decide the links in the band; the kept model only ordered the lines.

| Label | Drafts | Written |
| --- | --- | --- |
| match | 79 | 70 |
| non_match | 110 | 93 |
| unsure | 5 | 31 |
| total | 194 | 194 |

## D48: far apart on a campus or venue parcel (12 lines, match to unsure)

A parcel qualifies when an S32 college or S34 hospital point lies on it or it is larger than 2 ha: 589 Boston parcels do. The lines below go to the short locator checklist (`field/short_locator_queue.csv`).

| Line | Brand | Metres | Record A | Record B | Why it is unsure |
| --- | --- | --- | --- | --- | --- |
| R6-065 | Dunkin | 127 | 800 Boylston | 800 Boylston Street | 127 m apart on a campus or venue parcel (larger than 2 ha (7.3 ha)) |
| R6-067 | Starbucks | 134 | 110 Huntington | 110 Huntington Avenue | 134 m apart on a campus or venue parcel (larger than 2 ha (3.3 ha)) |
| R6-071 | Starbucks | 139 | 110 Huntington | 110 Huntington Ave | 139 m apart on a campus or venue parcel (larger than 2 ha (3.3 ha)) |
| R6-089 | Dunkin | 119 | 330 HUNTINGTON | 360 Huntington Avenue | 119 m apart on a campus or venue parcel (college: Northeastern University; college: Northeastern University Professional Programs; larger than 2 ha (8.1 ha)) |
| R6-097 | Dunkin | 82 | 360 Huntington Ave | 360 Huntington Ave, Northeastern University | 82 m apart on a campus or venue parcel (college: Northeastern University; college: Northeastern University Professional Programs; larger than 2 ha (8.1 ha)) |
| R6-100 | Dunkin | 80 | 360 Huntington Ave, Northeastern University | 360 Huntington Avenue | 80 m apart on a campus or venue parcel (college: Northeastern University; college: Northeastern University Professional Programs; larger than 2 ha (8.1 ha)) |
| R6-109 | Starbucks | 136 | 360 Huntington Ave | 380 Huntington Avenue | 136 m apart on a campus or venue parcel (college: Northeastern University; college: Northeastern University Professional Programs; larger than 2 ha (8.1 ha)) |
| R6-112 | Starbucks | 134 | 380 Huntington Avenue | 360 Huntington Avenue | 134 m apart on a campus or venue parcel (college: Northeastern University; college: Northeastern University Professional Programs; larger than 2 ha (8.1 ha)) |
| R6-124 | Dunkin | 229 | 100 William T Morrissey | 100 Campus Shuttle Loop | 229 m apart on a campus or venue parcel (college: University of Massachusetts Boston; larger than 2 ha (61.2 ha)) |
| R6-126 | Dunkin | 113 | Prudential Center, 800 Boylston St | 800 Boylston Street | 113 m apart on a campus or venue parcel (larger than 2 ha (7.3 ha)) |
| R6-149 | Dunkin | 268 | 100 William T Morrissey | 100 Morrissey Blvd | 268 m apart on a campus or venue parcel (college: University of Massachusetts Boston; larger than 2 ha (61.2 ha)) |
| R6-161 | Dunkin | 280 | 100 William T Morrissey | 100 Morrissey Blvd UMASS Boston | 280 m apart on a campus or venue parcel (college: University of Massachusetts Boston; larger than 2 ha (61.2 ha)) |

Draft matches more than 75 m apart whose parcel does not qualify stay match (2):

| Line | Metres | Record A | Record B | Draft reason |
| --- | --- | --- | --- | --- |
| R6-096 | 109 | 8 Park | 8 Park Plz City Place | D47: same parcel (133-135 Stuart ST, BOSTON, MA 02116), 1 same-brand license on it |
| R6-103 | 97 | 1 Harbor | One Harbor St | D47: same parcel (1 HARBOR ST, BOSTON, MA 02210), 1 same-brand license on it |

## D48: non_match drafts within 75 m (20 lines rechecked)

A non_match this close stays only with explicit evidence of two stores (differently named counters, or each record standing for its own same-brand license; a shared street address rules out the license reading). Without it: match if no other same-brand record is within 75 m, otherwise unsure. Distances are measured unrounded: a line shown as 75 m may be just over.

| Line | Metres | Record A | Record B | Written | Evidence |
| --- | --- | --- | --- | --- | --- |
| R6-008 | 4 | 749 E Broadway | 749 East Broadway | unsure | 4 m apart, no evidence of two stores, 1 other same-brand record(s) within 75 m |
| R6-034 | 13 | 749 Broadway | 749 E Broadway | unsure | 13 m apart, no evidence of two stores, 1 other same-brand record(s) within 75 m |
| R6-041 | 23 | 168 Canal | 180 Canal St | unsure | 23 m apart, no evidence of two stores, 1 other same-brand record(s) within 75 m |
| R6-059 | 18 | 11 W Broadway | 11 West Broadway | unsure | 18 m apart, no evidence of two stores, 2 other same-brand record(s) within 75 m |
| R6-069 | 45 | 11 Broadway | 11 W Broadway | unsure | 45 m apart, no evidence of two stores, 2 other same-brand record(s) within 75 m |
| R6-072 | 34 | 63-65 Court St Steaming Kettle | 63-65 Court Street | match | 34 m apart, no evidence of two stores, no other same-brand record within 75 m |
| R6-077 | 72 | 157 Seaport | 155 Seaport Blvd | match | 72 m apart, no evidence of two stores, no other same-brand record within 75 m |
| R6-078 | 69 | 700 Atlantic |  | unsure | 69 m apart, no evidence of two stores, 2 other same-brand record(s) within 75 m |
| R6-082 | 70 | 750 Washington | 750 Washington St NE Medical Ctr | unsure | 70 m apart, no evidence of two stores, 3 other same-brand record(s) within 75 m |
| R6-085 | 74 | 601 Congress St | 606 Congress St | unsure | 74 m apart, no evidence of two stores, 1 other same-brand record(s) within 75 m |
| R6-092 | 70 | 75-101 Federal St Federal St | 75-101 Federal Street | match | 70 m apart, no evidence of two stores, no other same-brand record within 75 m |
| R6-093 | 39 | 715 Boylston | 53 Huntington Ave | unsure | 39 m apart, no evidence of two stores, 2 other same-brand record(s) within 75 m |
| R6-099 | 68 | 750 Washington | 16 Kneeland Street | non_match | two same-brand licenses, one for each record |
| R6-101 | 62 | 16 Tremont | 100 City Hall Plaza | non_match | two same-brand licenses, one for each record |
| R6-104 | 35 | 53 Huntington Ave | 715 Boylston Street | unsure | 35 m apart, no evidence of two stores, 2 other same-brand record(s) within 75 m |
| R6-108 | 68 | 750 Washington | 16 Kneeland St, #18 | non_match | two same-brand licenses, one for each record |
| R6-114 | 74 | 2 Park | 12 Charles St S (City Place - Boston) | unsure | 74 m apart, no evidence of two stores, 1 other same-brand record(s) within 75 m |
| R6-115 | 54 | 11 W Broadway | 48 West Broadway | unsure | 54 m apart, no evidence of two stores, 2 other same-brand record(s) within 75 m |
| R6-127 | 68 | 16 KNEELAND | 750 Washington | non_match | two same-brand licenses, one for each record |
| R6-128 | 69 | 16 Tremont Street | 100 City Hall Plaza | non_match | two same-brand licenses, one for each record |

## D49: same street address once spelling is evened out (2 lines)

The drafts compared addresses by their parsed house number and street, which read '749 E Broadway' and '749 East Broadway', or '750 Washington' and '750 Washington St NE Medical Ctr', as different. Evened out (directions spelled out, a store or host name after the street type dropped, a direction on one side only ignored), these pairs share an address on two parcels, which D49 makes unsure. Lines within 75 m were already settled by the D48 recheck; the lines below are beyond it. Changed by the automated process after the confirmation; **accepted by the user on 24 Dec 2026** (consistent with B2-11 and B2-39).

| Line | Metres | Record A | Record B | Draft | Written |
| --- | --- | --- | --- | --- | --- |
| R6-129 | 144 | 750 Washington St NE Medical Ctr | 750 Washington Street | non_match | unsure |
| R6-139 | 170 | 296 State St | 296 State St Boston Long Wharf Marrio Tt | non_match | unsure |

## Parcels that qualify under D48 and carry brand records (37)

| Parcel | Address | Qualifies as | Dunkin' records | Starbucks records |
| --- | --- | --- | --- | --- |
| 0104126000 | Maverick ST, EAST BOSTON, MA 02128 | larger than 2 ha (806.6 ha) | 27 | 22 |
| 0402236000 | 112-54 Forsyth ST, BOSTON, MA 02115 / 360-402 HUNTINGTON AV, BOSTON, MA 02115 | college: Northeastern University; college: Northeastern University Professional Programs; larger than 2 ha (8.1 ha) | 4 | 3 |
| 0305364000 | 195 SUMMER ST, BOSTON, MA 02110 / 700 ATLANTIC AV, BOSTON, MA 02210 / ATLANTIC AV, BOSTON, MA 02210 (+1 more) | larger than 2 ha (7.4 ha) | 2 | 3 |
| 0401037100 | 111 HUNTINGTON AV, BOSTON, MA 02199 / 800 Boylston ST, BOSTON, MA 02116 | larger than 2 ha (7.3 ha) | 3 | 2 |
| 1303400000 | 200 WILLIAM T MORRISSEY BLVD, DORCHESTER, MA 02125 | college: University of Massachusetts Boston; larger than 2 ha (61.2 ha) | 4 | 0 |
| 2100360000 | 685-777 COMMONWEALTH AV, BOSTON, MA 02115 / 685-777 COMMONWEALTH AV, BOSTON, MA 02215 | larger than 2 ha (4.2 ha) | 2 | 2 |
| 0101662000 | 440 WM F MCCLELLAN HW, EAST BOSTON, MA 02128 | larger than 2 ha (3.1 ha) | 0 | 3 |
| 0202210000 | 5-31 Austin ST, CHARLESTOWN, MA 02129 | larger than 2 ha (2.5 ha) | 3 | 0 |
| 0400985000 | 100 HUNTINGTON AV, BOSTON, MA 02116 / 2-16 Harcourt ST, BOSTON, MA 02116 / Harcourt ST, BOSTON, MA 02116 (+5 more) | larger than 2 ha (3.3 ha) | 0 | 3 |
| 0401870000 | 300 LONGWOOD AV, BOSTON, MA 02115 | hospital: Boston Children's Hospital | 0 | 3 |
| 0401954000 | 1 Deaconess RD, BOSTON, MA 02215 | hospital: Beth Israel Deaconess Medical Center - West | 3 | 0 |
| 0402024000 | 550 HUNTINGTON AV, BOSTON, MA 02115 | college: Wentworth Institute of Technology; larger than 2 ha (4.2 ha) | 3 | 0 |
| 1400641010 | 456-476 BLUE HILL AV, DORCHESTER, MA 02121 | larger than 2 ha (2.0 ha) | 3 | 0 |
| 2100401000 | 10 BUICK ST, ALLSTON, MA 02134 / 899-925 COMMONWEALTH AV, ALLSTON, MA 02134 | larger than 2 ha (4.1 ha) | 3 | 0 |
| 0401841000 | 115 PALACE RD, BOSTON, MA 02115 | college: Massachusetts College of Art and Design | 0 | 2 |
| 0401862000 | 320-350 BROOKLINE AV, BOSTON, MA 02115 / 330 BROOKLINE AV, BOSTON, MA 02115 | hospital: Beth Israel Deaconess Medical Center - East; larger than 2 ha (2.6 ha) | 2 | 0 |
| 0503991000 | 595 COMMONWEALTH AV, BOSTON, MA 02215 | college: Boston University | 0 | 2 |
| 0703501055 | 1100-110 MASSACHUSETTS AV, DORCHESTER, MA 02125 | larger than 2 ha (3.8 ha) | 2 | 0 |
| 0801420000 | 818-840 HARRISON AV, BOSTON, MA 02118 / 830 HARRISON AV, BOSTON, MA 02118 | hospital: Boston Medical Center - Menino Pavilion; larger than 2 ha (3.8 ha) | 2 | 0 |
| 2005752010 | 1804-1810 CENTRE ST, WEST ROXBURY, MA 02132 | larger than 2 ha (2.5 ha) | 0 | 2 |
| 2101835100 | 736 Cambridge ST, BRIGHTON, MA 02135 | hospital: Boston Medical Center - Brighton; larger than 2 ha (3.8 ha) | 2 | 0 |
| 0302726000 | 10 BOWDOIN ST 6, BOSTON, MA 02114 / 10 BOWDOIN ST 8, BOSTON, MA 02114 / 10 BOWDOIN ST, BOSTON, MA 02114 (+149 more) | college: Sattler College | 1 | 0 |
| 0302961000 | 30 ROWES WHARF, BOSTON, MA 02110 / 350 ATLANTIC AV, BOSTON, MA 02210 / 60-70 ROWES WHARF, BOSTON, MA 02110 (+94 more) | larger than 2 ha (2.2 ha) | 0 | 1 |
| 0303430000 | Kneeland ST, BOSTON, MA 02111 | larger than 2 ha (14.1 ha) | 0 | 1 |
| 0304675000 | 4 BEACON ST, BOSTON, MA 02108 | college: Suffolk University | 0 | 1 |
| 0305379035 | 800 Washington ST 1, BOSTON, MA 02111 / 800 Washington ST 2, BOSTON, MA 02111 / 800 Washington ST, BOSTON, MA 02111 (+2 more) | hospital: Tufts Medical Center | 1 | 0 |
| 0602672000 | 162-188 SEAPORT BLVD, BOSTON, MA 02210 / 200 SEAPORT BLVD, BOSTON, MA 02210 | larger than 2 ha (9.6 ha) | 1 | 0 |
| 0703501010 | 7 Allstate RD, DORCHESTER, MA 02125 | larger than 2 ha (3.7 ha) | 0 | 1 |
| 0902718010 | 249 RUGGLES ST, ROXBURY CROSSING, MA 02120 | larger than 2 ha (3.2 ha) | 1 | 0 |
| 1302364060 | WILLIAM T MORRISSEY BLVD, SOUTH BOSTON, MA 02127 | larger than 2 ha (5.1 ha) | 1 | 0 |
| 1303445000 | 400-260 Mt Vernon ST, DORCHESTER, MA 02125 | larger than 2 ha (17.8 ha) | 0 | 1 |
| 1605017010 | 2100-2150 DORCHESTER AV, DORCHESTER, MA 02124 | larger than 2 ha (4.7 ha) | 1 | 0 |
| 1804383000 | 854-912 RIVER ST, HYDE PARK, MA 02136 | larger than 2 ha (3.5 ha) | 0 | 1 |
| 2009294000 | 255 SPRING ST, WEST ROXBURY, MA 02132 | larger than 2 ha (12.1 ha) | 0 | 1 |
| 2101272000 | 80-30 WARREN ST, BRIGHTON, MA 02135 | hospital: Franciscan Hospital for Children; larger than 2 ha (4.1 ha) | 1 | 0 |
| 2200863030 | 304-360 WESTERN AV, BRIGHTON, MA 02135 | larger than 2 ha (2.8 ha) | 0 | 1 |
| 2202748000 | N BEACON ST, BRIGHTON, MA 02135 | larger than 2 ha (8.3 ha) | 0 | 1 |

## Review 11: blind audit, built

`field/review11_blind_audit.csv`, 40 lines: 20 auto-accepted and 20 auto-rejected links (D46), 10 per brand on each side, split by venue in proportion to size with at least one per venue, drawn with seed 20261223 and shuffled. Frozen test pairs are left out. The file shows the evidence only: no decision, draft, pair id or distance. The distance was removed at the user's request (24 Dec 2026) because it encodes the rule's own 75 m and 150 m thresholds; the points stay, for the map. The answer key is `data/interim/review/review11_blind_audit_key.csv` (gitignored), SHA-256 `884f1b0dafb880c9310a5a6f39715ef7932deb305c6e104d66a4d79379fdd787`.

| Decision / brand / venue | Drawn | Pool |
| --- | --- | --- |
| auto_accept/Dunkin/campus_venue | 1 | 10 |
| auto_accept/Dunkin/street | 9 | 140 |
| auto_accept/Starbucks/campus_venue | 2 | 8 |
| auto_accept/Starbucks/logan | 1 | 1 |
| auto_accept/Starbucks/street | 7 | 36 |
| auto_reject/Dunkin/campus_venue | 2 | 66 |
| auto_reject/Dunkin/logan | 1 | 3 |
| auto_reject/Dunkin/street | 7 | 212 |
| auto_reject/Starbucks/campus_venue | 3 | 52 |
| auto_reject/Starbucks/logan | 1 | 6 |
| auto_reject/Starbucks/street | 6 | 78 |
