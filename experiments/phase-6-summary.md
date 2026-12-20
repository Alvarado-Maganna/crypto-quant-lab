# Phase 6 summary — Finer data (4h) → pooling BTC + ETH → re-pivot

> Closed: 2026-12-20 (phase-close PR). Protocol v1.2 (`docs/evaluation-protocol.md`, sha256 `1b1a6c64be491ce3902849d3eb7eb9089db48682bd1f61e166c369c68e2f808d`); plan v1.4 = `experiments/phase-6-plan.md` (`61a5706bb7d11e88e7ed588eb04b8fe56d07d681085942fe00e41e9fbb6a7149`) + amendments 1–4 (the newest wins), none edited. No independent close review (R8 not requested by the owner).
> Labels used below: MEASURED (computed from committed data or code), ESTIMATED (preflight counts from the signal only), ASSUMED, DERIVED (calculated from other numbers under a stated assumption).
> Language: this file is in English (CLAUDE.md). The only Spanish text is the owner's decision, quoted verbatim in section 5, with an English translation right below it.

## 1. Question and analogy

**Question:** with 4h bars or, if that is not enough, by pooling BTC + ETH, does any model collect enough independent tastings (N5: ≥ 730 days and ≥ 30 effective round trips) to be gradable? If so, does it show *indications* of edge after costs ×2, walk-forward and the DSR with the true N?

**Analogy:** the restaurant that could not gather 30 tasters. **Plan A:** smaller portions, served more often (4h bars). **Plan B:** a second branch with a similar clientele (ETH); a guest there who tastes the same dish at the same time as a guest here does not count as a new tasting (overlap rule). **Plan C:** redesign the menu without cooking.

## 2. Mechanical verdict

Labels from `phase_label()` (Phase 5, unchanged); "not run — <reason>" routes as not evaluable (plan D13). Copied from the cards; nothing is regraded.

| Card | Model | Plan | Bars | Verdict | Phase label | N of the card's DSR / N_final | Reason |
|---|---|---|---|---|---|---|---|
| 31 | F6.2-4h extreme funding | A | 4h (from 1h) | refuted, firm | nothing (DSR ≤ 0.162, N = 54) | 42 / 54 | dsr_min < 0.80; pct_max_N < 90 |
| 32 | F8.1-4h ridge regression | A | 4h (from 1h) | refuted, firm | nothing (DSR ≤ 0.341, N = 54); criterion (iv) fails | 52 / 54 | dsr_min < 0.80; pct_max_N < 90 |
| 33 | F4.3-4h Donchian breakouts | A | 4h (from 1h) | refuted, at threshold, mixed | nothing (DSR ≤ 0.690, N = 54) | 54 / 54 | dsr_min < 0.80; pct_max_N < 90; mixed |
| 34 | F6.2 pooled (BTC + ETH) | B | 1d | — | not run — N5 by design (label: not evaluable) | not applicable | gate (b) fails for `f62_h30`: 13 effective round trips (counted in the joint preflight) |
| 35 | F8.1 pooled (BTC + ETH) | B | 1d | inconclusive (N5) | not evaluable (DSR ≤ 0.362, N = 64); criterion (iv) fails | 64 / 64 | 27 effective round trips (25 BTC + 2 ETH) < 30 |
| 36 | F4.3 pooled (BTC + ETH) | B | 1d | — | not run — N5 by design (label: not evaluable) | not applicable | gate (b) fails for `donchian_55_20`: 18 effective round trips (counted in the joint preflight) |

**Route:** A → B → C. No card reached "indications" or "pass", so plan C (re-pivot, no data) closed the phase. "Not evaluable" means "not enough tastings to grade", not "does not work".

**Informative numbers (MEASURED; they grade nothing):** from 1,000 USDT, with costs.

| | 31 | 32 | 33 | 35 (500 + 500) |
|---|---|---|---|---|
| OOS window | 2021-01-01 → 2025-11-30 | 2020-01-01 → 2025-11-30 | 2020-01-01 → 2025-11-30 | 2020-01-01 → 2025-11-30 |
| Final balance / buy and hold | 1,893 / 3,133 | 5,205 / 12,595 | 7,515 / 12,595 | 6,383 / 17,846 |
| Sharpe / buy and hold | 0.586 / 0.689 | 0.777 / 1.007 | 1.131 / 1.007 | 0.856 / 1.038 |
| Round trips | 43 | 53 | 82 | 27 effective |
| Max drawdown | 35.4 % | 76.6 % | 53.0 % | 74.9 % |

**Trial counters (never go down):** directional BTC ≥ 40 at the start → 42 → 52 → 54 (cards 31–33) → **64** (card 35). ETHUSDT spot directional ≥ 2 → **12** (card 35). Delta-neutral carry **≥ 1** (unchanged). Cards 34 and 36 added 0 (their main computation never started; amendment 4).

**Holdout:** never opened (`experiments/holdout-log.md`, openings table empty). The seen block (2025-12-01 → 2026-11-30) was not touched.

## 3. What was learned

- **The method worked.** Four runs (31, 32, 33, 35), each clean on attempt 1. The single preflight count stopped cards 34 and 36 without spending trials. The independent reviewers (R1–R6) worked before each seal or run and found real problems before anything ran.
- **The bottleneck moved.** In Phase 5 the problem was too few round trips. At 4h they arrived (43 / 53 / 82), and the bar said "nothing". More trades do not create an edge; they only measure it better.
- **Quick arithmetic (ASSUMED, no data; Phase 7 block 1 will measure it):** with ~6 years of data the standard error of the annual Sharpe is about ±0.41; the best of 64 random strategies lands near 1.0, and passing the DSR would ask for roughly 1.6–1.7. With 25 years, about ±0.2 and roughly 0.8. **More years and fresh trials are worth more than finer bars.**
- **Pooling similar coins adds little.** In card 35, 2 of the 10 ETH round trips counted (MEASURED); in the four variants counted in the preflight, 8 of 76 ETH round trips counted (DERIVED). The overlap rule stays as written.
- **The assumed change rate of F8.1 (0.25) overestimated round trips for the third time** (cards 26, 32 and 35; card 32: 53 real against 230.875 estimated; card 35: 25 real on the BTC leg against 38 estimated). Future preflights need a more conservative estimate (Phase 7, block 6).
- **Card 33 (`donchian_55_20`, 4h) was the best of the phase** (Sharpe 1.131 against 1.007), but it is "nothing": "almost" authorizes nothing.

## 4. Reproducibility note

- `main` at the close: `255180b47a7bc5b21f3661ed4bec2faece781c65` (merge of PR #45).
- Seals: cards 31–33 `82bd8047f09dea659b6b13f179fb8fee93cc6712`; cards 34–36 `4a8fefb757417c9ce5b851eece49c1488b63bf07` (seal 1).
- Run commits: card 31 `938aa2c`, card 32 `c0a4ed4`, card 33 `8b62522`; card 35 `473b82707f15458377ea81aa993a04994ae5e0ab` (code pin `848b42cb89070978ecc013784dcf14130bb9ebb9`).
- Amendments (sha256): 1 `9c6093f716aa9b78a2fba1a58cb65507f47fbd7b841ee3c11ce6f92530abd042`; 2 `b5b4f9fb61d9ce98fff719f3f8c745a0d154af0fc01bde6bb31d2ff4ce78a89e`; 3 `244854c176ff362378be3afb91ed3ff1c7888f8a062faaa3715672ffdd2f2325`; 4 `1e1580b1173cc1654190ac5b1a03c3dfdd2e2152aa1dd3409cd19826eb2dd895`.
- Tests: 1,196 (synthetic data only). Data files and their hashes are listed in each card; raw data is not committed.

## 5. Direction decision (owner)

Written on 2026-12-20 (~17:20 Mexico City time), **after** seeing the results of cards 31–33 and 35, with no new data and no tests (plan D8: "Nothing is run"). It does not change plan v1.4, protocol v1.2, the labels or the counters. Everything here that needs data happens **outside Phase 6**, in Phase 7, with a new plan written and committed before each step.

**The owner's words (verbatim, Spanish):**

> "Vamos con la 1, creo es barata y sencilla y nos saca de muchas dudas y nos da nuevos insights. […] Rango con cobertura antes de 2b; siento 2b ya es como una nueva season y me gustaría empezarla fresco: primero exprimir todo crypto y aprender demasiado y pulir el laboratorio. […] En una de esas igual encontramos algo muy padre o simplemente pasamos a 2b con demasiadas cosas aprendidas y construidas." · "Me late, me gustaría cazar miles de mitos, obvio nunca haciendo data snooping, vamos."

**Translation:**

> "Let's go with option 1; I think it's cheap and simple, it clears up a lot of doubts and gives us new insights. […] Range with hedging before 2b; I feel 2b is already like a new season and I'd like to start it fresh: first squeeze all of crypto, learn a lot and polish the lab. […] Maybe we even find something really cool, or we simply move on to 2b with a lot of things learned and built." · "I like it; I'd like to hunt thousands of myths, obviously never data snooping, let's go."

**What was decided:**

1. **Phase 7 = "Crypto season":** squeeze crypto, with method, in this order.

| # | Block | What it is | Spends trials? | Hours (ESTIMATED) |
|---|---|---|---|---|
| 0 | Season rules | An ordered, **sealed** list of hypotheses plus an **attempt budget** on BTC, fixed before any real data is seen. The season ends when the list or the budget runs out | No | 1 |
| 1 | Power map of the bar | **Synthetic data only:** what Sharpe a strategy needs to pass with ~6 years and N = 64, 70, 80… It only **measures**; it changes no threshold. Its result sets the block 0 budget | No (known answer, TX2) | 3–5 |
| 2 | Myth kitchen | **Synthetic data only:** popular ideas (long + short hedge at the same time, grid, martingale, averaging down, …) against the math | No | 2–3 |
| 3 | Range with hedging (owner's idea, from a video) | Exact rule written first (what support/resistance is, entries, exits, how much is hedged) → card → preflight (N5, 25 % cost gate) → single run | Yes: a mixed position uses the highest counter (BTC, 5.2.e c) | 4–6 |
| 4 | Risk on top of buy and hold (volatility targeting) | Reduce the drawdown of buy and hold; it does not try to beat it | Yes (BTC) | 3–4 |
| 5 | Freeze card 33 (`donchian_55_20`, 4h) | Frozen card with a hash. **Freezing ≠ opening:** opening the holdout is decided later, knowing that it turns the holdout "seen" for every rule (rule 5), adds +1 (rule 4) and only answers "did it collapse?" (rule 7). Not before 2027-12-01 | No (opening would) | 0.5–1 |
| 6 | Polish the lab | Gaps found at the M7 read: holdout for a "nothing" rule (A1), starting count for a new coin (A5), close "BTC on another exchange = new counter" (I9), old "≥ 21" text in the protocol (A3); a more conservative round-trip estimate; hour estimates with a 1.5× buffer; automate the run cycle | No | 3–5 |
| 7 | Season close | What was learned and what carries over to 2b | No | 1 |

   **Total: ~18–26 h** (ESTIMATED, machine time not included).

2. **"Hunt thousands of myths", without snooping:** the myth kitchen can hunt as much as it wants because it uses **synthetic data only** and adds 0 trials. A myth that is to be taken to real data **is not tested on the spot**: it enters the **next sealed list** with its exact rule and pays its trial. No "one more" during the season.
3. **Phase 8 = other markets (2b):** a new season, started clean with what was learned and built.
4. **Set aside for now:** 2a (other cryptos: they move like BTC and the overlap rule cancels them). **For when there is appetite to build:** paper plumbing (option 5). **Kept as an idea:** 1h bars, only as a hypothesis of that scale written beforehand and inside a sealed list. **Not used:** BTC on another exchange to open a new counter.

## 6. Rules carried forward

- The holdout and the seen block stay untouched; one opening per frozen rule, not before 2027-12-01.
- Cards 22–36 are not regraded or rerun.
- No rule or threshold changes after seeing results. If a threshold ever changes: a new protocol version, +1 to the counter, and only for new tests (5.5).
- Counters never go down: directional BTC ≥ 64, ETHUSDT spot ≥ 12, carry ≥ 1.
- Prompts as files; the owner merges, with a merge commit.
- **No result justifies real money.**
