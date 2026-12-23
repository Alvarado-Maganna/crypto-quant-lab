# Hit rate of the card 38 rule on invented prices (output of hit_rate.py, seed 11)

Random walks with no edge for any timing rule. 150 markets per row, 2,160 days of 4h bars.
Median [5th, 95th percentile] over markets; gain / loss = mean win over mean loss of all trades, before costs.

| Market | L | Round trips | Hit rate, before costs | Hit rate, after 20 bps | Gain / loss |
|---|---|---|---|---|---|
| Fair game (mean return 0) | 90 | 103 | 24.5 % [17.6, 30.7] | 24.5 % [17.6, 30.7] | 3.09 |
| Fair game (mean return 0) | 180 | 60 | 25.0 % [15.6, 32.5] | 25.0 % [15.6, 32.5] | 3.08 |
| Buy and hold with Sharpe 1.007 | 90 | 96 | 28.3 % [21.1, 35.7] | 28.3 % [21.1, 35.7] | 3.19 |
| Buy and hold with Sharpe 1.007 | 180 | 54 | 29.7 % [20.0, 39.5] | 29.7 % [20.0, 39.5] | 3.26 |
