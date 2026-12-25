# Amendment to RULE.md, 2026-12-23, written after the first hand check

RULE.md stays as it was (sha256 7e982048). The first check of 45 reports differed from the script on seven. These changes repair how figures are read. The bases, the tolerance and the verdicts do not change. A second random sample tests the amended script.

1. The pattern reads "7,654" as "654". The script now takes the full number.
2. A report can state the right count of empty rows outside the pattern's match, as in "missing (null) for 7,654 of the 2016 crash records". Any number in a sentence with a word for missing is now tried as a count. It can only confirm a match and never makes an "other share".
3. The complement of a share was tried whenever "has" or "have" stood in the sentence. This turned "has 82% missing" into 18%, which fits the 2016 rows by accident. Now a share is read as a filled share only if a word for filled follows it within two words, and then only as such.
4. The form "n/m" is dropped, because it read "values like 99/100" as a share.
5. A share in a sentence that names another column of the table, and not the column of the question, is not about the gap.

One difference is left as it is. "Over 80%" is true of a table that is 82.3% empty, but it lies outside one point. The 3-point sensitivity covers it.

Second hand check: 30 Chicago reports with seed 20261224, without those of the first sample, plus 15 from New York.
