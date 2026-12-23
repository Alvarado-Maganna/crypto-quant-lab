# Synthetic counts (output of counts.py, seed 7)

Invented prices. Round trips over 2,160 days: median [5th, 95th percentile]. In = mean time in the market.
No return was computed.

| Filter | Definition |
|---|---|
| F0 | no filter |
| F1 | first idea: 2 separate touches of each level, counted from the bar after the last break |
| F2 | 2 separate touches of each level, not reset by a break |
| F3 | 1 touch of each level, counted from the bar after the last break |
| F4 | as F1, but separate = the opposite zone was touched in between |
| F5 | after a break, wait until a close with z >= 0.50 |
| F6 | RB3 alone: after a break, wait until a close with z > 0.20 |
| F7 | the middles of the two halves of the window differ by at most 0.20 of the range |
| F8 | F7 and F5 |
| F9 | the lowest low is at least L/2 bars old |
| F10 | the lowest low is at least L/4 bars old |
| F11 | 2 separate touches of the support, not reset by a break |
| F12 | F11 and F5 |
| F13 | RB2 alone: a touch of the support and a later close with z >= 0.50 |
| F14 | CHOSEN: RB2 and RB3 (F13 and F6) |

## Random walk, log drift 0 (300 markets)

| Filter | L = 90 | In | L = 180 | In |
|---|---|---|---|---|
| F0 | 351 [299, 400] | 47% | 238 [192, 296] | 49% |
| F1 | 28 [20, 36] | 3% | 16 [11, 23] | 3% |
| F2 | 72 [56, 88] | 8% | 49 [36, 64] | 9% |
| F3 | 71 [63, 79] | 10% | 38 [32, 45] | 10% |
| F4 | 16 [10, 22] | 2% | 8 [5, 14] | 2% |
| F5 | 79 [69, 89] | 11% | 43 [36, 50] | 11% |
| F6 | 150 [135, 169] | 26% | 85 [72, 99] | 28% |
| F7 | 153 [132, 179] | 20% | 101 [80, 126] | 21% |
| F8 | 68 [58, 77] | 9% | 37 [31, 44] | 9% |
| F9 | 69 [60, 78] | 10% | 37 [31, 43] | 10% |
| F10 | 106 [94, 118] | 16% | 56 [48, 65] | 17% |
| F11 | 156 [135, 179] | 20% | 103 [84, 124] | 22% |
| F12 | 76 [66, 85] | 10% | 42 [36, 49] | 11% |
| F13 | 159 [138, 183] | 20% | 103 [85, 124] | 22% |
| F14 | 103 [90, 115] | 15% | 58 [48, 69] | 16% |

## Random walk, drift of buy and hold (300 markets)

| Filter | L = 90 | In | L = 180 | In |
|---|---|---|---|---|
| F0 | 303 [257, 351] | 42% | 191 [152, 246] | 42% |
| F1 | 28 [21, 35] | 3% | 16 [10, 22] | 3% |
| F2 | 67 [51, 82] | 8% | 43 [30, 60] | 9% |
| F3 | 68 [60, 77] | 10% | 36 [30, 43] | 10% |
| F4 | 16 [9, 22] | 2% | 8 [4, 14] | 2% |
| F5 | 76 [66, 86] | 11% | 40 [34, 49] | 11% |
| F6 | 138 [120, 157] | 24% | 75 [61, 91] | 25% |
| F7 | 144 [119, 165] | 19% | 90 [71, 111] | 20% |
| F8 | 65 [56, 75] | 9% | 35 [29, 42] | 9% |
| F9 | 65 [57, 74] | 9% | 35 [29, 42] | 10% |
| F10 | 98 [86, 110] | 15% | 50 [42, 61] | 15% |
| F11 | 144 [123, 167] | 19% | 91 [73, 111] | 20% |
| F12 | 73 [63, 83] | 10% | 40 [33, 48] | 11% |
| F13 | 146 [126, 169] | 19% | 92 [73, 112] | 20% |
| F14 | 98 [84, 109] | 14% | 53 [44, 65] | 15% |

## Share of the moments near the support that the filter accepts

| Filter | Fall, L = 90 | Fall, L = 180 | Range, L = 90 | Range, L = 180 |
|---|---|---|---|---|
| F0 | 100% | 100% | 100% | 100% |
| F13 | 25% | 22% | 69% | 86% |
| F6 | 37% | 33% | 68% | 75% |
| F14 | 17% | 14% | 53% | 68% |

Fall: random walk with log drift −1.5 per year (100 markets). Range: log price pulled to a fixed level,
half-life 15 bars, standard deviation 6 % (25 markets). Both ASSUMED.
