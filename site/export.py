"""Write site/data.js from results/. Run after analyze.py."""
import json
from pathlib import Path

import nflreadpy as nfl
import pandas as pd

SITE = Path(__file__).resolve().parent
RESULTS = SITE.parent / "results"
CARD = ["epa", "success", "cpoe", "sack_rate", "adot", "int_rate"]


def main():
    tests = pd.read_csv(RESULTS / "stat_tests.csv")
    q = pd.read_csv(RESULTS / "qb_seasons.csv")

    players = nfl.load_players().to_pandas().dropna(subset=["gsis_id"])
    full = players.set_index("gsis_id").display_name
    q["name"] = q.id.map(full).fillna(q["name"])

    # Noise-adjusted EPA: pull toward the season average in proportion to the noise.
    season = q.groupby("season")
    mean = season.epa.transform("mean")
    tau = (season.epa.transform("var") - season.epa_var.transform("mean")).clip(lower=0)
    q["adjusted"] = mean + (q.epa - mean) * tau / (tau + q.epa_var)

    qbs = [{
        "name": r.name, "season": int(r.season), "team": r.team, "n": int(r.dropbacks),
        "adjusted": round(r.adjusted, 4),
        **{k: [round(getattr(r, k), 4), round(1.96 * getattr(r, k + "_var") ** 0.5, 4)]
           for k in CARD},
    } for r in q.itertuples(index=False)]

    stats = [{
        "stat": r.stat,
        **{g: [round(r[f"stability_{g}"], 3), round(r[f"stability_{g}_lo"], 3),
               round(r[f"stability_{g}_hi"], 3)] for g in ("stayed", "changed")},
    } for _, r in tests.iterrows()]

    data = json.dumps({"stats": stats, "qbs": qbs}, ensure_ascii=False)
    (SITE / "data.js").write_text(f"window.QB = {data};\n", encoding="utf-8")
    print(f"wrote site/data.js: {len(stats)} stats, {len(qbs)} QB seasons")


if __name__ == "__main__":
    main()
