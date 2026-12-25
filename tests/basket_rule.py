"""Second version of the rule of E1, for tests only (``experiments/phase-8-m2-decisions.md``, BK9 and BK10).

Slow and simple on purpose, with plain Python: no numpy, no pandas and nothing from ``src``. Dates are
``datetime.date``; ``closes[day][fund]`` is a price and ``interest[day]`` the return of cash in that session.
"""
from math import sqrt


def months_back(year, month, n):
    for _ in range(n):
        year, month = (year - 1, 12) if month == 1 else (year, month - 1)
    return year, month


def rule(days, closes, interest, first):
    """``{first session of the month: (held, weights, volatility)}`` for each month from ``first`` = (year, month) on."""
    funds = list(closes[days[0]])
    by_month = {}
    for day in days:
        by_month.setdefault((day.year, day.month), []).append(day)
    out = {}
    for month in sorted(by_month):
        if month < first:
            continue
        old_day = by_month[months_back(*month, 13)][-1]
        new_day = by_month[months_back(*month, 1)][-1]
        cash = 1.0
        for day in days:
            if old_day < day <= new_day:
                cash *= 1 + interest[day]
        held = {f: closes[new_day][f] / closes[old_day][f] > cash for f in funds}

        window = by_month[months_back(*month, 3)] + by_month[months_back(*month, 2)] + by_month[months_back(*month, 1)]
        previous = by_month[months_back(*month, 4)][-1]
        excess = []
        for day in window:
            total = 0.0
            for f in funds:
                if held[f]:
                    total += (closes[day][f] / closes[previous][f] - 1 - interest[day]) / len(funds)
            excess.append(total)
            previous = day
        mean = sum(excess) / len(excess)
        volatility = sqrt(sum((x - mean) ** 2 for x in excess) / len(excess)) * sqrt(252)
        factor = 1.0
        if volatility > 0.10:
            factor = 0.10 / volatility
        weights = {f: factor / len(funds) if held[f] else 0.0 for f in funds}
        out[by_month[month][0]] = (held, weights, volatility)
    return out


def changes(tables):
    """Months in which the set of funds held is not that of the month before (nothing, before the first)."""
    count, before = 0, set()
    for held in tables:
        now = {f for f, yes in held.items() if yes}
        if now != before:
            count += 1
        before = now
    return count
