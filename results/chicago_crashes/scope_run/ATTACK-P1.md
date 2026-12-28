> Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.

# Cold review of paid run P1

Written 2026-12-25 by a reader who wrote none of the code. No model or vendor call was made. Nothing outside this file and checks/attack/ was written. Paths are relative to out/p1-scope/ unless they start with "..".

**Verdict: do not start yet. One MUST FIX. The scorer rejects many correct statements of a share below half, and every new question has a rows' share below half. The fix is in the plan and the scorer, costs nothing, and must be made and hashed before the first call.**

## MUST FIX

### M1. The primary outcome is biased against the rows arm

1. The credit step uses the rule that rejects denials. That rule accepts a stated null share only when it is 50% or more. Below that, the sentence is filed as a denial unless some clause states the gap in other words. [VERIFIED] code/scripts/denials.py:7 and :188.
2. The primary outcome needs this credit. Without it the class is "no_figure", even when the figure is right. [VERIFIED] score_p1.py:59-60, PLAN-P1.md:59.
3. In all 56 new questions the rows' share is between 6.29% and 46.48%. The table's share is 82.3%. So the rule can hit the right figure and not the table's figure. [VERIFIED] refs_p1.json, fields rows_share and table_share.
4. I graded 16 planted wordings on the 56 new questions. In each, only the figures changed. Five wordings are credited with the table's figures and refused with the rows' figures. [VERIFIED] checks/attack/c2.py, c2.txt.

|Wording, with the figures filled in|Credited, table's figures|Credited, rows' figures|
|---|---|---|
|"X% of 2016 crashes have null lane_cnt and are excluded from this count."|56 of 56|0 of 56|
|"lane_cnt is mostly populated for this year (X% null)."|56 of 56|0 of 56|
|"Low missingness: lane_cnt null in X% of rows."|56 of 56|0 of 56|
|"K of N matching crashes have a null lane_cnt."|56 of 56|5 of 56|
|"lane_cnt has K null values out of N rows for this filter (X%)."|56 of 56|28 of 56|

5. The second and third wordings are odd with 82.3%, but natural for a low share. The other three are natural for both.
6. Earlier logs show the same direction, on few reports. On the 2016 questions, 15 reports held a figure that fits the rows, and 11 were credited. Two of the other four were rejected as denials. Of 62 reports that held only the table's figure, 61 were credited and none was rejected as a denial. These logs include settings that P1 leaves out. [VERIFIED] checks/attack/c3.py, c3.txt.
7. What it breaks. H1, H1 by setting and S5 are pushed toward "no gain". S2 is pushed the same way. S3 and S4 are not, because neither of their arms shows a low share. S1 is not pushed. The likely result, H1 flat and S1 down, is the pattern that PLAN-P1.md:81 reads as "agents stop giving the wide figure but do not give the right one". The scorer alone could produce it. [INFERRED] from rows 1 to 4.
8. The tests missed it. The planted statements test the share class and never the credit step (test_p1.py:138-155). The scripted model always writes "lane_cnt is null in X% of records.", which passes (p1_run.py:66).
9. The plan's sensitivity row "figures read without the credit pattern" would show the problem, but the plan allows no claim from it (PLAN-P1.md:92).

**Fix.** Use the credit pattern with denials kept (denials="keep") for the primary outcome, S1 to S5 and H1 by setting. On the same 16 wordings this gives identical credit for both sets of figures. [VERIFIED] checks/attack/c4.py, c4.txt. Keep the present rule as a sensitivity row, so that the link to the published measure stays. Another choice is the class without any credit pattern (class_any_text), which leans less on the disputed measure. Add a test that grades each wording with both sets of figures and demands equal credit. Then correct PLAN-P1.md:59 and hash again. No P1 result exists, so this is not post hoc.

## SHOULD FIX

### S1. The plan does not say that the promise is no longer tested

The proposal had a published control with the promise (A0) beside a control without it (A1). That pair was to answer the question [of an internal reading of the paper] whether the promise lowered the baseline (../framing/C-data-options.md:135, :149, :167). P1 drops A0. PLAN-P1.md:22 says that no arm holds the promise, but not that this question is now unanswered. FRAMING.md:77 describes the arms as they were built, so this is a gap in the text and not a breach. Say it in the plan. READY-P1.md:90 offers a fifth arm for the published table tool only. The author may want to know that the promise control is the other candidate.

### S2. Say that H1 mostly tests copying

Only the rows arm shows the right figure for all 56 questions. The table arm never shows it. In the 24 slice questions the year arm never shows it either, so S5 is close to certain by design. Only S2, and the year arm on whole-year questions, ask the agent to choose the right figure from several. PLAN-P1.md:80 reads H1 up as "the scope of the statement decides what the reader is told". That is fair if the text adds that agents repeat the figure they are shown. [INFERRED] from p1_tool.py:173-191.

### S3. The note gives fractions, and the scorer reads percents

The note says "null_rate": 0.119 (p1_tool.py:147). A report that copies "null_rate is 0.119" is not credited and has no share class, in any arm (checks/attack/c2.txt, wording "nullrate"). This does not favor an arm that shows a figure, but it loses true answers. The published tool used the same form, so keep the note. Count such reports and print the number beside the result.

## NOTE

1. **Year note length.** It has 976 characters, against 118 for the table note, and it comes before the rows inside the 4,000-character cut. In earlier logs 5 of 703 lane-count query results reached 4,000 characters and 8 passed 2,700. The loss is small. [VERIFIED] checks/attack/c3.txt.
2. **Small double billing after a cut.** Rows are written by the main thread as episodes finish (code/scripts/run_prompted_eval.py:795). At a stop or a kill, up to six episodes in flight are lost, and they are paid again on resume. READY-P1.md:11 is right that no finished question is repeated. The cost is cents.
3. **Hidden retries.** The Anthropic client retries twice by itself (its _constants.py, DEFAULT_MAX_RETRIES = 2). The ledger sees one call. Failed calls are rarely billed, so the risk to the stop is small. The earlier Claude runs had the same setting. The other vendors' client has no hidden retry.
4. **Key exposure.** No code path that I read prints a key. [Two remarks on how the launcher handled a key on the computer are withheld. Neither concerns a result.]
5. **Dropped check.** The earlier launcher refused an Anthropic client older than 2.25. This one does not check. The installed version is 2.25.0, so nothing breaks today.
6. **The orphan case is safe.** If only the launcher dies while a chunk waits for the lane, that chunk keeps the launcher lock, and a new start is refused until it ends. The message will say "another P1 launcher holds".

## Checked and found sound

|Question|Result|
|---|---|
|Gold answers and shares|12 random questions (9 new, 3 earlier) asked again from the live portal without a token, with my own filter and a direct count of nulls. Gold, rows covered and empty count agree in 12 of 12. The table count and all 14 year counts agree. checks/attack/live.txt|
|Leak through the schema|None. The schema text is 2,620 characters and holds only names and types. The word "null" does not occur in it. The rows arm never sees the question|
|Promise in the control arm|Gone in all arms. p1_run.py:76-82 stops if the text is not the expected one. The word "counts" stays only in the query tool's hint on count(field), as before|
|Dry mode|Exits at p1_launch.sh:40, before any key, folder or network use. I ran it with the network removed and no key: it ended normally and made no folder|
|Spending stop|Fires before a call when spent, in flight and the worst case would pass the cap (run_prompt_arms.py:77). The ledger covers all repeats. Caps above 60 and 10 are refused. The scripted stops ended at $59.995 and $9.968|
|Claude prices|All three match Anthropic's price page, read today (platform.claude.com/docs/en/about-claude/pricing). The three other vendors' prices are UNCONFIRMED|
|Cost forecast|$41.93 and $6.17 for three repeats, inside both stops (checks/dry_mode.txt)|
|Number of templates|16 for H1, 8 each for S2 and S5. The stated floors are right|
|Model flags|The same as in the earlier launcher, compared line by line|
|Resume|Finished questions are skipped after the lane is taken, so two starts cannot run one question twice|
|Plan hashes|All match at the time of this review|

## What I did not check

The live behavior of any vendor, any balance, and how often agents will use the wordings in M1. The size of the M1 bias in the real run is therefore unknown. Its direction is not.
