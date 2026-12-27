# Phase 9 starting rules

Decided by the owner on 2026-12-27, at the close of Phase 8 and before the search of M4 (what had already been seen is in section 7 of the
plan). R2 and R3 were completed the same day, after the review of the plan. They look forward only: no card is
re-graded, card 39 included, and no threshold or label of protocol v2.0 changes. Where the protocol is stricter, it wins. The Phase 9
plan takes them in and is sealed with them before the search starts.

## R1. A team may be studied as one hypothesis

**Studied, not adopted.** Today every strategy has to earn its label alone, and a team of modest strategies that differ from each other can be
easier to recognize than any of its members. The first module of Phase 9 measures, with invented data only, how many good teams a team
grade recognizes and how many without skill it lets through. Nothing is graded this way on real data until the study is reviewed, the
owner approves it, and a new protocol version defines the grade, with its trials (protocol 5.5). The door for a single strategy stays as it is. Four locks hold whatever the study says:

1. Members and weights are written before the run, chosen by reason, by published evidence and for being different.
2. No rule that the lab already ran on the same history enters, whatever its label or the reason given, and neither does the same rule with other settings.
   Card 39 does not come back.
3. The team must beat its own basket, always held, at equal risk.
4. The contribution of each member is reported, and no member changes after the result. The study proposes, before any real data, how many trials a
   team adds. Until a protocol version fixes it, the team adds 1 and each member whose own result or contribution is shown adds 1.

The study must include markets that pay well without any skill, crises in which everything falls together, returns with fat tails, members of
different kinds, and teams in which some members have no edge. The upper end of the 95 % interval of the false passes stays at 5 % or less in
every world without skill. This is stricter than the study of Phase 8, which used the point estimate.

## R2. Can the bar see it? The 50 % rule

Before an idea is run on real data, a rehearsal with invented data asks how often the bar would recognize it with the years of data that exist.
**Below 50 %, the idea is not run:** it waits on the bench, with its history unspent, until there are more years, more markets or a team
that may take it (R1).

- **When:** for finalists only, once their published results have been read and counted (R3, step 2).
- **What the rehearsal gives:** the smallest advantage over the basket that the bar recognizes at least 50 % of the time. It tries a fixed grid of assumed
  advantages, written in the plan before any published result of Phase 9 is read.
- **What it is compared with:** the published advantage of the rule **over its own basket, reduced by 60 %**; not its total Sharpe ratio. The idea
  goes on only if this number is at least the one of the rehearsal. It is never a parameter of the study (protocol 5.1), and no result of the lab is
  ever reduced.
- **Which published figure:** the advantage is taken after costs. If the study gives it before costs, or after costs lower than those of the lab,
  what is missing is taken out in the way the plan says. If there are several figures for the same rule, the lowest one is used.
- **Fixed for every idea, in the plan:** "recognize" means the label "indications" or "pass" under the protocol in force, with N = the counter after
  the card. The advantage is a difference of yearly excess Sharpe ratios. The plan has one table with the settings of each kind of
  market, written before the search. An idea takes the rows of its markets, with its own years of data and number of markets, and nothing else changes. There is one rehearsal per idea, and it is not repeated with other settings.
- **If the study does not give the advantage against its own basket,** the plan gives one single way to work it out, written before the
  search. It uses only figures of the study and no real prices, and in doubt it gives the lower number. If that way cannot be used, the idea waits.
- Why 60 %: McLean and Pontiff (Journal of Finance, 2016) report, for 97 predictors of stock returns, portfolio returns 26 % lower out of
  sample and 58 % lower after publication. Read in the abstract, not verified here. Those portfolios are long-short, so it is a guide.
- The 50 % is a judgement of the owner, not a measurement.
- Ideas with 30 years of data or more are preferred. It is not a requirement.

## R3. Filter first, scoreboard later

How published results count from now on. Protocol 5.2.f and PF6 say how a counter opens. For later readings, 5.1 taken literally leans towards counting
them, and this rule settles it that way.

1. **Blind filter.** A helper reads each study and hands over only the exact rule, who pays and why, the years and kind of data, the costs, and how
   it differs from the others. It leaves out every figure or phrase about how much the rule earned. Whoever chooses sees nothing else. An idea
   dropped here adds 0. **The helper does not choose:** it hands over every study it read that has an exact rule, and a list of the ones it left out with the
   reason, which can never be the result. The searches and both lists are saved in the repository.
2. **Results of finalists only.** The list of finalists is committed before the first result is read. Each published rule whose result is read adds 1 to the counter of its return stream, chosen or not, before any card
   is sealed. They are part of the N of the DSR of every card sealed after that. Once per rule, whatever the source, the window or the funds, as in the sealed list of Phase 8.
3. **Accidents count.** A result seen without looking for it adds 1 too. In doubt, it adds. There is no exception like OE1 of card 39.
   The 4 doubtful results of OE1 came before this rule and are not added by it; a Phase 9 card on that counter also reports its DSR with them.
4. Long-short results are listed and not counted, except those that use the same signal as the candidate (PF6).

## R4. Signals to review the course

Each one asks for a **review**; none changes a rule by itself. The numbers of this table may be changed only at the close of a phase. A review never
changes the bar: that needs protocol 5.5. The streak starts at 0 with the first card of Phase 9, and cards that did not run do not count.

| Signal | When | What is reviewed |
|---|---|---|
| Streak | 5 cards in a row without "indications" | Where ideas come from, and the bar |
| Time | A part takes more than twice its estimate, waits apart | The way of working |
| Repetition | The same mistake twice | The rule that should have stopped it |
| Search | More than half of the ideas of one search do not reach the 50 % of R2 | Where we search, and with what data |

## R5. Who starts a run

In `CLAUDE.md`, "Running things on this machine", from the merge of this change. In short: the run of a card with real data needs the owner's
yes, written in Claude Code as a message of its own, for that card and that commit; any other run that reads real data needs a yes too. If this line and `CLAUDE.md` differ, `CLAUDE.md` wins.
