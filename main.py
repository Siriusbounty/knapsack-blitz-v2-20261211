"""0/1 Knapsack Blitz solver: memory-lean exact dispatcher.

Angle: one-row (ring-buffer) DP over capacity -- O(W) memory instead of a
full n x W table -- plus a Pareto-frontier sweep with a work budget,
meet-in-the-middle for n <= 30, a one-row DP over total value, and
bounded grouping (binary splitting / monotone queue) for duplicate items.
Each case is routed to the cheapest exact method its bounds allow.
Reads /input/<id>.in, writes /output/<id>.out. Stdlib only.
"""
import os
from bisect import bisect_right
from collections import Counter, deque


def cap_dp(items, W):
    """One-row DP over capacities: dp[c] = best value with weight <= c.

    Full-width updates keep dp monotone (dp[c] really is the best
    value within c, not just at exactly c), which the transition
    dp[c] = max(dp[c], dp[c - w] + v) relies on.
    """
    dp = [0] * (W + 1)
    if len(items) >= 40:
        # High-value items first saturates dp early; measured ~10%
        # faster on the 20-case practice shape.
        items = sorted(items, key=lambda p: -p[1])
    for w, v in items:
        dp[w:] = [x if x >= y + v else y + v
                  for x, y in zip(dp[w:], dp)]
    return dp[W]


def monotone_bounded(dp, W, w, v, count):
    """Bounded-knapsack transition for `count` copies of (w, v) in O(W).

    For each residue class modulo w a monotone deque keeps the best
    dp_old[r + k*w] - k*v inside the sliding window of the last
    `count` positions, so each capacity is touched once per group
    instead of once per copy. Returns the new dp row.
    """
    old = dp
    new = old[:]
    for r in range(w):
        dq = deque()
        k = 0
        c = r
        while c <= W:
            val = old[c] - k * v
            while dq and dq[-1][1] <= val:
                dq.pop()
            dq.append((k, val))
            while dq[0][0] < k - count:
                dq.popleft()
            cand = dq[0][1] + k * v
            if cand > new[c]:
                new[c] = cand
            k += 1
            c += w
    return new


def cap_dp_grouped(items, W):
    """Capacity DP after collapsing duplicate (weight, value) items.

    Large duplicate groups on a narrow capacity go through the
    monotone-queue transition; other groups are binary-split into
    O(log count) chunks. Falls back to the plain one-row DP when
    there is nothing to group.
    """
    counts = Counter(items)
    if len(counts) == len(items):
        return cap_dp(items, W)
    dp = [0] * (W + 1)
    plain = []
    for (w, v), count in counts.items():
        if count >= 16 and W <= 120:
            dp = monotone_bounded(dp, W, w, v, count)
        elif count >= 4:
            k = 1
            left = count
            while left:
                take = k if k < left else left
                plain.append((w * take, v * take))
                left -= take
                k <<= 1
        else:
            plain.extend([(w, v)] * count)
    # Continue the one-row DP from the monotone-queue state.
    for w, v in plain:
        if w > W:
            continue
        dp[w:] = [x if x >= y + v else y + v
                  for x, y in zip(dp[w:], dp)]
    return dp[W]


def value_dp(items, W, total_v):
    """One-row DP over values: dp[x] = min weight achieving value x."""
    inf = 10 ** 30
    dp = [inf] * (total_v + 1)
    dp[0] = 0
    cur = 0
    for w, v in items:
        hi = cur + v
        dp[v:hi + 1] = [x if x <= y + w else y + w
                        for x, y in zip(dp[v:hi + 1], dp)]
        cur = hi
    for x in range(total_v, -1, -1):
        if dp[x] <= W:
            return x
    return 0


def frontier(items, W, budget):
    """Pareto frontier sweep; abort (return None) past the work budget.

    The frontier holds (weight, value) pairs no other pair beats.
    It is tiny when values are uncorrelated with weights, but can
    explode when value tracks weight -- the budget caps the wasted
    work before the caller falls back to DP / meet-in-the-middle.
    """
    fr = [(0, 0)]
    work = 0
    for w, v in items:
        new = [(x + w, y + v) for x, y in fr if x + w <= W]
        merged = []
        append = merged.append
        i = j = 0
        lf = len(fr)
        ln = len(new)
        best = -1
        while i < lf or j < ln:
            if j >= ln or (i < lf and fr[i][0] < new[j][0]):
                p = fr[i]
                i += 1
            elif i >= lf or new[j][0] < fr[i][0]:
                p = new[j]
                j += 1
            else:
                p = fr[i] if fr[i][1] >= new[j][1] else new[j]
                i += 1
                j += 1
            if p[1] > best:
                append(p)
                best = p[1]
        fr = merged
        work += lf + ln
        if work > budget or len(fr) > 8000:
            return None
    return fr[-1][1]


def mitm(items, W):
    """Meet in the middle: enumerate both halves, prune, bisect."""
    half = len(items) // 2

    def enum(part):
        ws = [0]
        vs = [0]
        for w, v in part:
            ws += [x + w for x in ws]
            vs += [y + v for y in vs]
        return ws, vs

    w1, v1 = enum(items[:half])
    w2, v2 = enum(items[half:])
    pw = []
    pv = []
    best = -1
    for w, v in sorted(zip(w2, v2)):
        if w > W:
            break
        if v > best:
            pw.append(w)
            pv.append(v)
            best = v
    ans = 0
    for w, v in zip(w1, v1):
        if w <= W:
            i = bisect_right(pw, W - w) - 1
            if i >= 0:
                cand = v + pv[i]
                if cand > ans:
                    ans = cand
    return ans


def prune_by_weight(items, W):
    """For a fixed weight only the top W//w values can ever be taken."""
    groups = {}
    for w, v in items:
        g = groups.get(w)
        if g is None:
            groups[w] = [v]
        else:
            g.append(v)
    out = []
    for w, vs in groups.items():
        keep = W // w
        if len(vs) > keep:
            vs.sort(reverse=True)
            del vs[keep:]
        out.extend((w, v) for v in vs)
    return out


def solve_case(items, W):
    usable = [(w, v) for w, v in items if v > 0 and w <= W]
    if not usable:
        return 0
    sum_w = 0
    sum_v = 0
    for w, v in usable:
        sum_w += w
        sum_v += v
    if sum_w <= W:
        return sum_v
    n = len(usable)
    if W <= 20000 and n > 60:
        usable = prune_by_weight(usable, W)
        n = len(usable)
        sum_v = sum(v for _, v in usable)
        if sum_w <= W:
            return sum_v
    cap_cost = n * (W + 1) if W <= 2000000 else None
    val_cost = n * (sum_v + 1) if sum_v <= 2000000 else None
    mitm_cost = (1 << ((n + 1) // 2)) if n <= 34 else None

    # Frontier first where it usually wins by a wide margin: the
    # meet-in-the-middle shape and wide-capacity DP shapes. The
    # budget bounds the loss when value tracks weight.
    if mitm_cost is not None and n >= 20 and (
            cap_cost is None or mitm_cost <= cap_cost) and (
            val_cost is None or mitm_cost <= val_cost):
        ans = frontier(usable, W, budget=mitm_cost)
        if ans is not None:
            return ans
        return mitm(usable, W)
    if cap_cost is not None and W >= 2000 and n >= 100 and (
            val_cost is None or cap_cost <= val_cost):
        ans = frontier(usable, W, budget=cap_cost // 6)
        if ans is not None:
            return ans
        return cap_dp_grouped(usable, W)

    # Cheapest remaining exact method.
    best = None
    method = None
    for cost, name in ((cap_cost, "cap"), (val_cost, "val"),
                       (mitm_cost, "mitm")):
        if cost is not None and (best is None or cost < best):
            best = cost
            method = name
    if method == "cap":
        return cap_dp_grouped(usable, W)
    if method == "val":
        return value_dp(usable, W, sum_v)
    if method == "mitm":
        return mitm(usable, W)
    # Outside every stated bound (should not happen): frontier is
    # still exact, just unbounded.
    return frontier(usable, W, budget=1 << 62)


def main():
    in_dir = os.environ.get("KNAPSACK_INPUT_DIR", "/input")
    out_dir = os.environ.get("KNAPSACK_OUTPUT_DIR", "/output")
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = list(map(int, fh.read().split()))
    if not data:
        answers = []
    else:
        t = data[0]
        pos = 1
        answers = []
        for _ in range(t):
            n = data[pos]
            W = data[pos + 1]
            pos += 2
            items = []
            append = items.append
            for _ in range(n):
                append((data[pos], data[pos + 1]))
                pos += 2
            answers.append(str(solve_case(items, W)))
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers))
        if answers:
            fh.write("\n")


if __name__ == "__main__":
    main()
