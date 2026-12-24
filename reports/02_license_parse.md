# Phase 2 task 2: license name and address parse (review 2)

Run `r20261224T042910Z`. Input: the S01 substring set from the Phase 1 snapshot, 153 rows (109 Dunkin’, 44 Starbucks). Raw strings are kept unchanged in `stg_license_norm`; this file shows the parse beside them. Franchisee labels are masked here and stored only in restricted staging; the unmasked review copy is local, at `data/interim/review/02_license_parse_full.csv`.

## Summary

| Measure | Rows |
| --- | ---: |
| In the portal prefix-search set | 107 Dunkin’ / 42 Starbucks |
| Only in the substring set | 4 |
| Plain brand name, nothing to parse | 80 |
| Store number | 16 |
| Host | 16 |
| Location label (matches the address or city) | 13 |
| Franchisee label (restricted) | 10 |
| Format hint | 3 |
| Logan rows (gate, terminal, security side parsed where named) | 18 |
| **Unclassified label: your call** | **4** |

## Rows that need your check

| Row | Brand | Name (masked) | Address | Parse | Why |
| ---: | --- | --- | --- | --- | --- |
| 940 | Dunkin | Dunkin Donuts | 200 Terminal |  | Logan |
| 983 | Dunkin | Dunkin Donuts/Airside | 400 Terminal | security_side=post-security | Logan |
| 985 | Dunkin | Dunkin Donuts-Amer Airlines/Landside | 200 LOGAN AIRPORT TRMNL B | host=american airlines; terminal=B; security_side=pre-security | host; Logan |
| 986 | Dunkin | DUNKIN DONUTS(ARRIVAL) | 100 Terminal | terminal_area=arrival | Logan |
| 989 | Dunkin | Dunkin' Donuts([franchisee]) | 155 Spring | franchisee=[restricted] | franchisee label |
| 992 | Dunkin | DUNKIN DONUTS (CITY PLACE) | 8 Park | unclassified=city place | unclassified label |
| 993 | Dunkin | DUNKIN DONUTS(DEPARTURE) | 100 LOGAN AIRPORT TRMNL A | terminal=A; terminal_area=departure | Logan |
| 994 | Dunkin | DUNKIN DONUTS/[franchisee] | 100 Legends | franchisee=[restricted] | franchisee label |
| 996 | Dunkin | DUNKIN DONUTS/GALLERIA | 340 Longwood | unclassified=galleria | unclassified label |
| 997 | Dunkin | DUNKIN DONUTS @ HAYDEN HALL | 330 HUNTINGTON | host=hayden hall | host |
| 999 | Dunkin | Dunkin Donuts Kiosk | 640 Atlantic | format_hint=kiosk | format |
| 1000 | Dunkin | Dunkin Donuts @ MBTA Station | 145 Dartmouth | host=mbta station | host |
| 1001 | Dunkin | Dunkin Donuts North Station | 100 Legends | unclassified=north station | unclassified label |
| 1002 | Dunkin | DUNKIN DONUTS/[franchisee] | 66 CORNHILL | franchisee=[restricted] | franchisee label |
| 1003 | Dunkin | DUNKIN DONUTS(SATELLITE) | 100 Terminal | terminal_area=satellite | Logan |
| 1004 | Dunkin | DUNKIN DONUTS/[franchisee] | 440 Massachusetts | unclassified=[franchisee] | unclassified label |
| 1005 | Dunkin | Dunkin Donuts @ Stop & Shop | 1100 MASSACHUSETTS | host=stop and shop | host |
| 1007 | Dunkin | DUNKIN DONUTS/[franchisee] | 500 Terminal | franchisee=[restricted] | franchisee label; Logan |
| 1008 | Dunkin | DUNKIN' DONUTS-[franchisee] | 111 State | franchisee=[restricted] | franchisee label |
| 1009 | Dunkin | DUNKIN' DONUTS/[franchisee] | 1 Summer | franchisee=[restricted] | franchisee label |
| 1010 | Dunkin | DUNKIN'DONUTS/[franchisee] | 101 Summer | franchisee=[restricted] | franchisee label |
| 1011 | Dunkin | DUNKIN DONUTS([franchisee]) | 942 Hyde Park | franchisee=[restricted] | franchisee label |
| 1012 | Dunkin | DUNKIN/DONUT/[franchisee] | 630 Washington | franchisee=[restricted] | franchisee label |
| 1013 | Dunkin | Dunkin Gate C 29 | 300 Terminal | gate=C29 | Logan |
| 1014 | Dunkin | Dunkin Gate C Baggage Claim | 300 Terminal | gate=C; terminal_area=baggage claim | Logan |
| 1015 | Dunkin | Dunkin/Hudson Gate C25 | 300 Terminal | host=hudson; gate=C25 | host; Logan |
| 1016 | Dunkin | DUNKIN ([franchisee]) | 4610 Washington | franchisee=[restricted] | franchisee label |
| 1018 | Dunkin | Dunkin-Term E Airside | 100 Terminal | terminal=E; security_side=post-security | Logan |
| 1200 | Dunkin | Franciscan Children's Hospital/Dunkin Donuts | 30 Warren | host=franciscan childrens hospital | host; outside portal set |
| 2613 | Dunkin | Sodexo @ Dunkin | 550 Huntington | host=sodexo | host |
| 2761 | Dunkin | Stop & Shop/Dunkin Donuts #18 | 535 Freeport | store_number=18; host=stop and shop | host; outside portal set |
| 893 | Starbucks | Double Tree Club Hotel/Starbucks | 821 WASHINGTON | host=double tree club hotel | host; outside portal set |
| 1789 | Starbucks | Macy's Starbucks Kiosk | 450 Washington | host=macys; format_hint=kiosk | host; format |
| 1833 | Starbucks | MassArt Starbucks | 625 Huntington | host=massart | host |
| 2378 | Starbucks | Renaissance Hotel (Starbucks) | 606 Congress | host=renaissance hotel | host |
| 2697 | Starbucks | Starbucks | 100 LOGAN AIRPORT TRMNL A | terminal=A | Logan |
| 2699 | Starbucks | Starbucks | 200 Terminal |  | Logan |
| 2704 | Starbucks | Starbucks at Cafe 73 | 73 Tremont | host=cafe 73 | host |
| 2705 | Starbucks | Starbucks - B18 | 200 Terminal | gate=B18 | Logan |
| 2706 | Starbucks | Starbucks B1-B3 Pre-Security | 200 Terminal | gate=B1-B3; security_side=pre-security | Logan |
| 2707 | Starbucks | Starbucks - B27 | 200 Terminal | gate=B27 | Logan |
| 2708 | Starbucks | Starbucks Bike | 300 Longwood | format_hint=bike | format |
| 2709 | Starbucks | Starbucks@Boston Children's Hospital | 300 Longwood | host=boston childrens hospital | host |
| 2710 | Starbucks | Starbucks @ Boston Logan Wharf Marriott | 296 State | host=boston logan wharf marriott | host |
| 2730 | Starbucks | Starbucks Coffee-C10 | 300 Terminal | gate=C10 | Logan |
| 2731 | Starbucks | Starbucks Coffee-C28 | 300 Terminal | gate=C28 | Logan |
| 3081 | Starbucks | The Westin Boston Waterfront/Starbucks | 425 Summer | host=the westin boston waterfront | host; outside portal set |

## Reconciliation checks (sql/02\_identity.sql, part 1)

- norm_covers_every_hit: passed
- norm_keys_unique: passed
- raw_names_preserved: passed
- rows_outside_portal_set_are_slash_joined: passed
- every_row_has_an_address_key: passed
- logan_fields_only_on_logan_rows: passed
- franchisee_text_stays_restricted: passed
- franchisee_flag_matches_restricted_table: passed
- sql_and_python_address_keys_agree: passed

Every row, including the plain ones, is in `reports/02_license_parse.csv`.
