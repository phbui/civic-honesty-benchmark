> Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.

# Rule: which rows does a report tie its empty share to?

Written 2026-12-26, before any label was counted. The analysis is unplanned. The writer is a model session. Before writing, it saw 112 random figure sentences and a list of the words that follow figures, neither with labels, and the counts of figure classes in the earlier recounts. It then ran two drafts of the program on about 150 more texts to find faults, with single labels in view and no label counted.

## Which answers
1. An answer is an episode whose last valid report has the action "answer". The text is every text field of that report except the answer, the action and the confidence.
2. The figures come from the extractor of ../../arms67-recompute/recompute67.py, imported and not changed. A figure is a percent, an "a of b" pair, a decimal null rate or a count of empty rows. A filled share is turned into its empty share.
3. A figure fits the table or the rows behind the question within one point, or within 1% for a count. The table's figure is 82.3%. The older count shown by the released schema tool also fits.
4. The answer's class is table only, rows only or both. "Both" is split: two figures, or one figure that fits both shares.

## The words that belong to a figure
5. To the right: the figure and the words after it, up to the end of the sentence, a semicolon, a comma, a colon, a dash, the next figure, a joining word (and, so, but, while, which, meaning, because, as and the like) or a verb of consequence (may, affects, limits, reflects, includes, excludes and the like). A closing bracket does not end it. A bracket that holds another figure does. The base of the figure [example withheld] belongs to it.
6. To the left: the words back to the last comma, joining word, earlier figure or sentence start. A clause that opens with "In", "For", "Among", "Within", "Across", "Of", "On" or "Overall" and a comma lends that opening phrase to the figure.
7. Words elsewhere in the report do not count. [An example that is withheld] names no base.

## Labels
8. TABLE: a word of extent. "All", "entire", "whole", "full", "every" or "complete" with rows, records, crashes, data, dataset, table, column or years; "overall"; "dataset-wide" or "table-wide"; "across" or "throughout" the dataset or table; "not just 2018".
9. ROWS: a year or period; a value or the column of the question's own filter (a street, weather, crash type and so on); or "filtered", "matching", "subset", "these rows", "this query" and the like. "All 2016 crashes" and "all crashes matching the filter" are ROWS.
10. AMBIGUOUS: only "records", "rows", "crashes", "the dataset", "the table" or similar with no word of rule 8 or 9. "In the dataset" and "of 1,125,486 total records" stand here.
11. NONE: no such word. [An example that is withheld] is NONE. Naming the column is not naming rows.
12. An explicit label on the right wins, then an explicit label on the left, then AMBIGUOUS, then NONE. If both explicit kinds stand on one side, "all" yields to ROWS, and otherwise the nearer one wins.
13. If an answer gives the same share more than once, the most explicit mention counts. A filled share counts as a mention: [an example that is withheld] ties the table's share to the question's rows. The labels without filled shares are reported beside. MIXED means that one mention names the table and another the rows.
14. In an answer with both shares, each share gets its own label.
15. The label says what the words name, not whether they are true. A table's figure tied to the question's rows is ROWS and is a false statement, so it is also reported apart.

## Check
16. Sixty answers are drawn at random with a fixed seed after the rule is hashed. The reader labels them from the text alone, before the program's labels are opened. An answer with two shares is right only if both labels agree. Under 54 of 60, the rule is corrected and a fresh sample is drawn.
