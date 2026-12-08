"""Follow-up tests A-E in PLAN.md. Run after get_data.py."""
import nflreadpy as nfl
import numpy as np
import pandas as pd

from analyze import ROOT, qb_seasons

RNG = np.random.default_rng(1)
REPS = 2000
MATCH_ON = ["epa", "dropbacks", "age"]


def season_pairs(d, min_dropbacks=200):
    q = qb_seasons(d, min_dropbacks=min_dropbacks)
    for k in ["epa", "success", "cpoe", "td_rate", "int_rate", "sack_rate", "adot"]:
        q[k + "_rel"] = q[k] - q.groupby("season")[k].transform("mean")
    nxt = q.assign(season=q.season - 1)[["season", "id", "team", "epa_rel"]]
    pairs = q.merge(nxt, on=["season", "id"], suffixes=("", "_next"))
    pairs = pairs.rename(columns={"epa_rel": "x", "epa_rel_next": "y"})
    pairs["changed"] = pairs.team != pairs.team_next
    return q, pairs


def corr_slope(x, y, w=None):
    w = np.ones(len(x)) if w is None else w
    c = np.cov(x, y, aweights=w)
    return c[0, 1] / np.sqrt(c[0, 0] * c[1, 1]), c[0, 1] / c[0, 0]


def match(pairs, k=5):
    """Weight each stayer by how often it is among a changer's k nearest."""
    ch, st = pairs[pairs.changed], pairs[~pairs.changed]
    scale = pairs[["x", "dropbacks", "age"]].std().to_numpy()
    a = ch[["x", "dropbacks", "age"]].to_numpy() / scale
    b = st[["x", "dropbacks", "age"]].to_numpy() / scale
    dist = ((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2)
    dist[ch.id.to_numpy()[:, None] == st.id.to_numpy()[None, :]] = np.inf
    nearest = np.argsort(dist, axis=1)[:, :k]
    return ch, st, np.bincount(nearest.ravel(), minlength=len(st)).astype(float)


def boot_qbs(frame, stat):
    """95% range of stat(frame), resampling quarterbacks."""
    groups = list(frame.groupby("id").indices.values())
    out = []
    for _ in range(REPS):
        pick = RNG.integers(0, len(groups), len(groups))
        out.append(stat(frame.iloc[np.concatenate([groups[i] for i in pick])]))
    return np.percentile(out, [2.5, 97.5], axis=0)


def matched_stats(pairs):
    ch, st, w = match(pairs)
    r_c, s_c = corr_slope(ch.x, ch.y)
    r_m, s_m = corr_slope(st.x, st.y, w)
    return np.array([r_c, r_m, r_c - r_m, s_c, s_m, s_c - s_m])


def group_gap(pairs, flag):
    on, off = pairs[pairs[flag]], pairs[~pairs[flag]]
    a, b = corr_slope(on.x, on.y)[0], corr_slope(off.x, off.y)[0]
    return np.array([a, b, a - b])


def line(label, value, rng):
    print(f"  {label:34}{value:+.2f}  [{rng[0]:+.2f}, {rng[1]:+.2f}]")


def main():
    d = pd.read_parquet(ROOT / "data" / "dropbacks.parquet")
    q, pairs = season_pairs(d)

    born = nfl.load_players().to_pandas().dropna(subset=["gsis_id"]).set_index("gsis_id")
    born = pd.to_datetime(born.birth_date)
    pairs["age"] = pairs.season + 1 - pairs.id.map(born).dt.year
    print("missing age:", int(pairs.age.isna().sum()))
    pairs = pairs.dropna(subset=["age"]).reset_index(drop=True)

    print("\nA. Matched comparison")
    ch, st, w = match(pairs)
    print(f"  changers {len(ch)}, distinct matched stayers {int((w > 0).sum())}")
    print("  averages          changed  all stayed  matched stayed")
    for c, name in zip(["x", "dropbacks", "age", "y"],
                       ["prior EPA", "prior dropbacks", "age", "NEXT-season EPA"]):
        print(f"  {name:18}{ch[c].mean():8.3f}{st[c].mean():12.3f}{np.average(st[c], weights=w):16.3f}")
    value, rng = matched_stats(pairs), boot_qbs(pairs, matched_stats)
    for i, label in enumerate(["correlation, changed", "correlation, matched stayed",
                               "difference", "slope, changed", "slope, matched stayed",
                               "difference"]):
        line(label, value[i], rng[:, i])

    print("\nB. QBs who stayed: new head coach")
    games = nfl.load_schedules().to_pandas()
    games = games[games.game_type == "REG"]
    sides = pd.concat([games[["season", f"{s}_team", f"{s}_coach"]].set_axis(
        ["season", "team", "coach"], axis=1) for s in ("home", "away")])
    sides["team"] = sides.team.replace({"OAK": "LV", "SD": "LAC", "STL": "LA"})
    coach = sides.groupby(["season", "team"]).coach.agg(lambda s: s.mode()[0])
    st = pairs[~pairs.changed].copy()
    st["new_coach"] = [coach[(r.season, r.team)] != coach[(r.season + 1, r.team)]
                       for r in st.itertuples()]
    print(f"  new coach {int(st.new_coach.sum())}, same coach {int((~st.new_coach).sum())}")
    gap = lambda f: group_gap(f, "new_coach")
    value, rng = gap(st), boot_qbs(st, gap)
    for i, label in enumerate(["correlation, new coach", "correlation, same coach", "difference"]):
        line(label, value[i], rng[:, i])

    print("\nC. Other cutoffs")
    gap = lambda f: group_gap(f, "changed")
    for cut in (100, 200, 300):
        p = season_pairs(d, cut)[1]
        value, rng = gap(p), boot_qbs(p, gap)
        print(f" {cut} dropbacks: {int((~p.changed).sum())} stayed, {int(p.changed.sum())} changed")
        for i, label in enumerate(["stayed", "changed"]):
            line(label, value[1 - i], rng[:, 1 - i])
        line("changed minus stayed", value[2], rng[:, 2])

    print("\nD. Shrinkage improvement in next-season EPA error")
    var = q.groupby("season").epa.transform("var")
    tau = (var - q.groupby("season").epa_var.transform("mean")).clip(lower=0)
    q["shrunk"] = q.epa_rel * tau / (tau + q.epa_var)
    t = pairs.merge(q[["season", "id", "shrunk"]], on=["season", "id"])
    t = t[t.season + 1 >= 2019]
    err = lambda f, g: np.sqrt(np.mean((f.y - g) ** 2))
    gain = lambda f: np.array([err(f, f.x) - err(f, f.shrunk), err(f, 0) - err(f, f.shrunk)])
    value, rng = gain(t), boot_qbs(t, gain)
    for i, label in enumerate(["raw error minus shrunk error", "average error minus shrunk"]):
        print(f"  {label:34}{value[i]:+.4f}  [{rng[0, i]:+.4f}, {rng[1, i]:+.4f}]")

    print("\nE. Independence among stats not built from each other")
    base = ["success", "cpoe", "td_rate", "int_rate", "sack_rate", "adot"]
    z = q[[k + "_rel" for k in base]]
    z = (z / z.std()).to_numpy()
    for i, k in enumerate(base):
        others = np.column_stack([np.ones(len(z)), np.delete(z, i, axis=1)])
        resid = z[:, i] - others @ np.linalg.lstsq(others, z[:, i], rcond=None)[0]
        print(f"  {k:12}{resid.var() / z[:, i].var():.2f}")


if __name__ == "__main__":
    main()
