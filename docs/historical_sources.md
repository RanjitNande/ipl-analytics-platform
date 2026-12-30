# Historical source permissions

Use this register before proposing a new source. Check the [source decisions](#source-decisions), [additional datasets](#additional-dataset-screening) and [permission holds](#permission-register). The drafts at the end have never been sent.

Sending them requires separate approval.

**Checked 27 December 2026.** Each row represents one distinct supply route. Links lead to evidence, never to an executable allowlist.

The linked organisation publishes the material unless otherwise specified. Third-party ownership remains unresolved unless identified. The dates describe the evidence seen. They do not guarantee continuous coverage.

Counts describe the provider or stated example, never net additions.

## How to read the matrix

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

Use the most detailed proposed [evidence level](data_dictionary.md#historical-evidence) from levels 1–4 for [storage estimates](archive/phase3c4_acceptance.md#resource-estimates). Allocate zero to blocked routes. Overlap is measured against the Cricsheet snapshot. Unknowns include missing inventories.

## Source decisions

| ID | Publisher and exact evidence | Dates, scope, fields and volume | Access, licence and automation | Reliability and overlap |
| --- | --- | --- | --- | --- |
| 01 A | [Cricsheet](https://cricsheet.org/downloads/), [coverage](https://cricsheet.org/coverage/), [omissions](https://cricsheet.org/missing/) | 2001–26 men and women worldwide, international and club. L1 23,661 matches with event arrays, rosters and metadata. | Tested in previous phases. Public ZIP JSON and Register CSV under [ODC-By](https://cricsheet.org/licensing/). Keep attribution and notices. Use only reviewed routes. Check added and revised windows separately. | Verified files. Annual, competition and alternate serialisations overlap. Gap pages guide discovery only. No combined ZIP. |
| 02 B | Wikimedia contributors, [Wikidata item Q96365120](https://www.wikidata.org/wiki/Q96365120), [entity JSON](https://www.wikidata.org/wiki/Special:EntityData/Q96365120.json) | 1988 Australia–England women's World Cup final. [3C.5A](archive/phase3c5a_acceptance.md) corroborated existence at L4. Three men's finals await review. Limit acquisition to ten reviewed requests. | Tested public JSON. [CC0 structured data](https://www.wikidata.org/wiki/Wikidata:Data_access) only. Follow [API rules](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines), descriptive user agent, backoff, revision-aware caching. Community edits. | Variable. Corroborate statements. Example predates Bronze. No text, images or linked external records. |
| 03 U | US Library of Congress, [Hoboken item](https://www.loc.gov/item/99472667/), [metadata](https://www.loc.gov/item/99472667/?fo=json) | 1859 England XI and US XXII. One L4 reference, dates, place and teams in title. | Seen. [Public rate-limited JSON/YAML API](https://www.loc.gov/apis/json-and-yaml/) needs no key. Test returned 403. Stop. Item advisory reports no known publication restrictions. No general reuse grant assumed. | Institutional catalogue, illustration record includes another sport. No overlap by date. Verify independently. |
| 04 D | Cricket Database [Tests](https://cricketdatabase.com/matches/test), [ODIs](https://cricketdatabase.com/matches/odi), [coverage](https://cricketdatabase.com/documentation/guides/coverage) | 1877–2026 Tests, 1971 onward ODIs, T20 and club. L1–3. Test page lists 2,806 including 1,069 detailed and 1,737 scorecards. Teams, ground, dates, innings, results. | Seen. [Free key](https://cricketdatabase.com/) 50 calls/day. [Match list](https://cricketdatabase.com/documentation/matches) limits free retrieval to 30 days despite broader summary marketing. [Terms](https://cricketdatabase.com/terms) bar page scraping where API available and bulk republication. Paid archive. | Moving counts disagree across pages. Substantial likely modern overlap. Early cards valuable if licensed. |
| 05 M | [ICC history](https://www.icc-cricket.com/about/cricket/history-of-cricket/early-cricket), [formats](https://www.icc-cricket.com/about/cricket/game-formats/the-three-formats), [U19](https://www.icc-cricket.com/media-releases/broadcast-details-of-the-icc-u19-women-s-t20-world-cup-2025-announced) | 1611 context to modern international events. L3–4 dated milestones, teams and results including 41 scheduled women's U19 games in Malaysia 2025. See [benchmarks](global_coverage.md#historical-gaps). | Seen. [Personal extracts with conditions](https://www.icc-cricket.com/about/the-icc/legal-notices/website-terms-of-use). Credit ICC, preserve content. Reference only. | Primary for status and schedules, no complete ID list. Partial overlap. |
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

The [original plan](archive/phase3c4_acceptance.md#phase-3c5-plan) preceded the Wikidata pilot. A provider licence, an API key and project approval are separate requirements.

## Additional dataset screening

27 December 2026 · Phase 3C.5B. Keep IDs 01–27 stable. Each link below is the publisher's file listing or indexed description used for provenance and licence review. U means unverified provenance or licence. X rejects this route for independent acquisition.

No permission to automate or import is inferred from file availability or code licences.

Unless specified, match count, exact years, gender, original rights holder, file encoding and net new matches are unknown. Overlap is a forecast by period and upstream provider. L levels indicate possible detail before validation.

For storage planning per 1,000 records use [the existing estimates](archive/phase3c4_acceptance.md#resource-estimates) of 195.31 MiB expanded L1, 39.06 MiB L2 and 3.91 MiB L3, plus original files and manifests. All blocked routes allocate zero.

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

See the [opportunity matrix and next decision](archive/phase3c5b_acceptance.md).

## Permission register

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

### Unsent drafts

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
