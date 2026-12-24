# Phase 1 vintage matrix

Run `r20261224T041452Z`. One row per source in config/boston.json. “Status” is the Phase 1 outcome; release, publisher date and retrieval time come from source_manifest or source_check. The CSV twin is `reports/01_vintage_matrix.csv`.

| ID | Source | Tier | Phase 1 status | Release | Publisher date | Retrieved (UTC) | Pinned or live | Refresh plan |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | Boston active food licenses (Analyze Boston) | core | loaded (6 file(s)) | — | 2026-11-14T17:25:19.773359; 2026-12-23T15:48:25.661110 | 2026-12-24T01:53:23Z | live (snapshotted) | Live table: re-snapshot at the start of each phase that uses it; the Phase 7 refresh publishes a diff. |
| N01 | Boston food establishment inspections, including inactive licenses | required | loaded (2 file(s)) | — | 2026-11-14T17:26:15.617457; 2026-12-23T15:48:15.766130 | 2026-12-24T01:39:30Z | live (snapshotted) | Live history: re-snapshot before the Phase 2 store-history build and Phase 5. |
| S02 | Overture Maps Places | core | loaded (1 file(s)) | 2026-12-16.0 | — | 2026-12-24T01:51:21Z | pinned | Pinned release 2026-12-16.0; Overture publishes monthly. Phase 7 moves to a newer release and logs the change. |
| S03 | Dunkin' store locator | core | manual-pending | — | — | 2026-12-24T01:39:31Z | manual | Manual, dated check in the phase that uses it. |
| S04 | Starbucks store locator | core | manual-pending | — | — | 2026-12-24T01:39:31Z | manual | Manual, dated check in the phase that uses it. |
| S05 | MassGIS address points | core | loaded (1 file(s)) | — | Sun, 20 Dec 2026 06:00:13 GMT | 2026-12-24T01:40:17Z | pinned | Pinned at download. |
| S06 | Massport Logan terminal maps | core | manual-pending | — | — | 2026-12-24T01:40:18Z | manual | Manual, dated check in the phase that uses it. |
| S07 | Boston street address management (SAM) | optional | not used in Phase 1 | — | — | — | manual | Manual, dated check in the phase that uses it. |
| S08 | Boston city boundary | core | loaded (2 file(s)) | — | 2024-05-01T14:01:03Z | 2026-12-24T01:36:40Z | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| S09 | Boston planning neighborhoods | core | loaded (1 file(s)) | — | 2026-01-21T18:01:28Z | 2026-12-24T01:36:41Z | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| S10 | MassGIS 2020 Census blocks (POP20, HOUSING20) | core | loaded (1 file(s)) | — | Tue, 24 Jan 2023 07:42:04 GMT | 2026-12-24T01:40:27Z | pinned | Fixed 2020 vintage; no refresh. |
| N02 | 2020 Census P.L. 94-171 table P5 (group quarters) | required | loaded (1 file(s)) | — | Thu, 12 Aug 2021 17:19:00 GMT | 2026-12-24T04:11:01Z | pinned | Fixed 2020 vintage; no refresh. |
| N09 | 2010 Census blocks and the Census 2010-2020 block relationship file | optional | available | — | Mon, 08 Feb 2021 15:10:36 GMT; Wed, 08 Sep 2021 15:54:23 GMT | 2026-12-24T01:40:28Z | pinned | Fixed 2010 vintage; no refresh. |
| S11 | OpenStreetMap Massachusetts extract (Geofabrik) | core | loaded (1 file(s)) | 20261223 | Thu, 24 Dec 2026 00:47:26 GMT | 2026-12-24T01:48:34Z | pinned | Frozen at download (Geofabrik updates daily); refresh only by a logged decision. |
| S12 | Boston FY26 parcels | core | loaded (1 file(s)) | — | — | 2026-12-24T01:49:38Z | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| N03 | Boston property assessment, FY21 and FY26; FY11 for the backtest | required | loaded (3 file(s)) | — | 2018-04-06T22:16:02.651463; 2021-04-23T21:07:29.616752; 2026-05-22T15:39:06.823803 | 2026-12-24T01:50:07Z | pinned | FY21, FY26 and FY11 pinned (assessment dates 1 Jan 2020, 1 Jan 2025, 1 Jan 2010). |
| S13 | Boston zoning subdistricts | core | loaded (1 file(s)) | — | — | 2026-12-24T01:50:10Z | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| S14 | Boston Main Street districts | optional | not used in Phase 1 | — | — | — | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| S15 | Boston sidewalk inventory | optional | not used in Phase 1 | — | — | — | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| S16 | MassGIS municipalities | optional | not used in Phase 1 | — | — | — | pinned | Pinned at download. |
| N04 | MassGIS statewide orthoimagery | optional | not used in Phase 1 | — | — | — | manual | Manual, dated check in the phase that uses it. |
| S35 | Boston coastal flood resilience overlay | optional | not used in Phase 1 | — | — | — | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| S17 | LODES workplace jobs (WAC, primary jobs) | core | loaded (1 file(s)) | LODES8 2024 | Wed, 14 Oct 2026 17:57:55 GMT | 2026-12-24T01:37:51Z | pinned | Pinned LODES 8.5, 2024; earlier years fetched by year for survival features [D20]. |
| S18 | LODES geographic crosswalk | core | loaded (1 file(s)) | — | Wed, 14 Oct 2026 17:58:05 GMT | 2026-12-24T01:37:55Z | pinned | Matches the LODES release; refresh with S17. |
| S19 | ACS 5-year detailed tables | required | loaded (2 file(s)) | — | Thu, 22 Jan 2026 12:15:04 GMT; Thu, 29 Jan 2026 12:41:16 GMT | 2026-12-24T01:50:23Z | pinned | 2020–2024 pinned; refresh to 2021–2025 after its 21 Jan 2027 release (Phase 7 data refresh), rerun and publish a diff. |
| N05 | Census Bureau city population estimate | required | available | — | Thu, 14 May 2026 12:45:32 GMT | 2026-12-24T01:50:23Z | pinned | Vintage 2025 estimates; check for Vintage 2026 before Phase 4. |
| S20 | LODES employed residents (RAC) | optional | not used in Phase 1 | — | — | — | pinned | Pinned. |
| S23 | MBTA GTFS schedules (archive) | core | loaded (2 file(s)) | Fall 2025, 2025-10-02T19:53:31+00:00, version D | 20250925; Tue, 22 Dec 2026 23:20:00 GMT | 2026-12-24T01:38:02Z | pinned | Version pinned by reference date 2025-10-01; archive versions by opening year for survival [D20]. |
| S24 | MBTA historic faregate entries | required | loaded (1 file(s)) | — | — | 2026-12-24T01:50:41Z | pinned | Calendar 2025 pinned. |
| S26 | MBTA bus ridership | required | not used in Phase 1 | — | — | — | pinned | Fall 2025 pinned (Phase 4). |
| S27 | Boston Region MPO pedestrian counts | required | loaded (2 file(s)) | — | Fri, 11 Aug 2023 13:18:25 GMT; Mon, 21 Aug 2023 18:00:20 GMT | 2026-12-24T01:38:05Z | pinned | Static file (publisher last modified 21 Aug 2023); recheck before Phase 4. |
| S31 | Boston Article 80 development projects | required | not used in Phase 1 | — | — | — | live (snapshotted) | Snapshot at download; re-pull before the phase that uses it. |
| S32 | MassGIS colleges and universities | optional | not used in Phase 1 | — | — | — | pinned | Pinned at download. |
| S34 | MassGIS hospitals | optional | not used in Phase 1 | — | — | — | pinned | Pinned at download. |
| S39 | Dunkin' iced coffee menu page, plus your price checks | required | manual-pending | — | — | 2026-12-24T01:50:42Z | manual | Manual, dated check in the phase that uses it. |
| S40 | Starbucks iced coffee menu page, plus your price checks | required | manual-pending | — | — | 2026-12-24T01:50:42Z | manual | Manual, dated check in the phase that uses it. |
| N06 | Starbucks annual report (Form 10-K) | required | loaded (1 file(s)) | — | Thu, 12 Nov 2026 21:08:58 GMT | 2026-12-24T01:51:58Z | pinned | Latest 10-K (FY2026); recheck before Phase 5. |
| N07 | Dunkin' franchise disclosure document, Item 19 | optional | manual-pending | — | — | 2026-12-24T01:50:42Z | manual | Manual, dated check in the phase that uses it. |
| N08 | National Coffee Association published data summaries | optional | manual-pending | — | — | 2026-12-24T01:50:42Z | manual | Manual, dated check in the phase that uses it. |
| S37 | Open Streets and Open Newbury dates | phase7 | not used in Phase 1 | — | — | — | manual | Manual, dated check in the phase that uses it. |
| S38 | NOAA Boston Logan daily weather | phase7 | not used in Phase 1 | — | — | — | manual | Manual, dated check in the phase that uses it. |
