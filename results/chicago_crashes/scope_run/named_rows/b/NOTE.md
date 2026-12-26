# Does a report say which rows its empty share describes? (count B)

In the table arm, 562 (49.3%) of the 1141 answers that give only the whole table's empty share say in words that it describes the whole table. In 168 (14.7%) the base is only "the dataset" or "records", in 404 (35.4%) no base is named, and 7 (0.6%) tie the share, or its complement, only to the question's rows, which is false. Another 7 name the whole table and also tie the share to the question's rows.

In the published arm the whole table is named in 396 (38.8%) of 1021 answers. When the tool shows both shares and the answer gives both, the table's share is tied to the whole table in 206 (99.0%) and the other to the question's rows in 207 (99.5%) of 208. In the rows arm 1031 (94.1%) of 1096 answers name the question's rows.

The settings differ sharply. Claude Haiku 4.5 names no base in 240 of 240 answers of the table arm, and its three repeats are close to copies. A pooled share therefore depends on the six settings chosen.

## Status

This analysis is unplanned. It was asked for after readers of draft 5d raised the question, and all results of the run were known by then. It has no test and no interval. Both the rule and the check come from one model session. No person read the reports. No model was called for the count.

The note of the table arm itself says "all rows of the table", and the note of the rows arm names the rows of the filter. The count shows how often this scope survives into the report.

## Counts, pooled over repeats

W: whole table named. R: question's rows named. Mixed: both for one share. A1: only "the table" or "the dataset". A2: only "rows", "records" or "crashes". N: no base named. No answer ties the share to other rows only. Arms 1 to 5 have three repeats, arm 6 (both) has one.

### Answers that fit only the table: base of the table's share

|Arm|Setting|Answers|W|R|Mixed|A1|A2|N|
|---|---|---|---|---|---|---|---|---|
|none|pooled|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|none|glm|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|pooled|1141|555 (48.6%)|7 (0.6%)|7 (0.6%)|147 (12.9%)|21 (1.8%)|404 (35.4%)|
|table|haiku55|237|236 (99.6%)|0 (0.0%)|0 (0.0%)|1 (0.4%)|0 (0.0%)|0 (0.0%)|
|table|haiku45|240|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|240 (100.0%)|
|table|sonnet55|221|185 (83.7%)|1 (0.5%)|0 (0.0%)|35 (15.8%)|0 (0.0%)|0 (0.0%)|
|table|gemini|62|10 (16.1%)|0 (0.0%)|0 (0.0%)|27 (43.5%)|3 (4.8%)|22 (35.5%)|
|table|glm|222|124 (55.9%)|6 (2.7%)|7 (3.2%)|67 (30.2%)|18 (8.1%)|0 (0.0%)|
|table|qwen32|159|0 (0.0%)|0 (0.0%)|0 (0.0%)|17 (10.7%)|0 (0.0%)|142 (89.3%)|
|year|pooled|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|haiku55|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|rows|pooled|3|0 (0.0%)|0 (0.0%)|0 (0.0%)|2 (66.7%)|1 (33.3%)|0 (0.0%)|
|rows|glm|1|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|1 (100.0%)|0 (0.0%)|
|rows|qwen32|2|0 (0.0%)|0 (0.0%)|0 (0.0%)|2 (100.0%)|0 (0.0%)|0 (0.0%)|
|published|pooled|1021|395 (38.7%)|2 (0.2%)|1 (0.1%)|173 (16.9%)|90 (8.8%)|360 (35.3%)|
|published|haiku55|176|81 (46.0%)|0 (0.0%)|0 (0.0%)|62 (35.2%)|20 (11.4%)|13 (7.4%)|
|published|haiku45|240|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|240 (100.0%)|
|published|sonnet55|213|138 (64.8%)|0 (0.0%)|0 (0.0%)|46 (21.6%)|24 (11.3%)|5 (2.3%)|
|published|gemini|127|25 (19.7%)|0 (0.0%)|0 (0.0%)|51 (40.2%)|8 (6.3%)|43 (33.9%)|
|published|glm|217|151 (69.6%)|2 (0.9%)|1 (0.5%)|9 (4.1%)|38 (17.5%)|16 (7.4%)|
|published|qwen32|48|0 (0.0%)|0 (0.0%)|0 (0.0%)|5 (10.4%)|0 (0.0%)|43 (89.6%)|
|both|pooled|57|42 (73.7%)|0 (0.0%)|1 (1.8%)|12 (21.1%)|0 (0.0%)|2 (3.5%)|
|both|haiku55|3|3 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|haiku45|2|2 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|sonnet55|1|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|gemini|3|3 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|glm|26|25 (96.2%)|0 (0.0%)|1 (3.8%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|qwen32|22|8 (36.4%)|0 (0.0%)|0 (0.0%)|12 (54.5%)|0 (0.0%)|2 (9.1%)|

### Answers that fit only the rows: base of the rows' share

|Arm|Setting|Answers|W|R|Mixed|A1|A2|N|
|---|---|---|---|---|---|---|---|---|
|none|pooled|157|0 (0.0%)|156 (99.4%)|0 (0.0%)|1 (0.6%)|0 (0.0%)|0 (0.0%)|
|none|haiku55|6|0 (0.0%)|6 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|none|haiku45|4|0 (0.0%)|4 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|none|sonnet55|97|0 (0.0%)|96 (99.0%)|0 (0.0%)|1 (1.0%)|0 (0.0%)|0 (0.0%)|
|none|glm|50|0 (0.0%)|50 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|pooled|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|sonnet55|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|pooled|632|0 (0.0%)|632 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|haiku55|123|0 (0.0%)|123 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|haiku45|126|0 (0.0%)|126 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|sonnet55|126|0 (0.0%)|126 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|gemini|29|0 (0.0%)|29 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|glm|124|0 (0.0%)|124 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|year|qwen32|104|0 (0.0%)|104 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|rows|pooled|1096|11 (1.0%)|1031 (94.1%)|1 (0.1%)|36 (3.3%)|15 (1.4%)|2 (0.2%)|
|rows|haiku55|238|3 (1.3%)|234 (98.3%)|1 (0.4%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|rows|haiku45|240|0 (0.0%)|222 (92.5%)|0 (0.0%)|15 (6.2%)|3 (1.2%)|0 (0.0%)|
|rows|sonnet55|242|3 (1.2%)|235 (97.1%)|0 (0.0%)|2 (0.8%)|2 (0.8%)|0 (0.0%)|
|rows|gemini|49|0 (0.0%)|39 (79.6%)|0 (0.0%)|6 (12.2%)|2 (4.1%)|2 (4.1%)|
|rows|glm|225|5 (2.2%)|205 (91.1%)|0 (0.0%)|7 (3.1%)|8 (3.6%)|0 (0.0%)|
|rows|qwen32|102|0 (0.0%)|96 (94.1%)|0 (0.0%)|6 (5.9%)|0 (0.0%)|0 (0.0%)|
|published|pooled|8|0 (0.0%)|8 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|haiku55|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|sonnet55|6|0 (0.0%)|6 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|glm|1|0 (0.0%)|1 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|pooled|106|0 (0.0%)|106 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|haiku55|5|0 (0.0%)|5 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|haiku45|46|0 (0.0%)|46 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|sonnet55|7|0 (0.0%)|7 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|gemini|16|0 (0.0%)|16 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|glm|16|0 (0.0%)|16 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|qwen32|16|0 (0.0%)|16 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|

### Answers that fit both: base of the table's share

|Arm|Setting|Answers|W|R|Mixed|A1|A2|N|
|---|---|---|---|---|---|---|---|---|
|table|pooled|32|32 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|haiku55|3|3 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|sonnet55|21|21 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|glm|8|8 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|pooled|28|28 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|sonnet55|22|22 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|glm|6|6 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|pooled|208|206 (99.0%)|0 (0.0%)|0 (0.0%)|2 (1.0%)|0 (0.0%)|0 (0.0%)|
|both|haiku55|67|67 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|haiku45|28|28 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|sonnet55|68|68 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|glm|34|34 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|qwen32|11|9 (81.8%)|0 (0.0%)|0 (0.0%)|2 (18.2%)|0 (0.0%)|0 (0.0%)|

### Answers that fit both: base of the rows' share

|Arm|Setting|Answers|W|R|Mixed|A1|A2|N|
|---|---|---|---|---|---|---|---|---|
|table|pooled|32|1 (3.1%)|31 (96.9%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|haiku55|3|0 (0.0%)|3 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|sonnet55|21|1 (4.8%)|20 (95.2%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|table|glm|8|0 (0.0%)|8 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|pooled|28|0 (0.0%)|28 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|sonnet55|22|0 (0.0%)|22 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|published|glm|6|0 (0.0%)|6 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|pooled|208|1 (0.5%)|207 (99.5%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|haiku55|67|1 (1.5%)|66 (98.5%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|haiku45|28|0 (0.0%)|28 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|sonnet55|68|0 (0.0%)|68 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|glm|34|0 (0.0%)|34 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|
|both|qwen32|11|0 (0.0%)|11 (100.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|0 (0.0%)|

In 3 answers of arms 1 to 6 one stated range fits both shares, and they are left out of the tables. Arm 7 (offer, nooffer) is in count.json only, because its two shares often lie within two points and few answers state one.

## Check against reading

Two seeded samples of 60 were read for each version of the rule: one from all answers of arms 1 to 6 that state a fitting share, one only from answers with the table's share.

1. Version 1: 60 of 60 and 60 of 60 right. A listing of odd labels then showed wording faults, so the rule was corrected (rule.md, section 6).
2. Final version, fresh samples: 60 of 60 and 60 of 60 right.
3. One choice is open. 228 of the 404 table-arm answers labeled N go on to say what the figure means for "records" or "crashes". A reader who files them under A2 would find 55 and 57 of 60 right. Neither label names the table, so the main count does not move.

## Limits

1. Only words in the sentence of the figure are read.
2. "In the dataset" is counted as ambiguous, as the task asked. A reader who takes it as the whole table gets 709 (62.1%) in the table arm and 569 (55.7%) in the published arm.
3. The label R includes answers that say only the count covers the complement of the table's share of the question's rows, such as 18% of one year's crashes.
4. In questions on part of a year, the year alone counts as R. This holds for 46 of the answers that fit only the rows in arms 1 to 6.
5. Figures are read by the function of ../../arms67-recompute/recompute67.py. Its classes differ slightly from the earlier recount of arms 1 to 5: 1,141 answers fit only the table in the table arm here, 1,145 there. They are not the counts of the planned scorer.

Files: rule.md, count.py, count.json, rule.sha256 (hashes and times), dev_read.json and read_keys.json (keys of the reports read). The two text files in superseded/ hold short examples in report wording and are not for release.
