"""Download regular-season dropbacks, 2006-2025, from nflverse into data/."""
from pathlib import Path

import nflreadpy as nfl
import polars as pl

OUT = Path(__file__).parent / "data" / "dropbacks.parquet"
COLS = ["season", "game_id", "posteam", "id", "name", "epa", "success", "cpoe", "air_yards",
        "pass_attempt", "sack", "complete_pass", "passing_yards", "yards_gained",
        "pass_touchdown", "interception"]


def main():
    frames = []
    for season in range(2006, 2026):
        plays = nfl.load_pbp([season])
        frames.append(
            plays.filter(
                (pl.col("season_type") == "REG") & (pl.col("qb_dropback") == 1)
                & (pl.col("qb_spike") == 0) & (pl.col("qb_kneel") == 0)
                & (pl.col("two_point_attempt") == 0)
                & pl.col("epa").is_not_null() & pl.col("id").is_not_null()
            ).select(COLS)
        )
        print(season, frames[-1].height, flush=True)
    OUT.parent.mkdir(exist_ok=True)
    pl.concat(frames, how="vertical_relaxed").write_parquet(OUT)


if __name__ == "__main__":
    main()
