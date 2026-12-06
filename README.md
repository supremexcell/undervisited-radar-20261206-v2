# undervisited-radar-20261206-v2

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=undervisited-radar-20261206-v2)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/supremexcell/undervisited-radar-20261206-v2/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=undervisited-radar-20261206-v2)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/supremexcell/undervisited-radar-20261206-v2/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=undervisited-radar-20261206-v2)

Ranks the Roblox games under 25,000 visits most likely to pass 100,000 visits in the 30 days after a snapshot. `main.py` (Python 3.13, stdlib only, offline, deterministic) reads the single `*.in` file under `/input` and writes `/output/<id>.out` with `{"ranked": [...]}` — at most 10 eligible ids, or `[]`.

## Model

A logistic score of P(breakout) fitted on the kit's 12 practice snapshots (2,325 eligible games, 68 breakouts), from seven per-game features: log recent level (mean of the last 3 daily visits, pre-release zeros included), log-linear daily growth rate, R² of that fit (smooth sustained growth), share of up-days in the last 7 active days, favorites share, average session length, and log days since release. Breakouts gain ~10× their recent daily level over the month, so the score ranks by takeoff probability, not extrapolated level — one-day spikers and launch faders score low despite a high last day.

A week-kind gate reads platform drift off the established games (≥25k visits): mean of their last 3 daily totals over mean of their first 3. In practice that ratio is 0.85–0.88 on no-breakout weeks and 0.98–1.57 on breakout weeks, so below 0.93 the answer is `[]` (any pick zeroes a no-breakout test). List length adapts to the same ratio: >1.2 (viral) up to 10 picks, 1.0–1.2 up to 6, below 1.0 up to 3 — short lists win on quiet weeks, where DCG divides by the number of picks once it exceeds the number of breakouts.

## Practice results (kit checker, bar 0.4)

| case | score | case | score |
| --- | --- | --- | --- |
| ex1 | 1.000 | p07 | 0.634 |
| p01 | 0.000 | p08 | 0.867 |
| p02 | 0.117 | p09 | 0.319 |
| p03 | 0.704 | p10 | 1.000 |
| p04 | 0.416 | p11 | 1.000 |
| p05 | 0.303 | p12 | 1.000 |
| p06 | 0.460 | **total** | **6.82 / 12** |

8 of 12 practice cases pass at 0.4 (plus ex1 at 1.0). Runtime ~0.1–0.5 s per case; two runs write identical bytes.

## Run locally

```sh
python3 main.py examples/input/p01.in /tmp/p01.out
```
