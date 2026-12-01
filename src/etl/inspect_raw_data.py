"""
Bronze Layer Data Audit Script
Reads all CSV files in data/bronze/ without modifying them and prints
schema, row counts, duplicates, missing values, domain checks, and
cross-file match_id foreign-key integrity.
"""

from pathlib import Path
import pandas as pd

BRONZE_DIR = Path("data/bronze")


def inspect_csv(file_path: Path) -> pd.DataFrame:
    """Inspect a single raw CSV file and print key data quality stats."""
    size_mb = file_path.stat().st_size / (1024 * 1024)
    print("=" * 70)
    print(f"FILE: {file_path.name} ({size_mb:.2f} MB)")
    print("=" * 70)

    df = pd.read_csv(file_path, low_memory=False)
    print(f"Rows: {len(df):,} | Columns: {len(df.columns)}")
    print(f"Exact duplicate rows: {df.duplicated().sum():,}")

    print("\n--- Columns & Dtypes ---")
    for col, dtype in df.dtypes.items():
        null_cnt = int(df[col].isna().sum())
        null_pct = (null_cnt / len(df)) * 100
        print(f"  {col:<22} | {str(dtype):<10} | nulls: {null_cnt:>8,} ({null_pct:5.1f}%)")

    if "match_id" in df.columns:
        print(f"\nUnique match_id: {df['match_id'].nunique():,}")

    if "date" in df.columns:
        print(f"Date range: {df['date'].min()} -> {df['date'].max()}")

    if "season" in df.columns:
        print("\n--- Seasons (unique values) ---")
        if "match_id" in df.columns:
            season_matches = df.groupby("season")["match_id"].nunique()
            for s, cnt in season_matches.items():
                print(f"  {str(s):<10}: {cnt} matches")
        else:
            print(df["season"].value_counts().sort_index())

    for col in ["innings", "toss_decision", "result_type", "method", "extra_type", "wicket_kind"]:
        if col in df.columns:
            print(f"\n--- Value Counts: {col} ---")
            print(df[col].value_counts(dropna=False).to_string())

    team_cols = [c for c in ["batting_team", "bowling_team", "team1", "team2", "match_won_by", "winner"] if c in df.columns]
    if team_cols:
        all_teams = set()
        for c in team_cols:
            all_teams.update(df[c].dropna().unique())
        print(f"\n--- Unique Team Names ({len(all_teams)}) ---")
        for t in sorted(all_teams):
            print(f"  - {t}")

    if "venue" in df.columns:
        venues = sorted(df["venue"].dropna().unique())
        print(f"\n--- Unique Venues ({len(venues)}) ---")
        for v in venues:
            print(f"  - {v}")

    return df


def find_match_id_col(df: pd.DataFrame) -> str | None:
    """Return the match identifier column name if present (handles naming variants)."""
    candidates = ["match_id", "matchId", "matchid", "id"]
    for c in candidates:
        if c in df.columns:
            return c
    for col in df.columns:
        low = col.lower()
        if "match" in low and "id" in low:
            return col
    return None


def check_cross_file_integrity(loaded: dict[str, pd.DataFrame]) -> None:
    """Verify match_id foreign-key alignment across CSV files using set operations."""
    print("\n" + "=" * 70)
    print("CROSS-FILE MATCH_ID INTEGRITY CHECK")
    print("=" * 70)

    file_ids = {}
    for name, df in loaded.items():
        id_col = find_match_id_col(df)
        if id_col is None:
            print(f"  {name}: No match_id/id column found (skipped)")
            continue
        id_set = set(df[id_col].dropna().unique())
        file_ids[name] = (id_col, id_set)
        print(f"  {name} ({id_col}): {len(id_set):,} unique IDs")

    names = list(file_ids.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            name_a, name_b = names[i], names[j]
            ids_a = file_ids[name_a][1]
            ids_b = file_ids[name_b][1]

            only_in_a = sorted(ids_a - ids_b)
            only_in_b = sorted(ids_b - ids_a)
            common = ids_a & ids_b

            print(f"\n  Comparing {name_a} <-> {name_b}:")
            print(f"    Matched IDs in both : {len(common):,}")
            print(f"    Orphans only in {name_a}: {len(only_in_a):,}")
            if only_in_a:
                print(f"      Examples: {only_in_a[:5]}")
            print(f"    Orphans only in {name_b}: {len(only_in_b):,}")
            if only_in_b:
                print(f"      Examples: {only_in_b[:5]}")
            if not only_in_a and not only_in_b:
                print("    Status: PASS (100% match_id alignment)")


def main() -> None:
    csv_files = sorted(BRONZE_DIR.glob("*.csv"))
    if not csv_files:
        print("ERROR: No CSV files found in data/bronze/")
        return

    loaded = {}
    for csv_file in csv_files:
        loaded[csv_file.name] = inspect_csv(csv_file)

    if len(loaded) >= 2:
        check_cross_file_integrity(loaded)
    else:
        print("\nNote: Single CSV file in Bronze — no cross-file join required.")


if __name__ == "__main__":
    main()
