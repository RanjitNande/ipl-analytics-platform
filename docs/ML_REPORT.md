# Machine Learning Methodology & Evaluation Report

## 1. Chronological Split & Leakage Prevention
- **Train:** `2008–2022` (15 seasons) | **Validation:** `2023` (model selection) | **Test:** `2024–2025` (untouched final evaluation).
- Every rolling and cumulative feature is computed strictly from matches **prior** to the target match using Silver Parquet.
- All imputers, scalers, and dense `OneHotEncoder(sparse_output=False)` transformers live inside `sklearn.pipeline.Pipeline` and fit strictly on Train.
- Deployment inference uses `models/latest_feature_state.joblib` (zero Silver Parquet dependency on Streamlit Cloud, zero train-serve skew).

## 2. Task A — Match Winner Prediction (Pre-Toss vs Post-Toss)
| Scenario | Model | Val 2023 Acc | Val AUC | Val LogLoss | Test 24–25 Acc | Test AUC | Test LogLoss |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pre-Toss | Baseline_Prior | 0.5479 | 0.5000 | 0.6918 | 0.4859 | 0.5000 | 0.6937 |
| Pre-Toss | **LogisticRegression** (selected) | 0.6438 | 0.6576 | 0.6387 | 0.4789 | 0.4352 | 0.7581 |
| Pre-Toss | RandomForest | 0.5342 | 0.5697 | 0.6913 | 0.5070 | 0.4854 | 0.7037 |
| Pre-Toss | HistGradientBoosting | 0.4658 | 0.4106 | 0.8033 | 0.4648 | 0.4852 | 0.7380 |
| Post-Toss | Baseline_Prior | 0.5479 | 0.5000 | 0.6918 | 0.4859 | 0.5000 | 0.6937 |
| Post-Toss | **LogisticRegression** (selected) | 0.6438 | 0.6439 | 0.6454 | 0.4507 | 0.4556 | 0.7480 |
| Post-Toss | RandomForest | 0.5068 | 0.5205 | 0.7043 | 0.5000 | 0.5188 | 0.6959 |
| Post-Toss | HistGradientBoosting | 0.4384 | 0.4417 | 0.7862 | 0.5141 | 0.5029 | 0.7309 |

## 3. Task B — First Innings Score Prediction (Stage-Wise Evaluation)
| Stage | Model | Val 2023 MAE | Val RMSE | Val R² | Test 24–25 MAE | Test RMSE | Test R² |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| stage_0 | Baseline_PriorVenueAvg | 28.86 | 34.66 | -0.3100 | 34.79 | 43.82 | -0.4026 |
| stage_0 | **Ridge** (selected) | 28.99 | 34.72 | -0.3139 | 35.26 | 44.96 | -0.4764 |
| stage_0 | RandomForest | 29.42 | 35.49 | -0.3733 | 38.27 | 47.69 | -0.6614 |
| stage_0 | HistGradientBoosting | 29.80 | 36.69 | -0.4678 | 39.90 | 49.24 | -0.7708 |
| stage_6 | Baseline_CurrentRRx20 | 24.36 | 30.99 | -0.0471 | 29.92 | 37.76 | -0.0415 |
| stage_6 | **Ridge** (selected) | 20.39 | 25.66 | 0.2819 | 25.11 | 31.19 | 0.2895 |
| stage_6 | RandomForest | 21.53 | 26.65 | 0.2258 | 27.04 | 33.60 | 0.1754 |
| stage_6 | HistGradientBoosting | 21.45 | 26.82 | 0.2160 | 28.47 | 35.09 | 0.1008 |
| stage_10 | Baseline_CurrentRRx20 | 19.21 | 24.79 | 0.3299 | 21.86 | 26.97 | 0.4688 |
| stage_10 | **Ridge** (selected) | 18.01 | 22.94 | 0.4264 | 19.26 | 24.25 | 0.5706 |
| stage_10 | RandomForest | 18.16 | 21.87 | 0.4784 | 20.16 | 26.17 | 0.4996 |
| stage_10 | HistGradientBoosting | 18.76 | 22.93 | 0.4266 | 22.03 | 28.22 | 0.4182 |
| stage_15 | Baseline_CurrentRRx20 | 14.16 | 17.55 | 0.6644 | 14.56 | 18.30 | 0.7461 |
| stage_15 | Ridge | 10.71 | 14.29 | 0.7774 | 11.37 | 14.91 | 0.8315 |
| stage_15 | RandomForest | 10.75 | 14.11 | 0.7828 | 12.70 | 17.70 | 0.7625 |
| stage_15 | **HistGradientBoosting** (selected) | 10.68 | 14.24 | 0.7789 | 12.33 | 17.87 | 0.7579 |

## 4. Task C — Player vs Team Runs Prediction (Batter vs Opponent Team)
| Model | Val 2023 MAE | Val RMSE | Val R² | Test 24–25 MAE | Test RMSE | Test R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline_PriorCareerAvg | 17.92 | 22.27 | 0.0646 | 17.98 | 22.28 | 0.0524 |
| Ridge | 16.15 | 21.67 | 0.1147 | 16.12 | 21.73 | 0.0990 |
| **RandomForest** (selected) | 16.10 | 21.68 | 0.1134 | 16.08 | 21.55 | 0.1137 |
| HistGradientBoosting | 16.16 | 21.68 | 0.1136 | 16.17 | 21.64 | 0.1064 |

## 5. Honest Out-of-Time Findings & Limitations
- **Task A (Match Winner):** Selected `LogisticRegression` (Pre-Toss) and `LogisticRegression` (Post-Toss) strictly on Val 2023 (Val AUC `0.6576` / `0.6439`), but both underperformed `Baseline_Prior` on untouched Test 2024–2025 (Test Acc `47.9%` / `45.1%`, Test AUC `0.4352` / `0.4556`). This reflects real post-auction squad turnover, the Impact Player rule shift, missing playing-XI/injury data, and inherent T20 randomness.
- **Task B (First Innings Score — Concept Drift vs Live Adaptation):** Stage 0 (Pre-Match) recorded Test R² `-0.4764` (MAE `35.26`) on 2024–2025 because IPL 1st-innings averages jumped from ~160 (2008–2022) to ~190 (2024–2025 Impact Player era). In contrast, live checkpoints (Stages 6, 10, 15) strongly beat the Current-RR baseline—reaching Test R² `0.7579` (MAE `12.33` vs baseline MAE `14.56`) at Over 15.
- **Task C (Player vs Team Runs):** `RandomForest` consistently beat `Baseline_PriorCareerAvg` on both Val and Test (Test MAE `16.08` vs baseline `17.98`). Because single-innings T20 batter scores still carry high natural variance, inference always displays an expected range (`prediction ± Test MAE`) alongside historical sample size.

## 6. Deployment Artifact Sizes (`models/`)
- `match_winner_pre_toss.joblib`: `0.004 MB`
- `match_winner_post_toss.joblib`: `0.004 MB`
- `first_innings_score.joblib`: `0.060 MB`
- `player_vs_team_runs.joblib`: `0.392 MB`
- `latest_feature_state.joblib`: `0.081 MB`
- **Total serialized ML artifacts:** `0.541 MB`
