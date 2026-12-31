# Sources and reuse rights

[Permissions](#historical-source-permissions) · [Photos](#photograph-sources) · [Historical coverage](#historical-coverage) · [Competition gaps](#phase-3c5d-competition-inventory) · [Portrait coverage](#player-photo-coverage)

Check the terms for the exact source, version and planned use before collecting or sharing anything. Public access does not grant permission to copy a dataset or photograph. If terms disagree, follow the narrower verified scope.

| Source | Allowed scope |
| --- | --- |
| Cricsheet | Approved historical JSON and Register snapshots. Keep notices and attribution. The combined archive remains blocked. |
| Wikidata | Reviewed structured facts under CC0. Check the identity, revision and evidence level. |
| Wikimedia Commons | Only [individually verified images](#photograph-sources). Retain the author, source and applicable licence. |
| Other historical providers | Use the [permission register](#permission-register). All 13 permission holds remain. |
| Live updates | [No verified ongoing free feed](#live-feasibility) meets the storage and display requirements. Label replay. |

The [dated checks](progress.md#evidence-source_checks) document exact URLs, response headers and transfer estimates. They do not establish current availability.

## Additional historical sources

Use the [dated catalogue and permissions matrix](#historical-source-permissions) with the [feasibility decision](progress.md#evidence-phase3c4_acceptance). The [coverage gaps](#historical-gaps) guide research.

The research list does not enable any new download route.

## Cricsheet data

| Source | Coverage and reliability | Format, extraction and cadence | Cost and permission |
| --- | --- | --- | --- |
| [Cricsheet match data](https://cricsheet.org/downloads/) | Men's and women's international, domestic and franchise matches. Includes Tests, ODIs, T20s and other competitions. Detailed, versioned records with known gaps. Coverage varies by competition. | HTTPS ZIP of [JSON](https://cricsheet.org/format/json/) files. Prefer JSON to legacy YAML and experimental CSV or XML. [Updates](https://cricsheet.org/contact/) are attempted most days without a delivery guarantee. No published numeric download quota identified. Check for changes before fetching. | ₹0. [Cricsheet licensing](https://cricsheet.org/licensing/) assigns ODC-By 1.0 to JSON. XML alone has separate CC BY 4.0 terms. |
| [Cricsheet Register](https://cricsheet.org/register/) | People including officials, venues, identifiers and name variants across the covered history. Useful for joins. Aliases can collide and external IDs are incomplete. No historical series of snapshots assumed. | Published people, names, venue and venue-name CSVs. Snapshot alongside match data. Updated when entities or identifiers change and the site rebuilds. No stated numerical quota identified. | ₹0. [ODC-By 1.0](https://cricsheet.org/licensing/) for non-XML data. Linking an external ID grants no access to that site's content. |

The [global matrix](#historical-coverage) holds the current dated catalogue counts and coverage gaps. The [field matrix](data.md#fields-available-for-analysis) describes optional and unsupported data. [Cricsheet](https://cricsheet.org/about/) is maintained by Stephen Rushe.

The [Register](https://cricsheet.org/register/) lists 19,066 people including officials and 598 venues. Counts of mappings, aliases and players are different measures.

### Attribution

[ODC-By sections 2–4](https://opendatacommons.org/licenses/by/1-0/) permit database use, extraction and adaptation, including commercial use, subject to the licence. This review grants no redistribution approval.

- At retrieval, record the terms and keep the original notices in Bronze.
- For public database transfers, include the licence or its URI with the data and documentation. Preserve notices under section 4.2.
- For public reports, charts and exports, show the source and licence links under section 4.3. Include credit in local dashboards and any [export manifest](data.md#aggregate-export-manifest).
- Check additional sources, individual content, brands, portraits and private details separately before use.

Suggested credit for a report

> Contains information from [Cricsheet match data and registers](https://cricsheet.org/), available under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). CricIntel calculated the summaries.

## Phase 3A source configuration

See the [nine original endpoint checks](progress.md#evidence-source_checks).

- Project IDs use the `cricsheet-` prefix. Suffixes `all`, `tests`, `ssh`, `ipl` and `wpl` select historical JSON ZIPs with local transfer ceilings of 256, 64, 32, 32 and 16 MiB respectively. These overlapping views can span seasons. Read category, event, dates and format from records later.
- Suffixes `people`, `names`, `venues` and `venue-names` select the Register CSVs at 8 MiB each. These safety caps are design choices. Recheck actual size and terms before any retrieval.
- The trusted catalogue supplies common provider and rights fields plus per-source IDs, names, exact URL, MIME, byte cap and optional competition ID. Add `expected_sha256` only with documented independent evidence. Optional `redirects` are exact reviewed URLs. Empty means deny all. Omit unknown `source_revision` and `entity_id`. Extend [provider rules](../src/data_collection/manifest.py) and tests before admitting a new host or type. Never paste secrets into the catalogue.
- The [licensing page](https://cricsheet.org/licensing/) and [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) were rechecked. Follow the attribution decision above. This review covers the selected JSON and Register data only.

## Source register conventions

For every entry, treat the linked provider as the publisher. Confirm the actual rights holder before use. Where commercial or redistribution permission, rate, attribution terms or history are not specified below, record them as unknown and hold that use.

Expected local bytes for excluded sources are zero by design. For optional APIs and user-contributed items, volume is unknown until an approved sample. Estimate it from response bytes × planned requests plus retained versions.

Honour service quotas and stop on restrictions.

| Publisher or rights holder | Reuse decision beyond the individual entries |
| --- | --- |
| CricketData, OpenCricket and Sportmonks, plus their upstream providers | Rate access alone conveys no republishing permission. Hold commercial use, extraction and display until all applicable grants are recorded. |
| Wikimedia contributors and individual media creators | Structured Wikidata is CC0. Keep provenance. For eligible Wikipedia text preserve author credits, revision and licence and meet share-alike duties. Check every Commons item for commercial, redistribution and attribution conditions. |
| Open-Meteo and credited data providers, OpenStreetMap contributors | Apply provider attribution, noncommercial free API terms for weather, and ODbL credit and applicable share-alike requirements for OSM databases. |
| Kaggle uploader and original suppliers | Verify complete rights chain, file licence, version, attribution and API rules before storing anything. No auction import approved. |
| ICC, BCCI, IPL and Rajasthan Royals or their licensors | Human reference only. No bulk download, derivative feed, commercial use or redistribution approved. No API quota verified. |
| Hawk-Eye and downstream tracking publishers | [Field review](data.md#advanced-tracking) records the observation types. Coverage, licensed update rate, quota and export rights remain unverified. No access planned. |

## Live feasibility

**No dependable, ongoing ₹0 delivery feed with the required storage and display rights was verified.** A free endpoint may still carry conditions on archiving, analysis or public display. These are provider claims, with no authenticated integration tests.

| Provider | Coverage, access and update timing | Limits, terms and decision |
| --- | --- | --- |
| [CricketData / CricAPI](https://cricketdata.org/pricing/) | JSON REST scores, current matches, schedules and results. Historical depth varies. The pricing page describes delays of minutes. [Terms](https://cricketdata.org/terms-of-use/) mention 5 minutes without registration and 30 seconds with a key. Treat timing as unverified. | ₹0 for 100 hits/day. [Fantasy endpoints](https://cricketdata.org/how-to-use-fantasy-cricket-api.aspx) include deliveries, with [trial charges](https://cricketdata.org/v1-0-launch-1st-may-2022/) of 10 credits per call on the free plan. Personal use restrictions apply. Obtain clarity on retention, derivation and display before integration. Candidate for private near-live scores only. |
| [OpenCricket API](https://opencricketapi.com/) | Keyed JSON REST. Starter covers recent scorecards and match summaries for 12 months, plus profiles. History updates as published. Provider cites about 20-second refresh for paid live scores. Mixed Cricsheet and ESPN provenance. | [Starter](https://opencricketapi.com/pricing) costs ₹0 with 1,000 requests/month and 10/minute. Live scores, fixtures, full history and deliveries require a paid plan. No open license for the ESPN component. Exclude live use. |
| [Sportmonks Cricket](https://www.sportmonks.com/cricket-api/) | Token-based REST JSON for live fixtures, deliveries and history by plan. Refresh by polling. No verified free latency or historical depth. [API v2 guide](https://docs.sportmonks.com/v2/cricket-api/our-api/introduction-to-our-api) names T20I, CSA T20 and BBL on a free plan. | Current offer advertises a 14-day trial and 2,000 calls/hour for its cricket plans. Ongoing free entitlement is unclear. [Terms](https://www.sportmonks.com/terms-of-service/) restrict storage and redistribution without written consent. Exclude from the warehouse. |

**Quota example.** At one hit per request, polling one endpoint every three minutes for four hours uses 80 hits, leaving 20 for discovery, retries or other queries. A 10-credit endpoint would allow only 10 calls on a 100-credit day.

Neither figure measures feed latency. Recheck current credits and endpoint rights before a test. Never create additional accounts to evade a quota.

Verify score, innings, status, target revisions, delivery keys, wicket and result payloads separately with a permitted feed before claiming support. No authenticated payloads or timing were tested.

The [streaming design](architecture.md#streaming) also requires reliable correction and recovery behaviour.

**Fallback.** Replay licensed historical deliveries through a separate Kafka topic with mode `historical_replay`, original date and explicit playback clock. Retain order.

Never fabricate a missing ball timestamp or derive individual deliveries from score differences. A later authorised adapter must prove allowed retention, quota behavior, correction handling, measured freshness and clear labeling before activation.

## Optional enrichment

| Source | Available history and reliability | Method, format, limits and frequency | Cost, license and use |
| --- | --- | --- | --- |
| [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) | [Ten historical items](progress.md#evidence-phase3c5a_acceptance) tested. Player and venue profiles have partial coverage. Team enrichment remains planned. | Small entity JSON requests or bounded SPARQL queries. Edits are continuous. Cache responses and handle throttling and query timeouts. | ₹0. [CC0 structured data](https://www.wikidata.org/wiki/Wikidata:Licensing). Verify ambiguous joins and dated claims independently. |
| [Wikipedia API](https://www.mediawiki.org/wiki/API:Etiquette) | Historical competition context and article revisions. Secondary source, variable citation quality. | MediaWiki Action API JSON on demand. Retain page and revision IDs. Community edits have no fixed cadence. | ₹0. Text generally under [CC BY-SA 4.0](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use), with exceptions. Prefer referenced primary evidence and links. |
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) | Historical or recent photos where uploaded. Identity and licensing vary per file. | MediaWiki image metadata JSON, then permitted originals or thumbnails. Updated on uploads and edits. Respect API limits. | ₹0 for qualifying files. Verify creator, file page, license, attribution, share-alike and personality rights individually. Follow the review below before any use. |
| [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) | ERA5 reanalysis from 1940, a gridded estimate of weather near a ground. Cannot establish on-field conditions or rain interruptions. | Archive REST JSON by coordinates and time. Model updates lag observations. Use date ranges and cache by site and model. | [Free noncommercial API](https://open-meteo.com/en/terms) with fewer than 600 calls/minute, 5,000/hour and 10,000/day. CC BY 4.0, credit applicable providers. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Current mapped stadium locations. Community edits are ongoing. Names and historical locations need review. | Use cached [Nominatim](https://operations.osmfoundation.org/policies/nominatim/) JSON for occasional manual lookups only. Identify application, maximum one request/second, no systematic collection or autocomplete. | ₹0 subject to usage policy. ODbL attribution and database share-alike considerations. Prefer verified coordinates already available under compatible terms. |
| [Kaggle](https://www.kaggle.com/docs/datasets) | Supplementary historical files such as [IPL 2024 auction data](https://www.kaggle.com/datasets/sandeepmistry2004/ipl-2024-players-auction-stats). Community provenance and update schedule vary. | Official download or authenticated API, commonly CSV in ZIP. Check dataset version, permissions and current account limits. | Many public downloads are free. [License metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets_metadata.md) is dataset-specific. Upstream rights for the auction candidate remain unverified. Exclude for now. |

For Wikimedia API clients, use an identifying User-Agent, serialize and cache requests and honor retry headers. The [shared policy](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits) lists 200 requests/minute for an unauthenticated bot with a compliant User-Agent.

Limits can change and individual services can be stricter.

### Photograph sources

[Phase 3D.2](#player-photo-coverage) used Cricinfo IDs to check identity against Wikidata. We could not verify access or photo reuse rights for the [ESPNcricinfo directory](https://www.espncricinfo.com/cricketers). The [published terms](https://i.imgci.com/link_to_database/MANAGEMENT/TERMS_USE.html) restrict copying. Keep collection blocked without permission. All four additions came from individually licensed Commons files.

[Phase 3E](progress.md#evidence-phase3e_acceptance) uses Cricsheet ground IDs and aliases for discovery, English Wikipedia revisions for ground links, and Wikidata sitelinks, coordinates and optional claims. Keep article text as private evidence.

The offline gallery links sources without reproducing the articles. Only Commons files with individual attribution and licence checks are shown. Preserve the original credit and licence links on further use, including share-alike terms where applicable.

The [stadium pilot](testing.md#stadium-samples-offline) uses Commons own-work grants or reviewed Flickr licences. Cross-check Register keys against article ground references, [Wikidata ground IDs](https://www.wikidata.org/wiki/Property:P3572) where present, coordinates and the depicted site. [Cric360](https://github.com/cogniqube/Cric360-Dataset), [world-stadiums](https://github.com/mapsam/world-stadiums) and [Austadiums](https://www.austadiums.com/stadiums/mcg) were reviewed as leads.

No image was taken from these sources because individual reuse evidence was insufficient for this pilot.

For [Phase 3D](progress.md#evidence-phase3d_acceptance), use the Register’s existing Cricinfo and CricketArchive keys against [P2697](https://www.wikidata.org/wiki/Property:P2697) and [P2698](https://www.wikidata.org/wiki/Property:P2698) in [Wikidata structured data](https://www.wikidata.org/wiki/Wikidata:Data_access).

No scorecard site access is needed. Retain CC0 attribution and the Cricsheet ODC-By notice. Follow [Wikimedia API guidance](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines).

The [ICC terms](https://www.icc-cricket.com/about/the-icc/legal-notices/website-terms-of-use) do not give this project a standalone reusable portrait feed. No team or tournament website has blanket approval.

[Phase 3D.1](progress.md#evidence-phase3d1_acceptance) also checks English Wikipedia article item IDs, Commons file revisions, authorship and individual grants. An article link or a public-domain label without an accepted licence link is insufficient.

Keep [BCCI](https://www.bcci.tv/copyright), [Cricket Australia](https://www.cricket.com.au/terms-conditions), [IPL](https://www.iplt20.com/terms-and-conditions), [Mumbai Indians](https://www.mumbaiindians.com/terms-and-conditions) and [official Flickr photos](https://www.flickr.com/photos/windiescricket/16464271496) outside automatic collection.

Require explicit per-file permission before reuse.

Require matching CC BY, CC BY-SA or CC0 labels and licence links, a credited source and creator, and no conflicting restrictions. Keep source URLs, timestamps and original rights evidence. Honour attribution and share-alike terms on derivatives.

Unknown copyright holders remain null. Review disputed or unidentified subjects separately. Recheck legal, privacy and personality restrictions before any external use.

Start with [Wikimedia Commons file pages](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia). Use [Wikidata P18](https://www.wikidata.org/wiki/Property:P18) and Wikipedia article images as discovery leads.

Follow each to the original file description. A reference, article licence or CC0 statement about structured data does not grant photo rights. Exclude non-free or fair-use-only files unless separately authorised.

Next consider other verified open repositories, then official providers with explicit reuse permission. Require ₹0 access throughout.

Use [MediaWiki image information](https://www.mediawiki.org/wiki/API:Imageinfo) to locate file metadata and revisions. Check the actual author, rights holder, title, source, licence version and permitted uses for each file.

Confirm storage, resizing, dashboard display and any planned distribution. Record the evidence and review date, including a public-domain basis when applicable. Review privacy and personality rights, especially for minors. Hold unclear cases for review.

Preserve the required credit, source and licence links, modification notices and any applicable share-alike terms. Display credits with the photo or through a clearly associated credit view where permitted.

Recheck changed files and permissions before reuse. No source-wide approval is implied.

## Official references with restricted reuse

Public reading is free for the examples below. No reusable bulk interface, license, historical completeness guarantee or API quota was verified for these sites. Use links for human verification.

Do not scrape them or copy protected material into the project.

| Publisher | Coverage, format and cadence | Reason to hold ingestion |
| --- | --- | --- |
| [ICC](https://www.icc-cricket.com/rankings/about) | Official international team and player rankings by format, HTML, updated over time with annual recalculation. Historical snapshots unverified. | [ICC terms](https://www.icc-cricket.com/about/the-icc/legal-notices/website-terms-of-use) reserve rights and limit extraction to personal use. |
| [BCCI](https://www.bcci.tv/) | Official board news, fixtures and dated squad announcements as HTML, released per event. Reliable for the announcement date. | [Copyright policy](https://www.bcci.tv/copyright) restricts copying and redistribution. Review each additional board separately. |
| [IPL](https://www.iplt20.com/auction/2025) | Official seasonal auction pages, including 2025, with HTML and dynamic tables. Updated around auctions. | [IPL terms](https://www.iplt20.com/terms-and-conditions) require written authorization for reproduction and derivatives. |
| [Rajasthan Royals](https://www.rajasthanroyals.com/) | Franchise-specific player pages and dated squad announcements, HTML updated by season or roster event. No verified full transfer history. | [Franchise terms](https://www.rajasthanroyals.com/terms-conditions) restrict copying and derivative use. Reassess each franchise individually. |

**Recruitment dependency.** Before valuing players, verify a permitted source with auction year, sale status, price units, currency, franchise and matching person IDs. Preserve the relevant budget, eligibility and retention rules as of that auction.

Until then, deliver performance comparisons and leave financial outputs unavailable.

## Historical source permissions

Use this register before proposing a new source. Check the [source decisions](#source-decisions), [additional datasets](#additional-dataset-screening) and [permission holds](#permission-register). The drafts at the end have never been sent.

Sending them requires separate approval.

**Checked 27 December 2026.** Each row represents one distinct supply route. Links lead to evidence, never to an executable allowlist.

The linked organisation publishes the material unless otherwise specified. Third-party ownership remains unresolved unless identified. The dates describe the evidence seen. They do not guarantee continuous coverage.

Counts describe the provider or stated example, never net additions.

### How to read the matrix

| Code | Meaning |
| --- | --- |
| A | Approved for automated acquisition in the agreed scope |
| B | Approved with restrictions |
| M | Manual access only |
| P | Permission required |
| D | Paid access for this historical scope |
| U | Unverified |
| X | Unsuitable or prohibited |

Only A and B can enter a download plan. Both still need phase approval.

| Evidence label | What we checked |
| --- | --- |
| Seen | We could read the public page or document. |
| Index | Only the search result was available. |
| Blocked | The request failed or returned nothing useful. |
| Tested | We ran a limited direct check. |

Treat volumes as provider claims until verified locally. Unless a row says otherwise, we saw public HTML without a login. We could not verify exports, reuse rights, automation, update schedules, full dates or totals. For blocked and index-only routes, authentication and quotas remain unknown.

Missing terms grant no permission. Check automation, storage, transformation and display separately. A licence never transfers to a third-party site, paywall or linked image.

Use the most detailed proposed [evidence level](data.md#historical-evidence) from levels 1–4 for [storage estimates](progress.md#evidence-phase3c4_acceptance). Allocate zero to blocked routes. Overlap is measured against the Cricsheet snapshot. Unknowns include missing inventories.

### Source decisions

| ID | Publisher and exact evidence | Dates, scope, fields and volume | Access, licence and automation | Reliability and overlap |
| --- | --- | --- | --- | --- |
| 01 A | [Cricsheet](https://cricsheet.org/downloads/), [coverage](https://cricsheet.org/coverage/), [omissions](https://cricsheet.org/missing/) | 2001–26 men and women worldwide, international and club. L1 23,661 matches with event arrays, rosters and metadata. | Tested in previous phases. Public ZIP JSON and Register CSV under [ODC-By](https://cricsheet.org/licensing/). Keep attribution and notices. Use only reviewed routes. Check added and revised windows separately. | Verified files. Annual, competition and alternate serialisations overlap. Gap pages guide discovery only. No combined ZIP. |
| 02 B | Wikimedia contributors, [Wikidata item Q96365120](https://www.wikidata.org/wiki/Q96365120), [entity JSON](https://www.wikidata.org/wiki/Special:EntityData/Q96365120.json) | 1988 Australia–England women's World Cup final. [3C.5A](progress.md#evidence-phase3c5a_acceptance) corroborated existence at L4. Three men's finals await review. Limit acquisition to ten reviewed requests. | Tested public JSON. [CC0 structured data](https://www.wikidata.org/wiki/Wikidata:Data_access) only. Follow [API rules](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines), descriptive user agent, backoff, revision-aware caching. Community edits. | Variable. Corroborate statements. Example predates Bronze. No text, images or linked external records. |
| 03 U | US Library of Congress, [Hoboken item](https://www.loc.gov/item/99472667/), [metadata](https://www.loc.gov/item/99472667/?fo=json) | 1859 England XI and US XXII. One L4 reference, dates, place and teams in title. | Seen. [Public rate-limited JSON/YAML API](https://www.loc.gov/apis/json-and-yaml/) needs no key. Test returned 403. Stop. Item advisory reports no known publication restrictions. No general reuse grant assumed. | Institutional catalogue, illustration record includes another sport. No overlap by date. Verify independently. |
| 04 D | Cricket Database [Tests](https://cricketdatabase.com/matches/test), [ODIs](https://cricketdatabase.com/matches/odi), [coverage](https://cricketdatabase.com/documentation/guides/coverage) | 1877–2026 Tests, 1971 onward ODIs, T20 and club. L1–3. Test page lists 2,806 including 1,069 detailed and 1,737 scorecards. Teams, ground, dates, innings, results. | Seen. [Free key](https://cricketdatabase.com/) 50 calls/day. [Match list](https://cricketdatabase.com/documentation/matches) limits free retrieval to 30 days despite broader summary marketing. [Terms](https://cricketdatabase.com/terms) bar page scraping where API available and bulk republication. Paid archive. | Moving counts disagree across pages. Substantial likely modern overlap. Early cards valuable if licensed. |
| 05 M | [ICC history](https://www.icc-cricket.com/about/cricket/history-of-cricket/early-cricket), [formats](https://www.icc-cricket.com/about/cricket/game-formats/the-three-formats), [U19](https://www.icc-cricket.com/media-releases/broadcast-details-of-the-icc-u19-women-s-t20-world-cup-2025-announced) | 1611 context to modern international events. L3–4 dated milestones, teams and results including 41 scheduled women's U19 games in Malaysia 2025. See [benchmarks](#historical-gaps). | Seen. [Personal extracts with conditions](https://www.icc-cricket.com/about/the-icc/legal-notices/website-terms-of-use). Credit ICC, preserve content. Reference only. | Primary for status and schedules, no complete ID list. Partial overlap. |
| 06 P | [Cricket Australia](https://www.cricket.com.au/womens-ashes/history) | Women's Ashes from 1934, Australia and England. Three opening Tests, cities and series history L3–4. | Seen. Editorial history only. No dataset grant verified. | Board history. Early gap, modern overlap. |
| 07 P | [Pakistan Cricket Board](https://www.pcb.com.pk/downloads/Domestic%20Tournaments%20schedule%202023-24.pdf) | 2023–24 Quaid-e-Azam Trophy, Hanif Mohammad Trophy and Pakistan Cup. L4 fixtures with rounds, dates, sides and grounds. | Seen public PDF, season schedule. Require a sanctioned results export. | Primary plans. Played status and overlap unknown. |
| 08 P | [New Zealand Cricket archive](https://archive.nzc.nz/cgi-bin/search.cgi), supplied through CricketArchive | NZ season and team search including 2026/27, Plunket Shield research target. Potential L2 scorecards. | Seen search page. Linked card entitlement untested. Check both owners. | Secondary supplier, possible duplication of 17 and local NZ matches. |
| 09 P | [Cricket West Indies](https://www.windiescricket.com/news/womens-cricket-returns-with-the-cg-insurance-super50-cup-and-t20-blaze-in-guyana/) | 2022 regional women's Super50 and T20 Blaze in Guyana, dated fixture and team information L4. | Seen. [Terms page](https://www.windiescricket.com/terms-of-use/) under update. No export approved. | Primary schedule, likely partial overlap. |
| 10 U | Cricket South Africa [four-day](https://cricket.co.za/domestic-cricket-south-africa/4-day-domestic-series/) and [T20](https://cricket.co.za/domestic-cricket-south-africa/t20-challenge/) | South African domestic competitions. L4 competition leads only. Seasons and match fields unconfirmed. | Index only. Both direct pages unavailable to browser. | Board leads. T20 competition overlaps, individual gaps unknown. |
| 11 P | [Asian Cricket Council](https://www.asiancricket.org/news/2025/19895) | February 2026 Bangkok, UAE Women vs India A Women, Rising Stars. One result, sides and margin L3. | Index evidence, dynamic page. Request development-team results rights. | Official report lead. Verify date and side class, overlap unknown. |
| 12 X | BCCI [IPL results](https://www.iplt20.com/matches/results/2008) | India franchise T20, 2008 route. Potential L2 scorecards. | Seen loading shell. [Personal-use terms](https://www.iplt20.com/terms-and-conditions) restrict copying and exploitation. No extraction. | Primary portal. High overlap with 1,243 local IPL records. |
| 13 P | ECB [The Hundred](https://www.thehundred.com/results), [rules](https://www.thehundred.com/info/competition-rules) | England and Wales, men and women from 2021. L3 results and five-ball set context. | Seen results shell, rights reserved. No API grant verified. | Primary competition. 389 already held in provider window. |
| 14 P | T Ten Sports Management [T10](https://ttensports.com/), [Abu Dhabi T10](https://www.abudhabit10.com/) | UAE 2026 season X, six teams advertised. L4 competition lead, seek L2 scorecards. | Seen public pages, rights reserved. Historical export unknown. | Primary for event identity. No supported T10 dataset locally. |
| 15 P | [CricketEurope](https://www.cricketeurope.com/), [Ireland StatsZone](https://cricketeurope.com/STATSZONE/IRELANDMEN/all.shtml) | 1856–1906 non-XI games, Irish first-class, ODI, T20I, women, academy, youth and interprovincial cricket through current site. L3–4 fixtures, teams, results. | Main site seen, historical list indexed. Verify compiler and board permissions. | Specialist history. Early and development opportunities, modern overlap. |
| 16 P | Association of Cricket Statisticians and Historians [first-class lists](https://archive.acscricket.com/online_library/fc_matches/index.html), [minor counties](https://archive.acscricket.com/research/tw/index.html) | Five list volumes spanning 1801–1998. England and overseas including Bangladesh, Zimbabwe and Sri Lanka links. L4 listings and possible L2 scores. | Seen index. Linked documents and individual compilations need review. No automated transcription grant verified. | Specialist classification. Low early overlap. Verify disputed early status and volume labels. |
| 17 D | [CricketArchive](https://cricketarchive.com/subscribe), [membership FAQ](https://my.cricketarchive.com/faq) | Over 300 years claimed. Global first-class, List A, T20, women, U19, leagues and friendlies. L2 full and partial cards, players, grounds. FAQ claims 675,345 cards. | Seen marketing. Subscription and sign-in for archive. No licensed bulk access verified. | Large specialist index, mixed detail. Never subtract local totals from card count. |
| 18 P | ESPN [Cricinfo records](https://www.espncricinfo.com/records), [Statsguru](https://stats.espncricinfo.com/ci/engine/stats/index.html), [package provenance](https://cran.r-project.org/web/packages/cricketdata/index.html) | Historical worldwide Tests, ODIs and other major games. L2–3 statistical queries, batting and bowling figures. Exact range unknown. | Statsguru indexed, records page blocked. [Disney terms](https://disneytermsofuse.com/app/uploads/2020/04/Disney-US-English-Terms-of-Use-041420.pdf) warn against automated copying. Confirm applicable regional terms and written export rights. | Specialist secondary records. Likely overlaps 20, 22, 23 and modern Bronze. |
| 19 U | [HowSTAT](https://www.howstat.com/) | International historical Test and limited-overs results lead, potential L2–3. Dates, countries and fields unverified. | Blocked in research browser. No verified API, licence or free limit. | No usable evidence of incremental coverage. |
| 20 P | Jalaz Kumar via [Kaggle](https://www.kaggle.com/datasets/jaykay12/odi-cricket-matches-19712017/activity) | ODI matches 1971–2017, L3 raw CSV and three feature variants. Team scope and columns unverified. | Indexed card says CC BY-NC-SA 4.0 and scraped ESPN source. [Kaggle access](https://www.kaggle.com/docs/datasets) and original grant both need clearance. | Derived data. Count raw matches once, high post-2002 overlap. |
| 21 X | DataHub datasets contributors via [GitHub cricket-results](https://github.com/datasets/cricket-results) | Frozen 19 December 2026, about 7,200 men's international results since 2002. L3 CSV match, result, margin and toss. | Seen. Cricsheet ODC-By attribution applies to underlying data. No reason to fetch repository or archives. | Explicit derivative, no independent expansion. |
| 22 P | Renin RK via [Elsevier Mendeley Data](https://data.mendeley.com/datasets/s3jyppp32t/1) | 2024 v1, years unspecified. Australia, England, India, Pakistan ODIs. L2 innings, individual fields untested. | Seen public download listing. CC BY 4.0 stated. Reproduction refers to ESPN scraping. File type and upstream rights unverified. | Research subset, likely overlap. |
| 23 P | Pratik Mullick via [CERN Zenodo](https://zenodo.org/records/12172717) | 1987–2023 ODI study, teams unspecified, L3 candidate, statistical data and R code. | Indexed 2024 v1, 360 kB ZIP. Data licence unresolved. ESPN-derived. Never execute included code. | Research snapshot. Likely overlaps 18 and 20. |
| 24 X | Jamil et al. via [Liverpool John Moores University](https://researchonline.ljmu.ac.uk/id/eprint/19244/) | 2023 paper, two men's ODI tournaments. Analyses 3,767 fast-bowling deliveries in final overs. L4 research citation only. | Seen PDF listing, CC BY-NC-ND for document. Underlying L1 data release unverified. | Research evidence, no importable match inventory identified. |
| 25 D | Charles Davis, Australian Sports Statistics [Sportstats](https://www.sportstats.com.au/) | Australian Tests 1877–2002, L2 reconstructed progressive scorecards and narrative. | Seen book listing and example link. Paid print edition. No digital reuse verified. | Specialist reconstruction. Primarily early opportunities. |
| 26 D | [OpenCricketAPI](https://opencricketapi.com/), [pricing and provenance](https://opencricketapi.com/pricing) | Global international and domestic. L2–3 recent innings and results. L1 historical detail paid. | Seen REST JSON documentation. Free key, 1,000/month and 10/minute for trailing 12 months. Full archive paid. Mixed Cricsheet ODC-By and ESPN with no general open grant. | High reuse of existing data. Exclude mixed payloads without item provenance. |
| 27 X | [Lincoln College Archive, Oxford](https://lincoln.ox.ac.uk/blog/an-early-history-of-cricket-rediscovered-in-the-college-archive/) | England, recollection of play around 1550 and a London scene based on a painting around 1743. Dates and places only. | Seen archive commentary. No image or text reuse approved. | Institutional historical context. No uniquely identifiable L4 fixture demonstrated, zero proposed imports. |

The [original plan](progress.md#evidence-phase3c4_acceptance) preceded the Wikidata pilot. A provider licence, an API key and project approval are separate requirements.

### Additional dataset screening

27 December 2026 · Phase 3C.5B. Keep IDs 01–27 stable. Each link below is the publisher's file listing or indexed description used for provenance and licence review. U means unverified provenance or licence. X rejects this route for independent acquisition.

No permission to automate or import is inferred from file availability or code licences.

Unless specified, match count, exact years, gender, original rights holder, file encoding and net new matches are unknown. Overlap is a forecast by period and upstream provider. L levels indicate possible detail before validation.

For storage planning per 1,000 records use [the existing estimates](progress.md#evidence-phase3c4_acceptance) of 195.31 MiB expanded L1, 39.06 MiB L2 and 3.91 MiB L3, plus original files and manifests. All blocked routes allocate zero.

Listed sizes are publisher figures.

| Route | Publisher and origin | Era, format and fields | Evidence and access | Estimated overlap and opportunity |
| --- | --- | --- | --- | --- |
| 28 U | bhuvaneshprasad, [Test cricket files](https://huggingface.co/datasets/bhuvaneshprasad/test-cricket-dataset-1877-2014/tree/main) | 1877–2014 Tests, six CSVs totalling about 20.26 MB. Match, player, batting, bowling, fall of wickets and partnership tables. Potential L2 | [Viewer](https://huggingface.co/datasets/bhuvaneshprasad/test-cricket-dataset-1877-2014) reports schema conversion trouble. Require the original compiler, upstream rights and file grant before export | Low early, substantial later. Best early card lead if men's scope and numbering confirmed |
| 29 X | anshu-29, [WC Analysis](https://github.com/anshu-29/WC_Analysis) | 1975–2019 World Cups. Edition CSVs, teams, venues and results L3 | Repository describes analysis but establishes no source chain or data grant. Reject file import | Early men's edition lead, high recent overlap. No 2023 coverage |
| 30 X | darthSoura, [Test scrape](https://github.com/darthSoura/Scraping-test-matches-data) and declared [Kaggle copy](https://www.kaggle.com/bong952/test-matches-played-from-1877-jan-2022) | 1877–Jan 2022 yearly Test summaries CSV, individual columns unverified L3 | ESPN statistics scrape. Neither mirror establishes upstream rights. No script execution | Same early target as 28. Later overlap likely. Count mirrors once |
| 31 X | Christopher Clayford, [Statsguru dump](https://www.kaggle.com/cclayford/cricinfo-statsguru-data/data) | Historical statistical tables, exact match fields and grain unknown, at most L3 for planning | Publisher identifies ESPN. Reject download absent 18 clearance | Likely duplicates other ESPN extracts. No defensible incremental estimate |
| 32 X | Bhavin Kotak, [wicket_dls v2](https://zenodo.org/records/23970106) | 2,617 men's ODIs analysed across 2002–26, JSON ZIP L1 deliveries and wickets | Author attributes raw records to [Cricsheet](https://cricsheet.org/downloads/) under ODC-By 1.0. Prior study results withdrawn. Skip package and use original route 01 only | High overlap. Zero independent source gain, snapshot differences untested |
| 33 U | Alleck and colleagues, Lehigh University, [Match Score Dataset v1](https://data.mendeley.com/datasets/2pt4vmyf27/1) | 2024 deposit across 12 sports. International cricket sides, scores and winner, partial L3 | CC BY 4.0 on deposit. Wikipedia-derived. Ask for page revisions, attribution chain, file schema, dates and event identifiers before download | International overlap plausible. No reliable fixture deduplication from documented fields alone |
| 34 X | ECB, [Play-Cricket API](https://play-cricket.ecb.co.uk/hc/en-us/articles/115004270145-Do-You-Have-an-API-to-Access-Play-Cricket-Data) | England and Wales clubs and leagues, results and associated information, potential L3 | Controller-specific agreements. [Education projects excluded from partner onboarding](https://play-cricket.ecb.co.uk/hc/en-us/articles/24640412683037-Play-Cricket-API-Access-for-commercial-non-profit-projects). No tokens requested | Potentially low grassroots overlap. Zero accessible additions |
| 35 X | walsri24, [Cricket Dataset](https://github.com/walsri24/Cricket-Dataset) | README lists 2,847 ODIs in Cricsheet JSON L1. Player CSV and Statsguru directory also visible | Mixed 01 and 31. Do not extend Cricsheet rights to other files or clone this bundle | High duplication. No confirmed independent records |
| 36 X | AnshulBari, [Dashboard](https://github.com/AnshulBari/Dashboard) | Competition batting and bowling views L2, aggregate edition and team statistics. Database implementation | Cricsheet plus ESPN snapshots for selected gaps. No independent scorecard export grant | High overlap. Aggregates cannot restore individual missing games |

See the [opportunity matrix and next decision](progress.md#evidence-phase3c5b_acceptance).

### Permission register

Reviewed 27 December 2026. All 13 P entries remain pending and unsent. The linked channels are public institutional or publisher routes for referral. None is evidence of a grant. Named custodians can have suppliers or contributing authors.

Unless explicitly identified, the exact underlying rights holder is unresolved.

For **each** row, no free academic or independent portfolio API or export entitlement was established. Hold automation, local retention, transformation, derived statistics, ML, demonstrations, publication and redistribution individually until confirmed.

Obtain attribution wording, duration, audience, quotas and deletion requirements in writing. Permission to download alone clears none of the other uses. Existing licence labels below apply only to material the depositor controls.

| ID | Custodian and public channel | Specific decision or question |
| --- | --- | --- |
| 06 | [Cricket Australia](https://www.cricket.com.au/contact-us) and licensors | [Terms](https://www.cricket.com.au/terms-conditions) require prior written permission for systematic compilation. Ask for a board-supplied women's export |
| 07 | [PCB](https://www.pcb.com.pk/contactus.html), affiliates and suppliers | [Terms §1.1](https://www.pcb.com.pk/terms-conditions.html) cover data. Seek a sanctioned domestic results file and scoring vendor clearance |
| 08 | [NZC](https://www.nzc.nz/corporate/contact) and [CricketArchive](https://cricketarchive.com/Miscellaneous/Contact_Us.html) | Clear board and database rights separately. Seek one Plunket Shield season. Search access and paid viewing establish no export rights |
| 09 | [Cricket West Indies](https://www.windiescricket.com/contact/) and regional scorers | Ask who can release both women's competition files. Ticket terms cannot clear data reuse |
| 11 | [ACC](https://www.asiancricket.org/contact) and event supplier | Request Rising Stars and Asia Cup results with A-team, age and official status fields. Confirm supplier authority |
| 13 | [ECB](https://www.ecb.co.uk/about/contact-us) and Hundred data provider | Ask for historical results only if a real gap emerges. Separate [Play-Cricket policy](https://play-cricket.ecb.co.uk/hc/en-us/articles/24640412683037-Play-Cricket-API-Access-for-commercial-non-profit-projects) excludes educational partner onboarding |
| 14 | [T Ten Sports Management](https://ttensports.com/) | Official operator site only. No dedicated licensing channel verified. Confirm the scorer and export rights before any approach |
| 15 | [CricketEurope editorial contact](https://www.cricketeurope.com/GENERAL/CONTACTUS/send.shtml) and StatsZone compilers | Request a credited historical subset and confirmation of any board rights |
| 16 | [ACS](https://acscricket.com/?page_id=37), volume authors and publishers | Request limited transcription or CSV and volume-specific credit. Public reading does not clear extraction |
| 18 | [ESPNcricinfo contact link in Statsguru footer](https://stats.espncricinfo.com/ci/engine/stats/index.html) | Seek referral to ESPN data licensing and original feed owners. No dedicated research grant verified. Avoid automated copying |
| 20 | [Jalaz Kumar via Kaggle](https://www.kaggle.com/datasets/jaykay12/odi-cricket-matches-19712017/activity) and 18 | Request upstream documentation via dataset discussion. CC BY-NC-SA 4.0 requires attribution, non-commercial scope and share-alike for shared adaptations. Confirm portfolio terms |
| 22 | [Renin RK via Mendeley](https://data.mendeley.com/datasets/s3jyppp32t/1) and 18 | Seek author referral via record. CC BY 4.0 requires credit and change notices. Verify ESPN authority first |
| 23 | [Pratik Mullick via Zenodo](https://zenodo.org/records/12172717) and 18 | Use contributor metadata for referral. Ask for a separate data licence and ESPN authority. Skip executable files |

#### Unsent drafts

For each draft use its subject and opening followed by the common closing below. These are independent enquiries. No institutional affiliation is claimed.

**16 · Early first-class fixture register**

Dear ACS team, could you share a free, small CSV of early first-class fixtures from one volume, or permit limited transcription? I would like dates, sides, grounds, played status, disputed classifications and the correct compiler credit.

Which author or publisher must also consent?

**15 · Early Irish match records**

Dear CricketEurope team, could you provide a free sample of Ireland's early fixtures and results, retaining non-XI status and source identifiers? Please identify any StatsZone contributors or board permissions needed.

**09 · Women's regional scorecards**

Dear Cricket West Indies team, could you share a free official file of 2022 Women's Super50 and T20 Blaze scorecards or deliveries, including actual results and abandoned games? Can the scoring provider authorize this use?

**06 · Historical women's internationals**

Dear Cricket Australia team, could you authorize a free extract of early Women's Ashes Tests from 1934 and Australian women's ODIs before October 2016? Official match numbers, scorecards and any available delivery records would help verify historical gaps.

**Common closing**

I run CricIntel, an independent non-commercial educational portfolio project for cricket data engineering, historical analytics, machine learning and business intelligence. I can use only free access.

Which years and fields are available by file or API? May I automate retrieval, store records privately, transform them, compute statistics and train models? Please clarify separately whether I may show derived views in portfolio demonstrations and publish aggregate results. I will follow your rate limits, automation conditions, attribution and retention requirements. I will not redistribute raw records publicly without express permission.

Please specify any additional restrictions.

Thank you,
Ranjit Nande

## Historical coverage

The snapshot covers the released Cricsheet catalogue. Worldwide totals remain unknown. Wikidata confirms one more historical match without adding any deliveries.

| To check | Use |
| --- | --- |
| Years and leagues | [Annual counts](#calendar-years-acquired) and [league paths](#league-paths) |
| Tournament and series totals | [Edition and series inventory](#phase-3c5d-competition-inventory) |
| Missing records | [Benchmarks](#independent-benchmarks) and [conditions for further work](#resume-conditions) |
| Earlier provider listings | [Catalogue archive](progress.md#evidence-catalogue) |

A count gap is a comparison between totals. It cannot identify missing fixtures. Do not add overlapping gaps. Keep 2,934 omission entries separate from the 2,932 distinct comparison keys.

### Calendar years acquired

**27 December 2026.** [Phase 3C.2](progress.md#evidence-phase3c2_acceptance) retained 23,661 unique Cricsheet matches from 19 December 2001 through 21 December 2026. All 26 annual counts matched the [verified list](../configs/years.json).

Each ID occurred in exactly one annual ZIP. Competition ZIPs contributed 477 identical repeats. The following figures group by first playing date, independent of the 51 displayed season labels.

Fourteen years appear both as JSON numbers and strings, giving 65 distinct typed source values. Original types remain in the inventory.

| Year | Matches | Year | Matches | Year | Matches |
| --- | ---: | --- | ---: | --- | ---: |
| 2001 | 1 | 2010 | 288 | 2019 | 1,652 |
| 2002 | 5 | 2011 | 292 | 2020 | 728 |
| 2003 | 140 | 2012 | 431 | 2021 | 1,640 |
| 2004 | 96 | 2013 | 526 | 2022 | 2,012 |
| 2005 | 95 | 2014 | 863 | 2023 | 2,009 |
| 2006 | 168 | 2015 | 883 | 2024 | 2,441 |
| 2007 | 222 | 2016 | 1,032 | 2025 | 2,546 |
| 2008 | 221 | 2017 | 1,075 | 2026 | 2,714 |
| 2009 | 271 | 2018 | 1,310 | Total | 23,661 |

The 18,845 men's matches and 4,816 women's matches include 11,020 international and 12,641 club matches. The latter group has 7,507 domestic and 5,134 league paths. There are 406 distinct team labels including 113 international labels.

Count composite teams, territorial sides, renames and aliases carefully. No country classification was inferred.

The [independent recount](data.md#classification) separates 5,954 provider T20 internationals from 320 non-official internationals and 3,289 ODIs from 506 international ODM records. Retain the raw type alongside the browsing group.

League paths reflect the reviewed event list. Other domestic paths can include competitions whose franchise status remains unknown.

#### League paths

| League | Matches | League | Matches | League | Matches |
| --- | ---: | --- | ---: | --- | ---: |
| IPL | 1,243 | BBL | 670 | WBBL | 562 |
| BPL | 469 | CPL | 445 | The Hundred | 389 |
| PSL | 357 | ILT20 | 168 | LPL | 143 |
| SA20 | 130 | MLC | 109 | Women's Cricket Super League | 95 |
| Nepal Premier League | 94 | WPL | 88 | Mzansi Super League | 56 |
| FairBreak | 39 | Women's CPL | 33 | European T20 Premier League | 31 |
| Women's T20 Challenge | 13 | Total | 5,134 | | |

The 1,134 distinct event labels include tours, bilateral series, tournaments and sponsors. Another 89 matches lack an event name. Examples include 90 matches labelled ICC Champions Trophy and 80 labelled Asia Cup.

There are 1,729 matches with “qualif” in the event label, case-insensitive. These searches cannot establish total qualifier coverage. Men's and women's World Cups and T20 World Cups have multiple source labels.

Do not infer formal country status or merge competitions from similar spelling. Use the local report for the full label counts.

The [published coverage](https://cricsheet.org/coverage/) and [omissions](https://cricsheet.org/missing/) are incomplete. The snapshot does not include the 388 withheld matches. No independent complete fixture universe was available.

See [acquisition methods](progress.md#evidence-phase3c2_acceptance) for the count-based comparison.

### Historical gaps

**27 December 2026 · Phase 3C.4.** The [annual table](#calendar-years-acquired) measures the released Cricsheet snapshot. Its 23,661 canonical L1 records cover 100% of the listed annual count. At that checkpoint no independent L2, L3 or L4 dataset had been imported. The later Wikidata pilot added one L4 reference.

All 388 withheld matches stay outside scope. No worldwide denominator is known. See the [source matrix](#historical-source-permissions) for rights and access.

#### Independent benchmarks

Use start dates and source match numbers within gender and format. Each counted number is distinct in its slice. Missing = expected minus held. Percentage = 100 × held / expected. Historical numbering is evidence for comparison, subject to corrections.

Count differences do not identify every missing fixture or confer download rights.

| Scope | Expected | Held | Gap | Coverage |
| --- | ---: | ---: | ---: | ---: |
| Men's [first 2,000 Tests](https://www.icc-cricket.com/news/tests-take-fresh-guard-at-2000-not-out), through England–India at Lord's starting 21 July 2011 | 2,000 | 273 | 1,727 | 13.65% |
| [Women's ODIs through 12 October 2016](https://www.icc-cricket.com/news/south-africa-and-new-zealand-to-feature-in-1000th-womens-odi) | 999 | 84 | 915 | 8.41% |
| England women in that ODI window | 305 | 31 | 274 | 10.16% |
| New Zealand women in that window | 298 | 14 | 284 | 4.70% |
| Australia women in that window | 292 | 28 | 264 | 9.59% |
| Men's World Cup editions 1975–99, ICC programme totals below | 202 | 0 | 202 | 0% |
| [2022 women's World Cup](https://www.icc-cricket.com/media-releases/full-match-schedule-for-icc-womens-cricket-world-cup-2022-announced), New Zealand | 31 | 31 | 0 | 100% by count |
| [2023 men's World Cup](https://www.icc-cricket.com/media-releases/broadcast-details-for-the-icc-mens-cricket-world-cup-2023), India | 48 | 39 | 9 | 81.25% |

The first two disjoint windows yield **2,642 missing match numbers by count**. Local ranges are 1578–2000 and 589–999 with gaps. This is a research target. No additional unique match is guaranteed available for import.

Never add team rows, a second provider's totals or missing lists to that target. For 2022 and 2023 use the exact ODI event labels `ICC Women's World Cup` and `ICC Cricket World Cup` respectively. Numbers span 1244–1274 and 4658–4705.

The nine-record difference could overlap withholding. No attempt to recover withheld content is authorised.

ICC programme counts by edition are [1975](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1975-overview) (15), [1979](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1979-overview) (15), [1983](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1983-overview) (27), [1987](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1987-overview) (27), [1992](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1992-overview) (39), [1996](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1996-overview) (37), [1999](https://www.icc-cricket.com/tournaments/cricketworldcup/news/mens-cricket-world-cup-1999-overview) (42).

Entire editions predate Bronze. Keep fixture slots separate from games played, including walkovers, abandonments and cancellations.

#### Eras and identifiable omissions

- **Before 1877.** [Lincoln College Archive](https://lincoln.ox.ac.uk/blog/an-early-history-of-cricket-rediscovered-in-the-college-archive/) describes a 1598 legal record recalling schoolboys playing around 1550 in Guildford. Preserve the distinction between document date and approximate play date. [ICC history](https://www.icc-cricket.com/about/cricket/history-of-cricket/early-cricket) reports adult play in 1611, county names in 1709 and a women's match in Surrey in 1745. A reference to play does not establish a specific fixture. The [US–Canada game in 1844](https://www.icc-cricket.com/about/cricket/history-of-cricket/19th-century) and the [1859 Hoboken reference](https://www.loc.gov/item/99472667/) are early L4 leads. Never backdate official Test status.
- **1877–2000.** Zero local matches. Both [1877 Tests](https://www.icc-cricket.com/about/cricket/history-of-cricket/19th-century), the [first three women's Ashes Tests starting in 1934](https://www.cricket.com.au/womens-ashes/history), the [first ODI in Melbourne in 1971](https://www.icc-cricket.com/news/remembering-40-years-of-odi-cricket) and the [1973 women's World Cup](https://www.icc-cricket.com/media-releases/history-of-the-icc-women-s-cricket-world-cup) are absent. The [1,500th men's Test in 2000](https://www.icc-cricket.com/news/celebrating-test-crickets-history-with-interesting-facts) gives a lower bound within the first benchmark.
- **2001–09, 2010–19, 2020–26.** Held men/women respectively 1,199/20, 7,297/1,055 and 10,349/3,741. The [Cricsheet missing list](https://cricsheet.org/missing/) contains 756, 1,574 and 604 rows for those periods. Its tracking windows differ by competition. The catalogue cutoff is 21 December 2026.

Read each dated omission under its gender heading and compare the exact unordered team labels and start date to canonical matches. Of 2,934 rows, 2,932 distinct keys and zero exact local hits, two keys repeat (England–India women on 28 February 2007 and Central Districts–Wellington women on 27 December 2019).

Treat these as leads. Aliases, date precision and doubleheaders can change the result. The page lists 98 men's and 15 women's Test rows and 322 men's and 561 women's ODI rows. These are separate from the independent benchmarks.

T20I omissions are not comprehensively enumerated.

Annual omission rows, ordered within each interval, allow comparison with the annual acquisitions above.

| Years | Listed rows by start year |
| --- | --- |
| 2001–09 | 3, 28, 99, 127, 120, 89, 89, 97, 104 |
| 2010–19 | 127, 61, 106, 106, 119, 207, 244, 185, 213, 206 |
| 2020–26 | 5, 40, 96, 97, 184, 177, 5 |

#### Formats and geography

| Source group | Men / women held | First year men / women | Main research gap |
| --- | ---: | --- | --- |
| Test | 909 / 25 | 2001 / 2003 | Earlier Tests and intermittent women's coverage |
| ODI | 2,660 / 629 | 2002 / 2007 | 1971 onward men, 1973 onward women |
| International T20 standard provider group | 3,697 / 2,257 | 2005 / 2009 | [England–New Zealand women in 2004](https://www.icc-cricket.com/news/the-world-cup-that-pioneered-womens-cricket), early associate tournaments |
| Non-official international IT20 | 240 / 80 | 2010 / 2013 | Separate from numbered T20. No promotion by team alone |
| International MDM and ODM | 17 / 0 and 476 / 30 | 2006 / unknown and 2010 / 2016 | Other representative cricket. Keep distinct from Test and ODI |
| Club MDM | 2,246 / 0 | 2012 / unknown | First-class lists, county, state and women's multi-day games |
| Club ODM | 1,264 / 327 | 2014 / 2020 | List A, domestic cups and historical lengths |
| Club T20 excluding Hundred | 7,135 / 1,280 | 2008 / 2015 | Domestic, discontinued leagues, local and emerging competitions |
| Hundred | 201 / 188 | 2021 / 2021 | Follow future seasons separately using five-ball sets |

The [ICC status change](https://www.icc-cricket.com/news/t20-international-cricket-drives-significant-growth-in-2019) matters for associate matches. Check both sides, date and applicable playing conditions.

Keep official status unknown without sufficient evidence. First-class and List A similarly require evidence beyond duration.

Use team representation for country comparisons, separately from host country. Exact international appearances across genders include India 1,378, Australia 1,260, Canada 242, Brazil 64, Argentina 62, Nigeria 164, Rwanda 212, Uganda 299, Japan 130, Thailand 259, Nepal 389, Jersey 138, Vanuatu 114, Samoa 62 and Cook Islands 35.

Each match contributes two appearances. The 113 team labels include territories and composites such as West Indies. Do not manufacture a country total, assume the home venue or infer associate status from today's membership.

National denominators outside the named windows remain unknown.

#### Competition priorities

Use the [league table](#league-paths) and [Cricsheet coverage windows](https://cricsheet.org/coverage/) together. IPL 1,243/1,243 and Hundred 389/389 leave no count gap in those windows.

BBL 670/686, BPL 469/499, CPL 445/454 and PSL 357/359 show 16, 30, 9 and 2 potential gaps. Separate exact event labels from provider competition families. For example the exact County Championship label gives 750 while the provider groups 1,483.

Resolve sponsor and division history before subtraction.

Prioritise leads from the missing list for Syed Mushtaq Ali Trophy (511), men's and women's Super Smash (298 and 160), CSA T20 Challenge (126), Sheffield Shield (99), County Championship (75), Plunket Shield (18) and Irish interprovincial T20 (13).

T20 Blaze shows 11 missing rows despite a displayed 17/17. Keep the discrepancy open. For discontinued competitions retain original names including Mzansi Super League and Women's Cricket Super League.

No explicit U19 event label was identified. Verify [41 scheduled 2025 women's U19 fixtures](https://www.icc-cricket.com/media-releases/broadcast-details-of-the-icc-u19-women-s-t20-world-cup-2025-announced) separately.

One Asian Cricket Council Women's Emerging Teams Cup record and 58 ICC Women's Emerging Nations Trophy records do not establish development coverage. T10, historical sides larger than eleven and unreviewed formats require their own rules.

Discover every further franchise, qualifier and regional season by board, gender and era. The current league list is open-ended.

### Phase 3C.5D competition inventory

28 December 2026 · [Reproduction and denominator evidence](progress.md#evidence-phase3c5d_acceptance). Counts below are distinct L1 IDs within that view. The [earlier single-label examples](#preliminary-competition-inventory) remain useful for comparison.

This pass adds aliases and series links without adding matches. Nulls in the [inventory](data.md#competition-inventory) preserve uncertainty. A zero below means no linked L1 item.

The [final reconciliation](progress.md#evidence-phase3c6_acceptance) checked all six World Cup rows below against the linked L1 IDs. The 2,302 open scope keys include the five partial comparisons.

Their 17 numbered leads may overlap provider and historical gaps. No combined missing-match count is supportable.

#### World Cups and ICC events

| Scope | Edition year (L1 count), in chronological order |
| --- | --- |
| Men's ODI | 1975, 1979, 1983, 1987, 1992, 1996 and 1999 (0 each), 2003 (49), 2007 (50), 2011 (49), 2015 (42), 2019 (36), 2023 (39) |
| Women's ODI | 1973, 1978, 1982, 1988, 1993, 1997, 2000 and 2005 (0 each), 2009 (1), 2013 (10), 2017 (30), 2022 (31), 2025 (30) |
| Men's T20 | 2007 (26), 2009 (27), 2010 (25), 2012 (25), 2014 (32), 2016 (27), 2021 (40), 2022 (39), 2024 (44), 2026 (49) |
| Women's T20 | 2009 (2), 2010 (3), 2012 (16), 2014 (23), 2016 (23), 2018 (22), 2020 (21), 2023 (23), 2024 (23), 2026 (33) |
| Men's U19 | 1988 and every even year 1998–2026 (0 each) |
| Women's U19 T20 | 2023 and 2025 (0 each) |
| Champions Trophy including early KnockOut | 1998, 2000 and 2002 (0 each), 2004 (14), 2006 (21), 2009 (15), 2013 (15), 2017 (15), 2025 (10) |
| World Test Championship | 2019–21, 2021–23 and 2023–25 (one final each). Bilateral Tests keep their own series. No cycle percentage |
| Men's ODI qualifier | 1979, 1982, 1986, 1990, 1994, 1997, 2001 and 2005 (0 each), 2009 (2), 2014 (4), 2018 (26), 2023 (34) |
| Women's ODI qualifier | 2003 (0), 2008 (3), 2011 (0), 2017 (30), 2021 (10), 2025 (15) |
| Men's global T20 qualifier | 2008 (3), 2010 (4), 2012 (6), 2013 (54), 2015 (36), 2019 (51), 2022 (20 labelled A and 19 with no letter) |
| Women's global T20 qualifier | 2013 (11), 2015 (16), 2018 (19), 2019 (17), 2022 (19), 2024 (23), 2026 (29) |
| Intercontinental Cup | 2004 (0), 2005 (0), 2006–07 (1), 2007–08 (2), 2009–10 (0), 2011–13 (3), 2015–17 (9) |
| World Cricket League Championship | 2011–13 (25), 2015–17 (36). Retain individual divisions and regional qualifiers separately |

World T20 aliases account for 31 additional label hits in 2014 and 26 in 2016 for men, plus 23 in each edition for women. The 2018 women's qualifier used the shorter label ICC Women's T20 Qualifier. These are reclassifications of existing records.

The regional and qualification search view contains 137 candidate scopes across 1,869 IDs, some outside ICC events. Preserve the original official categories inside qualifiers.

Other indexed labels include the Intercontinental Shield, Women's Emerging Nations Trophy, World XI tours, Afro-Asia Cup, League 2 and Super League.

#### International series

| Provider type | International IDs | Earlier two-side groups | IDs in those groups |
| --- | ---: | ---: | ---: |
| Test | 934 | 394 | 915 |
| ODI | 3,289 | 613 | 1,913 |
| T20, standard international category | 5,954 | 694 | 2,030 |
| IT20, non-official | 320 | 6 | 9 |
| ODM | 506 | 9 | 14 |
| MDM | 17 | 8 | 8 |
| Total | 11,020 | 1,724 | 4,889 |

The 1,724 groups are a subset of the original 2,598 partitions. After grouping formats and label variants, 1,368 named international scopes show two sides. This filter also catches single finals and incomplete tournaments.

The 92 triangular, tri-series and quadrangular label leads contain 581 matches. Use exact team labels and dates to investigate associate tours. Team labels alone cannot establish membership status or historical national identities.

The Ashes family covers 61 Tests across 13 seasons. Women's Ashes covers 44 matches in eight seasons. Keep July 2019 provisional because ODI 1168024 lacks an event ordinal. Border-Gavaskar covers 47 Tests across 13 seasons, including only the reviewed Test slices of mixed tours.

The 2023 World Test Championship final stays separate. Men's Asia Cup labels yield 96 matches in ten seasons and women's labels 75 in seven. East Asia and Rising Stars remain distinct.

See the [reviewed series](#denominator-evidence) before making completeness claims.

#### Domestic and league coverage

The domestic view has 33 competition families and 161 season scopes with 7,507 matches (2,246 MDM, 1,591 ODM, 3,670 T20). County Championship sponsor labels combine to 1,483 and Sheffield Shield labels to 227. Syed Mushtaq Ali Trophy contributes 828.

No exact label was found for Ranji, Duleep or Vijay Hazare. Do not infer first-class or List A status from duration alone.

The league view has 21 families and 141 season scopes with 5,134 matches. IPL 1,243, WPL 88, BBL 670, WBBL 562, PSL 357, CPL 445, WCPL 33, BPL 469, SA20 130, ILT20 168 and MLC 109 are label-based counts.

The Hundred retains 201 men's and 188 women's records under its own rules. These counts use the local event fields rather than provider menu totals. No supported T10 coverage.

Other examples include Nepal Premier League, Mzansi Super League, FairBreak and Women's Cricket Super League. All source labels, season bounds and teams are available in the private report.

### Gaps and discovery rules

- **Known missing examples.** The [provider's list](https://cricsheet.org/missing/) includes England–India on 14 January 2002 and India–South Africa on 19 March 2002 in women's Tests. Women's Super Smash was checked from December 2009 but supplied from January 2020. The gap alone gives no missing-match count.
- **No separate competition archive identified.** Ranji Trophy, Vijay Hazare Trophy, Duleep Trophy, Abu Dhabi T10 and Global T20 Canada need further authorised evidence. Check additional domestic competitions in Pakistan, Bangladesh, Sri Lanka and the West Indies independently. Verify historical sponsor names such as Marsh Cup before linking to Australia's one-day competition.
- **No separate event total verified.** Champions Trophy, World Test Championship, Asia Cup, Women's Asia Cup, ICC qualifiers and under-19 tournaments may be represented within broader files. Do not infer inclusion or absence until there is evidence. Apply appropriate youth-data safeguards. Verify format and playing conditions before accepting T10 or new variants.
- **Future discovery.** Record the current provider catalogue, identifiers, labels, dates and rights at each authorised run. Compare additions, removals and names against a dated alias table. Review ambiguous identities. Preserve discontinued competitions. Resolve overlapping files by source match ID and revision. A new name should require metadata review, not a new ingestion script.

### Reports after approved acquisition

1. Start from one accepted current revision per source match and an explicit release ID. Account separately for retrieved members, duplicates, superseded revisions, quarantined items, withheld entries and independently verified missing fixtures. Report gaps as unknown when a trustworthy fixture list is absent.
2. Group by stable competition and original season, then split by category, format and international, domestic or franchise classification. Keep unresolved classifications visible. Report first and last dates, distinct matches, innings, overs or sets, recorded and legal deliveries, runs, extras by type and wickets lost. Count unique players, teams, officials and venues at their own grain. Recompute distinct totals across groups.
3. Include global distinct competitions and seasons, source revisions and reconciliation counts. For each field at its native grain, report eligible rows, present valid values, missing, invalid, unknown and inapplicable cases. Calculate completeness only with a known positive eligible denominator. Record source, schema and rule versions. Keep the [preliminary field matrix](data.md#fields-available-for-analysis) separate from measured completeness.

### Preliminary competition inventory

The [earlier grouping](#preliminary-competition-inventory) found 2,598 event and season groups. Of these, 1,724 international groups had two team labels. A tournament fragment can also have two teams. Do not treat these groups as verified bilateral series.

Use the [reviewed edition and series inventory](#phase-3c5d-competition-inventory) for later comparisons.

### Phase 3C.5C acquisition backlog

**28 December 2026.** [Offline review](progress.md#evidence-phase3c5c_acceptance) found no additional authorised records. Count each accepted match once at its deepest available independent evidence level.

These counts exclude derived summaries, context entities and unconfirmed leads.

| Level | Added | Retained | Interpretation |
| --- | ---: | ---: | --- |
| L1 deliveries | 0 | 23,661 | Cricsheet canonical matches. Preserve all [3C.3 restrictions](data.md#scoring) |
| L2 scorecard only | 0 | 0 | No independent complete cards cleared |
| L3 summary only | 0 | 0 | No independent summaries cleared |
| L4 reference only | 0 | 1 | Q96365120, 1988 women's final. Existence only, outside the canonical match index |

Three men's finals remain possible, six items remain context and no overlap was found with the four match candidates. No new overlap rate can be estimated from zero imports. The tournament ID hold continues.

Keep official and non-official internationals, unknown status, warm-ups, age groups and development teams separate. No changes to disputed assignments, missing fielding credit or scoring holds.

#### Resume conditions

Use the [source IDs and permission register](#permission-register) and [existing edition inventory](#preliminary-competition-inventory). Every row is pending.

Reopen only with separate approval, verified rights for the intended use and a changed release or new evidence. Prefer deliveries, complete cards, summaries and then corroborated references.

Preserve the previous version and compare provider ID, revision and content hash before crediting additions.

| Scope and checkpoint | Source routes and evidence needed |
| --- | --- |
| 2001–26 annual history, 388 withheld | 01. Require a legitimate release signal, reviewed limits and new manifests. Compare changed members individually. No alternative search for withheld records |
| Men's Tests, Ashes, Border-Gavaskar and World Test Championship | 28 and 18 remain blocked. Seek numbered cards with series, ground and dates for the 1,727-number shortfall in the first 2,000 and separate later series rosters |
| Women's Tests since 1934 and first 999 women's ODIs | 06 and 18. Seek authoritative Ashes cards and numbered results for the 915-number ODI shortfall. Keep the 1988 L4 separate |
| Men's 1975–99 World Cups and women's editions from 1973 | 02 holds and official results needed. Reconcile 202 men's programme slots against played status. Require edition fixture lists, including group, knockout and final stages. See [three final decisions](progress.md#evidence-phase3c5c_acceptance) |
| 2023 men's World Cup, other ODI and T20 World Cups, Champions Trophy and qualifiers | 01 or separately licensed official exports. Compare the nine-record 2023 count difference to published IDs and stages. Obtain separate qualifying and warm-up lists |
| International bilateral Tests, ODIs, T20Is and tri- or quadrangular series across genders | Seek sanctioned tour schedules and played results with series IDs, dated sides and official class. The 1,724 two-side groups remain provisional. Separate IT20 and unnumbered ODM |
| Asia Cup, associates, U19 World Cups, youth and A teams | 11 and 15 for regional leads. Require separate organizers' fixture IDs and squad classes for both genders and each age group |
| Domestic first-class, List A, women's regional cricket, franchise leagues, T10 and discontinued events | 07–09, 13–16. Obtain approval before outreach for season-level results. Require scoring rules, format support, dated names, actual play and archive rights before import |

All [benchmark differences](#independent-benchmarks) remain count comparisons. Do not sum them with team subsets or the 2,934 omission entries (2,932 comparison keys). No complete worldwide denominator is available.

## ICC schedule references

The competition audit compares distinct Cricsheet matches with recorded play against fixtures scheduled by the International Cricket Council (ICC). A count difference alone cannot identify any missing match.

See [the complete 3C.5D audit](progress.md#evidence-phase3c5d_acceptance) for the accepted report hash, [series comparisons](#denominator-evidence), tests and outstanding restrictions.

### Denominator evidence

The denominator is the scheduled fixture count for that edition. Matching it cannot prove complete scorecards, deliveries or career appearances. There is no verified worldwide fixture count.

| Reviewed edition | Observed / scheduled | Evidence and disposition |
| --- | --- | --- |
| [Women's ODI World Cup 2022](https://www.icc-cricket.com/media-releases/full-match-schedule-for-icc-womens-cricket-world-cup-2022-announced) | 31/31, 100% | 28 distinct league pairings and ordinals plus two semi-finals and a final. All 31 show play |
| [Men's ODI World Cup 2023](https://www.icc-cricket.com/media-releases/icc-mens-cricket-world-cup-2023-schedule-announced) | 39/48, 81.25% | 36 of 45 distinct league slots plus both semi-finals and final. Absent league ordinals 3, 9, 13, 16, 22, 30, 34, 39, 42. No new IDs assigned. Do not seek withheld data |

## Player photo coverage

Count each roster ID once per group. The groups overlap. A linked profile has a verified Wikidata identity. A portrait also needs a licence and visual approval.

Use the [offline commands](testing.md#player-portraits-offline) to check the private backlog. See the [final audit](progress.md#evidence-photo_review) for rejected files, rights, test results and remaining leads.

### Phase 3D.2 portrait expansion

**Conditional pass.** Four more players have licensed jersey portraits. The current gallery covers 29 of 14,137 roster players (0.205%). Keep neutral placeholders for the other 14,108.

| Player and Commons record | Creator | Pixels |
| --- | --- | --- |
| [Ellyse Perry](https://commons.wikimedia.org/?curid=64002791) | Bahnfrend | 960 × 1,198 |
| [Fahima Khatun](https://commons.wikimedia.org/?curid=70091294) | Nurunnaby Chowdhury (Hasive) | 960 × 1,277 |
| [Rumana Ahmed](https://commons.wikimedia.org/?curid=70091325) | Nurunnaby Chowdhury (Hasive) | 960 × 1,268 |
| [Mohammed Siraj](https://commons.wikimedia.org/?curid=109317937) | Anand Anil | 960 × 1,279 |

All four use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Keep credits, source links and the same licence on the resized 3:4 views. Siraj’s [parent file](https://commons.wikimedia.org/?curid=67132794) has the same credit and licence. Its caption and date differ by one day.

We matched Register IDs to Wikidata and checked the Commons category, caption, licence revision and exact bytes. Visual review confirmed a clear face and cricket jersey. Official media-day status is unknown.

The cached search covered 892 categories. Its 7,021 hits included 911 repeats across searches. Of 4,161 new image titles, 1,500 received detailed checks. Among 79 candidates, four passed, 69 failed visual review and six failed decoding. Keep all 75 exclusions. The remaining titles are leads only.

Run `.conda/cricintel/bin/python -I scripts/collect.py photos review --jerseys` offline. Open `data/reports/players/jerseys.html` for portraits and credits. Add `--build` only to recreate missing derived files from verified private inputs. Keep the older reports unchanged. Filter earlier queues against the current missing IDs before any approved refresh.

### Observed coverage

| Scope | Matches | Roster IDs | Linked profiles | Approved portraits |
| --- | ---: | ---: | ---: | ---: |
| All | 23,661 | 14,137 | 7,320 (51.779%) | 29 (0.205%) |
| Indian domestic outside leagues · Syed Mushtaq Ali Trophy | 828 | 1,785 | 1,284 (71.933%) | 8 (0.448%) |
| International | 11,020 | 9,433 | 4,114 (43.613%) | 16 (0.170%) |
| Franchise and league competitions | 5,134 | 3,023 | 2,631 (87.033%) | 12 (0.397%) |
| Women's cricket | 4,816 | 3,558 | 1,292 (36.313%) | 7 (0.197%) |
| Associate sides | 5,519 | 7,033 | 1,903 (27.058%) | 5 (0.071%) |
| Indian competitions including leagues | 2,172 | 2,407 | 1,857 (77.150%) | 14 (0.582%) |
| Indian women's competitions including leagues | 101 | 161 | 129 (80.124%) | 3 (1.863%) |
| Women's Premier League | 88 | 136 | 108 (79.412%) | 2 (1.471%) |
| Women's T20 Challenge including the standalone match | 13 | 71 | 64 (90.141%) | 2 (2.817%) |

**Missing competition evidence.** No identified Ranji Trophy, Duleep Trophy, Irani Cup or Irani Trophy, Vijay Hazare Trophy or Indian women's non-league domestic matches in this snapshot. That includes the senior women's one-day and T20 trophies.

Player populations and coverage rates for these events remain unknown. A photo caption referring to a tournament cannot supply a roster.

Count each Register ID once within each row, using observed rosters after excluding disputed assignments. Rows overlap. Both percentages use the row's roster denominator. A linked profile requires the existing verified Register–Wikidata join.

The women's row uses cricket category. Indian competitions include overseas participants. The franchise row follows the existing `leagues` classification, including the Challenge and The Hundred.

International includes provider-numbered, non-official and unknown status, with separate counts in the private report. These are coverage observations only. Preserve all [analytical holds](data.md#scoring).

Associate coverage uses the represented side in international matches. For mixed sides, use the verified match registry to exclude opponents.

The fixed comparison uses observed team labels checked against the ICC directories for [Africa](https://www.icc-cricket.com/about/members/africa), [Americas](https://www.icc-cricket.com/about/members/americas), [Asia](https://www.icc-cricket.com/about/members/asia), [East Asia-Pacific](https://www.icc-cricket.com/about/members/pacific) and [Europe](https://www.icc-cricket.com/about/members/europe), plus [Timor-Leste and Zambia](https://www.icc-cricket.com/media-releases/outcomes-after-icc-annual-conference-in-singapore).

Retain provider spellings including Swaziland and Eswatini for the same member. Exclude composite XIs and Barbados. This comparison does not reconstruct membership on each match date.
