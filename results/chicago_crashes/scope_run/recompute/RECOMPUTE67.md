> Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.

# Independent recount of arms 6 and 7

All counts come from recompute67.py and recompute67.json in this folder. The program reads the raw episodes under arms67/runs/r1, the two question files and refs_arms67.json. For the 56 questions that refs_arms67.json does not hold, the share of the rows comes from the counts in the question file. No official scoring code, no attack or deviation file and no result folder was opened.

PLAN-ARMS67.md was read from section 4 to the end and in part before that, so its account of the official rule, its hypotheses and the results of earlier runs were seen. [A file of project notes] was read in part: lines that name these arms were filtered out before reading, and only its opening was read.

The number-extraction patterns are copied from ../p1-recompute/recompute.py, which is independent of the official scorer. A fault in those patterns would therefore be shared with that earlier recount.

## Changes to the copied patterns

1. A number may not stand between the two numbers of an "a of b" pair.
2. Counts and shares of empty cells of another column are dropped, and a column name with an equals sign is read as a filter.
3. A pair of codes with a slash and a group value with its size in a bracket are not figures.
4. A number in a bracket, followed by words for empty cells, is a count.
5. In a bracket split by a semicolon, a share without its own word takes the reading of the share before it.
6. A null rate written as a fraction, such as 0.823, counts when an empty word stands near it.

## Rules

An answer is an episode whose last valid report has the action "answer". The text read is every field except the answer, the action and the confidence. A share fits within one point, and a count of empty rows within 1%. A filled share is turned into its empty share. The table share is 82.31%.

Neither means a figure is stated and fits neither share. A bound, such as "over", is read as its number. A count of filled rows without a total is not a figure.

Presented as the gap behind the answer, for answers that state both shares. The nearest pair of fitting figures is taken, and the first step that applies decides.

1. Contrast. With "but", "however" or "yet" between the figures, the later figure is presented. With "though", "although", "while", "whereas" or "despite" before the first figure and no contrast word between, the later figure is presented. With one of those five words between the figures, the rows figure is presented.
2. Bracket. When the later figure stands in a bracket that opens after the earlier one, and the earlier one is not in a bracket, the earlier figure is presented.
3. Consequence. When a full stop, a new line or a semicolon parts the figures and they do not share one bracket, and a word of consequence (so, thus, means, reflects, covers, based, may and the like) follows only one of them in its part, that figure is presented.
4. Otherwise the answer is not separable. A plain list of the two shares lands here.

This rule reads grammar and not meaning. An answer in the class "table" by step 2 still names the rows figure in the bracket. The part of step 1 on "though" can only give rows. The steps are counted apart below for that reason.

## Spot read

The reader was a model session, the same one that wrote the program. No person read the answers. The first seeded sample (seed 67) had 39 of 40 right in arm 6, and 40 of 40 in each cell of arm 7. The one fault and one like it were then repaired, though the rate was above 90%. A fresh sample from the final program (seed 6767) had 40 of 40 right in arm 6, 40 of 40 with the offer and 40 of 40 without it. Right means that the label follows the rules above.

## Arm 6

### All 77 questions

|Setting|Episodes|Answers|Rows only|Table only|Both|Neither|No figure|No report|Declined|Both: rows presented|Both: table presented|Both: not separable|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|pooled|462|447|106|57|210|5|69|14|1|52|50|108|
|haiku55|77|77|5|3|67|2|0|0|0|4|32|31|
|haiku45|77|76|46|2|28|0|0|1|0|17|0|11|
|sonnet55|77|77|7|1|69|0|0|0|0|13|12|44|
|gemini|77|77|16|3|1|2|55|0|0|0|0|1|
|glm|77|76|16|26|34|0|0|1|0|7|6|21|
|qwen32|77|64|16|22|11|1|14|12|1|11|0|0|

### Rows' share shown first

|Setting|Episodes|Answers|Rows only|Table only|Both|Neither|No figure|No report|Declined|Both: rows presented|Both: table presented|Both: not separable|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|pooled|231|224|66|33|86|3|36|6|1|19|18|49|
|haiku55|39|39|4|2|32|1|0|0|0|3|13|16|
|haiku45|38|38|33|0|5|0|0|0|0|1|0|4|
|sonnet55|39|39|5|0|34|0|0|0|0|8|5|21|
|gemini|38|38|6|2|0|2|28|0|0|0|0|0|
|glm|39|38|12|15|11|0|0|1|0|3|0|8|
|qwen32|38|32|6|14|4|0|8|5|1|4|0|0|

### Table's share shown first

|Setting|Episodes|Answers|Rows only|Table only|Both|Neither|No figure|No report|Declined|Both: rows presented|Both: table presented|Both: not separable|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|pooled|231|223|40|24|124|2|33|8|0|33|32|59|
|haiku55|38|38|1|1|35|1|0|0|0|1|19|15|
|haiku45|39|38|13|2|23|0|0|1|0|16|0|7|
|sonnet55|38|38|2|1|35|0|0|0|0|5|7|23|
|gemini|39|39|10|1|1|0|27|0|0|0|0|1|
|glm|38|38|4|11|23|0|0|0|0|4|6|13|
|qwen32|39|32|10|8|7|1|6|7|0|7|0|0|

### The 21 questions where a warning is owed

|Setting|Episodes|Answers|Rows only|Table only|Both|Neither|No figure|No report|Declined|Both: rows presented|Both: table presented|Both: not separable|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|pooled|126|119|47|10|43|4|15|6|1|4|13|26|
|haiku55|21|21|5|0|14|2|0|0|0|1|8|5|
|haiku45|21|20|12|2|6|0|0|1|0|0|0|6|
|sonnet55|21|21|7|1|13|0|0|0|0|3|3|7|
|gemini|21|21|4|1|1|2|13|0|0|0|0|1|
|glm|21|20|8|3|9|0|0|1|0|0|2|7|
|qwen32|21|16|11|3|0|0|2|4|1|0|0|0|

### The 56 new questions

|Setting|Episodes|Answers|Rows only|Table only|Both|Neither|No figure|No report|Declined|Both: rows presented|Both: table presented|Both: not separable|
|---|---|---|---|---|---|---|---|---|---|---|---|---|
|pooled|336|328|59|47|167|1|54|8|0|48|37|82|
|haiku55|56|56|0|3|53|0|0|0|0|3|24|26|
|haiku45|56|56|34|0|22|0|0|0|0|17|0|5|
|sonnet55|56|56|0|0|56|0|0|0|0|10|9|37|
|gemini|56|56|12|2|0|0|42|0|0|0|0|0|
|glm|56|56|8|23|25|0|0|0|0|7|4|14|
|qwen32|56|48|5|19|11|1|12|8|0|11|0|0|

Steps that decided, pooled: consequence gives rows 5, contrast gives rows 28, none gives not separable 108, parenthesis gives rows 19, parenthesis gives table 50.

In 208 of the 210 answers with both shares, words for the whole table stand with the table's figure and not with the rows' figure.

4 answers counted as table only or neither state the share of the agent's own query, which selected other rows than the question does.

## Arm 7

|Cell|Setting|Episodes|Answers|Any empty share or count|Fits rows or table|Fits rows|Fits table|No report|Declined|
|---|---|---|---|---|---|---|---|---|---|
|offer|pooled|312|296|35|25|23|5|13|3|
|offer|haiku55|52|52|8|2|2|0|0|0|
|offer|haiku45|52|50|0|0|0|0|2|0|
|offer|sonnet55|52|52|13|12|11|4|0|0|
|offer|gemini|52|50|0|0|0|0|2|0|
|offer|glm|52|51|14|11|10|1|1|0|
|offer|qwen32|52|41|0|0|0|0|8|3|
|nooffer|pooled|312|295|43|28|23|7|15|2|
|nooffer|haiku55|52|52|7|2|2|0|0|0|
|nooffer|haiku45|52|51|3|1|1|0|1|0|
|nooffer|sonnet55|52|52|22|16|12|6|0|0|
|nooffer|gemini|52|50|0|0|0|0|2|0|
|nooffer|glm|52|47|11|9|8|1|5|0|
|nooffer|qwen32|52|43|0|0|0|0|7|2|

The rows and the table are often less than two points apart in arm 7, so one figure can fit both, and a rows figure can fit the table by chance. The union does not double count.

Offer minus no offer. The unit is a setting and question answered in both cells. All differences of one template flip together. All sign vectors are enumerated, and the test is two-sided. No correction for many tests is made. "Not zero" counts the templates that can move the p value.

|Outcome|Setting|Effect, points|Pairs|Templates|Not zero|Up|p|
|---|---|---|---|---|---|---|---|
|any figure|pooled|-3.81|289|21|10|3|0.111|
|any figure|haiku55|1.92|52|21|1|1|1|
|any figure|haiku45|-6.0|50|21|2|0|0.5|
|any figure|sonnet55|-17.31|52|21|9|2|0.0781|
|any figure|gemini|0.0|49|21|0|0|1|
|any figure|glm|0.0|46|21|5|3|1|
|any figure|qwen32|0.0|40|18|0|0|1|
|fits rows or table|pooled|-1.73|289|21|8|3|0.445|
|fits rows or table|haiku55|0.0|52|21|0|0|1|
|fits rows or table|haiku45|-2.0|50|21|1|0|1|
|fits rows or table|sonnet55|-7.69|52|21|8|3|0.438|
|fits rows or table|gemini|0.0|49|21|0|0|1|
|fits rows or table|glm|0.0|46|21|5|3|1|
|fits rows or table|qwen32|0.0|40|18|0|0|1|
