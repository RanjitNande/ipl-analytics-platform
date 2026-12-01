# Performance & Deployment Footprint Report

Measured against the full 2008–2025 IPL dataset (`1,169` matches, `278,202` deliveries, `13` SQLite indexes, `5` offline `.joblib` ML artifacts).

## 1. Key Performance Summary
- **Peak Python RSS Memory:** `193.65 MB` (Streamlit Community Cloud free-tier cap: `1,024 MB` — comfortable headroom).
- **Total Deployed Asset & Data Footprint (GitHub / Cloud):** `17.56 MB` (`ipl_serving.db.gz` + `models/` + WebP `assets/`).
- **Runtime Architecture:** Zero PySpark and zero ML training at runtime; `@st.cache_data` on queries/dropdowns/images + `@st.cache_resource` on `.joblib` models.

## 2. SQLite Analytics Latency (Target: < 1,000 ms)
| Query | First Run (ms) | Warm Avg (ms) |
| :--- | ---: | ---: |
| Overview KPIs (Gold) | 3.32 | 2.01 |
| Team Stats (15 rows) | 0.71 | 0.62 |
| Season Champions (18 seasons) | 5.60 | 2.66 |
| Death-Over Bowlers (Gold) | 1.25 | 0.80 |
| Head-to-Head MI vs CSK (Gold) | 0.55 | 0.51 |
| Venue Detail Bundle (Wankhede) | 34.03 | 35.79 |
| Batter vs Team (V Kohli vs CSK) | 4.97 | 4.45 |
| Bowler vs Team (JJ Bumrah vs CSK) | 2.07 | 2.12 |
| Bowler vs Batter (Bumrah vs Kohli) | 6.90 | 6.47 |
| Ball-by-Ball Page 1 (50 rows) | 6.49 | 3.88 |

## 3. ML Inference & Baseline Latency (Target: < 1,000 ms)
| Predictor | First Run (ms) | Warm Avg (ms) |
| :--- | ---: | ---: |
| Match Winner (Pre-Toss, Symmetric) | 728.54 | 3.29 |
| Match Winner (Post-Toss, Symmetric) | 5.86 | 3.50 |
| 1st Innings Score (Stage 0) | 43.50 | 3.60 |
| 1st Innings Score (Stage 15) | 154.39 | 7.12 |
| Batter vs Team Runs (V Kohli vs CSK) | 83.89 | 37.26 |
| Bowler vs Team Baseline (Bumrah vs CSK) | 3.99 | 2.56 |
| Bowler vs Batter Baseline (Bumrah vs Kohli) | 8.30 | 7.60 |

## 4. Ask IPL End-to-End Latency (Target: < 1,000 ms)
| Query | First Run (ms) | Warm Avg (ms) |
| :--- | ---: | ---: |
| Ask IPL: 2011 ka winner | 21.31 | 19.13 |
| Ask IPL: Bumrah vs Kohli | 22.85 | 23.68 |
| Ask IPL: Most sixes in IPL | 19.43 | 19.14 |
| Ask IPL: Kohli CSK Hinglish ML | 49.30 | 53.88 |
| Ask IPL: MI vs CSK winner prediction | 20.30 | 25.61 |

## 5. Artifact & Media Sizes
| Path | Size (MB) |
| :--- | ---: |
| `data/gold/ipl_serving.db (local only)` | 80.39 |
| `data/gold/ipl_serving.db.gz (deployed)` | 12.41 |
| `models/ (5 .joblib + metrics.json)` | 0.55 |
| `assets/players/ (572 WebP)` | 4.16 |
| `assets/teams/ (WebP logos)` | 0.29 |
| `assets/venues/ (WebP stadiums)` | 0.15 |
| **Total Deployed Payload (excl. local `.db`)** | **17.56** |
