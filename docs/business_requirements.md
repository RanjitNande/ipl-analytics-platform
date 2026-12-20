# Business requirements

**Owner:** Ranjit Nande · **Budget:** ₹0 incremental · **Review:** 20 December 2026

## Who makes which decision?

A scout needs a shortlist of comparable players. A recruitment lead needs to understand the performance, price and role trade-offs within a fixed budget. A match analyst needs to explain how context changed a result. Each should see the sample size, source coverage and date of the evidence.

The first question is practical. **Which batters scored most for each team and season in one covered competition, and which matches contributed those runs?** The first deliverable is a reproducible SQL report, with the player's stable ID, display name, format, competition, season, gender, team, matches played, innings batted and runs. A user must be able to check a figure against an innings and its deliveries. A total alone is insufficient evidence for a recruitment decision.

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
| B9 | A business user on Windows can refresh a report | After a Windows reboot, a [verified aggregate snapshot](architecture.md#windows-power-bi-handoff) refreshes in Power BI Desktop. Its as-of date, attribution, row counts and totals agree with the saved MySQL controls within documented rounding. No warehouse credentials or raw restricted data are embedded. |

## Delivery boundaries

- **First release path, phases 3–6.** Use the proposed WPL pilot, immutable raw files, validated matches and deliveries, then player and team totals in MySQL. Expand to men's and women's international, domestic and franchise cricket by source availability. Measure Tests, ODI, T20, other formats and coverage gaps separately. T10 coverage is unverified.
- **Analysis and application.** Plan Global Cricket Overview, Player Intelligence, Team Intelligence, Global Talent Scouting, Venue Intelligence and Player Matchup Analysis. Offer format, competition, season, country, team, player, venue, gender and date filters where supported. Unknown values remain visible. Provide responsive layouts and empty states.
- **Data-dependent modules.** Live Match Center requires replay or authorized events. Auction Intelligence and Squad Optimizer require licensed player prices, rule versions and eligibility. ML Intelligence Lab requires genuine evaluation. Data Operations Center requires measured pipeline events.
- **Limits.** Rankings, transfers, weather, profiles and photos require individual source review. An auction price is an observed transaction, distinct from a salary, retention fee, reserve price or estimate. Missing or unsold players have no known sale price. Do not claim financial savings, full global coverage or uninterrupted live service.

## Analytical plan

| Question | Method | Check against |
| --- | --- | --- |
| Next appearance runs or wickets | Separate random forest regressors for batting and bowling by format | Prior rolling mean, MAE and RMSE, R² when meaningful |
| Auction price, if enough distinct auctions exist | Gradient boosting regression on pre-auction features | Prior auctions' role median, MAE and RMSE in the original currency, report sold-player selection bias |
| In-play win probability | Logistic regression trained on historical states at fixed points in a match | Historical format and phase win rate, Brier score, log loss and calibration. Add ROC-AUC and threshold metrics where defined |
| Final innings score | Random forest regression at a specified legal-ball cutoff | Run-rate projection under the known innings limit, MAE and RMSE by phase |
| Similar players and replacements | K-means on scaled role features, then cosine similarity for neighbours | Silhouette and stability across periods, review against a role-only shortlist |
| Emerging talent | Transparent statistical ranking with sample-size controls | Simple rate ranking under the same eligibility criteria and subsequent performance |
| Budget allocation | OR-Tools CP-SAT with integer costs and a documented contribution objective | Compare with a greedy feasible squad under identical constraints and report solver status |

Keep an entire match in one chronological split. Fit preprocessing on training data only. Use later validation dates for choices and reserve the last period for a single evaluation. Historical in-play states must exclude final outcomes, later target revisions and post-match statistics. Save seeds, input versions, feature definitions and model artifacts locally.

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
