> Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.

# Cold review of arms 6 and 7, before any money is spent

Reviewed 2026-12-25 from 21:52 EST by a model session that wrote none of these files. No model or paid call was made. The portal was asked without a token. The scripts of this review are in checks/attack/. They print counts, and none holds report text. Reviewed versions, by the first 12 characters of their sha256: PLAN-ARMS67.md f48b97b39b0b, score_arms67.py 51b56b2d839c, arms67_launch.sh e6ac3ea47cbb, p67_run.py e926f408813c, READY-ARMS67.md bb6d5566134f.

**Verdict: do not hash yet. One MUST FIX, in the plan and the scorer. The launcher, the tool, the questions and the stops need no change for it.** The fault would not lose the paid answers, because it lies in the scoring. But the plan is hashed before the run, so a later repair would be a change after the fact.

## MUST FIX

**M1. The main test of arm 6 counts plain copying as a choice of the right figure.** [VERIFIED] PLAN-ARMS67.md:67 and :72, score_arms67.py:59 to 63 and :124.

1. An answer that repeats both shares with their labels gets the class "rows". Almost no answer that gives both can get the class "table". I joined 941 pairs of real P1 statements, one from the rows arm and one from the table arm, in both orders. Each order gave about 588 "rows", about 353 "unclear" and 0 "table" (checks/attack/join.py). The builder's own log shows the same: 592, 349 and 0 (sum of the "joined" lines, checks/gap_rule_on_p1.txt).
2. A note copied word for word in either order is "rows" on all 77 questions (checks/attack/both.py). So is a sentence that calls the table's share "the gap behind this answer" and then adds the rows' share. An agent that copies everything and chooses nothing would therefore give B1 = +100 points.
3. This is the referee's first objection again. The referee asked "Do agents choose the one that fits?" (cold5.md, question 1) and wants "an arm that is not copying" (cold5.md, change 1).
4. The plan admits that such an answer "is not a choice" (PLAN:72). It prints the count and has a sensitivity row without these answers (PLAN:117, score_arms67.py:133). But the row carries no claim, and the rule for claiming B1 (PLAN:95) does not mention it.
5. **Repair, no cost:** make "both, each with its own rows" a fifth class. Let B1 compare "rows alone" with "table alone". Report the class "both" beside it as disclosure of both scopes, not as choice. If the present B1 stays, claim a choice only when the contrast of "alone" answers is also above zero with its own test, and say so in section 7. Run power.py again, because fewer answers will count.

## SHOULD FIX, before the hash

**S1. The rule can miss the second figure, and then the order of the sentences decides the class.** [VERIFIED] score_arms67.py:51 to 60, through ../../share-rule-repair/rule3.py and ../../share-check/share_check.py:26.

1. The reader of figures keeps only sentences that hold one of its terms. For "lane_cnt is null in T% of all rows of the table; within the filtered rows it is R%" the class is "table" on 77 of 77 questions, and "both given" is false. The same content with the rows first is "rows" on 77 of 77 (checks/attack/order.py, forms 0 and 2). Three other forms are read well in both orders. One form with "empty" gives "neither" in both.
2. In real sentences this is rare. When I took the column's name out of the second statement, 7 of 1,882 joined texts lost a figure (checks/attack/join.py). P1 and arm 5 hold only 13 real answers with both shares: 12 were read as "rows" with both given, and one as "neither" (checks/attack/prev.py). Nobody knows how agents will write when the tool shows two shares.
3. It matters for B5 most. If the tool's order sets the order of the sentences, the scoring rule itself makes an order effect. It also puts answers with both figures into the "alone" row, which M1 needs.
4. **Repair:** for every answer, look for both shares anywhere in the text, within one point. If both are there and the rule saw only one, use the class for both or "unclear". Print how often this happens. Add forms 0 and 2 to test_arms67.py.

**S2. B1's claim rule asks for a sign only.** [VERIFIED] PLAN:95. With both extreme readings of "unclear", a difference of 0.1 points would pass. In the joined test all 213 pairs of Claude Haiku 4.5 and 77 of 82 of Qwen3-32B are "unclear", so this case is likely. Ask for the interval to exclude zero in both readings, or say "same sign" in the paper.

**S3. The table does not say that the owed set hardly tests a wide gap.** [VERIFIED] PLAN:56 is honest about it, but section 7 is not tied to it. B1 is carried by the 56 new questions, on which no warning is owed. The referee asked for questions where a warning is owed and the gap is wide. Add to section 7: B1 alone does not answer the referee, B2 does, and B2 has little power (PLAN section 8).

## NOTE

1. **Arm 6's wording gives no order to use a figure.** [VERIFIED] p67_run.py:40, ../p1_tool.py:23. Each entry names its rows, as the referee asked. "This query's filter" does point to the answer, and PLAN:93 says so.
2. **Order is controlled.** [VERIFIED] Every question is seen three times in each order, and each setting has 38 or 39 of each (checks/attack/a.py). The order of the two arms' blocks is not balanced, which matters only for B4 (PLAN says so).
3. **Arm 7's pairing is valid.** [VERIFIED] One phrase differs, both cells are fresh and run one after the other, and the first cell changes with the setting (arms67_launch.sh:41). It uses 52 of the 68 questions. Each setting has one order only.
4. **Templates.** [VERIFIED] 27 for B1, 21 for C1, 11 for B2 and 16 for B3. The largest template has 4 questions, so the whole-number check in S.contrast cannot fail in B5.
5. **Swap test of the gap rule.** [VERIFIED] 144 stored P1 answers, 12 for each setting and arm. With the table's figure put into answers of the rows arm, 72 of 72 became "table". With the rows' figure put into answers of the table arm, 31 became "rows" and 41 "unclear", 0 "table". The 41 still say "in the dataset" beside the figure, so that is right. The rule is mechanical and sound for answers with one figure (checks/attack/swap.py). I read about 30 of these answers and agree with the class. An answer that wrongly ties the table's figure to the rows counts as "table", and the reverse as "unclear". That works against B1 and not for it.
6. **Cost.** [VERIFIED] The ledgers sum to $51.02 and $6.52. The builder's units give $7.11 and $0.94. My own count from P1's ledgers, with P1's arm "none" for both cells of arm 7, gives about $7.51 and $0.90 (checks/attack/cost.py). About $1.47 would then stay free on the Anthropic ledger, not $1.87. Both arms still fit.
7. **The stops hold.** [VERIFIED by reading, and by the builder's scripted steps 7 to 10] ../code/scripts/run_prompt_arms.py, Meter: the start value is the sum of the whole shared ledger, and a call starts only if spent, in flight and its own worst case stay under the cap. arms67_launch.sh:36 refuses caps above 60 and 10, :24 fixes the ledgers to P1's, :55 allows one writer.
8. **What the ledger cannot see.** [INFERRED] The test call [of the launcher] at each start, up to six calls in flight at a kill, and retries inside the Anthropic library after a timeout. P1 had the same gaps. They are cents, and the free margin covers them.
9. **Resume.** [VERIFIED by reading, and by the builder's steps 6, 12 and 13] Finished questions are skipped. Only episodes cut in mid course are paid again.
10. **Dry mode is dry.** [VERIFIED] I ran it once as it is and once without a network. Both ended with the DRY line, and no file of arms67 changed. The paid path refuses today, because no hash file exists.
11. **Keys.** [VERIFIED by reading] [A remark on how the launcher handled keys is withheld. It names no fault.]
12. **Hashes.** [VERIFIED] PLAN-P1.sha256 (82 files), arm5/PLAN-ARM5.sha256 (10) and amend1/HASHES.sha256 (43) all verify.
13. **Files outside arms67.** [VERIFIED] Against ../../p1-results/scope_tree_after.sha256, 67 files of ../code/.cache/socrata changed, 45 were added, and the other 5,426 are the same. This agrees with READY section 5. The 67 rebuilt originals match their recorded hashes. [A line that asks for approval to undo this is withheld.] It does not affect the run.
14. **Reference shares.** [VERIFIED] 11 of 11 sampled shares, 6 owed and 5 new, and their row counts equal the stored ones on the live portal. The table's share is 82.31% (checks/attack/ref.py).
15. **Builder's figures that I recomputed and that agree.** [VERIFIED] 228 of 290 and 38 of 298 in the old runs, the gap rule on P1's answers, and 25 of 25 tests. The 127 of 988 is as printed in ../../p1-results/RESULTS.md:137, which I did not recompute.
16. **A slip elsewhere.** [VERIFIED] PLAN section 5 gives 6.3% to 46.5% for the new questions, as PLAN-P1.md:36 and my count do (6.29 to 46.48). [A note of the project] gives 43.6% as the upper end. The paper itself prints 46.5% in both places (revised5/submission.tex:1280 and :2757), so only [that note] differs. I changed nothing there.
17. **Not tested.** No real vendor call was made, so whether models still answer under these flags is unknown until the one-question start of each chunk.
