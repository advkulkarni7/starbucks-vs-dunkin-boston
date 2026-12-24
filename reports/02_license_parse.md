# Phase 2 task 2: license name and address parse (review 2 applied)

Run `r20261224T075044Z`. Input: the S01 substring set from the Phase 1 snapshot, 153 rows (109 Dunkin’, 44 Starbucks). Raw strings are kept unchanged in `stg_license_norm`; this file shows the parse beside them. Franchisee labels are masked here and stored only in restricted staging; the unmasked review copy is local, at `data/interim/review/02_license_parse_full.csv`.

## Summary

| Measure | Rows |
| --- | ---: |
| In the portal prefix-search set | 107 Dunkin’ / 42 Starbucks |
| Only in the substring set | 4 |
| Plain brand name, nothing to parse | 80 |
| Store number | 16 |
| Host | 14 |
| Operator, never a host [D43] | 2 |
| Café name; the brand locator decides [D43] | 1 |
| Location label (matches the address or city) | 14 |
| Franchisee label (restricted) | 11 |
| Format hint | 3 |
| Logan rows (gate, terminal, security side parsed where named) | 18 |
| Unclassified label | 0 |
| Review overrides applied / confirmed / mismatched / not found | 6 / 31 / 0 / 0 |

Address keys carry the street type when the record gives one, and the ZIP, so two streets with one base name (Dorchester St, Dorchester Ave) never share a key. The base key without type or ZIP is used only to pair candidates.

## Flagged rows (after review 2)

| Row | Brand | Name (masked) | Address | Parse | Why |
| ---: | --- | --- | --- | --- | --- |
| 940 | Dunkin | Dunkin Donuts | 200 Terminal |  | Logan |
| 983 | Dunkin | Dunkin Donuts/Airside | 400 Terminal | security_side=post-security | Logan |
| 985 | Dunkin | Dunkin Donuts-Amer Airlines/Landside | 200 LOGAN AIRPORT TRMNL B | terminal=B; terminal_area=american airlines; security_side=pre-security | Logan |
| 986 | Dunkin | DUNKIN DONUTS(ARRIVAL) | 100 Terminal | terminal_area=arrival | Logan |
| 989 | Dunkin | Dunkin' Donuts([franchisee]) | 155 Spring | franchisee=[restricted] | franchisee label |
| 992 | Dunkin | DUNKIN DONUTS (CITY PLACE) | 8 Park | host=cityplace state transportation building | host |
| 993 | Dunkin | DUNKIN DONUTS(DEPARTURE) | 100 LOGAN AIRPORT TRMNL A | terminal=A; terminal_area=departure | Logan |
| 994 | Dunkin | DUNKIN DONUTS/[franchisee] | 100 Legends | franchisee=[restricted] | franchisee label |
| 996 | Dunkin | DUNKIN DONUTS/GALLERIA | 340 Longwood | host=longwood galleria | host |
| 997 | Dunkin | DUNKIN DONUTS @ HAYDEN HALL | 330 HUNTINGTON | host=hayden hall | host |
| 999 | Dunkin | Dunkin Donuts Kiosk | 640 Atlantic | format_hint=kiosk | format |
| 1000 | Dunkin | Dunkin Donuts @ MBTA Station | 145 Dartmouth | host=mbta station | host |
| 1002 | Dunkin | DUNKIN DONUTS/[franchisee] | 66 CORNHILL | franchisee=[restricted] | franchisee label |
| 1003 | Dunkin | DUNKIN DONUTS(SATELLITE) | 100 Terminal | terminal_area=satellite | Logan |
| 1004 | Dunkin | DUNKIN DONUTS/[franchisee] | 440 Massachusetts | franchisee=[restricted] | franchisee label |
| 1005 | Dunkin | Dunkin Donuts @ Stop & Shop | 1100 MASSACHUSETTS | host=stop and shop | host |
| 1007 | Dunkin | DUNKIN DONUTS/[franchisee] | 500 Terminal | franchisee=[restricted] | franchisee label; Logan |
| 1008 | Dunkin | DUNKIN' DONUTS-[franchisee] | 111 State | franchisee=[restricted] | franchisee label |
| 1009 | Dunkin | DUNKIN' DONUTS/[franchisee] | 1 Summer | franchisee=[restricted] | franchisee label |
| 1010 | Dunkin | DUNKIN'DONUTS/[franchisee] | 101 Summer | franchisee=[restricted] | franchisee label |
| 1011 | Dunkin | DUNKIN DONUTS([franchisee]) | 942 Hyde Park | franchisee=[restricted] | franchisee label |
| 1012 | Dunkin | DUNKIN/DONUT/[franchisee] | 630 Washington | franchisee=[restricted] | franchisee label |
| 1013 | Dunkin | Dunkin Gate C 29 | 300 Terminal | gate=C29 | Logan |
| 1014 | Dunkin | Dunkin Gate C Baggage Claim | 300 Terminal | gate=C; terminal_area=baggage claim; security_side=pre-security | Logan |
| 1015 | Dunkin | Dunkin/Hudson Gate C25 | 300 Terminal | operator=hudson; gate=C25 | operator; Logan |
| 1016 | Dunkin | DUNKIN ([franchisee]) | 4610 Washington | franchisee=[restricted] | franchisee label |
| 1018 | Dunkin | Dunkin-Term E Airside | 100 Terminal | terminal=E; security_side=post-security | Logan |
| 1200 | Dunkin | Franciscan Children's Hospital/Dunkin Donuts | 30 Warren | host=franciscan childrens hospital | host; outside portal set |
| 2613 | Dunkin | Sodexo @ Dunkin | 550 Huntington | operator=sodexo | operator |
| 2761 | Dunkin | Stop & Shop/Dunkin Donuts #18 | 535 Freeport | store_number=18; host=stop and shop | host; outside portal set |
| 893 | Starbucks | Double Tree Club Hotel/Starbucks | 821 WASHINGTON | host=double tree club hotel | host; outside portal set |
| 1789 | Starbucks | Macy's Starbucks Kiosk | 450 Washington | host=macys; format_hint=kiosk | host; format |
| 1833 | Starbucks | MassArt Starbucks | 625 Huntington | host=massart | host |
| 2378 | Starbucks | Renaissance Hotel (Starbucks) | 606 Congress | host=renaissance hotel | host |
| 2697 | Starbucks | Starbucks | 100 LOGAN AIRPORT TRMNL A | terminal=A | Logan |
| 2699 | Starbucks | Starbucks | 200 Terminal |  | Logan |
| 2704 | Starbucks | Starbucks at Cafe 73 | 73 Tremont | venue_name=cafe 73; brand_outlet_rule=outlet only if the Starbucks locator lists it (review 3) | locator decides |
| 2705 | Starbucks | Starbucks - B18 | 200 Terminal | gate=B18 | Logan |
| 2706 | Starbucks | Starbucks B1-B3 Pre-Security | 200 Terminal | gate=B1-B3; security_side=pre-security | Logan |
| 2707 | Starbucks | Starbucks - B27 | 200 Terminal | gate=B27 | Logan |
| 2708 | Starbucks | Starbucks Bike | 300 Longwood | format_hint=bike | format |
| 2709 | Starbucks | Starbucks@Boston Children's Hospital | 300 Longwood | host=boston childrens hospital | host |
| 2710 | Starbucks | Starbucks @ Boston Logan Wharf Marriott | 296 State | host=boston logan wharf marriott | host |
| 2730 | Starbucks | Starbucks Coffee-C10 | 300 Terminal | gate=C10 | Logan |
| 2731 | Starbucks | Starbucks Coffee-C28 | 300 Terminal | gate=C28 | Logan |
| 3081 | Starbucks | The Westin Boston Waterfront/Starbucks | 425 Summer | host=the westin boston waterfront | host; outside portal set |

## Review overrides (config/overrides/license\_parse.csv)

| Override | Row | Action | Field | Status |
| --- | ---: | --- | --- | --- |
| LP001 | 992 | resolve_unclassified | host | applied |
| LP002 | 996 | resolve_unclassified | host | applied |
| LP003 | 1001 | resolve_unclassified | location_label | applied |
| LP004 | 1004 | resolve_unclassified | franchisee | applied |
| LP005 | 2613 | confirm | operator | confirmed |
| LP006 | 2613 | confirm | host | confirmed |
| LP007 | 1015 | confirm | operator | confirmed |
| LP008 | 985 | confirm | terminal_area | confirmed |
| LP009 | 985 | confirm | host | confirmed |
| LP010 | 2704 | move | venue_name | applied |
| LP011 | 2704 | set | brand_outlet_rule | applied |
| LP012 | 997 | confirm | host | confirmed |
| LP013 | 1000 | confirm | host | confirmed |
| LP014 | 1005 | confirm | host | confirmed |
| LP015 | 1200 | confirm | host | confirmed |
| LP016 | 2761 | confirm | host | confirmed |
| LP017 | 893 | confirm | host | confirmed |
| LP018 | 1789 | confirm | host | confirmed |
| LP019 | 1833 | confirm | host | confirmed |
| LP020 | 2378 | confirm | host | confirmed |
| LP021 | 2709 | confirm | host | confirmed |
| LP022 | 2710 | confirm | host | confirmed |
| LP023 | 3081 | confirm | host | confirmed |
| LP024 | 989 | confirm | has_franchisee_label | confirmed |
| LP025 | 994 | confirm | has_franchisee_label | confirmed |
| LP026 | 1002 | confirm | has_franchisee_label | confirmed |
| LP027 | 1007 | confirm | has_franchisee_label | confirmed |
| LP028 | 1008 | confirm | has_franchisee_label | confirmed |
| LP029 | 1009 | confirm | has_franchisee_label | confirmed |
| LP030 | 1010 | confirm | has_franchisee_label | confirmed |
| LP031 | 1011 | confirm | has_franchisee_label | confirmed |
| LP032 | 1012 | confirm | has_franchisee_label | confirmed |
| LP033 | 1016 | confirm | has_franchisee_label | confirmed |
| LP034 | 1014 | confirm | security_side | confirmed |
| LP035 | 2706 | confirm | security_side | confirmed |
| LP036 | 983 | confirm | security_side | confirmed |
| LP037 | 1018 | confirm | security_side | confirmed |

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
- address_key_carries_type_and_zip: passed
- every_override_applies: passed
- operators_are_never_hosts: passed

Every row, including the plain ones, is in `reports/02_license_parse.csv`.
