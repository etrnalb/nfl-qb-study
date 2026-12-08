# Do quarterback stats follow the quarterback?

How well do NFL quarterback stats carry over from one season to the next, and what happens when the
quarterback changes teams? Regular seasons 2006-2025, 727 quarterback seasons.

**Results page:** https://etrnalb.github.io/nfl-qb-study/

## Main finding
Among quarterbacks with 200+ dropbacks in both seasons, EPA per dropback correlated 0.45 from one
season to the next for those who stayed, and -0.02 for those who changed teams (66 moves). The gap
held against similar quarterbacks who stayed, but was weaker with a 100-dropback cutoff. It is a
pattern, not proof that the new team causes it.

See [PLAN.md](PLAN.md) for what was decided before and after seeing results, and
[FINDINGS.md](FINDINGS.md) for all results and limits.

## Reproduce
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python get_data.py      # downloads play-by-play into data/
.venv/bin/python analyze.py       # main tests, writes results/
.venv/bin/python followup.py      # tests A-E
.venv/bin/python destination.py   # tests F-G
.venv/bin/python site/export.py   # data for the results page
```

Data: [nflverse](https://github.com/nflverse/nflverse-data), CC BY 4.0. Built with Claude Code.
