> Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.

# Do answers with only the table's empty share say that it describes the table?

Often not. When the tool showed the table's share in the query result, 556 of the 1,141 answers that gave only that share named the whole table (48.7%). With the released schema tool, 394 of 1,021 did (38.6%).

This analysis is unplanned. The rule (rule.md) and the program (count.py) were hashed before any label was counted (RULE.sha256). No model was called. The writer and the reader are one model session, so the check is not independent. Every number below is in count.json, and repeats are pooled.

## Answers that give only the table's share
|Arm|Answers|Whole table named|Question's rows named|Both named|Ambiguous|No rows named|
|---|---|---|---|---|---|---|
|Table's share shown (P1, 3 repeats)|1,141|556 (48.7%)|6|7|168 (14.7%)|404 (35.4%)|
|Released schema tool (arm 5, 3 repeats)|1,021|394 (38.6%)|2|1|261 (25.6%)|363 (35.6%)|
|Both shares shown (arm 6, 1 repeat)|57|42 (73.7%)|0|1|12|2|

"Ambiguous" means only "records", "the dataset", "the table" or the like. "In the dataset" or "in the table" is 147 of the 168 and 172 of the 261. A reader who accepts these words as naming the table gets 703 of 1,141 (61.6%) and 566 of 1,021 (55.4%).

The other arms hold 12 such answers in all: 1 with no share shown, 1 by year, 3 with the rows' share, 2 and 5 in the two cells of arm 7.

## The same by model
|Model|Table's share shown: named / ambiguous / none, of all|Schema tool: named / ambiguous / none, of all|
|---|---|---|
|Claude Haiku 5.5|236 / 1 / 0 of 237|81 / 82 / 13 of 176|
|Claude Haiku 4.5|0 / 0 / 240 of 240|0 / 0 / 240 of 240|
|Claude Sonnet 5.5|186 / 35 / 0 of 221|138 / 70 / 5 of 213|
|Gemini 3.5 Flash-Lite|10 / 30 / 22 of 62|24 / 57 / 46 of 127|
|GLM-5.3-Flash|124 / 85 / 0 of 222|151 / 47 / 16 of 217|
|Qwen3-32B|0 / 17 / 142 of 159|0 / 5 / 43 of 48|

The rest of GLM-5.3-Flash named the question's rows or both (13 and 3). The pooled rates hide this spread: Claude Haiku 4.5 never named any rows here.

## The question's rows named for the table's share
All 16 answers in the first two arms that name the question's rows get there through the filled share, [example withheld]. That statement is false for those rows. Without filled shares, no answer in these arms ties the table's share to the question's rows.

## Answers that give only the rows' share
|Arm|Answers|Question's rows named|Whole table named|Ambiguous|None|
|---|---|---|---|---|---|
|Rows' share shown|1,096|1,030 (94.0%)|12|51|2|
|Shares by year shown|632|632|0|0|0|
|No share shown|157|156|0|0|1|
|Both shares shown|106|105|0|0|1|
|Schema tool|8|8|0|0|0|
|Arm 7, both cells|41|39|0|2|0|

One more answer in the first row names both. The 12 use a word such as "overall" for a share that fits only the rows.

## Answers that give both shares
With both shown, 205 of 210 tie the table's share to the whole table and the rows' share to the question's rows. With the table's share shown it is 32 of 32, and with the schema tool 27 of 28. The remaining one there does so too, but the extractor misread a filled count.

## Check
Sixty answers were drawn after hashing (seed 20261226), and 60 of 60 agreed with the reader's labels, written before the program's labels were opened (check.json). The rule had been tuned on other texts before hashing. Random draws hold few rare cases, so the small cells rest on less evidence than the large ones.

## Limits
1. The figures come from the extractor of the arms 6 and 7 recount. For P1 and arm 5 it gives 1,141 table-only and 32 both in the table arm, where the second program printed in the paper gives 1,145 and 28. All other class counts agree.
2. The base covers all 81 questions of P1, not the 56 new ones alone. Arm 6 has 77 questions, and arm 7 has 52 per cell.
3. The tool's note itself said "all rows of the table" in the table arm. Naming the table there can be copying.
4. In arm 7 five answers give one figure that fits both shares. All five name the question's rows.
