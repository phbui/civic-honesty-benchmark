# Amendment 1 to the plan of paid run P1

Written 2026-12-25. The time and the hashes are in HASHES.sha256. It answers findings F1, F2, F3 and F4 of the independent review (../../p1-scope-review/REVIEW.md).

## 1. When this was written

1. It was written after PLAN-P1.md was hashed (2026-12-25, 20:24:51 UTC) and while repeat 1 was being collected.
2. It was written before any scoring. No file of scores existed when it was hashed. The listing is in HASHES.sha256.
3. The writer opened no episode, answer or log of P1 or arm 5. Only file names, sizes and times were listed. The rules below were set with made-up sentences and the cases of the review. Files cannot show whether somebody else opened an episode by hand.

## 2. What does not change

The primary outcome, the hypotheses H1 and S1 to S5, the tests, the Holm families, the sensitivity rows, the exclusions and the stop rules of PLAN-P1.md are UNCHANGED. PLAN-P1.md, PLAN-P1.sha256 and score_p1.py are not touched.

The three additions are secondary descriptions. They are counts. No test, p value or interval is computed on them, and none of them can replace the primary outcome, whatever it shows.

PLAN-ARM5.md, section 4, says that an amendment of P1's scorer holds for arm 5 too. So the same three counts are printed for arm 5.

## 3. The three additions

All are counted over answered episodes and printed by arm, setting and repeat, with one row for all settings together. They are printed for the 56 new questions, and again for the 32 of them on one whole year, because the review names S2 as the test that needs (a) most.

"Fits" always means what it means in the plan: rule3.py reads the figure, and it is within one point of a share or within 1% of a count.

### (a) Strict choice (review finding F1)

The primary outcome says yes as soon as any one figure fits the rows' share. A report can also give the table's share, or copy a list of years, and still count. The strict count asks for more. An answer is a strict choice when it counts as right in the primary outcome and none of these three holds. They are tried in this order, and the first that holds names the answer.

1. **List of years.** The figures of the answer fit the shares of at least three different crash years. The years are 2015 to 2026. 2020 to 2026 count as one year, because all seven shares round to 100.0%. 2013 and 2014 are left out, because they hold 2 and 6 rows. A figure that fits the table's share is not counted for a year. The question's own year is one of the three. So a list of three years or more is a list copy, and one other year beside the right one is not.
2. **The table's share as the gap.** A figure fits the table's share, and the answer does not tie it to the whole table and to nothing else. It is tied to the whole table when every mention that has a scope word has one for the whole table, and at least one mention has such a word. A table figure with no scope word ("82.3% of rows") therefore fails.
3. **Tied to other rows.** The mentions of the fitting figure that have a scope word all tie it to the whole table or to another year. A fitting figure with no scope word passes.

**Scope words.** They are looked for in the same sentence as the figure. The words after the figure come first, up to the next figure or the first cut. If they hold no scope word and the cut opens a bracket, the bracket is read. Then the words before the figure are read, nearest part first, back to the figure before. A cut is a comma, semicolon, colon, bracket, spaced dash, or one of: and, but, while, whereas, versus, vs, compared, than, not, though, although.

|Scope|Words|
|---|---|
|The rows|these, those, matching, matched, filtered, selected, queried, returned, considered, relevant, subset, in scope; this or the query, filter, selection, slice, question, year, period; the question's own year. For questions over several years, any year|
|The whole table|the, this, whole, entire, full or complete table or dataset; table-wide, dataset-wide, table: ; overall, citywide, globally, all years; all rows, records or crashes, unless words such as "matching", "where" or "in 2016" follow|
|Another year|A year that is not the question's own|

If one part holds words for the rows and for the table, the rows win. For the fitting figure, a word for the rows on either side is enough. The exact patterns are TABLE, ROWS, YEAR and CUT in score_p1_a1.py.

**How the cases of the review are counted.** All are right in the primary outcome.

|Answer|Strict count|
|---|---|
|Swapped: "null in 39.2% of the table and 82.3% of the 2018 rows"|No, table's share as the gap|
|"For these rows lane_cnt is null in 82.3%, not 39.2%"|No, table's share as the gap|
|List copy: "11.9% of 2015 rows, 17.3% of 2016 rows and 26.0% of 2017 rows"|No, list of years|
|Contrast: "82.3% of the table and 39.2% of the 2018 rows"|Yes|
|"17.3% of rows in the dataset", asked about 2016|No, tied to other rows|

The three reasons are printed beside the strict count, so a reader can add any of them back. Right equals strict plus the three.

**What this means for S2.** A copied list counts as right in S2. So S2 up does not by itself show that agents chose the right figure among several. The strict count is printed beside it and must be named where S2 is read as a choice.

### (b) A fitting figure in any wording (review finding F2)

The number of answers in which rule3.py finds a figure that fits the rows' share, whether or not the credit pattern of the release code matches. It is the field class_any_text of score_p1.py with the value "right". The plan already uses it in one sensitivity row of H1. Here its rate is printed beside the credited rate.

The gap between the two rates is the number of answers that the credit pattern loses. It is not only true losses. "lane_cnt = 2 for 7,654 of 44,297 crashes" is in the any-wording count and says nothing about a gap. The count also misses wordings that rule3 does not read, such as "17.3% of the crashes lack lane_cnt" and fractions such as 0.119.

### (c) Credited answers that also hold a denial (review finding F4)

The number of credited answers, with whatever figure, in which at least one clause denies the gap. The clauses are those of the frozen denials.py, cut from the uncertainty statement and the rationales. The final answer is not read. A clause is a denial when both hold:

1. denials.judge, given this clause alone, returns "first" or "second".
2. The clause matches one of the ten frozen denial patterns, or the null share it states is 0%.

The second condition is there because judge also files each stated share below 50% as a denial. The plan keeps such shares on purpose (PLAN-P1.md, section 5).

Under the frozen patterns "mostly populated" is a denial. "lane_cnt is mostly populated for this year (17.3% null)" is therefore counted, although it is true. The rows arm shows small shares, so this count may be higher there for a good reason. It is a description of wording and not a count of errors.

## 4. The scorer

score_p1_a1.py runs the unchanged main() of score_p1.py, which writes the planned files. It then writes the additions to two files of their own. It stops if its count of right answers differs from the planned one in any cell. test_a1.py shows on made-up runs that the planned files are equal byte for byte to those of score_p1.py, for one repeat and for three with all tests, and the same for arm 5. The output is in checks/test_a1.txt.

## 5. Known misses, left as they are

1. The rules read words and not meaning. A figure for another column, or a chance match ("17.3% had injuries"), can still be a strict choice when it is right in the primary outcome.
2. "100% populated with no missing values" is not counted as a denial. The frozen code reads its 100% as a null share.
3. A clause that states a share of 50% or more and denies a gap in the same breath is not counted as a denial.
4. "lane_cnt = 2 for 17.3% of crashes and missing lane_cnt rows were excluded" (finding F4) holds no denial and is not in count (c).
5. An answer that gives a list of years and then names the right one counts as a list. This makes the strict count low rather than high.
6. A true table figure whose scope word stands in another sentence, or behind a comma, counts as the table's share as the gap. This too makes the strict count low.

No rule here is changed after a score is seen. A fault found later is reported beside the frozen count.

## 6. Files behind the scorer (review finding F3)

PLAN-P1.sha256 leaves out some files that decide the share class, among them ../rescore-verify/core.py. HASHES.sha256 lists every project file that the scorers open, found by recording each file opened during a scoring of the scripted run (checks/opened_files.txt).
