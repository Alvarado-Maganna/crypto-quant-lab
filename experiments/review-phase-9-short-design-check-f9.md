# Short check of version 2 of the study of rules with shorts or debt

**Commit reviewed:** `9f0d665136a13f235b37cdbbbef6199c022f1284`, branch `feat/phase-9-short-bar`. Paths are relative to the repository.

**Verdict: request changes before the run.** STOP: 0. High: 1. Medium: 1. Low: 5.

- **The five kinds that choose the door:** I found nothing that blocks them. Doors, limit and choice rule are the same as in version 1.
- **The kind "slow" hides a trap (N1).** As written, the study would probably tell the owner that about 6 % of the bad rules pass. With a signal of the type that 6-9 uses, 14 to 20 % pass at the same door in the worst worlds.
- **The fix of N1** adds 16 cases at the end and does not change the first 204.

I used invented data only, with root seed 1 and seeds of my own. I never used 20261230 and never started the full run. The reviewed checkout was clean at the end.

## Findings to fix before the run

### N1 (high). "slow" without the condition of changes lets through many rules without skill when the signal depends on past prices

- **Place:** `experiments/phase-9-short-design.md`, V2 ("Without skill"), V3 (bullet on "slow"), V5 (5). In `src/short_bar.py`, `cells` and `draw`.
- **Touches:** the code (new cases) and the text. It does not touch the doors, the limit or the choice rule.
- **Why:** the only bad "slow" rule of the study has a signal that is independent of prices.
  - The signal of 6-9 is earnings divided by price: when the market falls, the signal rises. 6-11 uses a yield, which also moves against the price of its bond.
  - Such a rule buys more after falls. That gives no skill, because the next month is still random.
  - The random timing test moves the table in time. Many moved tables then hold weights that already contain the return of that same month, with the sign against them. Those copies look worse than they should, so the real rule looks good.
- **Measured:** "slow", memory 0.99, N = 26, DSR >= 0.50, without the condition of changes. The correlation is between the change of the signal and the return of the month before. In brackets, the upper end.

| World without skill | Percentile >= 95 | Percentile >= 97.5 |
|---|---|---|
| Design, independent signal, 19 years, mean 0.9 (2,000 worlds) | 7.95 % (9.22) | 5.55 % (6.64) |
| Correlation -0.3, 19 years, mean 0.9 (4,000) | 11.18 % (12.19) | 8.18 % (9.06) |
| Correlation -0.5, same | 14.75 % (15.88) | 10.60 % (11.59) |
| Correlation -0.7, same | 17.57 % (18.79) | 13.50 % (14.59) |
| Correlation -0.95, same | 22.98 % (24.30) | 17.62 % (18.84) |
| Correlation -0.9, 30 years, mean 0.6 (2,000) | 20.70 % (22.53) | 15.20 % (16.84) |

- **They have no skill:** the gain from timing in the -0.95 row is 0.000 % a year (standard error 0.019).
- **No candidate saves it.** With the fix below (4,000 worlds, root seed 1), the worst upper end is 17.58 % at the expected door. The lowest of the nine doors is 15.29 %.
- **Other memories do not solve it.** With correlation -0.9 at percentile >= 97.5, the worst world gives 14.6 % with memory 0.98 and 19.7 % with 0.995. The one world tried with 0.95 gives 6.9 %.
- **6-10** (half this signal, half the last 12 months) gave 6.4 % and 5.1 % in the two worlds I tried. It may be a milder case.
- **The five kinds hold.** I gave the same type of signal (memory 0.97 and 0.90, mean 0.9, fat; neutral with 0.99, 0.95 and 0.90, mean 0.3) to all five, with every condition. At percentile >= 97.5 the worst upper ends were: twice 7.02 %, tilt 4.68 %, trend 4.56 %, timing 0.77 % and neutral 0.28 %. At percentile >= 95 the worst was 8.95 % (twice).

**Exact fix in `src/short_bar.py`.** I tested it in a copy: the first 204 cases give identical results.

1. Before the line `LONG = (0.025, 0.10)`:
```python
VALUE = 0.9                                        # "value": how much the signal of "slow" moves against the return of the month before
```
2. Replace the last `return` of `cells`:
```python
    out += [case("neutral", y, n, 0.3, s, s == "premium", s == "fixed") for s in ("fixed", "premium") for y, n in both]
    return out + [case("slow", y, n, m, "value", core=False) for y, n in both for m in MEANS]
```
3. In `draw`, just before `path = lfilter(`:
```python
        if signal == "value":                                             # dear after a rise, cheap after a fall: it knows nothing about the future
            x = base + scale * z - cell["mean"] / math.sqrt(12)
            e[:, 1:] = math.sqrt(1 - VALUE ** 2) * e[:, 1:] - VALUE * math.sqrt(1 - MEMORY ** 2) * x[:, :-1]
```
4. Tests:
   - `test_the_numbers_of_the_design`: 220 cases, the list ends with `[("slow", "value")] * 16`, and `sb.VALUE == 0.9`.
   - A new test: the monthly change of the signal has a correlation of about -0.9 with the return of the month before and about 0 with the return of its own month, and the mean timing gain is 0.

**Exact text.**

- V2, end of "Without skill", add:
> One more for "slow" ("value"): its signal moves against the return of the month before (correlation -0.9, ASSUMED), as earnings divided by price does. It knows nothing about the future.
- V3, replace "If it is 10 % or less, the owner may accept a grade without that condition for them, and only for them." with:
> "value" is included in that worst upper end. If it is 10 % or less, the owner may accept a grade without that condition for them, and only for them. It would be an exception to PF8, so a protocol version has to say it.
- V8, "Version 2", add:
> The short check then measured "slow" with a signal that moves against past prices: worst upper end 17.6 % with (0.50, 97.5), and over 15 % with every candidate. So 6-9, 6-10 and 6-11 are expected to wait for "no grade".

If the owner wants a separate answer for 6-10, it needs its own case, also written before the run.

### N2 (medium). V3b is fair only if the markets are alike, and it is proposed for ideas whose markets are not

- **Place:** design, V3b, last two paragraphs.
- **Touches:** only the text.
- **Why:** 4-7 buys low beta and sells high beta, so its markets differ by definition. Commodities (5-4) also move by very different amounts. A rule that always buys the markets that move most and sells the calm ones is left with exposure to the whole market. Cash as reference does not see it, and the exchange of columns takes it for skill.
- **Measured:** no market pays more per unit of risk, and the rule simply prefers the ones that move more. 2,000 worlds each, DSR >= 0.50, percentile >= 97.5, N = 26, upper end in brackets.

| Volatility of the ten markets | Years, mean | PF7 | V3b |
|---|---|---|---|
| All 18 % | 19, 0.6 | 0.10 % (0.36) | 0.10 % (0.36) |
| 12.6 to 23.4 % | 19, 0.6 | 0.95 % (1.48) | 3.55 % (4.45) |
| 9 to 27 % | 19, 0.6 | 2.00 % (2.71) | **14.80 % (16.42)** |
| 9 to 27 % | 30, 0.6 | 2.05 % (2.77) | **19.45 % (21.24)** |

- **Exact fix.** Replace the last two sentences of V3b ("It needs that the markets could be exchanged..." to "adjusted first.") with:
> It is fair only if the markets could be exchanged with each other: here they all have the same volatility and correlation. The short check measured what happens if they differ: with volatilities from 9 to 27 %, a rule without skill that always prefers the markets that move more passed 15 to 19 % of the time. So whatever this study says, the comparison cannot be used on real markets until an adjusted version (for example, returns at equal volatility and without the exposure to the whole group) has its own study with invented markets that differ. 4-7, which chooses by beta, is out of this proposal until then.

- In the sentence before, replace "for 5-1 to 5-4 and 4-7" with "for 5-1 to 5-4".

## Low findings

| # | Place | Why | Exact fix | Touches |
|---|---|---|---|---|
| L1 | `tests/test_short_bar.py`, `test_choice` | I planted an error that leaves the "long" worlds out of the choice, and all 30 tests passed. "long" is the worst world of the pilot, so it decides which doors are left. The code is right today | Add at the end of `test_choice`: `for sig in ("long", "fixed"):` / `rows = fake(false, good)` / `next(x for x in rows if x["signal"] == sig)["count"][sb.DOORS.index((0.50, 95.0))] = [1500] * 3` / `assert sb.choose(rows) == (0.65, 95.0)` | Tests |
| L2 | Design, V3b | "If it recognizes the good ones of premium" has no number and no door, so it could be decided after the results | Replace with: "If, with the door chosen, it recognizes 10 % or more of the good ones of 'premium' (19 years, fat, N = 34) and its worst upper end is 10 % or less" | Text |
| L3 | Design, V8, last line | It says "the pilot of 400 worlds had shown the figures above", but the figures above are from the pilot of 4,000. A reader cannot tell what was seen, and when | Say which figures came from the 400. Or, if it is a typing error, write "the pilot of 4,000 worlds" | Text |
| L4 | Design, V2 | "twice" no longer says which idea it stands for. 2-5 disappeared from the text | Add under the table of the 16 ideas: "'twice' stands for 2-5, which is not one of the 16: it waits by G5 of amendment 4. Its signal looks at 6 months; here, 12." | Text |
| L5 | Design, Limits | To reach 0.40 net, the good "slow" rule needs a market whose yearly Sharpe ratio moves by 1.00 for each deviation of the signal. That is a very strong signal, and the text does not say it | Add: "The good 'slow' rule needs a very strong signal: one deviation of it moves the yearly Sharpe ratio of the market by 1.00." | Text |

## Question 1. The first review

| Finding | Resolved? | Note |
|---|---|---|
| H1 | Partly | The definition is clear and in the code, and the kind "slow" exists. Its bad worlds miss the signal of 6-9: N1 |
| H2 | Yes | "premium" and "fixed" added, and the limit of PF7 is written. The new proposal needs N2 |
| H3 | Yes | "mix", with the first market always held as reference |
| M1 | Yes, one new gap | I planted 20 errors, 10 of them from the gaps of the first review. All 10 are caught now. Of the other 10, two were missed: "long" (L1), and a shift of one month in the path of "slow", which changes almost nothing with memory 0.99 |
| M2 | Yes | Column "What the kind does not cover". See L4 |
| M3 | Yes | Said in V3 |
| M4 | Yes | "long" added, and it counts for the choice |
| M5 | Yes | Said in the tables |
| M6 | Yes | Kind of each idea, N, PF8 and weak recognition are written |
| M7 | Yes | Shorts, and results with and without fees. Upward jumps are in Limits |
| L1 | Yes | 97.5 named as the expected choice |
| L2 | Yes | Said under the table of V6 |
| L3 | Yes | In Limits |
| L4 | Yes | Column "Has 30 months with a change" |
| L5 | Yes | Table "What V5 compares" |

## Question 2. V3b

- **It does what the text says:** the columns get one exchange for all the months, 200 exchanges, the same costs, strictly below, and only for "neutral".
- **It is fair when the markets are alike.** Alone, without costs or DSR, rules without skill reached percentile 90, 95 and 97.5 in 10.05, 5.25 and 2.70 % of 2,000 worlds.
- **It is not fair when they differ:** N2.

## Question 3. "slow" without the condition of changes

Yes, it hides a trap: N1.

## Question 4. Did anything become easier?

**Not for the five kinds.**
- `DOORS`, `LIMIT`, `TRIALS`, the tie and the 19 years, fat, N = 34 of the choice are the same.
- `choose` was split into `values` and `choose` with the same arithmetic. The added worlds "long" and "fixed" can only remove doors or lower their value.
- The 0.25 definition of a change is now in the code. It changed no result of the first 140 cases.

**One thing is easier: "slow" without 30 months with a change.** The text declares it and says that it was not written blind. That is why N1 matters.

## Question 5. Protocol and amendment 4

I found no contradiction.
- The new definition of a change differs from PF8 ("resizes do not count"), but it is written as a proposal to a protocol version.
- Grading "slow" without PF8 would be an exception to it. The text of N1 says so.
- The study gives no permission, does not change real money and adds 0 trials, as G8 asks.

## Code against design, and numbers

- **First 140 cases:** versions 1 and 2 give the same values in 140 of 140 (120 worlds each, root seed 1): every count, Sharpe ratio, fall of 50 % and ruin.
- **The pilot of V8 is confirmed.** I repeated the cases that decide it (4,000 worlds, root seed 1):

| Door | Worst upper end ("trend", "long") | Good ones | Value | "slow" | "mix" |
|---|---|---|---|---|---|
| 0.50, 90 | 12.89 % | 31.1 % | over the limit | 13.28 % | 9.95 % |
| 0.50, 95 | 8.10 % | 30.1 % | 22.9 | 8.75 % | 6.14 % |
| 0.50, 97.5 | 5.35 % | 28.9 % | 24.3 | 6.12 % | 3.74 % |

  (0.50, 97.5) leads by 1.4 points. At that door PF7 recognizes 3.0 % of "premium" and V3b 40.6 %, with a worst upper end of 1.59 % in the "fixed" worlds.
- **Sharpe ratios of the good ones** (19 years, fat): 0.39 to 0.40, 0.45 for "twice", 0.33 for "mix" and 0.42 for "premium", as the design says.
- Apart from the points above, code and text say the same. By reading, I found no look-ahead, real data or secrets.

## What looks good

- The new cases go at the end, so the old streams do not move, and this can be checked.
- V8 says what was seen and which points are not blind.
- The tests are much stronger than in version 1.

## What I could not check

- The full run and its seed, by instruction.
- The real correlation between the signals of 6-9 and 6-11 and past returns. The -0.9 is assumed. At percentile >= 97.5 the upper end is still 11.6 % with -0.5, and 9.1 % with -0.3.
- The full test suite. In the reviewed checkout I ran no tests. In a copy with one harmless planted error the 30 tests of the module passed.
- I did not repeat the ladder of V6. I read its code, and the margin formula for shorts is right.
