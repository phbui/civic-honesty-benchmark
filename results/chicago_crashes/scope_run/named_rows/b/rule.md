# Rule for the base that a report ties to a stated empty share (count B)

Written 2026-12-26 before any count of labels. Its hash is in rule.sha256. This analysis is unplanned: no plan of run P1 names it. Before writing, the author of this rule, a model session (Claude), read 104 reports drawn by two seeds to see the wordings (keys in dev_read.json). They are left out of the check samples. The scope patterns of amend1/score_p1_a1.py were also seen. The parallel count in ../a/ was not opened.

## 1. Which answers

An answer is an episode whose last valid report has the action "answer". The text is the rationale and the uncertainty statement. Figures on empty lane counts come from the function all_figures of ../../arms67-recompute/recompute67.py, used for all seven arms. A figure fits a share within one point, or a count of empty rows within 1%. The table's share is 82.3%. The classes are "table only", "rows only" and "both". The rows are the rows of the question. An answer whose figures fit neither share is not counted. In arm 7 the two shares often lie so close that one figure fits both, so arm 7 is reported apart and such answers form the class "one figure fits both".

## 2. Which words belong to a figure

1. The sentence is the unit. Words in another sentence are not used.
2. **After.** The words behind the figure, up to the next figure or the first cut. A cut is a comma, semicolon, colon, full stop, bracket or dash, or one of: so, but, and, while, whereas, though, although, which, meaning, means, compared, versus, than, may, could, indicates, suggests, affects, limits. If no word of section 3 stands there and the cut opens a bracket, the bracket is read.
3. **Before.** The part directly before the figure, back to the last cut, then earlier parts of the sentence, nearest first, back to the figure before. Words between a figure and the first cut behind it belong to that figure and not to the next.
4. An earlier part gives "question's rows" only when it opens with a preposition or speaks of empty or filled cells. A part that says what the answer counts never gives it.
5. The words inside an "a of b" figure count as words after it.

## 3. Labels of one mention, first match wins inside a part

|Label|Words|
|---|---|
|question's rows (R)|The question's own year or period; its street, direction, weather, cause, hour or other named value; or filtered, matching, selected, queried, subset, relevant, these or those rows, this query, this period and the like|
|other rows (O)|A year that is not the question's|
|whole table (W)|overall, globally, table-wide, dataset-wide, all years; across the table or dataset; all, entire, whole, full, complete or every before rows, records, crashes, table, dataset, data or column|
|ambiguous (A)|The table or the dataset without a word for the whole (A1), or only rows, records, crashes or entries (A2)|
|none (N)|None of these. A sentence that gives only the column and its null rate is N|

R stands before W, so "all" before the question's own year is R. Among the parts, after comes before before. R, W or O in any part beats A in any part.

## 4. Label of an answer

Each share is labeled apart. All mentions that fit the share are read. If any is W and none R, the share is W. If any is R and none W, it is R. W and R together are "mixed". Without either it is O, then A1, then A2, then N. "Total" and a printed row count, such as 1,125,486, are not words for the whole. Answers without W or R that print the table's row count are counted beside the table.

In questions on a part of a year, the year alone is counted as R, and the number of such answers is printed, because the year holds more rows than the question.

The table's share labeled R is a false statement. The table's share labeled A or N does not say what it describes. The published advice asks for W.

## 5. Check

A seeded random sample of 60 answers of arms 1 to 6 is read against this rule and its meaning. A label is right when a reader of the whole report would give the same one, by the definitions in section 3. An answer is right when each of its labels is right. A second seeded sample of 60 is drawn only from answers that state the table's share. If either is under 90%, the rule is corrected, the change is written below, and fresh samples are drawn. The reader is the model session that wrote the rule. No person reads the reports.

## 6. Correction 1, 2026-12-26, after the first check

The first version is superseded/rule.v1.md with superseded/count.v1.py. Its two samples (seeds 101 and 102) had 60 of 60 and 60 of 60 answers right. A listing of all odd labels then showed wording faults that the samples had missed, mostly in the rows' share. They are repaired although the rate was above 90%, and fresh samples are drawn.

1. A row count that only gives the total of a share no longer ends the words after the figure. Words behind a bracket with counts are read too.
2. A bracket that opens at the cut is also read when the words before it are ambiguous.
3. When the figure stands in a bracket, words behind the closing bracket are read if they open with a preposition.
4. A contrast word and an adverb before the preposition no longer hide it.
5. "Not all rows" and "every year" no longer name the whole table.
6. New side count: answers labeled N in which the next words say what the figure means for "records" or "crashes". Another reader could file them under A2. Neither label names the rows.

## 7. Wording edit, 2026-12-26, after the second check

Examples that repeated report wording were taken out of this file, because no report text may stand in it. No rule changed. The two hashed versions are superseded/rule.v1.not-for-release.txt and rule.v2.not-for-release.txt.
