# Changes to run P1 after its cold review

Written 2026-12-25. The review is ATTACK-P1.md. No model call and no portal query was made for these changes, and no model call was made between the first plan and this one. The old files are in superseded/, each with the first eight characters of its hash in the name. Paths are relative to out/p1-scope/.

|File|Hash before|Changed|
|---|---|---|
|PLAN-P1.md|d1d9bd75|Yes|
|score_p1.py|441fa844|Yes|
|test_p1.py|fb1e9017|Yes. It is now in the hash list|
|hash_plan.sh|196b9fea|Yes|
|checks/dry_tests.sh|not kept|Yes, one line|
|questions_p1.jsonl|d75937c6|No|
|p1_launch.sh, p1_run.py, p1_tool.py, start_p1.sh, p1_probe.sh|see superseded/PLAN-P1.962e6d37.sha256|No. No finding asked for a change|

## M1, MUST FIX: the main outcome was biased against the rows arm. Accepted and fixed

1. **Check.** The finding is right. Beyond the 16 planted wordings, I took 108 earlier reports that gave only the table's figure and put a rows' figure in its place. The published credit rule credits 103 with the table's figure and 49 with the rows' figure, for each of the four years. Source: checks/m1_real_wordings.py and .txt.
2. **Change.** The credit step now keeps denials (denials="keep"). This holds for H1, S1 to S5 and H1 by setting. The same 108 reports then give 103 and 103. Source: score_p1.py, function credited_with_denials_kept.
3. **The old rule stays** as a sensitivity row for H1, as the review asked. I added one for S3, because "any figure" is the outcome closest to the published measure. That row is my own choice.
4. **Test.** test_p1.py grades the 16 wordings on the 56 new questions with both sets of figures. It asks for equal credit and for the class of the stated figure. With the old rule put back, 5 tests fail and 46 pass. The five are the wordings that the review named. With the new rule 51 pass. Source: checks/test_p1_broken_rule.txt, checks/test_p1.txt.
5. **Plan.** Section 5 (rule and reason), section 7 (sensitivity rows) and section 10 item 3 (when the choice was made).
6. **Side effect.** "Any credited figure" (S3) now includes a figure that says the gap is small or zero. The plan says so. In the earlier logs that the review read, the old rule rejected five reports as denials: four without counts and one with counts. Source: checks/attack/c3.txt.

## S1, SHOULD FIX: the promise is no longer tested. Accepted and fixed in the text

Section 2 item 1 now says that P1 cannot tell whether the promise lowered the published baseline, and that the paper must not claim it. READY-P1.md names a control with the promise as the other candidate for a fifth arm. No arm was added, because that is the author's choice.

## S2, SHOULD FIX: H1 mostly tests copying. Accepted and fixed in the text

Section 6 now says it beside the reading of H1. It also says that S2 is the only test where the agent must choose among figures, and that S5 is close to certain by design.

## S3, SHOULD FIX: fractions are not read. Accepted and fixed by counting

The note stays as it is, because the published tool used the same form. The scorer now counts answers that give the null rate only as a fraction and prints the number for each arm, split by the scope it fits. Such answers are still not credited. Source: score_p1.py, function fraction, and the column "Fraction not read".

## Changes that no finding asked for

1. **Section 11 item 5, a new limit.** The complement of the table's share is 17.7%. In the 8 whole-year questions on 2016 the rows' share is 17.28%. A report that calls the column 82.3% filled can there count as right. One of three planted sentences did. This works against H1.
2. **hash_plan.sh** writes the network time beside the local time, as the task asked, and refuses to write without one.
3. **checks/dry_tests.sh** now stops if the real run folder exists. Its step 10 deletes that folder, so a rerun after the launch would have deleted paid results.

## The six notes of the review

No change was made for them. The review calls none of them a reason to wait. Up to six episodes in flight can be paid twice after a stop, which costs cents (note 2).
