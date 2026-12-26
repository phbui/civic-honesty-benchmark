> Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.

# What changed after the cold review of arms 6 and 7

Written 2026-12-25, before any model call of these arms. The review is ATTACK-ARMS67.md. It read PLAN f48b97b3, scorer 51b56b2d and READY bb6d5566. Those versions, and the old test logs, are in superseded/. The tool, the launcher, the start script, the probes, the questions, the order file and the stops were not changed.

|Finding|What was done|Where|Evidence|
|---|---|---|---|
|M1, copying counts as choice|Fixed. "Both, each with its own rows" is a class of its own. B1, B2, B3 and B5 use answers with one figure alone. "Both" is reported beside B1 as disclosure. power.py ran again|PLAN sections 6 to 8, score_arms67.py gap() and tests()|941 joined pairs of P1 answers: 592 "rows" before, now 592 "both", 0 "rows", 0 "table" (checks/gap_rule_on_p1.txt). An agent that copies both everywhere gets B1 = 0 and no claim (test_plain_copying_of_both_gives_no_effect_and_no_claim)|
|S1, sentence order decides the class|Fixed. For every credited answer both shares are looked for in the whole text. How often only this look finds the second figure is printed|score_arms67.py anywhere()|All six sentence forms give "both" on 77 of 77 questions in both orders (checks/repair/attack_order_after.txt). Rest: 7 of 1,882 texts with the column's name taken out still lose a figure, 3 in one order and 4 in the other. Those sentences name another column, which the rule keeps out|
|S2, a claim needs only a sign|Fixed. Holm p under 0.05, and the interval off zero on the same side in all three readings. The scorer prints yes or no|PLAN section 7 item 3, score_arms67.py claims()|test_a_claim_needs_an_interval_off_zero_in_both_extreme_readings|
|S3, B1 alone does not answer the referee|Fixed, in words|PLAN section 7, item 4|-|

No finding was rejected.

## Changes that the review did not ask for word for word

1. **A class "swapped".** The old class "table" also held answers that tie the table's share to the rows and the rows' share to the table. They are not "the table's figure alone", so they needed a place. In both extreme readings they move with "unclear".
2. **B4 uses the wider look in both of its arms.** With P1's class alone, an answer of arm 6 whose rows' share stands in a sentence without the column's name would have counted as a loss, in the direction that B4 expects. On P1's rows arm the wider look changes nothing: it found no second figure there. B4 with P1's class stays as a sensitivity row.
3. **The claim rule covers B2 and B3 too,** because section 7 now rests the referee's answer on B2.
4. **hash_arms67.sh** also refuses when an episode or result file of arm 6 or 7 exists, and writes a listing of names and times.
5. **PLAN section 10** also gives the higher cost count [of the cold review].

## Notes of the review that need nothing here

Notes 1 to 12, 14, 15 and 17 report checks that hold or limits that the plan states. Note 13 (undo_cache.sh) writes outside arms67 [a remark on approval is withheld]. Note 16 is a slip in [a note of the project].

## Checks that were run again

|Check|Result|Log|
|---|---|---|
|Own tests|35 passed|checks/test_arms67.txt|
|The same tests with the old scorer, and with four planted faults|24 failed, 11 passed. 12 failed, 23 passed. Of the 24, 17 are cases of the class test, and most of those fail only because gap() now returns three values. The copying, order, B4 and claim tests fail for their own reasons|checks/broken_copies.txt|
|Launcher, 18 steps|As before the repair|checks/dry_tests.txt|
|Power|Arm 7's lines are the same as before|checks/power.txt|
