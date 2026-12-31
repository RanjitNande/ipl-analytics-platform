# Interview notes

Start with the decision a recruiter needs to make. Show the [verified results](project_progress.md) and their limitations. Describe the dashboards and models as plans.

## What I can show today

### How do you restart a Bronze job?

I [run the same command](commands.md#process-bronze-offline). It checks the original bytes again and reuses verified batches. Each match keeps all its source links. Only a successful run returns a complete input list. I stopped test workers before and after publishing a batch or ready file. A restart verified the temporary files, finished cleanup and reproduced the release. I also interrupted an update and approved a newer synthetic revision. The job kept shared batches, isolated unfinished work and replayed the earlier profiles by checksum.

### How did you measure stadium coverage?

I counted each ground once. Among the 550 match venues, 85 have photos (15.45%). I also checked the full Register, including 48 grounds with no match in this snapshot. [The release](archive/phase3e_acceptance.md) has 133 photos for 90 of 598 venues. Several images depict the same site.

Two Wankhede uploads even showed the same scene with different hashes. I kept the approved one, recorded the duplicate and verified the offline gallery against its manifest.

### Why are there so few portraits?

[Phase 3D](archive/phase3d_acceptance.md) found many valid profile links without suitable portraits. An identifier confirms a link. A separate Commons licence check and visual review establish whether I can use a specific file. I kept the original 20, [verified five more](archive/phase3d1_acceptance.md) through article and file evidence, showed explicit gaps and excluded photo availability from recruitment features.

The private offline verifier rebuilds the same display crops and refuses changed evidence.

### How can another developer reproduce your environment?

The [manifest](../environment.yml) names the direct tools and versions. The [Linux lock](../conda-linux-64.lock) also records the exact builds of their dependencies.

The [setup script](../scripts/setup_environment.sh) creates a separate environment and checks it on subsequent runs. I tested a clean rebuild from the package cache and verified that a deliberate lock mismatch was detected.

On native Ubuntu 26.04.1, the default channels triggered a terms prompt. I selected conda-forge explicitly, verified all 34 archive checksums against its indexes and ran the initial nine-test migration suite.

The [final review](project_progress.md) adds failure cases and pre-install verification. System Python stayed unchanged. The [audit](archive/native_acceptance.md) records the results.

### Why check a lock and an archive separately?

The lock says which builds I expect. A separately reviewed SHA-256 list lets me check the actual download before installation. I verify the file in a private cache, then run Conda offline. I tested damaged archives, mismatched filenames and offline cache misses.

If someone can change both the lock and the manifest, I still need a trusted Git review.

### How did you test acquisition before fetching data?

I used synthetic HTTP responses, temporary files and ZIPs. I interrupted transfers, changed a cached file, tightened ZIP limits and simulated loss of a manifest after publishing the object.

The framework checks bytes before reuse. A local hash supports comparison. Only agreement with an independent trusted digest sets the verification flag. The [pilot](archive/phase3b_acceptance.md) also verified actual provider data.

### Does the pilot prove global coverage?

No. Catalogue counts tell us what a provider lists. The pilot reconciled 88 WPL files and five input manifests. It also exposed a licence file absent from the synthetic fixtures and a difference between alias counts on the website and in the CSVs.

The [year inventory](archive/phase3c2_acceptance.md) and [quality audit](archive/phase3c3_acceptance.md) establish the acquired coverage. A missing observation remains unknown.

### How much history is still missing?

I compared two official [numbered windows](global_coverage.md#historical-gaps) with distinct numbers in the local metadata. The shortfall was 1,727 men's Tests and 915 women's ODIs.

In the [competition inventory](archive/phase3c5d_acceptance.md) I found that counting just the trophy label missed the first Test of the 2016–17 Border-Gavaskar series. I verified the series scope before linking the specific Test IDs and kept the original labels.

The [1988 final](archive/phase3c5a_acceptance.md) adds evidence of one earlier match without changing either numbered window. It would still take a scorecard to support batting figures and delivery evidence for ball-level analysis.

### Why are there more verified identities than ball-by-ball matches?

I checked each [delivery identifier](archive/phase3c6_acceptance.md) against the match, revision and array positions. That gave 23,661 matches with play. The verified 1988 women's final predates all of them, so it raises the identity count to 23,662.

It supplies no deliveries. I kept the three uncertain finals outside both totals.

### How did you rename data without losing provenance?

I checked the [move plan](commands.md#move-an-older-checkout) for collisions, recorded each original hash and moved files without copying them. I updated the SQLite paths in one transaction. I could then compare both historical manifests after translating paths and show that the analytical decisions stayed the same.

### How do overlapping archives and scoring anomalies affect counts?

One match may appear in a year and a competition archive. I retain both memberships, compare byte hashes and select a unique revision only when evidence agrees. The [first multi-format pilot](archive/phase3c1_acceptance.md) had no overlapping IDs.

The [calendar years](archive/phase3c2_acceptance.md) overlap with WPL and The Hundred. I can explain the gap between the number of ZIP members and unique matches from the membership table. I still test disputed revisions synthetically.

The Hundred uses five-ball sets. A wide can repeat a ball label, so I identify an event by its position within a specific match revision.

### Why can a score balance while an individual rate remains uncertain?

I checked that the run components add up on every delivery. One over has seven events with no wide or no-ball and includes a penalty with no cause recorded. The applicable rule could exclude a ball. I preserve the runs and hold the rate for review.

The same distinction applies to a recorded catch without a named fielder.

### How do readable names preserve evidence?

I can [open a match by teams, date and ID](commands.md#browse-bronze-offline) directly in VS Code. The file is a read-only pilot copy. A small catalogue maps that name to the verified JSON member and its revision. I can trace the original ZIP and rights through the inventory.

Rebuilding the catalogue leaves the same bytes and checksums in place.

## What I plan to build

### What business decision drives the design?

A scout needs to compare players with similar opportunities. The first planned report will connect a player's season total back to real innings. Later, a recruiter can add price, availability and competition rules to decide who fits the squad.

Keeping cost data separate lets us explain which decisions the evidence supports.

### Why use Spark for a small competition?

A small ZIP can be read in Python. It gives us a cheap way to check cricket rules before expanding. Spark becomes useful for applying one schema and repeatable joins across larger historical batches and streaming data.

The first benchmark should include startup time and memory to show what Spark costs on native Ubuntu. Even with 18 logical CPUs, available RAM varied during migration. I plan to start with two Spark threads and measure total memory, including Python and overhead.

### Why keep Bronze, Silver, Gold and MySQL?

Bronze preserves the original evidence. Silver resolves identities and validates each event. Gold holds business summaries. MySQL indexes the summaries for interactive queries without starting Spark. A parsing bug can be fixed by replaying Bronze without downloading the match again.

### How can a wicket inflate a batter's runs?

A ball may have multiple wicket entries and a dismissal can involve multiple fielders. Joining those arrays directly to a delivery repeats its run value.

Keep deliveries and wicket events at their own grain, aggregate each independently and compare totals before and after the join.

### Why is over.ball unsafe as a unique key?

Several attempts can occur before the legal-ball counter advances. A wide still adds runs. Use the match ID and source array positions to preserve every event in order. A later correction can change those positions, so replace the affected match as a unit.

### What makes a pipeline idempotent?

Reprocessing the same input leaves the same published answer. Check digests and revisions, enforce unique business keys and commit a load marker with the warehouse update.

Test by loading twice and simulating an interruption after publication. A streaming checkpoint alone cannot tell whether MySQL already committed.

### How will you demonstrate the project without internet access?

I plan to start on Ubuntu with local dependencies, authorised data, thumbnails and model artifacts. I will use Dash to explain scouting and squad choices, then check a historical Superset chart against its MySQL totals. I will switch to labelled replay and show score changes and processing lag in Grafana.

FastAPI will provide the application data. NGINX is the proposed entry point.

I will report the [measured profile limits](environment_setup.md#interview-profiles), including startup time and any service switches. Live feeds are separate. The offline demo still needs integration and security tests.

### Can this project claim live analytics or savings?

A replay can demonstrate event handling and measure internal processing delay. Only an authorised current feed can demonstrate real-world score freshness. An optimizer can compare feasible squads against a baseline given the same rules and prices.

A projected benefit is no proof of actual savings.

### How will you prevent future information from leaking into predictions?

Define the prediction moment first. For a pre-match forecast, only include earlier games and information published before the match. For an innings forecast, include only deliveries and target changes known at that point.

Keep matches together across chronological train, validation and test windows.

See [requirements](business_requirements.md) for the proposed comparisons and [progress](project_progress.md) for the evidence collected so far.
