# Dunkin’ vs. Starbucks | Boston’s morning coffee run

**Location strategy, competitive access and expansion planning**  
Independent portfolio case study for a retail real estate director · Boston pilot · December 23, 2026

> **The decision**  
> Each brand can investigate three corridors and pursue at most two new locations. Where would it reach the most people who currently lack a convenient walk? Would opening an existing store an hour earlier address the same gap?

The three visits and two sites are proposed case constraints. Dunkin’ and Starbucks have not commissioned this study. The first verified output is a check of the public city license table. The rest is a build specification. No final outlet counts, neighborhood winners, revenue or profit estimates have been established.

**How to use this guide.** Start with the license audit, build the 10-minute walking comparison, then add the commute and two-site experiments. The source register supports the entire plan. The companion JSON holds source links, proposed settings, five data collection forms and an eight-origin example for automated testing. All cutoffs and strategic weights below are proposed analytical choices unless a source is named.

## 1. The executive assignment

A director should leave with **three field visits per brand, one location to defer, a one-site and two-site choice, and the finding most likely to reverse each recommendation**. If the evidence supports fewer than three visits, say so. The comparison uses identical rules for both chains.

| Decision | Primary measure | What the director should receive |
|---|---|---|
| Which chain is more convenient? | Share of Boston residents within 5, 10 and 15 minutes of a public entrance | A map of Dunkin’ only, Starbucks only, both and neither, plus unresolved origins |
| How much does network size explain? | Equal-count resampling of the larger chain | A coverage distribution and the observed smaller network, with the comparison limits |
| Where does the leader change? | Resident reach, workplace reach and morning route detours | A paired chart with denominators and uncertainty |
| Where should we visit? | Incremental access under a proposed site and feasibility checks | Three distinct corridors per brand, one conditional reserve and one documented rejection |
| Can operations close a gap? | Change in time-specific reach from opening an hour earlier | Compare one schedule adjustment with one new entrance during the same hour |
| Which two sites work together? | Unique newly covered origins across both, after existing coverage | Optimal pair within the tested set, a naive pair and the difference |
| What should be measured next? | Evidence that could change the ordering | A field checklist, a short validation plan and a stop condition |

### Four hypotheses to test before looking at rankings

1. A larger license footprint can produce a smaller advantage in actual walking access if several counters serve the same building. Compare raw records, verified outlets and street-only coverage.
2. A chain’s position among residential blocks can differ from its position around jobs. Calculate the same thresholds with two independent weights and look for reversals.
3. An apparently strong candidate close to a station can require a long detour because the usable entrance is on the opposite side of the tracks. Compare straight-line distance, network distance and extra route time.
4. Choosing the two highest individual scores can sacrifice incremental reach. Compare their union with the best feasible pair. A zero difference is a legitimate finding.

### Five Boston case studies to investigate

| Place | Question to take into the field | Most useful evidence |
|---|---|---|
| Logan Airport, East Boston | How many licensed counters would an ordinary street map make look available to neighbors? | Gate, terminal, security side and public approach from Massport |
| North Station and the West End | Do two near-identical address records represent distinct public options? | Concourse access, entrances, arena-only restrictions and event hours |
| Longwood Medical Area | Does an institutional counter improve access for a passerby at 6:30 a.m.? | Host access policy, building entry and posted hours |
| Allston near the Brookline boundary | Does an apparent gap disappear when the analysis includes stores across the city line? | A paired Boston-only and buffered network run |
| Back Bay and Newbury Street | Does a normal weekday ranking agree with a car-free Sunday comparison? | Entrances, documented dates, comparable counters or station activity and weather |

These places are proposed tests. Select recommended corridors from the full candidate set.

## 2. A real starting finding

On December 23, 2026, the [Analyze Boston food license table](https://data.boston.gov/dataset/active-food-establishment-licenses/resource/f1e13724-284d-478c-b8bc-ef042aa5b70b) showed 3,368 rows. I used the businessname column searches `dunkin` and `starbucks` separately and inspected the returned rows. These are screen observations of a changing source. No raw snapshot is attached.

| Diagnostic | Dunkin’ | Starbucks | Both lists |
|---|---:|---:|---:|
| Business-name matches | 107 | 42 | 149 |
| Missing both coordinates | 15 | 3 | 18 |
| Coordinate pairs present | 92 | 39 | 131 |
| Missing coordinate rate | 14.02% | 7.14% | 12.08% |
| Distinct displayed address strings within brand | 102 | 37 | — |
| Address contains “Terminal” or “Logan Airport” | 11 | 7 | 18 |
| Those address matches also missing coordinates | 5 | 2 | 7 |

**A map can change the comparison before the first route is calculated.** Dunkin’ represents 107 ÷ 149 = **71.81%** of the two name searches. Drawing only rows with coordinates yields 92 ÷ 131 = **70.23%**. Deleting incomplete rows shifts that share by **−1.58 percentage points**. This measures representation among license records. It says nothing about market share, spending or coffee purchases.

The two groups of 18 overlap in seven records. Removing both groups would discard 18 + 18 − 7 = 29 records. Treat this as a set-arithmetic test, never as a proposed cleaning rule. For example, separate Starbucks records at 200 Terminal mention a pre-security location and individual gates. Several Dunkin’ records at 300 Terminal refer to different counters. One address may host several outlets.

**Reconcile the handoff.** The earlier check recorded 109 Dunkin’ matches, 44 Starbucks matches and 20 missing coordinates. The current check is lower by two per brand and two missing coordinate pairs. Without the earlier raw export, the difference cannot be assigned to closures, openings or a change in filter semantics. Log the resource date, query method, field scope and snapshot hash. If the prior CSV appears, compare normalized row multisets while preserving repeated occurrences. Classify changes as scope, spelling, address, status, coordinates or unresolved.

### First chart to build

Show paired bars for each brand, divided into coordinates present and missing. Put the unfiltered and coordinate-only record shares alongside them. Add a linked table of exceptions by venue. Follow this with a **separate** reconciliation from records to distinct outlets. A second source can introduce additional outlets, so the reconciliation must allow additions as well as exclusions.

## 3. Source register

The register has **15 core sources, 12 additions and 13 optional study references**. Some are lookup tools, repeated releases or method references. They are not 40 independently downloaded files. Links point to publishers or named public resources. Inspect the live schema and usage conditions at ingestion. A missing optional source should disable only the analysis that depends on it.
### Stores

| ID and priority | Source and access | Record and fields | Use and limitation |
|---|---|---|---|
| S01 · Core | [Boston active food licenses](https://data.boston.gov/dataset/active-food-establishment-licenses/resource/f1e13724-284d-478c-b8bc-ef042aa5b70b) · City CSV or CKAN resource · snapshot | One license row. Retain businessname, dbaname, address, city, state, zip, licstatus, licensecat, descript, license_add_dt_tm, property_id and coordinates. | Start the two brand lists. Preserve subvenues. A date added to a license is weak evidence of an opening. Export manually if the API serves HTML. |
| S02 · Core | [Overture Maps Places](https://docs.overturemaps.org/guides/places/) · GeoParquet · pin one release | Place ID, names, brand, basic_category, taxonomy.primary, addresses, geometry, sources, confidence and operating_status. | Find missed outlets, specialty cafés and shops beyond city limits. Inspect the schema before filtering. Confidence concerns existence, not open hours. Archive the clipped input if permitted. |
| S03 · Core | [Dunkin’ directory](https://www.dunkindonuts.com/locations/us/ma/boston/) · Manual check · dated location page | Record the store link or ID, full address, posted hours, venue and services where displayed. | Check Boston and neighborhood area names, especially at boundaries. Search by street as well. Absence from the directory alone does not establish closure. |
| S04 · Core | [Starbucks café locator](https://www.starbucks.com/store-locator) · Manual check · dated result | Record location, store ID if exposed, weekly hours, pickup options and host retailer where available. | Compare store pages with host directories. Distinguish a Starbucks outlet from a venue serving Starbucks coffee. Keep unavailable evidence unknown. |
| S05 · Core | [MassGIS address points](https://www.mass.gov/info-details/massgis-data-master-address-data-statewide-address-points-for-geocoding) · GIS download · address records | Use address components, geographic town, postal town, CENTROID_ID and point geometry. | Recover missing coordinates. A building or parcel midpoint needs a separate entrance check. Retain ambiguous addresses in a review queue. |
| S06 · Core | [Boston Logan terminal map](https://maps.massport.com/) · Manual venue map · date checked | Terminal, concourse, gate, security side, level and venue name where visible. | Separate concessions and pre-security outlets. Keep all terminal outlets outside the primary street comparison. If unresolved, use a terminal-only flag. |
| S07 · Add | [Boston street address management](https://sam.boston.gov/) · Manual address tool | Address spelling, range and location evidence for exceptions. | Resolve ambiguous street aliases and building ranges. Never infer a unit or entrance from the parcel alone. |

### Geography

| ID and priority | Source and access | Record and fields | Use and limitation |
|---|---|---|---|
| S08 · Core | [Boston city boundary](https://gisportal.boston.gov/ArcGIS/rest/services/CityServices/COBBoundary/MapServer/0) · ArcGIS polygon · layer 0 | Selected Boston municipal geometry with source CRS and snapshot date. | Defines candidate eligibility and official outlet count. Compare to the Census town assignment for border discrepancies and keep a separate buffer. |
| S09 · Core | [Boston planning neighborhoods](https://gis.bostonplans.org/hosting/rest/services/Hosted/Boston_Neighborhood_Boundaries/FeatureServer/5) · ArcGIS polygons · layer 5 | Use name, geometry and a versioned local ID. Keep boundary exceptions. | Labels, filters and neighborhood summaries. These are planning geographies. Use network origins for the calculations. |
| S10 · Core | [MassGIS 2020 Census blocks](https://www.mass.gov/info-details/massgis-data-2020-us-census) · Statewide shapefile bundle · 2020 | GEOID20, TOWN, POP20, HOUSING20, BLKGRP20, TRACT20, INTPTLAT20 and INTPTLON20. Includes block groups and tracts. | Primary resident baseline. Filter TOWN to Boston and reconcile published totals before snapping origins. Keep zero-population blocks for jobs. |
| S11 · Core | [OpenStreetMap via Geofabrik](https://download.geofabrik.de/north-america/us/massachusetts/index.html) · Massachusetts .osm.pbf · freeze file date | Walkable ways, nodes and crossings. Consult foot, access, highway, bridge, tunnel, level, barrier, entrance, opening_hours and café tags. | Build the pedestrian graph and check entrances. Preserve attribution and version. Incomplete tags remain unknown. OSM POIs provide supplementary evidence. |
| S12 · Core | [Boston FY26 parcels](https://gis.bostonplans.org/hosting/rest/services/FY26_Parcels_Detailed/FeatureServer/0) · ArcGIS · fiscal 2026 assessment | PID, GIS_ID, BLDG_SEQ, LU, LU_DESC, LUC, BLDG_TYPE, FULL_ADDRESS and geometry. Assessment reference date is Jan 1, 2025. | Generate candidate commercial or mixed-use frontages. Deduplicate geometry. Do not export names of owners. Occupancy, rent and availability need direct confirmation. |
| S13 · Core | [Boston zoning subdistricts](https://gis.bostonplans.org/hosting/rest/services/Zoning_Subdistricts_Data/FeatureServer/0) · ArcGIS polygon · layer 0 | Unique_Code, Zoning_District, Zoning_Subdistrict, Subdistrict_Use, Article and geometry. | Flag apparent mismatches and candidate research requirements. A general district label cannot establish permission for a particular use. |
| S14 · Add | [Boston Main Street districts](https://gisportal.boston.gov/arcgis/rest/services/Planning/OpenData/MapServer/0) · ArcGIS polygon · layer 0 | District name, dist_name and geometry. | Label named commercial corridors and compare their coverage. Avoid restricting the entire city to these districts. |
| S15 · Add | [Boston sidewalk inventory](https://gisportal.boston.gov/arcgis/rest/services/Infrastructure/OpenData/MapServer/0) · ArcGIS · layer 0 | Segment or feature, swk_width, condition fields if documented and geometry. | Cross-check difficult routes and field-audit queue. Parse width units and check update dates. Do not certify accessibility based on this layer. |
| S16 · Add | [MassGIS municipalities](https://www.mass.gov/info-details/massgis-data-municipalities) · Municipal polygons · latest documented vintage | Municipality identifier, town and geometry. | Name cross-border outlets, verify water handling and prepare a metro extension. Keep a fixed city universe for the initial case. |

### People and work

| ID and priority | Source and access | Record and fields | Use and limitation |
|---|---|---|---|
| S17 · Core | [LODES workplace jobs](https://lehd.ces.census.gov/data/lodes/LODES8/ma/wac/ma_wac_S000_JT01_2024.csv.gz) · Gzip CSV · 2024, LODES 8.5 | Work block w_geocode, primary jobs C000 and industry counts CNS01–CNS20. | Second independent reach measure. Workplace jobs do not establish daily physical attendance. Treat JT00 as a separate sensitivity case. |
| S18 · Core | [LODES geographic crosswalk](https://lehd.ces.census.gov/data/lodes/LODES8/ma/ma_xwalk.csv.gz) · Gzip CSV · match LODES release | Statewide block IDs, geographic names, place and county codes. Inspect headers for current definitions. | Audit unmatched workplace blocks and municipality assignments. Preserve all 15 digits. Check geography vintage changes. |
| S19 · Add | [ACS 5-year detailed tables](https://www.census.gov/programs-surveys/acs/data/summary-file.2024.html) · 2020–2024 summary files or API with key | Tract or block group estimates and margins of error for population, household structure, access to vehicles, commuting and enrollment. | Describe context and test an alternative allocation. Use geography-specific availability and reliability checks. Avoid treating survey values as precise block counts. |
| S20 · Add | [LODES employed residents](https://lehd.ces.census.gov/data/lodes/LODES8/ma/rac/ma_rac_S000_JT01_2024.csv.gz) · Gzip CSV · 2024 | Residence block h_geocode, C000 and industry counts. | Compare residential job holders with workplace jobs. Keep people, primary jobs and trip records separate. |
| S21 · Study | [LODES in-state flows](https://lehd.ces.census.gov/data/lodes/LODES8/ma/od/ma_od_main_JT01_2024.csv.gz) · Gzip CSV · 2024 | Work block w_geocode, residence block h_geocode, job count S000. | Map broad origins of primary jobs with Massachusetts homes and workplaces. Aggregate to towns for display. Commute mode and exact paths are unavailable. |
| S22 · Study | [LODES inbound flows](https://lehd.ces.census.gov/data/lodes/LODES8/ma/od/ma_od_aux_JT01_2024.csv.gz) · Gzip CSV · 2024 | Same fields as S21. Jobs have a Massachusetts workplace and an out-of-state residence. | Use UNION ALL with S21 at the same year and job type. Massachusetts alone does not supply all jobs held by Boston residents working elsewhere. |

### Mobility

| ID and priority | Source and access | Record and fields | Use and limitation |
|---|---|---|---|
| S23 · Core | [MBTA LAMP schedules](https://performancedata.mbta.com/) · GTFS archive · Parquet or SQLite | stops, parent_station, location_type, coordinates, routes, trips, stop_times, calendars, exceptions and active dates. | Use type 2 street entrances where available. Verify the public side. Fall back to a labeled station point. Schedule frequency is a service measure. |
| S24 · Add | [MBTA historic gate entries](https://www.arcgis.com/home/item.html?id=7859894afb5641ce91a2bb03599fdf5b) · Historical files · target calendar 2025 | Station or split, service date, 30-minute period and successful faregate interactions. | Calculate typical weekday entries at covered gated stations. Respect 3 a.m. service boundaries. Coverage gaps, held-open gates and ungated stops need explicit handling. |
| S25 · Study | [MBTA rolling gate entries](https://www.arcgis.com/home/item.html?id=001c177f07594e7c99f193dde32284c9) · Recent window · inspect reporting lag | Station, dated period and entries. Inspect the separate current-file granularity. | Alternate refresh for more recent periods. Keep either the archive or this file per key. Compare overlapping windows and remove incomplete months. |
| S26 · Add | [MBTA bus ridership](https://www.arcgis.com/home/item.html?id=8daf4a33925a4df59183f860826d29ee) · ArcGIS table · target fall 2025 | Season, day type, trip start, route variant, direction, stop_id, stop_sequence, average_boardings and average_alightings. | Use nearby bus activity, particularly beyond gated rail coverage. Keep boardings and alightings distinct. Trip start is different from stop arrival. |
| S27 · Add | [Boston Region MPO counts](https://www.ctps.org/bike-ped-counts-app) · Download all data · inspect location-years | Count location, count date, start and end, mode, direction and count where present. | Validate selected streets with timed pedestrian counts. Match segment, period and duration. An unobserved crossing has no measured count. |
| S28 · Study | [Bluebikes trip histories](https://bluebikes.com/system-data) · Official trip archives · complete common months | Start and end timestamps, station IDs and station references. Confirm each vintage’s columns and permitted use. | Optional station-level arrival and departure context after terms review. Keep trip files private. Drop the module if usage or coverage is unclear. |
| S29 · Study | [MassDOT count stations](https://www.mass.gov/traffic-volume-and-classification-in-massachusetts) · Count portal · specific count year | Station, road, direction, date, interval and volume or AADT if supplied. | Separate drive-through study. Match the correct side of a road. Annual traffic cannot establish a morning turn-in rate. |
| S30 · Study | [MassDOT road inventory](https://www.mass.gov/info-details/massgis-data-massgis-massdot-roads) · Linear GIS features · record vintage | Road segment ID, functional class, direction and available traffic fields. | Check traffic-station links and road context. Curb access, queues and feasibility require fieldwork. |

### Anchors and change

| ID and priority | Source and access | Record and fields | Use and limitation |
|---|---|---|---|
| S31 · Add | [Boston Article 80 projects](https://gis.bostonplans.org/hosting/rest/services/Hosted/A80_project_points_display/FeatureServer/0) · Planning points · timestamp snapshot | project_id, project_status, project__record_type, total_residential_units, gross_square_footage, last_filed_date, last_board_approved_date and website_url. | Compare the current ranking with a future watchlist. Verify phases and replacements. Separate units filed, approved, permitted or under construction and completed. |
| S32 · Add | [MassGIS colleges](https://www.mass.gov/info-details/massgis-data-colleges-and-universities) · Campus points · record metadata date | Institution, address and campus geometry if available. Confirm the relevant building entrances. | Identify campus walks and embedded venues. Do not assign an entire university to one point. |
| S33 · Study | [NCES IPEDS](https://nces.ed.gov/ipeds/datacenter/DataFiles.aspx?gotoReportId=7&year=2024) · Directory plus fall enrollment · 2024 | UNITID, institution type, reported enrollment and distance education if available. | Check campus scale and reporting units. Avoid counting students again as additional residents. Flag multi-campus institutions. |
| S34 · Add | [MassGIS hospitals](https://www.mass.gov/info-details/massgis-data-hospitals) · Hospital locations · record metadata date | Facility name, address, type and mapped position if supplied. | Define hospital-area morning cases and host restrictions. Verify actual entrances. No inference about patients or shift volumes. |
| S35 · Study | [Boston coastal flood overlay](https://gis.bostonplans.org/hosting/rest/services/Coastal_Flood_Resilience_Overlay_District/FeatureServer/0) · ArcGIS district · layer 0 | Overlay geometry and effective vintage. | Flag site due diligence. This is a planning overlay, not a flood-loss calculation. |
| S36 · Study | [Boston business inventory pilot](https://www.boston.gov/departments/analytics-team/business-inventory-pilot) · Method reference · access conditional | Study areas, collection approach and retail vacancy concept. | Use as inspiration for a storefront walk. A ready-to-download inventory was not established. Never substitute an assessment for a current vacant listing. |

### Events and prices

| ID and priority | Source and access | Record and fields | Use and limitation |
|---|---|---|---|
| S37 · Study | [Open Streets and Open Newbury](https://content.boston.gov/news/mayor-wu-announces-2025-open-streets-and-open-newbury-events) · 2025 announced dates and routes | Event corridor, start and finish, scheduled date, verified occurrence and cancellation notes. | Build an event-day comparison only after confirming actual dates. Check other large events, transit disruptions and weather. |
| S38 · Study | [NOAA Boston Logan](https://www.ncei.noaa.gov/cdo-web/datasets/GHCND/stations/GHCND%3AUSW00014739/detail) · GHCN daily · USW00014739 | Date, TMAX, TMIN, PRCP, SNOW and quality flags where available. | Match comparable weather days. Validate units and missing values. One airport station is a regional control. |
| S39 · Study | [Dunkin’ iced coffee reference](https://www.dunkindonuts.com/menu/categories/iced-coffee-cold-brew-espresso/coffee/original-blend-iced-coffee/) · Menu and optional local observations | Beverage, recipe, ice, cup volume, location, price, channel and date from a documented observation. | Use to identify a comparable product. The product page alone does not supply a Boston price series. |
| S40 · Study | [Starbucks iced coffee reference](https://www.starbucks.com/menu/product/2123863/iced) · Menu and optional local observations | Beverage, recipe, ice, cup volume, location, price, channel and date from a documented observation. | Match S39 by channel and approximate size. Publish both ticket price and price per listed fluid ounce. Exclude unavailable and promotional observations. |
### Retrieval instructions and documentation

- **Boston licensing.** The [catalog](https://data.boston.gov/dataset/active-food-establishment-licenses) lists a [dictionary](https://data.boston.gov/dataset/active-food-establishment-licenses/resource/6dd036ea-cc30-4c30-9a07-efb5fa425d6b). Resolve resource `f1e13724-284d-478c-b8bc-ef042aa5b70b` at run time. Do not hard-code the temporary CSV filename. If automated access fails, support the official downloaded file as an explicit input. Check content type, actual bytes, headers and row count. A web challenge page is not a CSV.
- **Overture.** Start with the dated release `2026-12-16.0` shown in the [Places guide](https://docs.overturemaps.org/guides/places/) if available. Otherwise pin a supported release and record the change. Use DuckDB with httpfs and spatial or the [Explorer](https://docs.overturemaps.org/getting-data/explore/). Filter the bounding box first and clip to the exact buffered region second. Retain all potential outlets before resolving brand aliases. The [schema](https://docs.overturemaps.org/schema/reference/places/place/) uses `basic_category` and `taxonomy`. Old examples using `categories` can break. Operating status and confidence cannot establish daily opening times.
- **ArcGIS.** Read layer metadata, geometry type, CRS, object ID field, query capabilities and maximum record count. Request a count and the object IDs, then download stable ID batches where supported. Otherwise page in deterministic order and check unique IDs against the count. The FY26 parcel service caps responses at 2,000 features. Some services return Esri JSON only. Preserve polygon rings and holes. Request only necessary fields.
- **Census.** Use S10 for a reproducible resident baseline. [Boston’s published 2020 count](https://data.census.gov/all?q=boston) is 675,647. The [2020–2024 ACS](https://www.census.gov/data/developers/data-sets/acs-5year.html) supplies context. Use summary files for keyless bulk access or keep the API key in a private environment variable. The [2021–2025 release is scheduled for January 21, 2027](https://www.census.gov/newsroom/press-releases/2026/acs-5-year-release-date.html). Refresh explicitly after release.
- **Jobs.** [LODES v8.5](https://lehd.ces.census.gov/data/lodes/LODES8/LODESTechDoc8.5.pdf) reports data on 2020 blocks with 2025 TIGER geography. Check the [Massachusetts directory](https://lehd.ces.census.gov/data/lodes/LODES8/ma/) for matching versions. The state files are gzip CSV. Hash the downloaded bytes. Match publisher checksums to the compressed or uncompressed content as documented.
- **Transit.** Use the [MBTA specification](https://github.com/mbta/gtfs-documentation/blob/master/reference/gtfs.md), [GTFS reference](https://gtfs.org/documentation/schedule/reference/), [historical gate definitions](https://www.arcgis.com/sharing/rest/content/items/7859894afb5641ce91a2bb03599fdf5b/info/metadata/metadata.xml?format=default&output=html) and [bus dictionary](https://www.arcgis.com/sharing/rest/content/items/8daf4a33925a4df59183f860826d29ee/info/metadata/metadata.xml?format=default&output=html). If ArcGIS offers a link collection, store the specific extract, data period and revision. Never infer passenger counts from scheduled service.
- **Reuse.** Record the [Overture source-specific credits](https://docs.overturemaps.org/attribution/), [OpenStreetMap terms](https://www.openstreetmap.org/copyright), [MassGIS attribution](https://www.mass.gov/info-details/massgis-frequently-asked-questions) and, if used, the [bikeshare agreement](https://bluebikes.com/data-license-agreement). Review separate terms for tiles, routing inputs and downloadable databases. Keep official ordering interfaces to permitted manual checks. Avoid bulk copies of proprietary locators, ratings and menus. Publish only permitted derived outputs with appropriate credit.

### Five small datasets you can create

| Form in the JSON | Unit | Collection rule | Why it matters |
|---|---|---|---|
| outlet_review | One dated evidence decision | Record separate source, outlet, host, access, entrance, evidence and review state | Reproduce which counters qualified and why |
| posted_hours | One outlet, channel, weekday, interval and validity window | Keep split hours and building restrictions. Use close-day offset for midnight | Test early opening and uncertainty |
| field_observation | One line across a sidewalk, direction and timed session | Count anonymous crossings with a timer. Mark interruptions. Leave missing values blank | Check whether modeled access aligns with observed street activity |
| price_check | One matched product, outlet, date and channel | Record listed ounces, recipe and pretax amount. Keep promotion status | Local price comparison without claiming chain-wide pricing |
| site_review | One candidate review | Record street frontage, barriers, observed availability, zoning questions and the next test | Turn the ranking into a scouting decision |

### Measures the public sources cannot supply

| Requested conclusion | Evidence that would be needed | Defensible output today |
|---|---|---|
| Brand market share or repeat purchases | Market-wide spending, transactions or a representative consumer panel | Share of verified outlets, unique access and observed sample prices |
| Store sales or actual customer traffic | Authorized point-of-sale records, counter visits or validated comparable data | Timed pedestrian crossings, entrance observations and station activity as separate evidence |
| Customer diversion from nearby stores | Store transaction histories plus a valid counterfactual | Existing access overlap and nearest-store reassignment under a walking rule |
| Rent, vacancy, permitting or build cost | Current listing or broker evidence, landlord confirmation and site review | Commercial frontage to investigate, unknown availability by default |
| Return on investment | Net sales, contribution margin, occupancy, labor, buildout, timing and capital costs | An optional break-even worksheet with explicit user-entered assumptions |

## 4. Build a defensible store inventory

### 4.1 Capture and standardize

1. Save raw files by provider, release and retrieval time. Record the original URL, final resource identifier, retrieval timestamp, source date, SHA-256, byte count, encoding, row count, schema signature, licensing note and commands. Keep current and historical snapshots separate.
2. Read business names, ZIPs, property IDs and geographic IDs as strings. Preserve every raw field in restricted storage as permitted. Keep only required business attributes in staging. Never carry personal telephone or property owner information to the public extract.
3. Recreate S01’s business-name searches first. In a separate pass normalize Unicode, punctuation, apostrophes, address abbreviations and case. Check both businessname and dbaname. Retain raw strings, unit, gate, floor and host separately. Treat embedded names, franchisee corporate names and abbreviations as candidates requiring evidence.
4. Do not filter solely on a postal city equal to Boston. Keep neighborhood aliases such as Dorchester and Brighton. Test the recovered entrance against the municipal polygon. Keep outlets outside the line in a separate context set.
5. Query Overture for both name and brand aliases across all categories. For other cafés inventory the actual taxonomy frequencies, approve a mapping and compare OSM and local licenses. A name containing “coffee” is only a lead. Review a stratified sample of excluded cafés to estimate missed matches.

### 4.2 Resolve records into physical outlets

| Situation | Resolution |
|---|---|
| Same trusted brand store ID and consistent unit, location and operating dates | Link evidence to a single outlet. Preserve history and verify ID reuse on relocation. |
| Same brand and address within 75 m | Generate a candidate pair. Require compatible host, unit and access plus independent confirmation. Distance alone cannot merge records. |
| Same building, different gate, concourse or counter | Keep distinct outlet IDs under a shared venue ID where evidence supports it. |
| Two brands at one location | Retain both. A shared host is not a duplicate. |
| One store with multiple customer doors | One outlet, multiple entrance records. Use the shortest eligible route per origin and count the store once. |
| Provider marks a closure while a current page lists a location | Preserve both dated observations. Disputed status remains unresolved until adjudicated. |
| No coordinates or implausible point | Match official address points, check unit and public entrance, then cross-check another source. Leave unresolved cases off the primary graph and quantify their effect. |

Maintain separate **format**, **access** and **operating status** fields. A kiosk is a format. Its accessibility depends on the host and time.

- Formats include street café, counter, licensed kiosk, drive-through with walk-up entrance, host retailer, airport concession and unclassified.
- The primary access set contains verified public street entrances of operating outlets. The second set adds verified publicly accessible embedded counters within host limits. Keep controlled campuses, post-security outlets, ticketed venues, drive-only service, temporary closures and unresolved cases separate. Keep terminal outlets in a dedicated travel view.
- The direct competition layer includes other verified coffee-first businesses. A broader comparison can include bakeries, café chains and quick-service venues with a documented coffee offering. Build a local alias review list for businesses such as Tatte, Caffè Nero, Blue Bottle, Flour and independent cafés if found. Never equate missing brand metadata with independence.

### 4.3 Quality checks worth showing

Review all candidate merges, splits, disputed openings, host restrictions and missing coordinates affecting the shortlist. Blindly recheck at least 20 accepted matches and 20 excluded leads if available, stratified by venue and brand. If one person performs both passes, label this a repeat audit. Preserve disagreement reasons and use a second reviewer if available. Sample accuracy cannot establish that the directory is complete.

Show a source overlap matrix, a breakdown of unresolved cases by neighborhood, and a bridge from raw hits through additional sources, adjudicated matches, outlet splits, exclusions and qualified street venues. Each contributing source record needs a disposition. Report how recommendations change when plausible unresolved outlets are included. A source that republishes the same underlying listing is not independent evidence.
## 5. Measure who can walk to coffee

### 5.1 Give each signal its own meaning

| Signal | Weight and geography | Decision supported |
|---|---|---|
| 2020 residents | S10 POP20 at 2020 block internal points | Residential access under a fixed published population distribution |
| 2024 workplace jobs | S17 C000 at w_geocode, including zero-resident job blocks | Access around work locations under the selected employment universe |
| 2020–2024 ACS | S19 estimates and margins at supported tract or block group | Context and alternative population allocation |
| 2025 faregate entries | S24 by station, time and service date | Intensity and timing of recorded station entries |
| Fall 2025 bus activity | S26 average stop activity by season, route, trip and day type | Nearby transit patterns beyond faregate locations |
| Pedestrians | S27 or original observation at a dated screenline | Local validation within that time window |
| Development | S31 project and status snapshot | Future watchlist conditional on delivery |

Do not add residents, jobs, college enrollments, transit entries and bike trips into a “potential customers” total. Each chart should display the relevant years. Applying a current inventory to older weights produces a cross-sectional scenario, not a reconstructed 2020 or 2025 store network.

### 5.2 Census and employment parameters

| ACS table | Question | Calculation rule |
|---|---|---|
| B01003 | How sensitive is the ranking to newer area totals? | Compare the total population estimate with the 2020 baseline at compatible boundaries |
| B08201 | Where is vehicle availability low? | Use the household universe and documented no-vehicle cell, including its margin of error |
| B08301 | How do workers usually travel? | Divide each selected mode or work-from-home count by that table’s worker universe |
| B08302 | When do commuters leave home? | Build documented departure bands among workers who commute. Respect the published universe |
| B14007 | Where are college and graduate students enrolled? | Aggregate the relevant enrollment cells after checking labels. Keep the original age universe |
| B25003 | What fraction of occupied homes are rented? | Renter-occupied units divided by occupied units |
| B19013 | What is the neighborhood income context? | Report the published median at its own geography. Never average tract medians into a city median |

Use [ACS group metadata](https://api.census.gov/data/2024/acs/acs5/groups.html) to resolve cell labels, estimates, annotations and margins. Verify a table exists at the requested geography before requesting it. Use tract-level output if block groups are unavailable. Do not give households a preference for either brand based on income or demographic traits.

**Alternative population sensitivity.** For a compatible block group, multiply its ACS population by each block’s share of the group’s 2020 population. If that sum is zero, use documented residential-unit information or leave the estimate unallocated. Check boundary changes, institutional populations and new developments. Reconcile the allocated plus unallocated estimate to the parent. Label this as a model. Preserve the main 2020 results so the change is visible.

**Workplace sensitivity.** Use primary jobs (JT01) once. Test all jobs (JT00) separately. Explore the education, health care, professional services, accommodation and food industries using the official industry definitions. Use S20 to compare where employed residents live with where jobs are located. Use S21–S22 only for broad home-to-work links. Maintain separate job and residence universes, check source differences and aggregate small origin-destination flows. LODES does not observe a commuter’s route, travel time or purchase.

### 5.3 The pedestrian network

1. Build a walking graph from a dated OSM extract using a PBF-capable reader such as pyrosm or osmium, then NetworkX or a sparse graph engine. For a small pilot, [OSMnx](https://osmnx.readthedocs.io/en/stable/) can supply a saved walking graph. Record the graph construction rules. Use one graph and one edge-time definition for all brands.
2. Store coordinates in WGS84 for exchange. Use Massachusetts Mainland **EPSG:26986** in meters for local distances and spatial joins. A source layer in Massachusetts feet must be transformed before applying meter thresholds. Keep coordinate order longitude, latitude. Validate by plotting a known landmark.
3. Route across Boston plus 2.5 km, then repeat using 4 km. Count Boston origins and candidates only. Keep external stores and walk paths that serve Boston. Show an additional city-only run specifically to measure edge bias.
4. Respect pedestrian permissions, crossings, stairs, bridges, tunnels, street levels and private paths. Do not connect nearby nodes across rail tracks, water, turnstiles or limited-access roads. Preserve real disconnected components. Keep a step-free sensitivity case for mapped barriers without claiming certified accessibility.
5. Prefer the documented customer door, then a verified public building entry. Split the closest eligible edge when practical. Add the cost of both origin and destination connectors. Flag snaps over 50 m and quarantine those over 100 m pending review. Test both ends of every shortlisted route. A short snap across a wall is still invalid.
6. Use a base speed of 80 meters per minute, with 60 and 96 as sensitivity values. At the base speed 5, 10 and 15 minutes correspond to 400, 800 and 1,200 meters **along the route**. Use unrounded seconds and inclusive thresholds. Test +15 seconds per mapped major crossing separately. These are scenario variables.
7. Compute distances from origins to outlets. For directed graphs run multi-source shortest paths from eligible doors on the reversed graph. Use a virtual source with door connector costs or an equivalent weighted initialization. Keep at least two distinct outlet alternatives per brand for closure tests and a sparse all-in-range matrix for site selection.
8. Distinguish a failed origin snap, a real disconnected component, a path longer than the search cutoff and a confirmed trip within the limit. Cache routes through 20 minutes plus necessary connectors. A capped search cannot support an uncensored median beyond the cap. Expand cutoffs for detour legs if the budget requires it.
9. Use origin-based counts, not polygon intersections or dashboard hexagons, for metrics. A smoothed isochrone may cross water. Clip visual fills, show reachable street segments on zoom and allow inspection of a raw path.

For large or unusually shaped blocks compare an internal point with multiple residential or employment entrances where credible weights exist. Mass is conserved within each block. Do not spread job counts using residential addresses by default. Flag campuses, major hospitals, waterfront blocks and large complexes as high-leverage cases.

### 5.4 Coverage formulas and denominator rules

For origin i, brand b and scenario s, let t(i,b,s) be the shortest valid walk to an eligible entrance. Let w(i) be either residents or jobs. Let T be 600 seconds for the primary analysis. Use the same set of quality-checked origins for both brands.

| Measure | Definition | Interpretation |
|---|---|---|
| Reach | Sum w(i) where t ≤ T | Count each origin once per brand |
| Citywide lower bound | Reach divided by all Boston weight, retaining unknowns in the denominator | Minimum documented share for the inventory and model |
| Route uncertainty upper bound | (Reach + unresolved origin weight) divided by all Boston weight | Maximum if unresolved origins were within reach, with the same outlet list |
| Resolved-origin reach rate | Reach divided by resolved Boston weight | Secondary comparison with coverage of the analysis itself shown alongside |
| Four access groups | Dunkin’ only, Starbucks only, both, neither, plus a separate unknown group | Mutually exclusive and exhaustive within a fixed population |
| Relative walk advantage | Starbucks walk seconds minus Dunkin’ walk seconds when both routes are measured | Positive means Dunkin’ is closer. Treat ±60 seconds as a practical tie |
| Time to reach | Population-weighted median or 90th percentile with an explicit universe | For right-censored values, state “over 20 min” when the percentile exceeds the cap |
| Options within reach | Number of distinct eligible outlet IDs within T | Multiple doors count once. Report zero, one and two-plus |
| Brand-exclusive access | Weight with focal brand available and rival unavailable within T | Exclusive choice among these two only. Other cafés may exist |
| Community café gap | Weight without either brand or any approved alternative coffee shop within T | Depends on competitor completeness, report narrow and broad definitions |
| Coverage per additional location | New coverage after adding one site, or coverage lost after removing one | More informative than dividing total reach across overlapping stores |
| Missing-data burden | Unresolved origin, outlet and hour counts separately | Explains whether apparent gaps can be trusted |

Time-based coverage has a second uncertainty source. For the **lower** bound include only verified open outlets. For the **upper** bound add otherwise eligible outlets with unknown hours. Keep unplaced stores out of both sets unless a separate plausible placement scenario is specified. Four-way assignments with ambiguous hours should display “uncertain” unless identical under both bounds. Never combine separate uncertainty ranges as if they were a statistical confidence interval.

## 6. The signature experiment — Coffee on the way

**Can someone get coffee on the way to the T with two extra minutes of walking?** A nearby café can still require crossing a major road and doubling back. A slightly farther one can lie directly on the route.

1. Build a set of public rapid-transit entrances using S23, with a documented selection of routes and station types. Treat a station complex and an entrance as separate keys. Validate entrances near large stations. Isolate any station-center proxies.
2. For each resolved Boston residential origin, choose the nearest eligible station entrance on foot within 15 minutes. Fix the same destination for both brands. Keep other origins visible as outside this experiment. Estimate reach among the eligible origins only.
3. For each qualifying outlet, compute walking seconds from the origin to the door and from the door to the fixed entrance. Enforce a consistent entrance for both legs or model a real public interior path between doors. Subtract direct walking time. Minimize over qualifying outlets for each brand.
4. At a specific departure time, check that the outlet and host admit the public **when the walker arrives**. A timed example can include the ability to finish service before closing. Handle overnight hours, exceptions and unknown access separately. Do not assume that a current schedule was in place during a historical event.
5. Use 1, 2, 3 and 5 extra walking minutes. Show an optional 0, 2 or 5 minutes of assumed service delay separately. Do not silently convert walking time to end-to-end time. Check that added walking time is nonnegative aside from numerical tolerance.
6. Test an alternate entrance of the same station and an alternate nearby station in separate scenarios. Hold them fixed for both parties in each pair. Report the number of eligible origins and population covered by each route method.

**Worked illustration, entirely fictional.** A direct trip takes 8 minutes. Via one café the two legs take 5 + 4 minutes. Via another they take 3 + 8. The closer first stop costs 3 extra minutes while the other costs 1. With a two-minute walking budget, only the first itinerary qualifies. Waiting in line is excluded.

**Show the route.** Draw the direct path in charcoal and the two alternatives with distinct labeled line styles. A timeline switches between walk to café, assumed service and walk to station. Beside it, show the share of eligible residents meeting each budget and the count of cases where the nearest café differs from the smallest detour. Use a documented frequent reversal or a typical example, whichever exists.

**Do not call the result observed commuters.** It measures access for a hypothetical walk to the nearest station. S24 supplies a separate station-level view of recorded gate activity. Never distribute a station’s full entries to every entrance, surrounding block or store.

### Transit and hour controls

- Use an ordinary weekday morning window of 06:30 inclusive to 09:30 exclusive in America/New_York. Build the six expected half-hour slot keys for the selected historical gate file. Retain missing, closed and zero as distinct states. Include the three-hour window only when covered or explicitly accounted for. Inspect daylight-saving transitions and service dates that run past midnight.
- Keep a crosswalk for split faregate labels. Do not add a parent count to its components. Compute the total per valid station-day first, then the median by station and month. Require at least 10 valid weekdays per reported month as a proposed quality rule. Show excluded days and months. Use common months for comparisons.
- Compare entry activity around a station with the shortest walk from a qualifying door to an entrance. If one entrance qualifies, a station-level indicator means **at least one qualifying entrance**. It does not imply every rider passed it. Check a stricter all-entrances rule and show entrance count.
- For bus data, preserve stop sequence and route variant. Use an appropriate time-period label or verify the actual stop schedule before inferring a morning stop time. Label the seasonal averages. Suppress any aggregate that combines incompatible seasons or misses a substantial part of the service pattern.
- For early-hours work, observe posted hours for locations capable of changing results. Compare Tuesday 06:30, 07:30, 12:30 and 17:30 with Saturday 09:30 and Sunday 08:30. Show counts and bounds. If the ranges change the leader, say the comparison is unresolved. A selected-station sample must not be presented as citywide.
## 7. Separate network size, location choice and competition

### Equal footprint experiment

Use verified, eligible in-city outlets under one common access definition. For this experiment first omit external stores for both brands so the in-city store budgets are exactly equal. Report a second run holding each brand’s external context fixed and describe the resulting asymmetry. Keep the same graph and origins throughout.

1. Let k be the count of the smaller in-city network. If either brand has zero eligible stores, skip the experiment. For equal counts, compare the two actual networks directly.
2. Draw k outlets from the larger network without replacement 1,000 times, seed 20261223. Calculate unique coverage and median walking time with the existing sparse matrix. Never sample entrances as if they were stores.
3. Show the smaller chain’s actual reach and the larger chain’s complete reach against the median and 5th–95th percentiles of the sampled distribution. Repeat with job weights.
4. If useful, compare random subsets with a greedy best-coverage subset of the same size and a geographically stratified subset. Explain how stratification changes the question. For a full curve, permute each network and show mean reach after 1 through k stores.
5. Describe results as sensitivity to subset selection among observed outlets. They cannot establish which chain chose more profitable stores, what it would have built at a different budget or a causal strategy effect.

### Competition, distance and resilience

| Analysis | Computation | Best visual or output |
|---|---|---|
| Head-to-head | Focal outlets with a rival reachable in five minutes divided by total eligible focal outlets. Repeat in reverse | Paired rates with both numerators and denominators |
| Same-brand density | Walk to nearest different same-brand outlet, excluding other doors of the same unit | Distribution by brand and venue type |
| Alternative coffee | Recompute neither-brand areas after including direct competitors and then a broader substitute inventory | Three nested maps and remaining resident weight |
| Circular-map error | Compare a straight 800 m radius against 600 seconds by network at 80 m/min from identical origins and doors | Highlight false positives near tracks, water and highways |
| Border effect | Compare the identical city origins with internal versus buffered outlets | Before-and-after map, listing cross-border stores responsible |
| Remove one outlet | Exclude each outlet and all of its doors. Recompute newly uncovered origins and changes to the second-best alternative | Ranked bars for marginal contribution to access |
| Improve resilience | Count origins with one accessible outlet that gain a second, separately from first-time coverage | A backup-access panel, useful in dense areas |
| Conditional clustering | Randomly relabel the fixed outlet locations while preserving brand counts within comparable districts or formats | Observed rival adjacency versus simulated distribution, conditional on the selected locations |

If modeling spatial association, predeclare the statistic, distance and eligibility universe. Conditional relabeling answers whether the labels are unusually arranged at these locations. It cannot establish that one chain deliberately followed the other. A secondary descriptive model can compare outlet attributes by brand using spatially held-out neighborhoods. Use a simple logistic baseline and out-of-area metrics. Skip it if labels are sparse or the model merely recovers location IDs. Never use brand presence as a label for a successful store.

## 8. From retail corridors to candidate locations

### 8.1 Construct the choice set without using either chain’s rank

1. Identify commercial or mixed-use parcel frontages in S12 after reviewing the land-use codebook. Retain the parcel-to-building relationship. Dissolve repeated assessment geometries for candidate generation. Cross-check with commercial districts, other food-service frontages and mapped public access. Include commercial streets outside formal Main Streets districts.
2. Generate a point at a known public door or plausible street-facing retail frontage. Use a near-side sidewalk point when the door is unknown. Record the method. Never place a candidate at a polygon centroid across a divided road. A proposal represents a **corridor anchor** pending availability checks.
3. Create a shared master set with deterministic IDs, full intersection or street-segment label, municipality, neighborhood, coordinates, supporting parcel IDs, source confidence and reason for inclusion. Keep at most one near-equivalent point per 100 m along the same walkable frontage. Retain opposite sides of a barrier if routes differ. Test a 50 m alternative in the top districts.
4. Exclude water, restricted sites, nonpublic paths, places without plausible frontage, and exact occupied storefronts from immediate scouting. Apply brand-specific exclusions consistently. Host counters, development projects and drive-throughs belong to separate studies. Never treat a lack of vacancy data as proof of occupancy or availability.
5. Review zoning subdistrict, relevant overlays, frontage, access, storefront evidence and operational constraints. Flag legal or technical uncertainty for follow-up. Confirmed inaccessible sites leave the candidate set. Unknown availability permits a field visit only.
6. Group comparable nearby locations into named corridors for presentation using the same street spine, a five-minute walk and manual barrier checks. Prevent chain-link clustering from swallowing an entire neighborhood. Keep the precise anchor and full ungrouped ranking. Compare the best anchor in each corridor, avoiding an arbitrary neighborhood-centroid score.

### 8.2 Calculate the gain of adding a location

For brand b, freeze A as the set with current 10-minute access. For candidate j, let Cj be the set of origins within 10 minutes of that candidate. Intersect each with resolved Boston origins. Compute these values separately for residents and jobs.

| Quantity | Formula or rule | Decision |
|---|---|---|
| Gross catchment | Weight of Cj | How much activity is close to this point? |
| New reach | Weight of Cj outside A | Who would newly meet the walk threshold? |
| Same-brand overlap | Weight of Cj intersecting A divided by weight of Cj | How much access would duplicate existing coverage? |
| Rival-only gain | Of new reach, weight currently reached by the rival | Where would two-brand choice expand? |
| Neither-brand gain | Of new reach, weight currently reached by neither | Where is the first of these two chains potentially useful? |
| New reach with a third option | New weight already served by another verified café | Does a chain gap coincide with local alternatives? |
| Shorter walk | For existing covered origins, weighted minutes saved by the better of the proposed and current door | Would an infill site improve convenience despite little new reach? |
| Reassignment exposure | Previously covered weight for which the proposed outlet becomes strictly closer than all existing focal stores | Which nearby stores warrant a diversion study? |
| New street access under uncertainty | Repeat after adding plausible unverified locations to the existing network | Could missing records eliminate the apparent gap? |

When a denominator is zero, show “undefined.” Neither-brand gain plus rival-only gain must equal new reach when competitor coverage is resolved. Otherwise add a rival-unknown bucket. A shorter walk or change of nearest outlet does not measure transactions diverted.

### 8.3 Rank sites without hiding the assumptions

First show the **Pareto frontier**. A candidate is dominated on coverage when another feasible candidate adds at least as many residents and jobs, with one strictly better. Keep dominated sites for the pair optimizer because their coverage may be geographically complementary.

For a set S, calculate the union of new origins across its sites. Write R(S) as the additional resident share of the fixed city population and J(S) as the additional share of the defined city primary-job base. Both are fractions. Compute each just once.

**Priority score in weighted percentage points = 100 × [α × R(S) + (1 − α) × J(S)].**

| Strategy | α | Why it is included |
|---|---:|---|
| Neighborhood | 1.00 | Maximize additional resident coverage |
| Residential emphasis | 0.75 | Test a mixed neighborhood preference |
| Balanced starting point | 0.50 | Give each type of access equal influence after normalization |
| Workplace emphasis | 0.25 | Test an employment-oriented preference |
| Workplace | 0.00 | Maximize coverage around jobs |

Use the same weights to compare brands before testing different priorities. These are strategy choices. The result is neither a probability nor an expected financial return. Keep competitor density, feasibility, uncertainty and new development visible beside the score. Adding a second overlap penalty to a new-reach score would penalize the same coverage twice.

**Independent commuter strategy.** In a separate ranking, maximize the share of eligible origins newly within a two-minute station detour. Compare with the resident and job lists. Do not force incomplete faregate data into a citywide score. Show which corridor wins on each criterion and why.

### 8.4 Two sites, one budget

For every eligible pair, union the new origin IDs before summing any weight. Compare the best feasible pair with the top two individually ranked feasible locations, a greedy sequential choice and a seeded random feasible-pair distribution. Apply the same corridor or separation constraints to every method. Show an unconstrained run and a distinct-corridor run.

**Synthetic unit test.** The eight fictional origins in the companion JSON have 450 residents and 370 jobs. Existing stores cover 50 residents and 115 jobs. The coverage matrix must give the following increments.

| Selection | New residents | New jobs | Why it matters |
|---|---:|---:|---|
| X | 250 | 45 | Best single resident reach |
| Y | 240 | 120 | Second individual resident choice |
| Z | 150 | 210 | Strong workplace access |
| X + Y | 310 | 125 | Both cover 180 of the same newly reachable residents |
| X + Z | 400 | 255 | Adds 90 more residents than X + Y |
| Y + Z | 330 | 250 | Another feasible combination |
| X + Y + Z | 400 | 255 | No further first-time coverage relative to X + Z |

If X + Y returns 490 residents, the model counted overlap twice. If X alone returns 280, it included residents already served. Neither result is viable. Use the scenario to demonstrate the algorithm without implying any Boston finding.

**Scale the optimization.** Enumerate all pairs when practical using compressed bit sets or sparse sets. For up to three sites and larger universes use a maximum-coverage integer program. Define binary x for selected sites and y for newly reached origins. Restrict the sum of x to the site budget. Bound each y by the sum of the x values of sites that cover that origin. Forbid incompatible pairs, and use a single-site-per-corridor constraint only in the scenario that needs it. Maximize the weighted sum of y on previously uncovered origins. Prefer fewer sites on exactly tied results. Report solver status, optimality gap, runtime and any candidate pruning. Call a heuristic result “best tested” unless optimality was established.

### 8.5 Robustness and the final decision

Cross three walking limits, three walking speeds, five strategic weights and two venue definitions. This gives **90 configurations per brand**. Freeze candidate identities and corridor membership first. Apply the full grid to single-site rankings. Re-run the pair search on a declared subset or the full grid if practical. Evaluate the 2.5 versus 4 km buffer, uncertain inventory, crossing penalties, alternate origins and newer population estimates as separate diagnostics.

- Track median rank, 10th–90th rank range, share of runs in the top three, feasible-run count and the most important reversal. Distinguish an ineligible case from a missing result. Compare only a fixed, fully documented decision universe. An unresolved run prevents an unqualified stability label.
- A proposed “robust” label requires a top-three finish in at least 63 of 90 planned cases and no critical access dispute. Also show results within each strategy. This label describes scenario stability, not a 70% probability of commercial success.
- Calculate regret as the best feasible score in a scenario minus the selected candidate’s score in that same scenario. Show the worst and median gaps. A stable second-place candidate may be a better scouting choice if the nominal winner is highly sensitive.
- Publish a “why this site might be wrong” paragraph for each recommendation. Choose an example where a plausible change flips the decision, or show that no tested change did.
## 9. Creative extensions worth the effort

Choose additions that can change a decision or visibly test an assumption. Build the first three after basic reach is reliable. Add the rest only with sufficient evidence.

| Feature | Work to perform | Reader interaction and decision |
|---|---|---|
| **Open earlier or open elsewhere?** | For a verified store opening at 07:00, test 06:00 where host access allows. Compare one hour of extended coverage with a hypothetical new store over exactly the same interval. Evaluate every 15 minutes | Switch from current hours to early opening to a new store. Show unique additional residents at each snapshot and person-minutes separately |
| **The wrong side of the tracks** | Find the largest difference between a straight line and the actual walking route near barriers. Inspect crossings and reject graph errors | Toggle distance method and see which blocks change status. Rank the street obstacles that matter |
| **The last nearby outlet** | Remove each store and recompute access, with all doors removed together | Select a location to see how many residents would lose access and which existing outlet becomes closest |
| **Boston’s invisible coffee counters** | Compare terminal, campus, arena, hospital, hotel and large-retailer records with public access under documented host rules | Reveal the change from all counters to a street-only view. Highlight how access restrictions affect the comparison |
| **The local café test** | Reclassify apparent gaps using other coffee specialists, then a broad substitute definition. Audit top gaps by hand | Switch between two chains, direct cafés and all qualifying alternatives. Distinguish a competitive opening from a general gap |
| **First-mover scenario** | Add a proposed Dunkin’ and rerank Starbucks rival-only versus neither-brand gains. Reverse the order | Show how competitive context changes. Pure own-brand new reach stays unchanged unless a site is removed or another constraint is added |
| **Future Boston** | Attach nearby S31 projects by verified phase. Compare permitted or under-construction units with approved units in a separate scenario | Toggle future project layers. See which corridors have the most pending units and which assumptions would be required to convert them to residents |
| **Open Newbury Sundays** | Compare verified car-free days with comparable regular Sundays at affected and reference locations | Show a period-by-location difference chart. Label the outcome as observed mobility and investigate displacement to nearby streets |
| **The cup-size trap** | Collect matched iced coffee observations in several corridors on the same day and channel | Toggle price per cup versus listed ounce and display the actual sample. Do not extrapolate to every outlet |
| **Beyond downtown** | Separate resident, job, morning station and weekend profiles. Standardize continuous variables and compare interpretable groups | Highlight residential, employment, transit-oriented and mixed corridors without labeling residents as customers |
| **Peak versus backup access** | Compare first accessible store with second accessible store by neighborhood and time | Identify areas vulnerable to one closure or a restricted host |
| **Recheck after a disruption** | Remove a documented crossing, bridge or entrance in a copy of the network. Recalculate routes | Show the before-and-after map and clearly label a hypothetical closure. Reopen the edge to verify restoration |
| **Street versus drive-through** | Use S29–S30 for comparable road counts, turn restrictions, available queue space and side-of-road checks | Keep a separate suburban expansion screen. No conversion of vehicle volume into orders |
| **Greater Boston** | Extend matched methods to Cambridge, Somerville, Brookline and additional municipalities only after checking local licensing coverage | Display coverage completeness before cross-city rankings. Preserve the original Boston analysis unchanged |

### A practical field study

Use the city’s [business inventory approach](https://www.boston.gov/departments/analytics-team/business-inventory-pilot) as a precedent for collecting observations. The goal is to challenge the model with independent street evidence.

1. **Select sites before visiting.** Choose three high-ranked corridors and three comparators matched by area type, transit proximity and storefront density. Include one visually appealing location that the model ranked low. Freeze predictions and write down the expected ordering.
2. **Measure consistently.** Conduct 20-minute sessions on two ordinary weekdays and one weekend at each of six locations. That is 18 sessions or six hours of observation, excluding travel. Match weekday and weekend periods across each pair. Rotate the order of visits. Pick a fixed sidewalk line, count both directions separately and record interruptions.
3. **Capture conditions.** Record rain, special events, construction, actual public entrance, visible access limits, independent café alternatives, available signage and obvious crossings. Keep short counts as observations. A 20-minute count multiplied by three is an hourly equivalent for that window only.
4. **Check reproducibility.** If two observers are available, independently count at least two sessions and compare differences. If working alone, repeat the same period on another day and report variation. Never collect faces, plates, names, device identifiers or individual movements.
5. **Compare predictions and observations.** Show each matched pair, recorded minutes, crossings per minute and direction of agreement. With six locations treat the pattern as descriptive. Higher pedestrian counts cannot validate profitability or the total residential population modeled.
6. **Record the decision change.** Move a proposal to hold when the only apparent frontage is inaccessible, when the route is invalid, or when nearby alternatives were missed. Preserve the original and revised rankings. If fieldwork is unavailable, use comparable MPO sessions where possible and mark the remaining checks pending.

### A price experiment a recruiter can understand

Target 6–10 comparable outlet pairs across different corridors. Match street format and ordering channel, with a short walk between each pair. Use an unsweetened iced coffee with no flavor or milk, then an optional plain hot coffee or latte as a second product. Check the same day and record unavailable items. Never compare “medium” and “grande” by name alone.

Calculate pretax ticket price, dollars per listed ounce, standardized cost for 16 listed ounces and within-pair differences. Plot paired dots and report median difference, spread, number of pairs and the actual dates. Ice fill, recipe and order channel remain limitations. Do not infer willingness to pay or use a menu item as the average customer ticket.

### A small, defensible event study

Start with the city’s [2025 Open Newbury calendar](https://content.boston.gov/news/mayor-wu-announces-2025-open-streets-and-open-newbury-events). Verify actual occurrence, timing and corridor for each date. Separate the December event from summer dates. Do not assume every Sunday in the season was included.

Choose a covered outcome before selecting controls, such as gate entries during the announced window or a comparable pedestrian count. Use nearby unaffected corridors that share pre-period activity patterns but are unlikely to receive spillovers. Match normal Sundays on season, weather and service. Calculate (event-area event day − event-area comparison day) − (reference-area event day − reference-area comparison day). Plot raw series, matched dates, placebo dates, disruptions and exclusions. If controls, timing or counts fail, publish a descriptive comparison or drop the feature. Even a clean estimate measures the selected mobility outcome.

### Optional economics with no invented rent or sales

Build a separate editable Excel exercise if local cost evidence becomes available. Leave unknown inputs blank. Show the units, period, source and observation date beside each amount. Use the same basis for every alternative.

- **Contribution per order** equals a net average transaction amount excluding tax, minus truly variable ingredients, packaging, processing and incremental per-order labor. Do not include fixed shift labor twice.
- **Required orders per operating day** equal monthly incremental fixed costs divided by contribution per order and operating days per month. Include only documented rent basis, occupancy, utilities, fixed staffing, insurance and other relevant costs. Display “insufficient inputs” for missing or nonpositive contribution or operating days.
- **Earlier opening** uses added shift cost per morning divided by incremental contribution per order. Compare with that hour’s evidence only. If some purchases merely shift from later, rerun with a separately declared incremental share.
- **Maximum supportable monthly occupancy cost** equals assumed daily incremental orders × operating days × unit contribution minus other monthly fixed costs and a target surplus. Do not clamp a negative answer to zero.
- If stated rent is per square foot per year, convert to monthly using rentable area and divide by 12. Clarify included operating charges. Never use assessed value as rent. Keep one-time fit-out, financing, ramp-up and franchise requirements separate.
- Run a two-way sensitivity table on unit contribution and occupancy costs. A required capture rate needs a compatible observed exposure denominator at that location and time. Skip it for population, job and faregate counts. The decision is what a visit must establish for the opportunity to work.

### A future test with a real operator

For early opening, propose a matched-store pilot with random assignment of eligible independent store clusters to normal or extended hours. Predefine training, staffing, number of observation weeks and store spillover rules. Estimate sample size using actual pre-period variation and a minimum worthwhile effect. Measure full-day incremental contribution after labor across the local network, not early-hour orders alone. Check displacement, queue time, waste and neighboring store effects. This is an experiment design until transaction data and authorization exist.
## 10. Engineering plan for Windows and the automated pipeline

Use SQL for reproducible business measures, Python for graph work and scenario generation, and an interactive web map for the public story. If a BI deliverable is useful, build a compact Tableau workbook from the same aggregate files. Do not maintain three separate versions of the metrics.

| Layer | Recommended tool | Work to demonstrate |
|---|---|---|
| Acquire and validate | Python, requests, PyArrow, versioned configuration and tests | Catalog lookup, schema drift, manifests, local file fallback and reproducible extracts |
| Spatial SQL | DuckDB Spatial with Parquet and GeoParquet | Bounding-box queries, point-in-polygon, joins, anti-joins, windows, pivots, conditional aggregation and quality checks |
| Optional enterprise version | PostgreSQL with PostGIS | Materialized views, GiST indexes, ST_Covers, ST_DWithin and performance plans on a subset |
| Routing | GeoPandas, Shapely, pyproj, NetworkX or a sparse routing engine | Meter-based geometry, directed travel, route reconstruction, connector QA and matrix caching |
| Decisions | Python sets, NumPy, SciPy or OR-Tools when necessary | Weighted set unions, maximum coverage, resampling, uncertainty, constraints and repeatable test fixtures |
| GIS review | QGIS | Check entrances, frontage, border cases, walk paths and geocoding exceptions |
| Presentation | React, TypeScript, MapLibre GL JS and a lightweight chart library | A map with linked charts and accessible tables, built from precomputed results |
| Business handoff | Excel and a short memo | One-site reconciliation, a pair-union audit and optional sensitivity analysis |

### 10.1 Tables and natural keys

Every output carries a run ID or is partitioned by run. Every spatial table declares its CRS. Time-varying facts include dates or interval keys. Make source row IDs local to their snapshot. Store the provider identifier separately.

| Model | One row represents | Essential fields and checks |
|---|---|---|
| source_manifest | Source extract or file | run_id, source_id, release, source_date, fetched_utc, resource, hash, size, schema, row_count, license_note |
| stg_license | Raw row in a snapshot | snapshot_id + row_number, source row ID, raw and standardized names and address, status, property reference, coordinates, error flags |
| stg_place | Provider feature per release | provider + release + place_id, taxonomy, name, brand, point, confidence, status, provenance |
| bridge_outlet_evidence | Relationship between evidence and an outlet | observation_id + outlet_id, decision, review method, date, conflict and confidence |
| dim_venue | Site or host building | venue_id, host, type and access constraints |
| dim_outlet | One physical counter or store per effective period | outlet_id, venue_id, brand, format, access, operating state, valid dates, eligible flags, city flag |
| dim_entrance | Public or restricted entry for a venue or store | entrance_id, outlet_id or host link, point, connector, graph node, restriction, snap result |
| fact_hours | Dated schedule interval | outlet_id + channel + weekday + interval + validity start, open, close, next_day, host limits, exception flag |
| dim_origin | Weighted point inside one reference block | origin_id, GEOID20, geography version, resident weight, job weight, Boston flag, snap status and approach cost |
| dim_station_access | Entrance within one station complex | station_id + entrance_id + vintage, entrance type, coordinates and verification status |
| fact_gate | Station split and half-hour of a service date | raw_label + service_date + period, mapping ID, entries, valid flag and issue |
| fact_bus | One documented average at its full provider grain | season, day type, route, variant, direction, trip time, sequence, stop and published period |
| dim_candidate | One plausible entry or frontage | candidate_id, corridor_id, location, source, land use, host, exclusion reason, street-side confidence |
| bridge_candidate_parcel | Candidate to supporting parcel or building | candidate_id + parcel reference, evidence type and review status |
| fact_walk | Origin to an eligible target under one graph configuration | graph_id + origin_id + target_type + target_id, path length, travel seconds, connector costs and quality flags |
| dim_scenario | One immutable scenario definition | scenario_id, method version, thresholds, graph, speed, time, coverage universe, weights and seed |
| mart_origin_access | One Boston origin in a named scenario | scenario_id + origin_id, nearest and alternate IDs and times by brand, access state, resolved flags and weights |
| mart_candidate_gain | Origin-level binary coverage gain for a feasible candidate | scenario_id + brand + candidate_id + origin_id, existing flag, new flag and weights via origin ID |
| mart_site_summary | Candidate, brand and scenario | gross, new, duplicate, rival-only, neither, alternatives, ranking, exposure and constraints |
| mart_portfolio | Distinct sorted candidate set, brand and scenario | set_id, members, union gain, score, rank, constraint status, method and solver status |
| audit_exceptions | One unresolved or resolved anomaly | issue_id, affected entity, severity, source, resolution evidence and timestamp |
| report_metric | A reproducible displayed number | metric_id + scenario_id + geography + universe, numerator, denominator, unit, query, run, limitation |

Keep raw gate rows, jobs and licenses out of the same wide join. Aggregate each to its own intended grain. Join only when a shared geography or a documented relationship supports it. Never copy the full weight of a block onto every entrance. For a block with multiple representative points, use explicit weights that sum to the block total.

### 10.2 SQL milestones

| File | Work | Acceptance evidence |
|---|---|---|
| 01_sources.sql | Inspect schema, blanks, duplicates, raw name searches and unparseable numbers | Prior vs current audit and missing-coordinate split |
| 02_identity.sql | Normalize strings, generate candidate matches, apply dated review overrides, identify conflicting links | Every record has a review disposition. No fuzzy merge is silently accepted |
| 03_geography.sql | Validate geometries, transform coordinates, classify city membership, assign one neighborhood and flag ties | No boundary record multiplies its source weight |
| 04_origins.sql | Join the full block spine to workplace jobs, preserve zero-population work areas, reconcile geographies | Total residents and jobs before and after every join |
| 05_mobility.sql | Resolve GTFS versions, stop mappings and gate periods, derive comparable station windows | Valid-day counts and rejected records by reason |
| 06_access.sql | Collapse multiple doors to outlet minima, rank distinct stores, assign access states, compute population and job coverage | Four groups plus unknown reconcile for each weight |
| 07_candidates.sql | Generate eligible fronts, apply manual review, compute new reach against the frozen network | Gross equals existing overlap plus new reach for resolved cases |
| 08_portfolios.sql | Deduplicate origins by candidate set and calculate the two weight totals | Synthetic single, pair and triple results agree exactly |
| 09_stability.sql | Rank by scenario with deterministic ties, summarize top-three frequency and regret | No missing run is counted as a success |
| 10_public.sql | Prepare compact tables and manifest for chart, map, memo and permitted exports | One metric dictionary, identical figures across outputs |

**Example A.** This read-only audit assumes an imported table with the city’s column names. Reproduce the web query with a documented substring rule. A mismatch requires explanation. Check malformed nonblank coordinates separately.

```sql
WITH hits AS (
  SELECT 'Dunkin' AS brand, latitude, longitude
  FROM stg_license
  WHERE LOWER(COALESCE(businessname, '')) LIKE '%dunkin%'
  UNION ALL
  SELECT 'Starbucks' AS brand, latitude, longitude
  FROM stg_license
  WHERE LOWER(COALESCE(businessname, '')) LIKE '%starbucks%'
)
SELECT brand, COUNT(*) AS matched_rows,
       SUM(CASE WHEN NULLIF(TRIM(CAST(latitude AS VARCHAR)), '') IS NULL
                  OR NULLIF(TRIM(CAST(longitude AS VARCHAR)), '') IS NULL
                THEN 1 ELSE 0 END) AS missing_either_coordinate
FROM hits
GROUP BY brand
ORDER BY brand;
```

**Example B.** Assume `set_member` contains a set ID and its candidates for one brand and one scenario, and `dim_origin` has exactly one row per origin in the frozen run. Deduplicate the membership before joining weights. A separate completeness test must catch missing origins or weights. The left join preserves zero-gain portfolios.

```sql
WITH portfolios AS (
  SELECT DISTINCT scenario_id, brand, set_id FROM set_member
), reached AS (
  SELECT DISTINCT m.scenario_id, m.brand, m.set_id, g.origin_id
  FROM set_member m
  JOIN mart_candidate_gain g
    ON g.scenario_id = m.scenario_id AND g.brand = m.brand
   AND g.candidate_id = m.candidate_id
  WHERE g.new_flag = 1
)
SELECT p.scenario_id, p.brand, p.set_id,
       COALESCE(SUM(o.residents), 0) AS new_residents,
       COALESCE(SUM(o.jobs), 0) AS new_jobs
FROM portfolios p
LEFT JOIN reached r
  ON p.scenario_id = r.scenario_id AND p.brand = r.brand
 AND p.set_id = r.set_id
LEFT JOIN dim_origin o ON r.origin_id = o.origin_id
GROUP BY p.scenario_id, p.brand, p.set_id;
```

Avoid `SUM(DISTINCT residents)`. Two different origins can have the same population. If multiple versions of dim_origin coexist, add the matching run key or materialize a frozen view first.

### 10.3 Project structure and repeatable commands

| Location in the proposed repository | Contents |
|---|---|
| config/ | Dated source register, aliases, approved land-use codes, scenarios, geography, overrides and evidence links |
| data/raw/ | Immutable, access-controlled inputs. Excluded from Git by default |
| data/interim/ | Typed source tables, crosswalks, graph files, rejects and QA plots |
| sql/ and src/ | Numbered queries, acquisition adapters, network building, routing, scenario evaluation and export |
| tests/fixtures/ | Fictional city, duplicate outlet, barrier, time interval, tie and portfolio cases |
| reports/ | Run manifest, inventory reconciliation, quality log, assumptions, coverage tests and decision memo |
| public_data/ | Permitted derived layers, compact tables, provenance and scenario metadata |
| web/ | Interactive comparison and client-side display logic. No private sources or API credentials |
| docs/ | Dictionary, relationship diagram, sources, attribution, methodology, decisions and reproducible setup |

The following is a **proposed command interface** for future development. No executable pipeline is bundled.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m coffee audit --config config/boston.json
.\.venv\Scripts\python.exe -m coffee inventory --city Boston
.\.venv\Scripts\python.exe -m coffee network --scope pilot
.\.venv\Scripts\python.exe -m coffee baseline --scope city
.\.venv\Scripts\python.exe -m coffee scenarios --scope city
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m coffee export --scope public
```

Create the lockfile from a tested Windows environment. Implement each step to reuse verified inputs, fail clearly on incompatible schema, and write a run manifest. Keep local exports separate from external publishing. Cache distance matrices by graph hash, entrance set, travel assumptions and origin hash. A change in strategy weights should not require a graph rebuild. Confirm that the configured speed affects the underlying path cost and that a crossing penalty invalidates the appropriate cache.
## 11. Dashboard and storytelling brief

**Working title — Boston’s Morning Coffee Run**  
**Subtitle — What changes when the walk, the opening time and the station entrance all count?**

Use four main chapters, **Compare**, **Commute**, **Expand** and **Verify**. The eight views below are linked sections within them. On desktop give roughly two-thirds of the active view to the map and one-third to evidence. On a phone lead with the result and a compact legend, then offer map and table tabs and a bottom sheet for details. Default to the 10-minute street-only resident measure. Use text labels, shapes and different line styles so the comparison survives grayscale.

| View | Business question | Main visual and supporting chart | Interaction and decision |
|---|---|---|---|
| 1. Executive decision | Where should the team spend its first scouting day? | Shortlist map, rank-versus-stability plot, incremental resident and job counts | Toggle brand and objective. Select a corridor to see its biggest risk and next check |
| 2. From license to door | Which outlets really enter the comparison? | Reconciliation waterfall, coordinate-completeness bars and shared-venue exception list | Compare raw and reviewed layers. Explain every inclusion, addition and exclusion |
| 3. Who has the shorter walk? | Where is access unequal? | Four-way access map with unknowns, weighted coverage curves and neighborhood dumbbells | Change 5, 10 or 15 minutes, residents or jobs, and the border treatment |
| 4. Coffee on the way | Which route requires the smallest detour? | Direct and via-store polylines, minute breakdown, cumulative detour curve and station activity heatmap | Choose an origin, fixed station, departure and service delay. Show the eligibility denominator |
| 5. Does size explain the lead? | How much reach comes with the same number of outlets? | Equal-footprint distribution, marginal coverage curve and removal-impact bars | Move the store budget, remove one store or include verified embedded outlets |
| 6. Find the next corridor | Which feasible anchor adds useful coverage? | Incremental residents versus jobs scatter, Pareto frontier and stacked existing versus new catchment | Select a candidate, inspect rival-only and neither-brand gains and compare alternatives |
| 7. Pick two sites | Which pair reaches more distinct origins? | Two linked maps, unique X, exclusive Y and shared area, overlap loss and selection table | Lock the first site, recommend its best partner, compare with the naive pair and test an earlier opening |
| 8. Can we trust this? | What would change the recommendation? | Rank heatmap, scenario frequency bars, source dates, missing-hours ranges and field evidence | Filter failures and reverse the main assumption. Open the metric definition and source for each claim |

### A design that helps the analysis

- Use cream paper, charcoal text, dark orange circles for Dunkin’, deep green squares for Starbucks, a labeled purple pattern for both and gray for neither. Show unknowns with a distinct hatch. Avoid relying on brand logos or green versus orange alone.
- At city scale draw generalized origins or aggregated display cells. If using H3, calculate at origin level first. Do not classify a whole mixed cell by one center point. Show the population mix or dominant share and the border rule. At street scale show doors, crossings and the actual walking path.
- Give every metric an “Explain this number” drawer with numerator, denominator, scope, date, scenario, exclusions, SQL file and run ID. Preserve selected filters in a shareable state. A reset restores the exact default analysis.
- Allow a proposed point to snap only to a precomputed approved anchor. Display the distance moved and the reason. Do not fabricate an instantaneous route to an arbitrary dragged pin. A live routing version can be added later.
- Provide a sortable, keyboard-accessible list equivalent to the map. For a missing optional layer, display the coverage reason. Never draw a missing observation as a zero. Limit the public app to vetted data. Provide a static fallback if basemap tiles fail.
- Precompute the default and selected alternative scenarios. Keep large graphs, raw trips and source archives off the client. Measure desktop and mobile cold-load time, response to filters, memory and keyboard navigation. Optimize heavy layers before adding animation.

### The evidence card for every finalist

| Item | What to display |
|---|---|
| Recommendation | Brand, named corridor, public intersection, strategy, review tier and current evidence date |
| Access result | Newly covered residents and jobs, their city denominator and gain over the next feasible alternative |
| Competition | Own overlap, rival-only gain, neither-brand gain and presence of other verified cafés |
| Operational alternative | Earlier opening or a different nearby entrance, with the relevant time window |
| Robustness | Median rank, top-three appearances out of 90, worst regret and the assumption most likely to reverse it |
| Field evidence | A verified route, frontage confidence, public access, observation date and unresolved concerns |
| Decision | Investigate, keep as reserve or defer. Name one specific condition for changing that decision |

A shape and a color cannot replace plain language. An example headline template is “Investigate [corridor] first for [brand]. It would bring [count] additional residents within a ten-minute walk. The recommendation changes if [specific evidence].” Leave the brackets unfilled until reproduced.

## 12. Tests and acceptance criteria

| Test | Condition to check | Action if it fails |
|---|---|---|
| Input integrity | Source has expected type, schema, checksum and a recorded vintage. No challenge HTML or silently truncated page | Quarantine the file, retain the previous accepted version and show the affected module as unavailable |
| License control | Compare both raw name results, missing coordinates and venue subset against the dated audit | Reconcile changes. Never force new files to equal old counts |
| Spatial completeness | Total returned ArcGIS feature IDs equals expected unique IDs. Originals and projected layers are plausible | Fix pagination, geometry repairs or CRS before proceeding |
| Keys | No duplicate primary keys at outlet, origin, scenario, route, gain or portfolio grain | Recover full grain. Investigate rather than deleting arbitrary rows |
| Identity | Two gates at one address remain separable. Two entrances for one café add only one option | Review entity linkage and door handling |
| Population | Boston block population equals 675,647 under the cited 2020 definition, with any revision documented | Resolve geography, water, group quarters or version differences |
| Employment | All jobs reconcile between source, accepted Boston blocks, excluded geographies and unresolved records. Zero-resident job blocks survive | Repair ID padding, geography crosswalk or join strategy |
| Routing fixtures | Directed edge, barrier, bridge, public entrance, isolated component and connector cases behave as intended | Block affected citywide metrics until corrected |
| Boundary precision | Exactly 600 seconds qualifies at ten minutes. A route of 600.1 seconds does not | Remove rounding before classification |
| Travel sanity | No negative extra walk. Network length should respect the geometric lower bound within a documented tolerance | Inspect snapping, projected units and directed path costs |
| Time rules | Verify overnight opening, split intervals, holiday exception, unknown host access and exact closing time | Hold time-specific outputs. Keep structural metrics available |
| Access partition | Only-D + only-S + both + neither + unknown equals the full base for each metric | Check overlapping joins and missing denominators |
| Monotonicity | Coverage cannot fall as the walking threshold grows or an eligible outlet is added under unchanged conditions | Inspect cutoff handling, scenario filters and cache keys |
| Coverage bounds | Known-open reach ≤ possible-open reach ≤ structurally eligible reach with a fixed store list | Fix unknown-hour and restricted venue logic |
| Station controls | Split labels reconcile to their published universe. Parent entries are never repeated for each door | Restrict comparison to audited stations |
| Candidate controls | Gross = new + prior overlap on resolved origins. New = rival-only + neither + rival-unknown | Inspect origin cardinality and rival scope |
| Portfolio math | Fixture returns X + Y = 310 residents, X + Z = 400, and all pairs agree with independent set arithmetic | Rebuild union logic and investigate duplicate IDs |
| Optimization | Exact best pair is at least as good as any feasible baseline for the same objective and constraints | Compare choice set, tie rules, exclusions and solver state |
| Stability | All 90 settings have unique IDs per brand. A failed run has an explicit status | Withhold stability claims until comparable runs are complete |
| Manual checks | Inspect at least 12 varied routes, including barriers and borders, plus every shortlisted frontage | Fix material errors and rerun affected areas |
| Independent cross-check | Trace one city total, one neighborhood, one outlet removal and the best pair independently from raw keys | Hold the affected headline until SQL, Python and Excel agree |
| Public release | No personal fields, secrets, restricted data, unlicensed tiles, unpublished field notes or unlabeled synthetic numbers | Remove or aggregate the fields and review attribution |

Suggested technical tolerances are exact integer counts, less than 0.01 percentage point difference for independently rounded published rates and no unexplained discrepancy in geography joins. Track the share of weight with failed routing separately for both bases. A proposed publication target is at least 98% assigned to a reviewed route state in each base. A technically valid disconnected origin is a resolved state. Explain concentration of unresolved cases even if the target is met. Hold a winner if the uncertainty can reverse it.

### Sample audits to perform by hand

- **Logan.** Choose two same-address gates, inspect the security side and confirm both are excluded from the street map.
- **Boundary.** Inspect one Boston origin whose nearest chain outlet is outside the city. Walk through a second run with external stores excluded.
- **Station.** Trace one direct route and two via-café trips using the same door and time. Recalculate extra seconds by hand.
- **Pair.** Export unique origin IDs reached by each finalist. In Excel remove precovered IDs, union the remaining keys, deduplicate by origin, join each weight once and compare totals.
- **Rank reversal.** Change only one sensitivity setting and demonstrate the exact pathway from that change to the reordered candidates.

## 13. Development sequence and deliverables

The schedule is an effort estimate for one person who already knows Python and SQL. It assumes local development and public sources. Reconciliation and field visits can add time. Complete one narrow end-to-end slice before citywide routing.

| Milestone | Estimated effort | Work that must exist at the end | Gate to proceed |
|---|---|---|---|
| 1. Source proof | 1–2 focused days | Manifest, independent license search, vintage matrix, geography preview and unresolved-source list | Explain differences with the earlier audit and identify usable data |
| 2. Identity | 2–4 days | Reviewed outlet inventory, competing café mapping, host register and explicit exceptions | Each included outlet has a decision and a plausible public entrance |
| 3. Walking pilot | 2–3 days | Two contrasting areas, a shared host test, one border test and a direct versus via-coffee route | Manually inspect paths and pass the synthetic cases |
| 4. Boston baseline | 2–4 days | Two independent city denominators, access groups, curves, alternate-store reach and peer comparison | Counts reconcile and assumptions are visible |
| 5. Expansion | 2–4 days | Eligible anchor set, scorecards, single and pair results, strategy sweeps and a hold recommendation | Independent union check and a documented challenge to the top choice |
| 6. Public story | 2–4 days | Responsive map, four primary chapters, accessible tables, one-page memo and walkthrough | Every public number traces to an output and SQL or Python calculation |
| 7. Enrichment | Variable | Early hours, field observations, price study, event contrast, urban development or a regional comparison | Publish each only when its independent quality checks pass |

**The first release is complete** when a reviewer can see what was counted, compare both brands on a common basis, inspect an actual route, choose sites, see the overlap cost and identify what could overturn the recommendation. It does not depend on a paid mobility feed, a revenue model, a customer survey, a predictive model or every optional study.

### Portfolio package

1. **Interactive case study.** Start on the recommendation and make the evidence accessible within one selection. Use a custom map as the main experience. Keep the first screen focused on one decision.
2. **One-page consulting memo.** Include decision, short answer, strongest chart, three reasons, one rejected alternative, primary uncertainty and the next field action. Keep the two brands’ decisions distinct.
3. **Reproducible project.** README, setup instructions, environment lock, data dictionary, source manifest, SQL, Python, tests, QA report, data-use notes and fixture. Include small permitted sample outputs. Never commit secret keys or large restricted files.
4. **Technical appendix.** Show one wrong calculation corrected, the data model, routing assumptions, controls, known limitations, runtime and a scenario sensitivity table.
5. **Field evidence.** Include dated anonymized observation summaries and a before-and-after decision log if the field study ran. Keep “to verify” separate from “observed.”
6. **Two-to-three-minute walkthrough.** Use 0–20 seconds for the decision, 20–45 for record quality, 45–80 for the two paths to one station, 80–115 for the two-site choice, 115–140 for the reversal test and 140–155 for the field recommendation.

### Skills the work should visibly demonstrate

| Skill | Recruiter-visible evidence |
|---|---|
| SQL and data modeling | Source reconciliation, distinct grains, anti-joins, windows and tested set unions |
| Python and spatial analysis | Verified entrances, routing, sparse catchments and origin weighting |
| Analytical judgment | Independent denominators, explicit time limitations, desktop versus field evidence |
| Statistical reasoning | Equal-footprint reference distribution, paired comparisons, missing-data bounds and sensitivity |
| Decision analytics | Pareto trade-offs, constrained selection, greedy versus exact results and regret |
| Communication | Executive recommendation, chart annotations, explanation drawer and a concrete reason to defer |

**Resume wording after implementation.** “Analyzed [verified outlet count] Dunkin’ and Starbucks locations using spatial SQL and Python, then compared [candidate count] Boston corridors by incremental walking access. Identified a two-site combination reaching [reproduced difference] more residents than the two highest individual choices.” Use this wording only when each claim is true. If the best pair and the baseline tie, report that result or another validated insight.

## 14. Copy-ready handoff for the automated pipeline

Use this instruction with the Markdown and JSON files in the project workspace.

> Work on the independent Boston Dunkin’ vs. Starbucks location strategy case. Read the playbook and configuration, inspect the existing repository, preserve all user work and create a development plan before implementation. Use Windows-compatible commands. Start with a source audit and an end-to-end pilot. State which inputs are available, which require manual verification, which are optional and what each missing source prevents.
>
> Use the dated license observations as independent diagnostics. Reproduce the simple name searches before broader aliases or entity matching. Explain differences honestly. Never force totals to match a benchmark. Keep the exact license rows, physical outlets, host venues and public entrances distinct. Preserve contact and owner data outside the public extract.
>
> Verify the Massachusetts block population and workplace job controls independently. Build an auditable pedestrian graph with border stores and public-access rules. Test directed paths and synthetic coverage unions before scaling. Produce one demonstrable route with two alternative coffee stops and a fixed destination. If reliable posted hours are unavailable, publish structural access only and explain the constraint.
>
> Preserve a common candidate set, score gains from previously uncovered origins, compute the unique union for portfolios and compare against a fair baseline. Use the scenario grid and keep every denominator and limitation visible. Prioritize the real audit, station detour, two-site optimization and the evidence that could reverse a decision. Use actual observations only in the Boston results. Keep the eight-origin test fixture isolated.
>
> Deliver the agreed milestone with commands, exact row counts, test outcomes, exceptions, data lineage and remaining decisions. Do not invent available properties, profit, foot traffic, revenue, store closures or measured sales effects. Keep the work local until explicitly authorized to publish.

**First milestone acceptance.** Show the new versioned source manifest, the two license search results, the coordinate comparison, a row-disposition plan for the shared venues, the Boston population control and the Massachusetts job file schema. Include the first route only if it has passed entrance and network checks. Avoid spending the first milestone on styling or speculative modeling.
