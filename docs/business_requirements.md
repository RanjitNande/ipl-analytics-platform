# Business requirements

**Owner:** Ranjit Nande · **Budget:** ₹0 incremental · **Review:** 20 December 2026

## Who makes which decision?

A scout needs a shortlist of comparable players. A recruitment lead needs to understand the performance, price and role trade-offs within a fixed budget. A match analyst needs to explain how context changed a result. Each should see the sample size, source coverage and date of the evidence.

The first question is practical. **Which batters scored most for each team and season in one covered competition, and which matches contributed those runs?** The first deliverable is a reproducible SQL report, with the player's stable ID, display name, format, competition, season, gender, team, matches played, innings batted and runs. A user must be able to check a figure against an innings and its deliveries. A total alone is insufficient evidence for a recruitment decision.

## Global objectives

Maximise authorised worldwide historical coverage from the earliest evidenced games to the present. Report separate [levels of evidence](data_dictionary.md#historical-evidence) and [measured gaps](global_coverage.md#historical-gaps). Require additional acquisition and cross-source review before individual enrichment. An accepted reference can improve historical visibility without qualifying for player comparisons.

Consolidate fragmented historical evidence into a global scouting and squad optimisation platform. Cover all authorised seasons of men's and women's international, associate, domestic and franchise cricket. Support opponents, venues, home and away, career progression, playing styles, pressure, fielding, availability and recruitment where evidence permits. Preserve each original field. Distinguish source observations, calculated metrics, predictions and hypothetical decisions.

Use the [competition matrix](global_coverage.md) to prioritise gaps and the [field matrix](microdata_availability.md) to explain what each source supports. The WPL pilot validates a reusable process. Report observed counts, date ranges and uncertainty separately for each season, format and category. Do not pool leagues or playing conditions into a single ranking without a validated adjustment.

## Acceptance criteria by capability

| ID | User need | Evidence required to accept |
| --- | --- | --- |
| B1 | An analyst can trust the historical load | A manifest accounts for each source match, revision and rejection. Replay of unchanged input leaves published keys, counts and totals unchanged. A correction replaces the affected totals once. |
| B2 | A scout can compare players fairly | The first report reconciles against accepted Silver rows and a manual check of licensed score evidence. Display sample size, the observation window and unresolved coverage. Separate formats and competitions. |
| B3 | A match analyst can investigate performance | Drill from team, venue or batter–bowler summaries to innings and ordered events. Test extras, shortened games, no results, Super Overs and multiple innings with genuine examples before claiming support. |
| B4 | A recruiter can identify similar and emerging players | Show the comparison group, features, weights, minimum sample and missing-data policy. Explain a player's nearest alternatives and sensitivity to the chosen period. |
| B5 | A decision maker can assess model quality | Show prediction time, training window, chronological validation and held-out test results against a simple baseline. Withhold unsupported predictions. |
| B6 | A recruitment lead can compare feasible squads | Use documented competition rules, prices, currency, budget, retained players, role bounds, eligibility and overseas limits. Independently recalculate feasibility and cost. Show alternatives, remaining funds, projected contribution and a feasible baseline, or explain infeasibility. |
| B7 | A spectator can distinguish a replay from a current score | Label mode, source, last update and staleness in the payload, API and screen. A restart or duplicate does not double count. A correction updates the displayed state. |
| B8 | An operator can detect faults | Show the last successful run, failures, rejection reasons, throughput, freshness and resource use. Verify resumption after an interrupted load. |
| B9 | An analyst can explore historical cricket offline on Ubuntu | Open Apache Superset through the [local site](architecture.md#unified-local-website), filter competition, season, player, team and venue, and reconcile MySQL row counts and totals within documented rounding. Show release time and attribution. Deny unauthorised queries. |
| B10 | A scout can identify players across views | Use the verified primary photo on profiles, comparisons, scouting, squad selection, auction intelligence, similar-player and replacement recommendations. Test namesakes and missing photos. |
| B11 | An analyst can recognise the correct ground | Support profiles, match dashboards, comparisons, stadium intelligence, historical statistics and maps. Test renamed venues, multiple views, credits and missing images. |

## Photograph coverage

Measure [expanded coverage](phase3d1_acceptance.md) by distinct roster ID. Count file outcomes and temporary search failures separately. The [approved player standard](phase3d_acceptance.md) requires individual professional portraits, cricket jerseys, clear faces and upper bodies, source renditions of at least 600 × 800 pixels and a 3:4 display. Reject action, casual, group and blurred photos. Prefer clean studio or media-day backgrounds. Quality, verified identity and reuse rights take priority over coverage.

For each release report players and venues separately. Count distinct stable IDs in the accepted records, including entities never searched. Exclude officials who did not play. Count an entity once if it has at least one verified, authorised and displayable photo with the required credit. Multiple views and thumbnails never increase the entity count. Report unresolved identities separately.

- **Without a photo** = total unique entities minus covered entities. **Coverage percentage** = 100 × covered / total. Report unavailable for an empty denominator. Break out gaps by competition, category and era where known.
- Report distinct restricted source files, failed downloads after retries and duplicate files detected per run. Measure total image storage in bytes across retained files and thumbnails, counting each physical file once. Never count placeholders as photos.
- Keep all views functional with a neutral placeholder and accessible text. Missing rights, broken paths or uncertain identities must never cause a fallback to another entity's photograph.

## Delivery boundaries

- **Interview acceptance.** Demonstrate the full historical workflow and clearly labelled replay on native Ubuntu with external connectivity off after local preparation. Test unified navigation, protected routes, offline assets, restart and resource limits. Genuine live data and external updates may require internet access. Windows, CSV handoff and cloud hosting are outside the acceptance criteria. Local deployment suffices.

- **Phase 3A.** Demonstrate offline planning, controlled HTTPS transfer, safe ZIP handling, verifiable provenance, repeatability and recovery using synthetic tests. Real downloads and coverage claims require a separately approved [Phase 3B pilot](phase3_readiness.md).
- **Readable evidence.** In [Bronze](../README.md#browse-bronze-offline), open each pilot match directly in a file manager by teams, date and provider ID and each Register by a plain name. Verify original bytes and locate the matching source, rights and revision without another download.
- **Historical coverage.** Reconcile [calendar-year history](phase3c2_acceptance.md) by provider match and version across every archive membership. Require verified evidence before crediting a player in a disputed roster. Separate unsupported, conflicting and warning records. Never count a directory listing as the current match population.
- **First release path, phases 3–6.** Use the [verified WPL acquisition](phase3b_acceptance.md), immutable raw files, validated matches and deliveries, then player and team totals in MySQL. Expand to men's and women's international, domestic and franchise cricket by source availability. Measure Tests, ODI, T20, other formats and coverage gaps separately. T10 coverage is unverified.
- **Analysis and application.** Plan Global Cricket Overview, Player Intelligence, Team Intelligence, Global Talent Scouting, Venue Intelligence and Player Matchup Analysis. Offer format, competition, season, country, team, player, venue, gender and date filters where supported. Unknown values remain visible. Provide responsive layouts and empty states.
- **Data-dependent modules.** Live Match Center requires replay or authorized events. Auction Intelligence and Squad Optimizer require licensed player prices, rule versions and eligibility. ML Intelligence Lab requires genuine evaluation. Data Operations Center requires measured pipeline events.
- **Limits.** Rankings, transfers, weather, profiles and photos require individual source review. An auction price is an observed transaction, distinct from a salary, retention fee, reserve price or estimate. Missing or unsold players have no known sale price. Do not claim financial savings, full global coverage or uninterrupted live service.

## Analytical plan

| Question | Method | Check against |
| --- | --- | --- |
| Next appearance runs or wickets | Separate random forest regressors for batting and bowling by format | Prior rolling mean, MAE and RMSE, R² when meaningful |
| Auction price, if enough distinct auctions exist | Gradient boosting regression on pre-auction features | Prior auctions' role median, MAE and RMSE in the original currency, report sold-player selection bias |
| In-play win probability | Logistic regression on delivery states with score, wickets, legal balls remaining and then-known target. Evaluate at fixed checkpoints | Historical format and phase win rate, Brier score, log loss and calibration. Add ROC-AUC and threshold metrics where defined |
| Final innings score | Random forest regression at a specified legal-ball cutoff | Run-rate projection under the known innings limit, MAE and RMSE by phase |
| Similar players | K-means on scaled, role-specific features | Silhouette, stability across periods and cricket relevance |
| Replacement candidates | Cosine similarity within eligible peers using role and format | Review neighbours against a role-only shortlist and test sensitivity to weights |
| Emerging talent | Transparent statistical ranking with sample-size controls | Simple rate ranking under the same eligibility criteria and subsequent performance |
| Budget allocation | OR-Tools CP-SAT with integer costs and a documented contribution objective | Compare with a greedy feasible squad under identical constraints and report solver status |

For each model, version its business question, target, eligibility, sources, missingness policy, features and fitted preprocessing. Use recent form, experience, opposition and venue only as known at the cutoff. Check overlap by player, match and season, including held-out player tests for claims about newcomers. Explain influential features, uncertainty, selection bias and excluded cases. Keep an entire match in one chronological split. Fit preprocessing on training data only. Use later validation dates for choices and reserve the last period for a single evaluation. Historical in-play states must exclude final outcomes, later target revisions and post-match statistics. Save seeds, input versions, feature definitions and model artifacts locally.

Emerging talent uses an explainable statistical ranking. Publish the minimum observations, weights, comparison group, recent trend, consistency, role effectiveness, competition level and verified age if used. For CP-SAT, set dated bounds on batters, bowlers, all-rounders, keepers and squad size. Check team balance, availability, retained players and overseas status against that edition's rules. Recalculate feasible cost with integer minor units. When sale data is insufficient, offer role-matched comparisons and leave prices and real budget recommendations unavailable.

## How success will be measured

Report these per source, competition, format and time window where possible. No production values have been measured.

| Measure | Definition |
| --- | --- |
| Coverage | Distinct accepted match, player and competition IDs and delivery keys, with dates and gaps. Count people in playing roles separately from officials. |
| Completeness and accuracy | Populated required values / expected required values. For accuracy, independently verified values in agreement / values checked, with the reference, sample size and selection method. Self-consistency alone does not measure accuracy. |
| Duplicates and quality | Repeated input keys beyond the first / input rows at that grain, plus rejected records by reason and unresolved identities. Report revisions separately. |
| Reliability and speed | Successful runs / attempted runs, wall time, accepted deliveries per elapsed second, peak resident memory, CPU time and incremental disk use. Record native host resources, concurrent processes and workload. |
| Timeliness | Time since latest source update, provider lag when observable, ingestion-to-publication delay and API response percentiles. Separate replay timing from provider latency. |
| Recruitment utility | Held-out model error versus baseline, constraint violations, cost, budget remaining, role mix and projected contribution versus a feasible baseline. |

Report an undefined rate as unavailable when its denominator is zero. See the [dictionary](data_dictionary.md) for counting rules and [roadmap](project_progress.md) for delivery order.
