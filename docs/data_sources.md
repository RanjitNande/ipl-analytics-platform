# Sources and reuse rights

Check the terms for the exact source, version and planned use before collecting or sharing anything. Public access does not grant permission to copy a dataset or photograph. If terms disagree, follow the narrower verified scope.

| Source | Allowed scope |
| --- | --- |
| Cricsheet | Approved historical JSON and Register snapshots. Keep notices and attribution. The combined archive remains blocked. |
| Wikidata | Reviewed structured facts under CC0. Check the identity, revision and evidence level. |
| Wikimedia Commons | Only [individually verified images](#photograph-sources). Retain the author, source and applicable licence. |
| Other historical providers | Use the [permission register](historical_sources.md#permission-register). All 13 permission holds remain. |
| Live updates | [No verified ongoing free feed](#live-feasibility) meets the storage and display requirements. Label replay. |

The [dated checks](archive/source_checks.md) document exact URLs, response headers and transfer estimates. They do not establish current availability.

## Additional historical sources

Use the [dated catalogue and permissions matrix](historical_sources.md) with the [feasibility decision](archive/phase3c4_acceptance.md). The [coverage gaps](global_coverage.md#historical-gaps) guide research.

The research list does not enable any new download route.

## Cricsheet data

| Source | Coverage and reliability | Format, extraction and cadence | Cost and permission |
| --- | --- | --- | --- |
| [Cricsheet match data](https://cricsheet.org/downloads/) | Men's and women's international, domestic and franchise matches. Includes Tests, ODIs, T20s and other competitions. Detailed, versioned records with known gaps. Coverage varies by competition. | HTTPS ZIP of [JSON](https://cricsheet.org/format/json/) files. Prefer JSON to legacy YAML and experimental CSV or XML. [Updates](https://cricsheet.org/contact/) are attempted most days without a delivery guarantee. No published numeric download quota identified. Check for changes before fetching. | ₹0. [Cricsheet licensing](https://cricsheet.org/licensing/) assigns ODC-By 1.0 to JSON. XML alone has separate CC BY 4.0 terms. |
| [Cricsheet Register](https://cricsheet.org/register/) | People including officials, venues, identifiers and name variants across the covered history. Useful for joins. Aliases can collide and external IDs are incomplete. No historical series of snapshots assumed. | Published people, names, venue and venue-name CSVs. Snapshot alongside match data. Updated when entities or identifiers change and the site rebuilds. No stated numerical quota identified. | ₹0. [ODC-By 1.0](https://cricsheet.org/licensing/) for non-XML data. Linking an external ID grants no access to that site's content. |

The [global matrix](global_coverage.md) holds the current dated catalogue counts and coverage gaps. The [field matrix](microdata_availability.md) describes optional and unsupported data. [Cricsheet](https://cricsheet.org/about/) is maintained by Stephen Rushe.

The [Register](https://cricsheet.org/register/) lists 19,066 people including officials and 598 venues. Counts of mappings, aliases and players are different measures.

### Attribution

[ODC-By sections 2–4](https://opendatacommons.org/licenses/by/1-0/) permit database use, extraction and adaptation, including commercial use, subject to the licence. This review grants no redistribution approval.

- At retrieval, record the terms and keep the original notices in Bronze.
- For public database transfers, include the licence or its URI with the data and documentation. Preserve notices under section 4.2.
- For public reports, charts and exports, show the source and licence links under section 4.3. Include credit in local dashboards and any [export manifest](data_dictionary.md#aggregate-export-manifest).
- Check additional sources, individual content, brands, portraits and private details separately before use.

Suggested credit for a report

> Contains information from [Cricsheet match data and registers](https://cricsheet.org/), available under the [Open Data Commons Attribution License 1.0](https://opendatacommons.org/licenses/by/1-0/). CricIntel calculated the summaries.

## Phase 3A source configuration

See the [nine original endpoint checks](archive/source_checks.md#phase-3a-source-configuration).

- Project IDs use the `cricsheet-` prefix. Suffixes `all`, `tests`, `ssh`, `ipl` and `wpl` select historical JSON ZIPs with local transfer ceilings of 256, 64, 32, 32 and 16 MiB respectively. These overlapping views can span seasons. Read category, event, dates and format from records later.
- Suffixes `people`, `names`, `venues` and `venue-names` select the Register CSVs at 8 MiB each. These safety caps are design choices. Recheck actual size and terms before any retrieval.
- The trusted catalogue supplies common provider and rights fields plus per-source IDs, names, exact URL, MIME, byte cap and optional competition ID. Add `expected_sha256` only with documented independent evidence. Optional `redirects` are exact reviewed URLs. Empty means deny all. Omit unknown `source_revision` and `entity_id`. Extend [provider rules](../src/data_collection/sources.py) and tests before admitting a new host or type. Never paste secrets into the catalogue.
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
| Hawk-Eye and downstream tracking publishers | [Field review](microdata_availability.md#advanced-tracking) records the observation types. Coverage, licensed update rate, quota and export rights remain unverified. No access planned. |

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
| [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access) | [Ten historical items](archive/phase3c5a_acceptance.md) tested. Player and venue profiles have partial coverage. Team enrichment remains planned. | Small entity JSON requests or bounded SPARQL queries. Edits are continuous. Cache responses and handle throttling and query timeouts. | ₹0. [CC0 structured data](https://www.wikidata.org/wiki/Wikidata:Licensing). Verify ambiguous joins and dated claims independently. |
| [Wikipedia API](https://www.mediawiki.org/wiki/API:Etiquette) | Historical competition context and article revisions. Secondary source, variable citation quality. | MediaWiki Action API JSON on demand. Retain page and revision IDs. Community edits have no fixed cadence. | ₹0. Text generally under [CC BY-SA 4.0](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use), with exceptions. Prefer referenced primary evidence and links. |
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) | Historical or recent photos where uploaded. Identity and licensing vary per file. | MediaWiki image metadata JSON, then permitted originals or thumbnails. Updated on uploads and edits. Respect API limits. | ₹0 for qualifying files. Verify creator, file page, license, attribution, share-alike and personality rights individually. Follow the review below before any use. |
| [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) | ERA5 reanalysis from 1940, a gridded estimate of weather near a ground. Cannot establish on-field conditions or rain interruptions. | Archive REST JSON by coordinates and time. Model updates lag observations. Use date ranges and cache by site and model. | [Free noncommercial API](https://open-meteo.com/en/terms) with fewer than 600 calls/minute, 5,000/hour and 10,000/day. CC BY 4.0, credit applicable providers. |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Current mapped stadium locations. Community edits are ongoing. Names and historical locations need review. | Use cached [Nominatim](https://operations.osmfoundation.org/policies/nominatim/) JSON for occasional manual lookups only. Identify application, maximum one request/second, no systematic collection or autocomplete. | ₹0 subject to usage policy. ODbL attribution and database share-alike considerations. Prefer verified coordinates already available under compatible terms. |
| [Kaggle](https://www.kaggle.com/docs/datasets) | Supplementary historical files such as [IPL 2024 auction data](https://www.kaggle.com/datasets/sandeepmistry2004/ipl-2024-players-auction-stats). Community provenance and update schedule vary. | Official download or authenticated API, commonly CSV in ZIP. Check dataset version, permissions and current account limits. | Many public downloads are free. [License metadata](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets_metadata.md) is dataset-specific. Upstream rights for the auction candidate remain unverified. Exclude for now. |

For Wikimedia API clients, use an identifying User-Agent, serialize and cache requests and honor retry headers. The [shared policy](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits) lists 200 requests/minute for an unauthenticated bot with a compliant User-Agent.

Limits can change and individual services can be stricter.

### Photograph sources

[Phase 3D.2](photo_review.md) used Cricinfo IDs to check identity against Wikidata. We could not verify access or photo reuse rights for the [ESPNcricinfo directory](https://www.espncricinfo.com/cricketers). The [published terms](https://i.imgci.com/link_to_database/MANAGEMENT/TERMS_USE.html) restrict copying. Keep collection blocked without permission. All four additions came from individually licensed Commons files.

[Phase 3E](archive/phase3e_acceptance.md) uses Cricsheet ground IDs and aliases for discovery, English Wikipedia revisions for ground links, and Wikidata sitelinks, coordinates and optional claims. Keep article text as private evidence.

The offline gallery links sources without reproducing the articles. Only Commons files with individual attribution and licence checks are shown. Preserve the original credit and licence links on further use, including share-alike terms where applicable.

The [stadium pilot](commands.md#stadium-samples-offline) uses Commons own-work grants or reviewed Flickr licences. Cross-check Register keys against article ground references, [Wikidata ground IDs](https://www.wikidata.org/wiki/Property:P3572) where present, coordinates and the depicted site. [Cric360](https://github.com/cogniqube/Cric360-Dataset), [world-stadiums](https://github.com/mapsam/world-stadiums) and [Austadiums](https://www.austadiums.com/stadiums/mcg) were reviewed as leads.

No image was taken from these sources because individual reuse evidence was insufficient for this pilot.

For [Phase 3D](archive/phase3d_acceptance.md), use the Register’s existing Cricinfo and CricketArchive keys against [P2697](https://www.wikidata.org/wiki/Property:P2697) and [P2698](https://www.wikidata.org/wiki/Property:P2698) in [Wikidata structured data](https://www.wikidata.org/wiki/Wikidata:Data_access).

No scorecard site access is needed. Retain CC0 attribution and the Cricsheet ODC-By notice. Follow [Wikimedia API guidance](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines).

The [ICC terms](https://www.icc-cricket.com/about/the-icc/legal-notices/website-terms-of-use) do not give this project a standalone reusable portrait feed. No team or tournament website has blanket approval.

[Phase 3D.1](archive/phase3d1_acceptance.md) also checks English Wikipedia article item IDs, Commons file revisions, authorship and individual grants. An article link or a public-domain label without an accepted licence link is insufficient.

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
