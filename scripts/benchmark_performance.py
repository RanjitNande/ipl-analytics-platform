"""
Phase 7: Real-Dataset Performance & Memory Benchmark Suite
Measures actual cold/warm latencies across SQLite Gold marts, indexed drill-downs,
Ask IPL English/Hinglish/ML queries, offline ML inference, artifact sizes, and
peak Python RSS memory (vs Streamlit Community Cloud's 1,024 MB cap).
Writes honest measured numbers to docs/PERFORMANCE_REPORT.md.
"""

from pathlib import Path
import resource
import sys
import time
from typing import Callable, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.analytics import queries as q
from src.ask_ipl.router import answer_question
from src.ml.predict import (
    predict_first_innings_score,
    predict_match_winner,
    predict_player_vs_team_runs,
    project_bowler_vs_batter,
    project_bowler_vs_team,
)

REPORT_PATH = PROJECT_ROOT / "docs/PERFORMANCE_REPORT.md"


def time_call(fn: Callable) -> Tuple[float, float]:
    """Return (first_run_ms, warm_avg_ms_over_5_runs)."""
    t0 = time.perf_counter()
    fn()
    first_ms = (time.perf_counter() - t0) * 1000.0

    warm_times = []
    for _ in range(5):
        t1 = time.perf_counter()
        fn()
        warm_times.append((time.perf_counter() - t1) * 1000.0)
    return round(first_ms, 2), round(sum(warm_times) / len(warm_times), 2)


def folder_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    if path.is_file():
        return round(path.stat().st_size / (1024 * 1024), 2)
    total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
    return round(total / (1024 * 1024), 2)


def main() -> None:
    sql_benchmarks = [
        ("Overview KPIs (Gold)", q.get_overview_kpis),
        ("Team Stats (15 rows)", q.get_team_stats),
        ("Season Champions (18 seasons)", q.get_season_champions),
        ("Death-Over Bowlers (Gold)", lambda: q.get_phase_bowling_leaderboard("Death", 300, 15)),
        ("Head-to-Head MI vs CSK (Gold)", lambda: q.get_head_to_head("Mumbai Indians", "Chennai Super Kings")),
        ("Venue Detail Bundle (Wankhede)", lambda: q.get_venue_detail_bundle("Wankhede Stadium, Mumbai")),
        ("Batter vs Team (V Kohli vs CSK)", lambda: q.get_player_batting_vs_team("V Kohli", "Chennai Super Kings")),
        ("Bowler vs Team (JJ Bumrah vs CSK)", lambda: q.get_player_bowling_vs_team("JJ Bumrah", "Chennai Super Kings")),
        ("Bowler vs Batter (Bumrah vs Kohli)", lambda: q.get_bowler_vs_batter("JJ Bumrah", "V Kohli")),
        ("Ball-by-Ball Page 1 (50 rows)", lambda: q.get_ball_by_ball_page(season_year=2025, match_phase="Death", page=1, page_size=50)),
    ]

    ml_benchmarks = [
        ("Match Winner (Pre-Toss, Symmetric)", lambda: predict_match_winner("Mumbai Indians", "Chennai Super Kings", "Wankhede Stadium, Mumbai")),
        ("Match Winner (Post-Toss, Symmetric)", lambda: predict_match_winner("Mumbai Indians", "Chennai Super Kings", "Wankhede Stadium, Mumbai", "Mumbai Indians", "field")),
        ("1st Innings Score (Stage 0)", lambda: predict_first_innings_score("Royal Challengers Bengaluru", "Mumbai Indians", "M Chinnaswamy Stadium, Bengaluru", stage=0)),
        ("1st Innings Score (Stage 15)", lambda: predict_first_innings_score("Royal Challengers Bengaluru", "Mumbai Indians", "M Chinnaswamy Stadium, Bengaluru", stage=15, runs_so_far=142, wickets_lost=3, boundaries_so_far=16, recent_runs=48, recent_wickets=1)),
        ("Batter vs Team Runs (V Kohli vs CSK)", lambda: predict_player_vs_team_runs("V Kohli", "Chennai Super Kings")),
        ("Bowler vs Team Baseline (Bumrah vs CSK)", lambda: project_bowler_vs_team("JJ Bumrah", "Chennai Super Kings")),
        ("Bowler vs Batter Baseline (Bumrah vs Kohli)", lambda: project_bowler_vs_batter("JJ Bumrah", "V Kohli")),
    ]

    ask_benchmarks = [
        ("Ask IPL: 2011 ka winner", lambda: answer_question("2011 ka winner")),
        ("Ask IPL: Bumrah vs Kohli", lambda: answer_question("Bumrah vs Kohli")),
        ("Ask IPL: Most sixes in IPL", lambda: answer_question("Most sixes in IPL")),
        ("Ask IPL: Kohli CSK Hinglish ML", lambda: answer_question("Virat Kohli CSK ke against kitne runs bana sakta hai?")),
        ("Ask IPL: MI vs CSK winner prediction", lambda: answer_question("MI vs CSK winner prediction")),
    ]

    sql_res = [(lbl, *time_call(fn)) for lbl, fn in sql_benchmarks]
    ml_res = [(lbl, *time_call(fn)) for lbl, fn in ml_benchmarks]
    ask_res = [(lbl, *time_call(fn)) for lbl, fn in ask_benchmarks]

    # Peak RSS memory on Linux is reported in KB by getrusage
    peak_ram_mb = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2)

    sizes = {
        "data/gold/ipl_serving.db (local only)": folder_size_mb(PROJECT_ROOT / "data/gold/ipl_serving.db"),
        "data/gold/ipl_serving.db.gz (deployed)": folder_size_mb(PROJECT_ROOT / "data/gold/ipl_serving.db.gz"),
        "models/ (5 .joblib + metrics.json)": folder_size_mb(PROJECT_ROOT / "models"),
        "assets/players/ (572 WebP)": folder_size_mb(PROJECT_ROOT / "assets/players"),
        "assets/teams/ (WebP logos)": folder_size_mb(PROJECT_ROOT / "assets/teams"),
        "assets/venues/ (WebP stadiums)": folder_size_mb(PROJECT_ROOT / "assets/venues"),
    }
    deploy_total = round(
        sizes["data/gold/ipl_serving.db.gz (deployed)"]
        + sizes["models/ (5 .joblib + metrics.json)"]
        + sizes["assets/players/ (572 WebP)"]
        + sizes["assets/teams/ (WebP logos)"]
        + sizes["assets/venues/ (WebP stadiums)"],
        2,
    )

    lines = [
        "# Performance & Deployment Footprint Report",
        "",
        "Measured against the full 2008–2025 IPL dataset (`1,169` matches, `278,202` deliveries, `13` SQLite indexes, `5` offline `.joblib` ML artifacts).",
        "",
        "## 1. Key Performance Summary",
        f"- **Peak Python RSS Memory:** `{peak_ram_mb:.2f} MB` (Streamlit Community Cloud free-tier cap: `1,024 MB` — comfortable headroom).",
        f"- **Total Deployed Asset & Data Footprint (GitHub / Cloud):** `{deploy_total:.2f} MB` (`ipl_serving.db.gz` + `models/` + WebP `assets/`).",
        "- **Runtime Architecture:** Zero PySpark and zero ML training at runtime; `@st.cache_data` on queries/dropdowns/images + `@st.cache_resource` on `.joblib` models.",
        "",
        "## 2. SQLite Analytics Latency (Target: < 1,000 ms)",
        "| Query | First Run (ms) | Warm Avg (ms) |",
        "| :--- | ---: | ---: |",
    ]
    for lbl, first_ms, warm_ms in sql_res:
        lines.append(f"| {lbl} | {first_ms:.2f} | {warm_ms:.2f} |")

    lines.extend([
        "",
        "## 3. ML Inference & Baseline Latency (Target: < 1,000 ms)",
        "| Predictor | First Run (ms) | Warm Avg (ms) |",
        "| :--- | ---: | ---: |",
    ])
    for lbl, first_ms, warm_ms in ml_res:
        lines.append(f"| {lbl} | {first_ms:.2f} | {warm_ms:.2f} |")

    lines.extend([
        "",
        "## 4. Ask IPL End-to-End Latency (Target: < 1,000 ms)",
        "| Query | First Run (ms) | Warm Avg (ms) |",
        "| :--- | ---: | ---: |",
    ])
    for lbl, first_ms, warm_ms in ask_res:
        lines.append(f"| {lbl} | {first_ms:.2f} | {warm_ms:.2f} |")

    lines.extend([
        "",
        "## 5. Artifact & Media Sizes",
        "| Path | Size (MB) |",
        "| :--- | ---: |",
    ])
    for k, v in sizes.items():
        lines.append(f"| `{k}` | {v:.2f} |")
    lines.append(f"| **Total Deployed Payload (excl. local `.db`)** | **{deploy_total:.2f}** |")

    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
