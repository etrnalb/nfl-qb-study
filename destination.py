"""Tests F and G in PLAN.md."""
import numpy as np
import pandas as pd

from analyze import ROOT
from followup import REPS, boot_qbs, line, season_pairs

RNG = np.random.default_rng(2)


def corr(a, b):
    return np.corrcoef(a, b)[0, 1]


def main():
    d = pd.read_parquet(ROOT / "data" / "dropbacks.parquet")
    team = d.groupby(["season", "posteam"]).epa.mean()
    team = team - team.groupby("season").transform("mean")
    main_qb = (d.groupby(["season", "posteam", "id"]).size().sort_values()
               .reset_index().groupby(["season", "posteam"]).id.last())

    p = season_pairs(d)[1]
    p = p[p.changed].copy()
    p["dest"] = [team[(r.season, r.team_next)] for r in p.itertuples()]

    def f(frame):
        a, b = corr(frame.x, frame.y), corr(frame.dest, frame.y)
        return np.array([a, b, b - a])

    print(f"F. {len(p)} moves, predicting the QB's next-season EPA")
    value, rng = f(p), boot_qbs(p, f)
    for i, label in enumerate(["his own prior EPA", "new team's prior passing EPA",
                               "destination minus own"]):
        line(label, value[i], rng[:, i])

    rows = [{"team": t, "now": team[(s, t)], "next": team[(s + 1, t)],
             "kept": main_qb[(s, t)] == main_qb[(s + 1, t)]}
            for s, t in team.index if (s + 1, t) in team.index]
    t = pd.DataFrame(rows)

    def g(frame):
        k, r = frame[frame.kept], frame[~frame.kept]
        a, b = corr(k.now, k["next"]), corr(r.now, r["next"])
        return np.array([a, b, a - b])

    groups = [x for _, x in t.groupby("team")]
    boot = [g(pd.concat([groups[i] for i in RNG.integers(0, len(groups), len(groups))]))
            for _ in range(REPS)]
    value, rng = g(t), np.percentile(boot, [2.5, 97.5], axis=0)
    print(f"\nG. team passing EPA, season to season: {int(t.kept.sum())} kept the QB, "
          f"{int((~t.kept).sum())} replaced him")
    for i, label in enumerate(["kept", "replaced", "kept minus replaced"]):
        line(label, value[i], rng[:, i])
    print("  average team EPA before / after (relative to league)")
    for kept, label in ((True, "kept"), (False, "replaced")):
        s = t[t.kept == kept]
        print(f"  {label:10}{s.now.mean():+.3f} / {s['next'].mean():+.3f}")


if __name__ == "__main__":
    main()
