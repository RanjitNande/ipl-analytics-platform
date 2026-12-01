# Bronze Layer Data Audit Report

## 1. Source, Attribution & License
- **Primary Repository:** https://github.com/SahilGogna/IPL-Hackathon
- **Upstream Cricket Data Source:** Cricsheet.org (IPL ball-by-ball records)
- **License:** This data is derived from Cricsheet.org match data, covered by the Open Data Commons Attribution License (ODC-BY 1.0) (https://cricsheet.org/licensing/). Public use requires attribution; redistribution must carry this license notice. No separate `LICENSE` file exists in the `IPL-Hackathon` GitHub repo itself, but the underlying ODC-BY terms still apply since that is the original data's license.
- **Documentation Discrepancy:** `DATA.md` in the source repository describes a different column schema (`batter`, `runs_batter`, `wicket_kind`, `valid_ball`) that does **not** match the actual CSV headers inside `archive.zip`. All ETL rules in this project are based strictly on verified CSV inspection.

## 2. Canonical Bronze Files (Immutable)
`archive.zip` contained 5 CSV files. Three redundant 2008–2023 files (`IPL_ball_by_ball_updated.csv`, `deliveries_updated_mens_ipl.csv`, `matches_updated_mens_ipl.csv`) were relocated untouched to `data/bronze/unused_duplicates/`.

| File | Size | Rows | Columns | Exact Duplicates | Unique `matchId` | Date Range |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `matches_updated_ipl_upto_2025.csv` | 0.28 MB | 1,169 | 28 | 0 | 1,169 | 2008-04-18 to 2025-06-03 |
| `deliveries_updated_ipl_upto_2025.csv` | 29.69 MB | 278,205 | 20 | 3 | 1,169 | 2008-04-18 to 2025-06-03 |

- **Cross-File Foreign-Key Integrity (`matchId`):** **PASS** — 1,169 matched IDs, 0 orphans in either file.
- **Extras Component Reconciliation:** **PASS** — 0 mismatches across all 278,205 rows (`extras == isWide + isNoBall + Byes + LegByes + Penalty`, treating nulls as 0).
- **Season Coverage:** 18 IPL seasons (`2007/08` through `2025`).

## 3. Verified Data Quality Findings & Locked Silver Rules

### 3.1 Season-to-Year Mapping & 2021 Split Schedule
- Verified via match date-range cross-check: map `2007/08` -> `2008`, `2009/10` -> `2010`, `2020/21` -> `2020` into integer `season_year` (`2008–2025`).
- **2021 Schedule Note:** The 2021 IPL season has an intentional mid-season date gap (Phase 1: `2021-04-09` to `2021-05-02`; resumed in UAE: `2021-09-19` to `2021-10-15`) due to COVID-19 suspension. This gap is real schedule history, not missing data.

### 3.2 Franchise Standardization (19 Raw Strings -> 15 Canonical Franchises)
| Raw Team Name | Canonical Team Name |
| :--- | :--- |
| `Delhi Daredevils` | `Delhi Capitals` |
| `Kings XI Punjab` | `Punjab Kings` |
| `Royal Challengers Bangalore` | `Royal Challengers Bengaluru` |
| `Rising Pune Supergiants` | `Rising Pune Supergiant` |

*(Distinct historical franchises kept separate: `Deccan Chargers` vs `Sunrisers Hyderabad`, `Gujarat Lions` vs `Gujarat Titans`, `Pune Warriors` vs `Rising Pune Supergiant`.)*

### 3.3 Complete Venue Standardization (59 Raw Strings -> 36 Canonical Stadiums)
39 raw variant/renamed venue strings consolidate into 16 canonical stadiums; 20 venues remain unchanged 1-to-1 (`16 + 20 = 36` canonical venues).

**Consolidated Venues (39 -> 16):**
| Canonical Venue Name | Raw Variant Strings Merged | Count |
| :--- | :--- | ---: |
| `Arun Jaitley Stadium, Delhi` | `Arun Jaitley Stadium`, `Arun Jaitley Stadium, Delhi`, `Feroz Shah Kotla` | 3 |
| `Brabourne Stadium, Mumbai` | `Brabourne Stadium`, `Brabourne Stadium, Mumbai` | 2 |
| `Dr DY Patil Sports Academy, Mumbai` | `Dr DY Patil Sports Academy`, `Dr DY Patil Sports Academy, Mumbai` | 2 |
| `Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam` | `Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium`, `Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam` | 2 |
| `Eden Gardens, Kolkata` | `Eden Gardens`, `Eden Gardens, Kolkata` | 2 |
| `Himachal Pradesh Cricket Association Stadium, Dharamsala` | `Himachal Pradesh Cricket Association Stadium`, `Himachal Pradesh Cricket Association Stadium, Dharamsala` | 2 |
| `M Chinnaswamy Stadium, Bengaluru` | `M Chinnaswamy Stadium`, `M Chinnaswamy Stadium, Bengaluru`, `M.Chinnaswamy Stadium` | 3 |
| `MA Chidambaram Stadium, Chepauk, Chennai` | `MA Chidambaram Stadium`, `MA Chidambaram Stadium, Chepauk`, `MA Chidambaram Stadium, Chepauk, Chennai` | 3 |
| `Maharaja Yadavindra Singh International Cricket Stadium, Mullanpur` | `Maharaja Yadavindra Singh International Cricket Stadium, Mullanpur`, `Maharaja Yadavindra Singh International Cricket Stadium, New Chandigarh` | 2 |
| `Maharashtra Cricket Association Stadium, Pune` | `Maharashtra Cricket Association Stadium`, `Maharashtra Cricket Association Stadium, Pune`, `Subrata Roy Sahara Stadium` | 3 |
| `Narendra Modi Stadium, Ahmedabad` | `Narendra Modi Stadium, Ahmedabad`, `Sardar Patel Stadium, Motera` | 2 |
| `Punjab Cricket Association IS Bindra Stadium, Mohali` | `Punjab Cricket Association IS Bindra Stadium`, `Punjab Cricket Association IS Bindra Stadium, Mohali`, `Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh`, `Punjab Cricket Association Stadium, Mohali` | 4 |
| `Rajiv Gandhi International Stadium, Uppal, Hyderabad` | `Rajiv Gandhi International Stadium`, `Rajiv Gandhi International Stadium, Uppal`, `Rajiv Gandhi International Stadium, Uppal, Hyderabad` | 3 |
| `Sawai Mansingh Stadium, Jaipur` | `Sawai Mansingh Stadium`, `Sawai Mansingh Stadium, Jaipur` | 2 |
| `Zayed Cricket Stadium, Abu Dhabi` | `Sheikh Zayed Stadium`, `Zayed Cricket Stadium, Abu Dhabi` | 2 |
| `Wankhede Stadium, Mumbai` | `Wankhede Stadium`, `Wankhede Stadium, Mumbai` | 2 |

**Unchanged Single-Variant Venues (20 -> 20):**
`Barabati Stadium`, `Barsapara Cricket Stadium, Guwahati`, `Bharat Ratna Shri Atal Bihari Vajpayee Ekana Cricket Stadium, Lucknow`, `Buffalo Park`, `De Beers Diamond Oval`, `Dubai International Cricket Stadium`, `Green Park`, `Holkar Cricket Stadium`, `JSCA International Stadium Complex`, `Kingsmead`, `Nehru Stadium`, `New Wanderers Stadium`, `Newlands`, `OUTsurance Oval`, `Saurashtra Cricket Association Stadium`, `Shaheed Veer Narayan Singh International Stadium`, `Sharjah Cricket Stadium`, `St George's Park`, `SuperSport Park`, `Vidarbha Cricket Association Stadium, Jamtha`.

### 3.4 Cricket Indicators, Wickets, Super Overs & Duplicates
- **Over Indexing & Phases:** `over` is 0-indexed (`0–19`). Derive `over_number = over + 1` (`1–20`), with `Powerplay` (1–6), `Middle` (7–15), and `Death` (16–20).
- **Extras & Indicators:** `isWide`, `isNoBall`, `Byes`, `LegByes`, `Penalty` store run counts (null -> `0`).
  - `total_runs = batsman_runs + extras`
  - `is_legal_ball = 1` if `wide_runs == 0 and noball_runs == 0` else `0`
  - `is_batter_ball = 1` if `wide_runs == 0` else `0`
  - `bowler_runs_conceded = batsman_runs + wide_runs + noball_runs`
- **Wickets:** `is_wicket = 1` when `dismissal_kind` is not null (13,823 total). `is_bowler_wicket = 1` for `caught`, `bowled`, `lbw`, `caught and bowled`, `stumped`, `hit wicket` (12,645 total); excludes `run out`, `retired hurt`, `retired out`, `obstructing the field`.
- **Super Overs:** `inning` 3–6 holds 171 deliveries. Flag `is_super_over = 1` when `inning > 2` and filter out for standard career/innings analytics unless explicitly requested.
- **Exact Duplicates:** Drop the 3 confirmed exact duplicate delivery rows (`matchId` 419152, 1359536, 1426287; expected Silver delta: -3 rows, -2 runs), verified explicitly in Silver reconciliation.
- **Match Outcomes & D/L:** 1,146 normal results, 15 ties (Super Over winner in `eliminator`), 8 `no result`, 19 `D/L` matches. Derive `effective_winner = coalesce(winner, eliminator)`, `is_tie`, `is_no_result`, `is_dls`.
