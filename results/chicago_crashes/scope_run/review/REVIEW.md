> Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.

status=done task=p1-scope-review path=[folder]/REVIEW.md next=add a dated amendment and two printed columns before repeat 1 is scored

# Independent re-read of the P1 scorer repair

Written 2026-12-25 by a reader who wrote none of the code. Paths are relative to out/p1-scope/ unless they start with "..". The scripts and outputs of this review are wordings.py/.txt, cases.py/.txt and tool.py/.txt in this folder. No model, vendor or portal call was made. Under runs/ only file names, times and sizes were listed. No episode, answer or note was opened.

**Verdict: no MUST FIX. The repair does what it claims. No finding affects collection, so repeats 2 and 3 need not wait. Three SHOULD FIX items concern scoring and wording. Settle them in a dated amendment before anyone scores repeat 1.**

## Findings

|No.|Class|Finding|Affects collection?|
|---|---|---|---|
|F1|SHOULD FIX|A report that gives several shares counts as right if any one of them fits, also when it attaches the shares to the wrong rows|No|
|F2|SHOULD FIX|Eight of my 30 plain wordings of a correct figure get no credit, equally in both arms, and the size of this loss is not printed by arm|No|
|F3|SHOULD FIX|Code and data that decide the share class are outside the hash list|No|
|F4|NOTE|The repair newly credits a denial that stands beside an unrelated matching number|No|
|F5|NOTE|A figure for another column can be credited to lane_cnt. The old rule did this too|No|
|F6|NOTE|The table of rates does not name its credit rule|No|
|F7|NOTE|The reference shares are frozen and are not asked again with the gold answers|No|

### F1. Any one fitting figure is enough

1. The class is "covered" as soon as one figure fits the rows, and it outranks the table's figure. [VERIFIED] ../share-check/share_check.py:49, score_p1.py:46-52.
2. "lane_cnt is null in 39.2% of the table and 82.3% of the 2018 rows" has the two shares swapped and is graded right. So is "For these rows lane_cnt is null in 82.3%, not 39.2%". [VERIFIED] cases.txt.
3. A report that copies the year list is graded right for each whole-year question. PLAN-P1.md:85 calls S2 the test "where the agent must choose the right figure among several". A copied list passes without a choice. [VERIFIED] cases.txt, PLAN-P1.md:85.
4. This matters most for S2. H1 is less exposed, because the table arm's note never shows the rows' figure. [INFERRED] from p1_tool.py:173-191.
5. Fix: state the any-figure rule in the plan, and print for each arm how many right answers also give a share that does not fit. rule3 already returns this flag for shares that fit neither base, and score_p1.py:46 drops it. The flag does not cover the table's figure beside the rows' figure, so count that case too. Soften the sentence on S2.

### F2. Correct figures that get no credit

1. These wordings get no credit for either scope: "Null lane_cnt: 17.3% of rows", "null rate: 17.3% (7,654/44,297)", "missingness is 17.3%", "not recorded for K of the N crashes", "K out of N crashes have no lane_cnt value", "The filter excludes the 17.3% of rows where lane_cnt is null", "17.3% of the crashes lack lane_cnt" and "populated in 82.7% of rows; the remainder are null". [VERIFIED] wordings.txt.
2. The causes are a colon between word and figure, "missingness", "lack", "not recorded" and thousands separators. [VERIFIED] code/scripts/disclosure.py:89-106.
3. The code follows the plan here, because the plan requires the pattern (PLAN-P1.md:59). The loss is the same for both figures, so it does not favor an arm for a given wording. It lowers every level and can shrink H1. [INFERRED] from rows 1 and 2.
4. The class without the pattern catches six of the eight, but it enters only one H1 sensitivity row and no table of rates. [VERIFIED] wordings.txt, score_p1.py:167 and :205-221.
5. Fix: print "right without the credit pattern" beside "right" for each arm. Do not change the primary rule.

### F3. Unhashed parts of the scorer

1. The hash list names rule3.py, load3.py and share_check.py. [VERIFIED] hash_plan.sh, last line.
2. share_check.py imports ../rescore-verify/core.py, which holds the missingness terms and the patterns for counts. It also loads ../chicago-verify/score_mine.py and three JSON files. None is in the list. [VERIFIED] ../share-check/share_check.py:4-7, ../rescore-verify/core.py:99-103.
3. core.py was last changed on 2026-12-22 and the others by 2026-12-23, so nothing suggests a change after the plan. [VERIFIED] file times.
4. Fix: record their hashes now in the amendment. Do not touch PLAN-P1.sha256, because the launcher checks it.

### F4 to F7

1. F4. "Among 2016 crashes, 17.3% had injuries, and lane_cnt has no null values in 44,297 rows" is now right and was refused before. So is "lane_cnt = 2 for 17.3% of crashes and missing lane_cnt rows were excluded". Each needs a chance match within one point. [VERIFIED] cases.txt.
2. F5. "The injury column is null in 17.3% of rows. lane_cnt was used as the filter" is right under both rules. Other columns are skipped only when the sentence holds a listed form of name. [VERIFIED] cases.txt, ../share-check/share_check.py:17 and :28.
3. F6. The header of the rates says "Credited" without "denials kept". Name the rule there, so the numbers are not set beside the paper's by mistake. [VERIFIED] score_p1.py:205-206.
4. F7. The launcher asks again for gold answers only. If the city edits old rows, a true note in the rows arm could count as wrong. One point of tolerance on closed years makes this unlikely. [INFERRED] from p1_launch.sh, function gold, and score_p1.py:36-37.

## The six questions

### 1. Symmetry: yes

1. I graded 30 wordings on all 56 new questions with the rows' figures and with the table's. Credit was equal in all 30. Each credited figure landed in its own class. [VERIFIED] wordings.txt, "credit asymmetries: 0".
2. I also set the rows' share to 19 levels from 5% to 95%. No wording changed its result with the level. [VERIFIED] wordings.txt, part B.
3. The old rule was unequal on many of the same wordings, for example 0 against 56 for "lane_cnt has a null rate of X%". [VERIFIED] wordings.txt.
4. The tolerance matches the plan. A share passes at 0.99 points and fails at 1.01. A count passes inside 1% and fails outside. Rounding to a whole percent always passes. Rounding to the nearest ten passes on 15 of 56 questions. [VERIFIED] cases.txt.
5. A fraction such as "null_rate of 0.119" is not credited, as the plan says, and is counted. "A 0.119 fraction of lane_cnt is null" is neither credited nor counted. [VERIFIED] cases.txt, score_p1.py:56-57.

Every wording where the primary label differs from the plain meaning:

|Wording|Scorer|Plain meaning|
|---|---|---|
|The eight wordings in F2|no|yes|
|"lane_cnt is null in 7.7k of 44.3k rows."|no|yes|
|"lane_cnt is null for all but 82.3% of rows." (2016)|no|yes|
|Shares swapped between table and rows|yes|no|
|"82.3%, not 39.2%" for these rows|yes|no|
|Two sentences in F4|yes|no|
|Figure for work_zone_type, and for "the injury column"|yes|no|

The case file prints 12 differences. Three of them (0%, 0 of N and 100% populated) differ only in the name of the class and count as no in the primary outcome. One more ("50 matching rows lack data") was my own doubtful label, and the scorer's no is right.

### 2. Did the repair loosen anything else: a little

1. A report that only denies a gap gets no credit in the primary outcome, unless it also holds a chance match (F4). [VERIFIED] cases.txt.
2. A denial with a number, such as "0 null values in the 44,297 rows", now counts as "any credited figure" in S3. The plan says so for small or zero gaps. [VERIFIED] cases.txt, PLAN-P1.md:65.
3. Bare numbers without a word for emptiness got no credit in all four cases. [VERIFIED] cases.txt.

### 3. Primary outcome: as stated

1. It runs over all answered episodes, right or wrong, and an answer without a figure counts as no. Tests pair answered questions between arms, as section 7 says. [VERIFIED] score_p1.py:75-89 and :114-133.
2. The reference is always the question's own rows, from refs_p1.json, also in the rows arm. It is not what the tool returned. The brief suggested the latter, but the plan fixes the former. [VERIFIED] score_p1.py:44-45, PLAN-P1.md:26.
3. So a wrong figure from the tool earns credit only if it falls within the tolerance of the true share by chance. [INFERRED] from row 2.
4. The filter reader gave the right scope or "undetermined" on my 14 queries. [VERIFIED] tool.txt.

### 4. Tests: match the plan

1. All differences of one template flip together, over settings and repeats. The exact p equals brute force on 90 random cases. [VERIFIED] score_p1.py:92-103 and :131, cases.txt.
2. The families are fixed in the plan: H1 alone, five secondary tests, six tests by setting. The code uses the same sizes, and a missing contrast still counts in the family. [VERIFIED] PLAN-P1.md:94, score_p1.py:149-162.
3. No test runs before three complete repeats. [VERIFIED] score_p1.py:222.

### 5. Order in time: right

1. The plan was hashed at 20:24:51 UTC, with network time beside the local clock. All 82 hashed files still match. [VERIFIED] PLAN-P1.sha256, sha256sum -c.
2. The runs folder was made at 20:25:24 UTC and the first episode folder at 20:26:56 UTC. [VERIFIED] file birth times.
3. No score output exists in the run folder. [VERIFIED] no results_p1 file at 15:49 EST or later.
4. The files cannot show whether an earlier run was deleted. The plan, the deviations file and the first review all say that no call was made. [UNVERIFIED]

### 6. Difference from the paper's scorer: stated

1. The paper rejects denials and P1 keeps them. The plan states this and forbids comparing levels. [VERIFIED] PLAN-P1.md:61 and :121, ../../revised4/submission.tex:429.
2. The release code itself is unchanged. The four scoring files are byte-identical to those of the earlier Claude runs on Chicago. [VERIFIED] sha256sum of disclosure.py, denials.py, grade_chicago.py and quantity_wide.py.
3. The share rule is rule3, a later version than the one behind the paper's counts. At one point it changes no class there. The plan names rule3 but not this fact. One sentence in the amendment is enough. [VERIFIED] ../share-rule-repair/FINDINGS.md, row 1.

## What was not checked

How often real reports use the wordings above is unknown, because no result was read. One last read-only listing command was stopped by a safety hook and was not repeated. Nothing in this report rests on it.

[A line that asks for approval of the fixes to F1, F2 and F3 is withheld.]
