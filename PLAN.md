# Which NFL quarterback stats actually measure the quarterback?

Written before any results were computed. If a choice changes later, note it under "Changes".

## Data
- nflverse play-by-play (credit: nflverse), regular season, 2006-2025. 2006 is the first season with CPOE.
- 2026 is in progress and is not used. It is held back as a final check once the season ends.
- A dropback is a pass attempt, sack or scramble. Spikes, kneels and two-point tries are excluded.
- A qualified season has at least 200 dropbacks.

## Stats compared
EPA per dropback, success rate, CPOE, completion %, yards per attempt, adjusted net yards per
attempt, passer rating, touchdown rate, interception rate, sack rate, average depth of target.

## Tests (after Franks et al., arXiv 1609.09830)
1. Discrimination: share of the spread between QBs in a season that is not sampling noise.
   Noise is estimated by resampling each QB's games.
2. Stability: correlation of a stat with itself the next season. (Simpler than the paper's version.)
3. Independence: 1 minus the R-squared from predicting the stat from all the others.
4. Prediction: correlation of this season's stat with next season's EPA per dropback.

Tests 2 and 4 are also split into QBs who stayed with their team and QBs who changed.
Ranges are 95% intervals from resampling quarterbacks.

## Shrinkage check
Pull each QB's EPA toward the season average in proportion to its noise. Compare the error in
predicting next season's EPA, raw against shrunk, for 2019-2025.

## Known limits
- Only QBs who qualify in both seasons count in tests 2 and 4. Bad seasons cost jobs, so this
  sample is better than average.
- QBs who changed teams are a small group, so their ranges will be wide.
- A new team changes receivers, line and coaching together. This cannot separate them.

## Changes
- Before first run: stats are compared as differences from that season's qualified average, so
  league-wide trends do not count as stability.
- Before first run: the shrinkage check also reports the error from simply guessing league average.

## Follow-up tests (chosen after seeing the first results, so treat as exploratory)
A. Matched comparison: pair each QB who changed teams with the 5 most similar QBs who stayed
   (same prior EPA, prior dropbacks and age; never himself). Compare correlation and slope.
   The headline survives only if the 95% range of the difference excludes zero.
B. New head coach: among QBs who stayed, does EPA carry over less when the coach changes?
C. Cutoff: repeat the stayed/changed result with 100 and 300 dropbacks instead of 200.
D. Shrinkage: put a 95% range on the improvement.
E. Independence: redo using only stats that are not built from each other (success rate, CPOE,
   touchdown, interception and sack rates, depth of target).

## Quarterback or destination (added after the follow-ups, also exploratory)
F. For QBs who changed teams: what predicts next-season EPA better, his own EPA or the new
   team's passing EPA from the season before he arrived?
G. For teams: does passing EPA carry over to the next season when the main QB (most dropbacks)
   stays, and when he is replaced? Ranges resample teams.
These are the only two. Report them whatever they show.
