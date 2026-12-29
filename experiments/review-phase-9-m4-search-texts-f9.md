# Review: Phase 9 M4, dated note and bench list before the search

Branch `feat/phase-9-m4-search`, commit `9e86f8f`, against `main`. The diff is only the two new texts.

I read in full: both texts, the filter, the rehearsal note, `experiments/review-phase-9-m4-notes-check-f9.md`, the plan, the starting rules, amendments 1 to 3, and protocol sections 13 and 14.
I read in part, to check facts: `experiments/trial-counter.md`, `experiments/phase-8-sealed-list.md`, `experiments/phase-7-summary.md`, `experiments/review-phase-9-m4-notes-f9.md` and `experiments/holdout-log.md`.
No web, no market data, no file changed.

**Result: 0 STOP, 0 high, 1 medium, 8 low.**

## Short answers

1. **Does the note settle N1 to N5?** Yes, all five. It changes nothing else by surprise. The new parts (count of each other reason to wait, both sets of figures kept, what happens if a card already ran) follow from the five points. Two small gaps are left: L1 and L2.
2. **Contradictions, or steps without a rule?**
   - One contradiction in outcome: M1.
   - One change to the reading order of F2 that is not declared as an exception: L3.
   - Steps with a gap: L2, L4 and L7.
3. **Does the bench list show a result, or leave an idea out because of one?** It shows no result. I found no idea left out because of a result. Some ideas recorded earlier in the repository are missing without a word (L5), and four "pieces" leave without a question of F1 (L6).
4. **Are the reasons of Parts B and C supported by F1?** Each reason written for a waiting or stopped idea exists in F1. For several waiting ideas it is incomplete, because Q1 also seems to stop them (M1). "Not a rule by themselves" is not a reason of F1 (L6).
5. **Could a result reach whoever chooses through these texts?** I found no path. There is a different leak: the first *answer* could reach the second helper (L4).

## Medium

### M1. Some ideas marked "Waits" would be filtered under F1
**Place:** `experiments/phase-9-m4-bench-list.md`, Part C (C3 and C6 clearly; C1 and C2 arguably), and the "Wait" rows of Part B.

**Why:** F1 says "If one question stops the idea and another makes it wait, it is filtered, and both are written". Q1 stops an idea when the markets, the signal, its length or a condition are missing.
- C3 "grows only as its evidence grows" does not say how.
- C6 "while its own trend is up" does not give the length of the trend.
- C1 and C2 do not define "small" or "young", and list no markets.
- In Part B, the grid, "bought on a pullback" and "absorption of orders" are named without an exact rule.

**What it changes:** the list where these ideas end, what would bring them back, and the count of Q1, which can trigger the review of F3, step 4.

**What it does not change:** no figure and no real data. No idea runs because of it. The second helper would probably notice, but it is cleaner to settle it before the first query.

**Replacement text.** In Part B, replace "They already have a reason of F1, or are not a rule by themselves. The reason is never a result." with:
> They already have a reason of F1, or are not a rule by themselves. The reason is never a result. The reasons of Parts B and C are those known today, not the final answer: Q1 to Q7 are applied to each idea, with only what this list says. If Q1 or another question also stops an idea that waits here, it is filtered and both reasons are written (F1, "Two reasons at once").

In Part C, change the header "Where it goes" to:
> Where it goes, unless a question also stops it

## Low

### L1. Two details of N1
**Place:** `experiments/phase-9-m4-dated-note.md`, N1.

**Why:**
- The plan (section 5) says that a mean given only as a compounded return counts as missing. The second helper gets the table of section 5, not that sentence, so it could answer "goes on" by mistake.
- It is not said how an idea with two reasons to wait is counted. The intraday trend has two.

**Add at the end of N1:**
> A mean return given only as compounded counts as a missing figure (plan, section 5), and the second helper is told so. An idea with several reasons to wait counts once in each of them.

### L2. Two gaps in the order of things
**Place:** `experiments/phase-9-m4-dated-note.md`, N3 and header.

**Why:**
- N3 covers a mistake found after a card ran. It does not cover one found after the list is sealed and before the first run. B1 allows a change of order then, but nobody says what may move.
- The header says which three texts the note beats. It does not say that the plan, the starting rules, amendments 1 and 2 and the protocol still win over it.

**Add to N3, after "the corrected figures are only reported":**
> If the list is already sealed but no card ran, the queue is committed again and the list is sealed again with the new order only. Its ideas, teams, members and weights do not change.

**Add to the header, after "this text wins":**
> If it differs from the plan, the starting rules, amendments 1 and 2 or the protocol, they win.

### L3. "Read first" changes the order of F2
**Place:** `experiments/phase-9-m4-bench-list.md`, Part A, "How they are searched", first point.

**Why:** F2 says that up to six studies are read "in the order in which they appear". The list puts a study that someone already knew in the first place, in six of the ten places. It is written openly before the search and does not depend on a result found in it, so I see no bias problem beyond "not blind". But it is an exception, and the filter does not have it.

**Replace the first point with:**
> - They use the queries of their place and its limit of six studies. There are no extra ones. The study named here is read first and is one of the six: this is the only exception to "in the order in which they appear" (filter, F2). The other five follow that order.

### L4. The second helper could see the first answer
**Place:** `experiments/phase-9-m4-bench-list.md`, Parts B and C ("the second helper judges them too").

**Why:** A2 and F3, step 3 ask for a second helper who does not know the first answer. Here the answers ("Wait", "Stopped by Q1") are in a committed file. If the short sheets copy the reason as a verdict, or the helper opens this file, the check is lost for these ideas.

**Add to Part B, after the introduction:**
> The sheet of these ideas has the facts (rule, markets, how often it decides, data), never the words "waits" or "stopped". The second helper does not get this list and is told not to open it.

### L5. Ideas recorded earlier that are not in the list
**Place:** `experiments/phase-9-m4-bench-list.md`, whole list.

**Why:** `experiments/phase-7-summary.md` (section 6) records ideas of the same notebook that I do not find here:
- market mood and news;
- the EMA 9 > 21 > 50 trend on BTC, buying the pullback;
- pressing winners with fewer, larger moves;
- the same rule on other coins.

`experiments/trial-counter.md` also names the 101 formulaic signals, and municipal bond closed-end funds at the end of the year (perhaps inside A4 or A5). I see no sign that a result removed them. By their descriptions most would wait or be stopped. But A2 says "No idea is thrown away", and nothing can be added after the commit of the finalists.

**Add a row to the table of Part B** (the owner confirms it against his notes):
> | **Recorded before, with no place in the search.** Market mood and news; pressing winners with fewer, larger moves; EMA 9 > 21 > 50 on BTC, buying the pullback; the same rule on other coins; the 101 formulaic signals | The first two have no exact rule (Q1). The next two are on coins. The last one needs shorts |

**And add to the introduction:**
> Municipal bond closed-end funds at the end of the year are part of A5.

### L6. "Not a rule by themselves" is outside F1
**Place:** `experiments/phase-9-m4-bench-list.md`, Part B, last row.

**Why:** the volatility dial, the meter of the climate, round numbers and extreme funding as a brake leave without a question, without a list of F4 and without the second helper. Card 31, a relative of the last one, ran and was labelled "nothing", so a reader could wonder whether a result removed it. The reason given (pieces of another rule) is fair, and it fits the fourth list of F4.

**Replace the reason cell with:**
> Pieces of another rule: alone, they do not say what to buy or when. They are written in the list of F4 "left out", with this reason. No result was used

### L7. Part B does not say what would bring each idea back
**Place:** `experiments/phase-9-m4-bench-list.md`, Part B.

**Why:** A2 and F4 ask for it. Part C has it and Part B does not.

**Add after the table:**
> **What would bring them back:** for those that wait, what the reason names (a grade in the protocol, a row in the table, the data, or a phase with coins). For Q1, a written rule with nothing left to the eye. For Q7, nothing on the same history (R1, lock 2).

### L8. The "not blind" mark is missing or doubtful in Parts B and C
**Place:** `experiments/phase-9-m4-bench-list.md`, Parts B and C.

**Why:**
- The list defines "not blind" as having read a result of the idea **or of a close relative**, by the author **or the owner**. Part C only says that the author read no result "of them".
- C4 (one simple rule on many markets) is close to Moskowitz, Ooi and Pedersen (2012) and to card 39. C6 is called "Relative of card 39". Both results were read.
- Part B has no mark at all, although the counter shows that results of several of its ideas were read.
- C4 and C5 enter the search, but the sentences about "no exact rule" and "the same questions" are only in Part A.

The mark decides nothing, so this is only honesty of the record.

**Replace "The author has read no published result of them." with:**
> The author has read no published result of these exact versions. C4 and C6 are marked "not blind", because results of close relatives were read (card 39 and the studies of trend in many markets). C4 and C5 follow the rules of Part A: if no study has an exact rule, Q1 stops them, and Q7 is applied to them too.

**Add to Part B:**
> All the ideas of this part are treated as "not blind".

## What looks good

- N2 closes the case where the main version was not kept, and still says "Never the one that earned most".
- N3 applies the correction to all ideas with the same seeds, keeps the first figures, and separates a correction from a change of rule.
- N4 agrees with C2 of amendment 3 and with protocol 2.2. N5 agrees with the seed formula of E6.
- The bench list adds no query, asks for no result, and does not put known ideas last.
- C5 judges only old markets, and no rule on minimum history changes.
- `scripts/check_seals.py`: 115 entries, 0 problems.
- The sha256 of the two texts, taken from Git, are `3ec6aec12d7d949fe6272933878efc6ece475132926087895f6cdb9e411b7b8d` (note) and `8289e49d29c2cf3f12e027a55d20d378bb033e51868e1117c3658a191e3dab06` (list).
- No data, no secrets, English everywhere, only ASCII characters. Look-ahead, costs and leakage do not apply: there is no code and no result.

## What I could not check

- The bench of the owner, which is outside the repository: whether the list is complete, and what he or the author had read. L5 rests only on what the repository records.
- The content of the named studies. From memory only, not verified: Daniel and Moskowitz (NBER 20439) is about crashes of a long-short momentum strategy, so it may have no rule for "buying after a panic, in broad groups" (A3). The list already covers that case: the other studies of place 3 are read, and Q1 stops the idea if none has a rule.
- Whether Part B ideas have an exact rule in the notes of the owner. If they do, that part of M1 falls.
- The search itself, the sheets and the program that looks for words of performance: they are not in the diff.
- I did not run the test suite.

**Verdict:** request changes, small ones. M1 should be settled before the first query. The low findings can go in the same edit or in a dated note, and none of them has to stop the search. L3, L4 and L5 are only useful if they are done before it starts or, for L4, before the second helper is launched.
