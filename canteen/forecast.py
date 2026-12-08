from datetime import datetime, timedelta


def forecast(orders, days=7):
    if days <= 0:
        return {}
    if not orders:
        raise ValueError("empty orders")

    ds = [x["ts"].date() for x in orders]
    d1 = min(ds)
    d2 = max(ds)
    span = (d2 - d1).days + 1
    all_d = []
    for i in range(span):
        all_d.append(d1 + timedelta(days=i))

    items = []
    for x in orders:
        if x["item"] not in items:
            items.append(x["item"])
    items.sort()

    m = {}
    for d in all_d:
        m[d] = {}
        for it in items:
            m[d][it] = 0
    for x in orders:
        m[x["ts"].date()][x["item"]] += x["qty"]

    wd_lists = {}
    for d in all_d:
        w = d.weekday()
        if w not in wd_lists:
            wd_lists[w] = []
        s = 0
        for it in items:
            s += m[d][it]
        wd_lists[w].append(s)

    wd_avg = {}
    for w in wd_lists:
        wd_avg[w] = sum(wd_lists[w]) / len(wd_lists[w])
    overall = sum(wd_avg.values()) / len(wd_avg) if wd_avg else 0.0

    fac = {}
    for w in range(7):
        if overall > 0 and w in wd_avg:
            fac[w] = wd_avg[w] / overall
        else:
            fac[w] = 1.0

    win = 21 if len(all_d) >= 21 else len(all_d)
    rec = all_d[-win:]

    lvl = {}
    for it in items:
        if len(rec) % 7 == 0:
            s = 0
            for d in rec:
                s += m[d][it]
            lvl[it] = s / len(rec)
        else:
            vals = []
            for d in rec:
                f = fac[d.weekday()]
                if f > 0:
                    vals.append(m[d][it] / f)
                else:
                    vals.append(float(m[d][it]))
            lvl[it] = sum(vals) / len(vals)

    out = {}
    for k in range(1, days + 1):
        td = d2 + timedelta(days=k)
        f = fac[td.weekday()]
        row = {}
        for it in items:
            v = round(lvl[it] * f)
            if v < 0:
                v = 0
            row[it] = v
        out[td.isoformat()] = row
    return out


def cooking_plan(fc):
    if not fc:
        return []
    ds = sorted(fc.keys())
    n = len(ds)
    items = []
    for d in ds:
        for it in fc[d]:
            if it not in items:
                items.append(it)
    items.sort()

    lines = []
    for it in items:
        tot = 0
        best_d = ds[0]
        best_q = -1
        for d in ds:
            q = fc[d].get(it, 0)
            tot += q
            if q > best_q:
                best_q = q
                best_d = d
        abbr = datetime.strptime(best_d, "%Y-%m-%d").strftime("%a")
        lines.append(f"{it}: cook {tot} over the next {n} days, most on {abbr} {best_d} ({best_q})")
    return lines


def mae(fc: dict[str, dict[str, int]], actual: dict[str, dict[str, int]]) -> float:
    """Mean absolute error: the average of |forecast - actual| over every (date, item) in `actual`. Done for you.

    A date or item missing from `fc` counts as a forecast of 0. Lower is better.
    """
    errors = [abs(fc.get(d, {}).get(i, 0) - q) for d in actual for i, q in actual[d].items()]
    return sum(errors) / len(errors)
