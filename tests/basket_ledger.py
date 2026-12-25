"""Second ledger of the basket account, for tests only (``experiments/phase-8-m2-decisions.md``, BK7).

It is slow and simple on purpose: it counts the units of each fund and the dollars of cash, one session at a time, with
plain Python and no numpy or pandas. It imports nothing from ``src``. All the numbers can be ``fractions.Fraction``, and
then the result is exact.

Dates are ``datetime.date``. Prices and weights are dicts: ``closes[day][fund]``, ``opens[day][fund]``,
``weights[day][fund]``. ``opens`` and ``weights`` have a row only on the days with a trade.
"""
from datetime import timedelta


def interest_of(day_before, day, published):
    """Interest of one session. It walks back from the session before until it finds a published value.

    ``published`` maps a date to percent a year; days without a value are not in it."""
    look = day_before
    while look not in published:
        look -= timedelta(days=1)
        if (day_before - look).days > 5:
            raise LookupError(f"no recent rate on {day_before}")
    return published[look] * (day - day_before).days / 36500


def ledger(days, closes, opens, interest, weights, *, cost=None, fees=None, start=1000):
    """``(balances, fees)``: dollars at the close of each day from the first trade on, and the part paid at each trade.

    ``cost`` is the cost per side; ``fees`` maps each trade day to the part of the account to pay instead."""
    funds = list(closes[days[0]])
    units = {f: 0 for f in funds}
    dollars = start
    balances, paid = {}, {}
    trading = False
    for day in days:
        if day in weights:
            trading = True
            dollars += dollars * interest[day]
            worth = dollars + sum(units[f] * opens[day][f] for f in funds)
            if fees is None:
                traded = sum(abs(weights[day][f] * worth - units[f] * opens[day][f]) for f in funds)      # dollars
                bill = cost * traded
            else:
                bill = fees[day] * worth
            paid[day] = bill / worth
            rest = worth - bill
            dollars = rest
            for f in funds:
                units[f] = rest * weights[day][f] / opens[day][f]
                dollars -= rest * weights[day][f]
        elif trading:
            dollars += dollars * interest[day]
        if trading:
            balances[day] = dollars + sum(units[f] * closes[day][f] for f in funds)
    return balances, paid
