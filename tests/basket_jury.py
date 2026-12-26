"""Second version of the grade of a basket, for tests only (``experiments/phase-8-m2-decisions.md``, BK11-BK13).

Slow and simple on purpose, with plain Python: no numpy, no pandas and nothing from ``src``. The accounts come from the
second ledger (``basket_ledger.py``). Random choices are not made here: the caller gives the months of each sample and
the order of the blocks.

``days`` are the graded days, ``balances[day]`` dollars at the close, ``interest[day]`` the return of cash.
"""
from math import sqrt

from basket_ledger import ledger


def daily(balances, start=1000):
    """``{day: return}`` of the full account."""
    out, before = {}, start
    for day, now in balances.items():
        out[day] = now / before - 1
        before = now
    return out


def excess_of(balances, interest):
    return {day: r - interest[day] for day, r in daily(balances).items()}


def deviation(values):
    mean = sum(values) / len(values)
    return sqrt(sum((x - mean) ** 2 for x in values) / (len(values) - 1))


def sharpe_of(values):
    values = list(values)
    sd = deviation(values)
    return None if sd < 1e-12 else sum(values) / len(values) / sd * sqrt(252)


def months_of(days):
    """The days of each calendar month, in order."""
    out = {}
    for day in days:
        out.setdefault((day.year, day.month), []).append(day)
    return list(out.values())


def shifted_balances(days, closes, opens, interest, weights, fees, s):
    """The account that uses in month (m + s) mod T the weights and the fee of month m."""
    trades = list(weights)
    new_weights, new_fees = {}, {}
    for m, day in enumerate(trades):
        target = trades[(m + s) % len(trades)]
        new_weights[target] = weights[day]
        new_fees[target] = fees[day]
    in_order = {day: new_weights[day] for day in trades}
    return ledger(days, closes, opens, interest, in_order, fees=new_fees)[0]


def share_above(rule, basket, samples):
    """Share of the samples (lists of month positions) in which the rule has the higher Sharpe ratio."""
    months = months_of(rule)
    above = 0
    for sample in samples:
        ours, theirs = [], []
        for m in sample:
            for day in months[m]:
                ours.append(rule[day])
                theirs.append(basket[day])
        a, b = sharpe_of(ours), sharpe_of(theirs)
        if a is not None and b is not None and a > b:
            above += 1
    return above / len(samples)


def same_risk(rule, basket, interest, days):
    """``(name of the account mixed, k, final balance of the rule, final balance of the basket)`` over ``days``."""
    sd_rule, sd_basket = deviation([rule[d] for d in days]), deviation([basket[d] for d in days])
    if sd_rule > sd_basket:
        name, k, k_rule, k_basket = "rule", sd_basket / sd_rule, sd_basket / sd_rule, 1
    else:
        name, k, k_rule, k_basket = "basket", sd_rule / sd_basket, 1, sd_rule / sd_basket
    money_rule = money_basket = 1000
    for d in days:
        money_rule *= 1 + interest[d] + k_rule * rule[d]
        money_basket *= 1 + interest[d] + k_basket * basket[d]
    return name, k, money_rule, money_basket


def without_best_year(excess):
    months = months_of(excess)
    blocks = []
    while len(months) >= 12:
        blocks.append([excess[day] for month in months[:12] for day in month])
        months = months[12:]
    best, best_growth = None, None
    for position, block in enumerate(blocks):
        growth = 1
        for x in block:
            growth *= 1 + x
        if best is None or growth > best_growth:
            best, best_growth = position, growth
    rest = [x for position, block in enumerate(blocks) if position != best for x in block]
    return sum(rest) / len(rest), best


def alarms(balances, start_day, start=1000):
    """Days on which the alarm sounds. For each day it looks again at the whole past."""
    history = [(start_day, start), *balances.items()]
    out, quiet = [], True
    for i, (day, now) in enumerate(history):
        past = [b for _, b in history[:i]]
        if past and now > max(past):
            quiet = True
        elif past and quiet and (max(past) - now) / max(past) >= 0.30:
            out.append(day)
            quiet = False
    return out


def month_returns(balances, start=1000):
    out, before = [], start
    for month in months_of(balances):
        out.append(balances[month[-1]] / before - 1)
        before = balances[month[-1]]
    return out


def deepest(returns):
    """Worst fall, positive, of an account that starts at 1 and earns ``returns`` one by one."""
    money = peak = 1
    worst = 0
    for r in returns:
        money *= 1 + r
        peak = max(peak, money)
        worst = max(worst, 1 - money / peak)
    return worst


def reordered(returns, order):
    blocks = [returns[i:i + 3] for i in range(0, len(returns), 3)]
    return [r for b in order for r in blocks[b]]
