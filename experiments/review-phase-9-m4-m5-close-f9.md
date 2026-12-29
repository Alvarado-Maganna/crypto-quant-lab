# Short check of the closing of the search and its seals (Phase 9 M4 and M5)

Commit reviewed: `03eaf00fba815ca18d524481d9ea31d0602d4f14`. Range: `667ad84745a599e3415a9ced3247c7d02f3d6cc5..03eaf00fba815ca18d524481d9ea31d0602d4f14` (3 commits, 4 files).

**Verdict: approve. 0 STOP, 0 high, 0 medium, 6 low.** The seals are correct. The low findings are about the wording or completeness of the note, and one file left without a seal. None changes a rule, a counter, the queue or a seal already made. L1 to L5 touch only `experiments/phase-9-m5-settings-note.md`, which is open. L1 is the one most worth fixing before the merge.

## Blocking issues

None.

## Low findings

### L1. The marks of the chosen ideas are incomplete

- **Place:** `experiments/phase-9-m5-settings-note.md`, last section, second paragraph, "Two marks stay".
- **Why:** three of the four chosen ideas have something to declare for certain, and the fourth has a possible one.
  - 2-4 is also marked "Not blind: relative of card 39 (G5)" in `experiments/phase-9-m4-finalists.md` (section 1a) and in G5 of amendment 4. The note does not say it.
  - For 2-7, the notes of place 3 in the same file say that a helper saw a summary with results of a "study of country indices of repository.up.ac.za or core.ac.uk", without knowing which one. The study of 2-7 was read in the repository of that university, so it may be the same.
  - No decision depends on the marks, and the sealed list of finalists has them right. That is why this is low.
- **Replace** from "Two marks stay:" to "(`phase-9-m4-finalists.md`, notes of place 6)." **with:**

> These marks stay: 2-3 is "not blind" (A2 of the bench list), and so is 2-4 (relative of card 39, G5). A helper of the search saw a result of 6-12 by accident (`phase-9-m4-finalists.md`, section 8, notes of place 6), and another one may have seen one of 2-7 (same section, notes of place 3: the study is not named with certainty).

- **And replace** "That helper does not choose, and reading the studies was its task," **with:**

> Those helpers do not choose, and reading the studies was their task,

### L2. "The only one that is not mostly stocks" is not exact

- **Place:** same section, third paragraph, last sentence.
- **Why:** three of the five funds of 2-4 (SPY, EFA and IYR) have the row "broad stocks" in `experiments/phase-9-m5-settings.json`. The sentence also comes after a list of six ideas, and 1-2 gives 20 % to each of five classes, so it is not mostly stocks by weight either.
- **Replace** "2-4 stays because it is the only one that is not mostly stocks." **with:**

> 2-4 stays because, of the four chosen, it is the only one that can also hold 10-year government bonds or commodities.

### L3. The sheets of 2-2 and 2-4 give two estimates of the cost, and the note quotes only the higher one

- **Place:** same section, third paragraph.
- **Why:** all six figures of the note are in the Q5 lines. But the sheets of 2-2 and 2-4 also give about 2.7 % a year, from the highest turnover that the paper names, doubled. The 7.3 % and 6.5 % are the check made by the helper from the rule. With 2.7 %, 2-2 would look cheaper than 2-3 (3.4 %), so the reader should know which one was used. The higher one is the prudent choice, and it fits the exact rule (one month, only the first).
- **Add** after "and 0.2 % for 2-7.":

> For 2-2 and 2-4 this is the estimate made from the rule. Their sheets also give about 2.7 %, from the highest turnover that the paper names for its portfolios, doubled; the higher figure was used.

### L4. Some delegated decisions are not named among those confirmed

- **Place:** same section, first paragraph, against line 3 of the same file.
- **Why:** line 3 says that decisions 1, 2, 5 and 6 were taken by delegation, "to be confirmed by him". The note clearly confirms decision 2 (2-7). It does not name:
  - decision 1: 1-2 goes on without its 14 markets that have only closed funds. "1-2 stays among the finalists" can be read as the exception of G5 in amendment 4 only;
  - decision 5: `later` of 2-3 stays empty. This one matters more now, because 2-3 was chosen;
  - decision 6: what is pending in `src/basket_grade.py` before the card of 1-2 or 2-7. 2-7 was chosen too.
- **Add** at the end of the first paragraph, **only if the owner confirms it:**

> He also confirmed decisions 1, 5 and 6 of the section "Decisions and points for the audits": 1-2 goes on without its 14 markets that have only closed funds, `later` of 2-3 stays empty until the last month of data of its page is known, and the points of `src/basket_grade.py` are settled before the card of 2-7.

- **If he does not, add instead:**

> Decisions 1, 5 and 6 of the section "Decisions and points for the audits" are still to be confirmed by him.

### L5. The note cites a study that is not in this branch and does not say where it is

- **Place:** same section, last paragraph.
- **Why:** the figures are correct: `tables.md` of the study says "DSR >= 0.50, percentile >= 97.5". But a reader of `main` will not find the study until the other branch is merged.
- **Replace** "the door that the study of shorts and debt chose: DSR >= 0.50 and percentile >= 97.5." **with:**

> the door that the study of shorts and debt chose: DSR >= 0.50 and percentile >= 97.5 (`experiments/phase-9-short-bar/tables.md`, commit `95de5beaf6201671225bd9609d477df60ba7afb5` of the branch `feat/phase-9-short-bar`, not merged yet).

### L6. The data inventory is left out of the seals

- **Place:** `experiments/sealed-files.json`; file `experiments/phase-9-m4-data-inventory.md`.
- **Why:** it meets the same reason given for the new seals. It decided which ideas have data, and so the months that order the queue. Also, `experiments/phase-9-m5-settings-note.md` cites it by line number, so any inserted line would break those references. I found no rule that says it must stay open.
- **What to do:** this needs the owner's authorization, because it was not in his list. If he gives it, add the file to `whole`, with the sha256 taken from Git, and its lock in `.claude/settings.json`:

> `"Edit(/experiments/phase-9-m4-data-inventory.md)",`

- If he prefers to leave it open, nothing else is needed for this PR.

## What was checked and is right

**Amendment 4.** Only one sentence changed, and no rule did. The sentences of the settings note that still say "to be confirmed" (line 3 and decision 2) are older text that the new dated note answers, except for L4. I found nothing else in the branch that contradicts the new sentence.

**The note of the owner's decisions.**

- The six costs match the Q5 lines: 7.3, 6.5, 3.4, 2.2, 0.32 to 0.64 and 0.2 %.
- 6-12, 2-3, 2-7 and 2-4 are places 1, 2, 4 and 5 of `experiments/phase-9-m5-rehearsals/queue.md`, in that order. 2-2 is place 3 and 1-2 is place 6.
- "Its advantage is net of costs" is true: E3 of the rehearsal note and `src/rehearsal.py` fix the difference of Sharpe ratios after costs. Those are the costs of the invented rule, not the turnover of each idea.
- 2-3 is "not blind" by A2, and the result of 6-12 seen by a helper is in the notes of place 6. Section 7 of the finalists does say that seeing results while reading was the task of the first helpers. The published result of 6-12 will add 1, once, when it is read for its card (G3).
- G8 has 16 ideas. It asks that any idea left out, and any team, be named in writing before the first reading or run of the first group. The note does both, and it agrees with B1 and G3.
- Writing the protocol version after the four ideas does not go against G8: the first group does not wait for the second. Naming the door now, in writing, helps against choosing it after seeing results.

**Seals.**

- `whole` goes from 94 to 110 entries. `cards` (16) and `append_only` (5) are the same.
- No earlier entry was changed, removed or moved to another group.
- The 16 new sha256 were recomputed from the bytes in Git at the reviewed commit: 16 of 16 match.
- `.claude/settings.json` has exactly 16 new locks, one for each new entry. None was removed or repeated, and nothing else changed in that file.
- `scripts/check_seals.py`: 131 entries checked, 0 problems.
- None of the 16 is a card, a counter or an append-only note. I found no rule that says that one of them must stay open.
- The changed lines have no local path, user name or secret.

**To keep in mind, not a finding.** `scripts/run_rehearsals.py` reads `experiments/phase-9-m5-settings.json` and writes `queue.json` and `queue.md` in the sealed folder. The second group will need its own settings file and its own output folder. If N3 of the dated note ever applies (a mistake in the code of the rehearsals), the queue can only be written again with the owner's authorization.

## What could not be checked

- That the owner confirmed each decision, that he had first chosen 2-2, and that the author had not looked at the costs. The repository has only the note itself.
- That no price or published result was read by whoever chooses. It rests on their word.
- Which study the helper of place 3 saw (L1). The text itself says that it is not clear.
- Whether the costs estimated in the sheets are realistic. I only compared the note with the sheets.
- The study of shorts and debt. I only compared the door with its `tables.md`; I did not review its method or its run.
- The full test suite: it was running at the time, and I did not run it or read its result.
- The code, the finalists, the settings and the rules of amendment 4 were not reviewed again, as asked.
