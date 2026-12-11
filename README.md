# knapsack-blitz-v2-20261211

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/Siriusbounty/knapsack-blitz-v2-20261211/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/Siriusbounty/knapsack-blitz-v2-20261211/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack batch solver (Python 3.13, stdlib only) built around
memory-lean reconstruction-free DP: a one-row (ring-buffer) DP over
capacity uses O(W) memory instead of a full n x W table, and each case is
routed to the cheapest exact method its bounds allow — all-fit sum,
Pareto-frontier sweep with a work budget (aborts to the fallback when
value tracks weight and the frontier would explode), meet-in-the-middle
for n <= 30, one-row DP over total value, and bounded grouping of
duplicate items (monotone-queue transition on narrow capacities, binary
splitting elsewhere). Per-weight pruning keeps only the top W//w values
for each weight, which collapses the N=20000, W=60 shape.

Locally (min of reps, shared/throttled CPU, so ratios matter more than
absolutes): 1500 small cases ~11 ms, MITM n=30 ~1 ms (v~w/1000 shape
~95 ms via frontier-abort + MITM), N=150/W=8000 v=w+800 ~40 ms,
20-case practice shape ~100 ms, 2x N=500 value-1..4 ~58-85 ms. Against a
textbook full-table DP on 150x8000: ~180-230 ms and 11.5 MiB peak RSS vs
~300-450 ms and 25.8 MiB for the full table — the one-row DP is both
faster and less than half the memory. Verified on all 4 public examples
and 600 randomized cases against brute force across every method shape.

## Run it

```sh
python3 main.py   # reads /input/<id>.in, writes /output/<id>.out
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=dn3tcxxh&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
