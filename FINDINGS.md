# First pass (2006-2025, 727 qualified seasons, 179 QBs)

Full numbers: results/stat_tests.csv. Reproduce with get_data.py, then analyze.py.

1. For QBs who stayed (424 pairs), EPA per dropback correlates 0.45 with the next season.
   For QBs who changed teams (66 pairs) it is -0.02 (95% range -0.28 to 0.25).
2. Sack rate (0.26) and depth of target (0.33) still carry over after a team change.
3. Interception rate is mostly noise (discrimination 0.26, stability 0.11).
4. Predicting next-season EPA, 2019-2025 (187 pairs), typical error: raw EPA 0.106,
   league average 0.102, shrunk EPA 0.092.

## Follow-up tests (exploratory; reproduce with followup.py)
A. Matched on prior EPA, prior dropbacks and age: correlation -0.02 for changers, 0.44 for similar
   stayers. Difference -0.46 (95% range -0.77 to -0.11).
B. Stayed, new head coach (82) vs same coach (342): 0.40 vs 0.43. No clear difference.
C. The size of the gap depends on the cutoff. Changed minus stayed: -0.20 at 100 dropbacks
   (range -0.44 to 0.02), -0.47 at 200, -0.48 at 300.
D. Shrunk EPA clearly beats raw EPA. It is not clearly better than guessing league average
   (the range reaches zero).
E. Among stats not built from each other, success rate (0.24) and CPOE (0.32) overlap most with
   the rest; depth of target (0.87) and interception rate (0.84) overlap least.

## Safe to say
- Last season's EPA was a weaker guide for quarterbacks on a new team, also against similar
  quarterbacks who stayed, at the 200 and 300 cutoffs.
- Raw EPA is a poor forecast; adjusting for sample noise helps.

## Not safe to say
- "EPA tells you nothing after a move": at 100 dropbacks changers still show 0.25.
- "The team causes it": matching covers only three things, and teams choose whom to let go.

## Quarterback or destination (exploratory; reproduce with destination.py)
F. For 66 moves, neither the QB's own prior EPA (-0.02) nor the new team's prior passing EPA
   (0.01) predicted his next season.
G. Team passing EPA carried over 0.47 when the main QB stayed (375 team seasons) and 0.14 when he
   was replaced (233). Difference 0.33 (95% range 0.18 to 0.49).
- Reading: F and G fit the idea that EPA reflects the QB and team together. That is a hypothesis,
  not a proof. G is not matched: teams that replaced a QB were already worse (-0.059 against
  +0.037), and an injury counts as a replacement.
