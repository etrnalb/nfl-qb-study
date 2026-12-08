"""Run the tests in PLAN.md on data/dropbacks.parquet and write results/."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
MIN_DROPBACKS = 200
RNG = np.random.default_rng(0)

NAMES = {"epa": "EPA per dropback", "success": "Success rate", "cpoe": "CPOE",
         "cmp_pct": "Completion %", "ypa": "Yards per attempt", "anya": "Adj. net yards/att",
         "rating": "Passer rating", "td_rate": "Touchdown rate", "int_rate": "Interception rate",
         "sack_rate": "Sack rate", "adot": "Avg depth of target"}
STATS = list(NAMES)


def game_totals(d):
    att = (d.pass_attempt == 1) & (d.sack == 0)
    return d.assign(
        n=1, att=att.astype(int), cmp=d.complete_pass, yds=d.passing_yards.fillna(0),
        td=d.pass_touchdown, pick=d.interception, sk=d.sack,
        sk_yds=np.where(d.sack == 1, -d.yards_gained.fillna(0), 0),
        cpoe_sum=d.cpoe.fillna(0), cpoe_n=d.cpoe.notna().astype(int),
        air_sum=np.where(att, d.air_yards.fillna(0), 0),
        air_n=(att & d.air_yards.notna()).astype(int),
    ).groupby(["season", "id", "game_id"])[
        ["n", "epa", "success", "att", "cmp", "yds", "td", "pick", "sk", "sk_yds",
         "cpoe_sum", "cpoe_n", "air_sum", "air_n"]].sum()


def metrics(t):
    """Stats from totals. t maps column name to an array."""
    a = t["att"]
    part = lambda v: np.clip(v, 0, 2.375)
    rating = (part((t["cmp"] / a - .3) * 5) + part((t["yds"] / a - 3) * .25)
              + part(t["td"] / a * 20) + part(2.375 - t["pick"] / a * 25)) / 6 * 100
    return {
        "epa": t["epa"] / t["n"], "success": t["success"] / t["n"],
        "cpoe": t["cpoe_sum"] / t["cpoe_n"], "cmp_pct": t["cmp"] / a, "ypa": t["yds"] / a,
        "anya": (t["yds"] + 20 * t["td"] - 45 * t["pick"] - t["sk_yds"]) / (a + t["sk"]),
        "rating": rating, "td_rate": t["td"] / a, "int_rate": t["pick"] / a,
        "sack_rate": t["sk"] / (a + t["sk"]), "adot": t["air_sum"] / t["air_n"],
    }


def qb_seasons(d, resamples=500, min_dropbacks=MIN_DROPBACKS):
    """One row per qualified QB season: each stat and its sampling variance."""
    names = d.groupby("id")["name"].agg(lambda s: s.mode()[0])
    teams = d.groupby(["season", "id"])["posteam"].agg(lambda s: s.mode()[0])
    rows = []
    for (season, qb), g in game_totals(d).groupby(level=[0, 1]):
        if g.n.sum() < min_dropbacks:
            continue
        x = g.to_numpy(dtype=float)
        weights = RNG.multinomial(len(x), np.full(len(x), 1 / len(x)), size=resamples)
        boot = metrics(dict(zip(g.columns, (weights @ x).T)))
        row = {"season": season, "id": qb, "name": names[qb], "team": teams[(season, qb)],
               "dropbacks": int(g.n.sum())}
        for k, v in metrics(dict(zip(g.columns, x.sum(axis=0)))).items():
            row[k] = v
            row[k + "_var"] = np.var(boot[k], ddof=1)
        rows.append(row)
    return pd.DataFrame(rows)


def corr_ci(pairs, x, y, reps=2000):
    """Correlation with a 95% interval from resampling quarterbacks."""
    groups = [g[[x, y]].to_numpy() for _, g in pairs.groupby("id")]
    boot = []
    for _ in range(reps):
        pick = RNG.integers(0, len(groups), len(groups))
        s = np.concatenate([groups[i] for i in pick])
        boot.append(np.corrcoef(s[:, 0], s[:, 1])[0, 1])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return np.corrcoef(pairs[x], pairs[y])[0, 1], lo, hi


def main():
    q = qb_seasons(pd.read_parquet(ROOT / "data" / "dropbacks.parquet"))
    rel = q.copy()
    for k in STATS:
        rel[k] = q[k] - q.groupby("season")[k].transform("mean")

    nxt = rel.assign(season=rel.season - 1)[["season", "id", "team"] + STATS]
    pairs = rel.merge(nxt, on=["season", "id"], suffixes=("", "_next"))
    groups = {"all": pairs, "stayed": pairs[pairs.team == pairs.team_next],
              "changed": pairs[pairs.team != pairs.team_next]}

    z = (rel[STATS] / rel[STATS].std()).to_numpy()
    table = []
    for i, k in enumerate(STATS):
        by_season = q.groupby("season")
        disc = (1 - by_season[k + "_var"].mean() / by_season[k].var()).mean()
        others = np.column_stack([np.ones(len(z)), np.delete(z, i, axis=1)])
        resid = z[:, i] - others @ np.linalg.lstsq(others, z[:, i], rcond=None)[0]
        row = {"stat": NAMES[k], "discrimination": disc,
               "independence": resid.var() / z[:, i].var()}
        for label, p in groups.items():
            for test, y in (("stability", k + "_next"), ("predicts_epa", "epa_next")):
                r, lo, hi = corr_ci(p, k, y)
                row.update({f"{test}_{label}": r, f"{test}_{label}_lo": lo,
                            f"{test}_{label}_hi": hi})
        table.append(row)
    table = pd.DataFrame(table)

    # Shrinkage: noise variance against true spread, season by season.
    var = q.groupby("season")["epa"].transform("var")
    noise = q.groupby("season")["epa_var"].transform("mean")
    tau = (var - noise).clip(lower=0)
    rel["epa_shrunk"] = rel.epa * tau / (tau + q.epa_var)
    test = rel.assign(season=rel.season)[["season", "id", "epa", "epa_shrunk"]].merge(
        nxt[["season", "id", "epa"]], on=["season", "id"], suffixes=("", "_next"))
    test = test[test.season + 1 >= 2019]
    rmse = lambda guess: float(np.sqrt(np.mean((test.epa_next - guess) ** 2)))

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    table.to_csv(out / "stat_tests.csv", index=False)
    q.to_csv(out / "qb_seasons.csv", index=False)

    print(f"qualified seasons {len(q)}, QBs {q.id.nunique()}")
    print("pairs:", {k: len(v) for k, v in groups.items()})
    show = ["stat", "discrimination", "independence", "stability_all", "predicts_epa_all"]
    print(table[show].round(2).to_string(index=False))
    for t in ("stability", "predicts_epa"):
        print(f"\n{t}: stayed vs changed team, with 95% ranges")
        for _, r in table.iterrows():
            print(f"{r.stat:22}" + "  ".join(
                f"{g} {r[f'{t}_{g}']:+.2f} [{r[f'{t}_{g}_lo']:+.2f},{r[f'{t}_{g}_hi']:+.2f}]"
                for g in ("stayed", "changed")))
    print(f"\nNext-season EPA error, {len(test)} pairs: raw {rmse(test.epa):.4f}, "
          f"shrunk {rmse(test.epa_shrunk):.4f}, league average {rmse(0):.4f}")
    brady = q[(q.season == 2007) & (q.name == "T.Brady")].iloc[0]
    print(f"check: Brady 2007 passer rating {brady.rating:.1f} (official 117.2)")


if __name__ == "__main__":
    main()
