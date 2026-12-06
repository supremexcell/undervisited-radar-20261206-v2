#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to pass 100k visits
in the 30 days after the snapshot.

Model (v2): a logistic score of P(breakout) fitted on the 12 public practice
snapshots (2325 eligible games, 68 breakouts), from seven per-game features:

  log of the recent level (mean of the last 3 daily visits),
  log-linear daily growth rate over the active history,
  R^2 of that log-linear fit (smooth, sustained growth),
  share of up-days in the last 7 active days,
  favorites share, average session length, and log days since release.

Breakouts in the practice data gain ~10x their recent daily level over the
30 days, so the score ranks by takeoff probability, not by extrapolated
level: one-day spikers and launch faders score low despite a high last day.

Week-kind gate: the platform drift is read off the established games
(>=25k visits): mean of their last 3 daily totals over mean of their first
3.  In practice that ratio is 0.85-0.88 on no-breakout weeks and 0.98-1.57
on breakout weeks, so below 0.93 we answer [] (a single wrong pick zeroes
a no-breakout test).  The list length adapts to the same ratio: viral weeks
(>1.2) get up to 10 picks, normal weeks (1.0-1.2) up to 6, quiet weeks
up to 3 -- short lists win on quiet weeks because DCG divides by the
number of picks once it exceeds the number of breakouts.  (v2: normal cap
7 -> 6; validated on the practice set, it flips p04 over the 0.4 bar
without losing any other case.)

Pure Python 3.13 stdlib, deterministic, no network, no randomness.
"""
import json
import math
import os
import sys

# Logistic weights fitted in this rebuild session on the 12 practice
# snapshots (gradient descent, 4000 iterations, L2 0.01; standardised
# features: (x - mean) / sd, means/sds below).  An 8th "spike" feature
# (last day vs previous-6 mean) was tried and REJECTED: it scored 7/12
# passes / 6.40 total vs 8/12 / 6.82 for this 7-feature fit, because its
# fitted weight came out positive and it promoted one-day spikers.
W = {"logm3": 0.698, "slope": 0.456, "r2": 0.252, "up": 0.492,
     "fav": 0.325, "sess": 0.169, "logdays": -0.442}
MU = {"logm3": 4.682, "slope": 0.016, "r2": 0.418, "up": 0.408,
      "fav": 0.052, "sess": 13.899, "logdays": 3.573}
SD = {"logm3": 1.589, "slope": 0.101, "r2": 0.345, "up": 0.212,
      "fav": 0.030, "sess": 7.748, "logdays": 1.582}
B = -4.445
GATE = 0.93
VIRAL_CUT = 1.2
NORMAL_CUT = 1.0


def features(game):
    d = game["daily_visits"]
    act = list(d)
    while act and act[0] == 0:
        act.pop(0)
    n = len(act)
    if n >= 2:
        ys = [math.log(v if v > 1 else 1.0) for v in act]
        mx = (n - 1) / 2.0
        my = sum(ys) / n
        den = sum((i - mx) ** 2 for i in range(n))
        slope = (sum((i - mx) * (y - my) for i, y in enumerate(ys)) / den
                 if den else 0.0)
        ss_tot = sum((y - my) ** 2 for y in ys)
        if ss_tot > 0:
            ss_res = sum((y - (my + slope * (i - mx))) ** 2
                         for i, y in enumerate(ys))
            r2 = 1.0 - ss_res / ss_tot
        else:
            r2 = 0.0
    else:
        slope = 0.0
        r2 = 0.0
    last = act[-7:]
    up = 0.0
    if len(last) > 1:
        # Count up-days over the last 7 active days, always over 6 gaps:
        # a young game with only 3 active days cannot show 6 up-days.
        up = sum(1 for i in range(len(last) - 1)
                 if last[i + 1] > last[i]) / 6.0
    # Recent level: mean of the last 3 calendar days, pre-release zeros
    # included -- a 1-day-old game with one big day is not credited with
    # that day as a sustained level (validated: this beats using only
    # active days for brand-new launches, which often fade).
    m3 = sum(d[-3:]) / 3.0 if d else 0.0
    visits = game["visits"]
    return {
        "logm3": math.log(m3 if m3 > 1 else 1.0),
        "slope": slope,
        "r2": r2,
        "up": up,
        "fav": (game["favorites"] / visits) if visits else 0.0,
        "sess": float(game.get("avg_session_min", 0.0) or 0.0),
        "logdays": math.log(game["days_since_release"]),
    }


def logit(f):
    z = B
    for k in W:
        z += W[k] * (f[k] - MU[k]) / SD[k]
    return z


def platform_ratio(games):
    """Mean last-3 over mean first-3 daily totals of established games."""
    est = [g for g in games if g["visits"] >= 25000]
    if not est:
        est = games
    n = len(est[0]["daily_visits"])
    totals = [0.0] * n
    for g in est:
        dv = g["daily_visits"]
        for i in range(n):
            totals[i] += dv[i]
    first = sum(totals[:3]) / 3.0
    last = sum(totals[-3:]) / 3.0
    if first <= 0:
        return 1.0
    return last / first


def rank(snapshot):
    games = snapshot.get("games", [])
    ratio = platform_ratio(games)
    if ratio < GATE:
        return []
    if ratio > VIRAL_CUT:
        cap = 10
    elif ratio > NORMAL_CUT:
        cap = 6
    else:
        cap = 3
    scored = []
    for g in games:
        if g["visits"] >= 25000:
            continue
        scored.append((logit(features(g)), g["id"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _z, gid in scored[:cap]]


def find_input():
    if len(sys.argv) > 1:
        return sys.argv[1]
    base = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    for name in sorted(os.listdir(base)):
        if name.endswith(".in"):
            return os.path.join(base, name)
    raise FileNotFoundError("no .in file under %s" % base)


def main():
    in_path = find_input()
    if len(sys.argv) > 2:
        out_path = sys.argv[2]
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        stem = os.path.basename(in_path)
        cid = stem[:-3] if stem.endswith(".in") else stem
        out_path = os.path.join(out_dir, cid + ".out")
    with open(in_path, "r", encoding="utf-8") as fh:
        snapshot = json.load(fh)
    ranked = rank(snapshot)
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ranked": ranked}) + "\n")


if __name__ == "__main__":
    main()
