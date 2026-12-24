# The wide reading of quantified disclosure: rule

This rule is post hoc. It was written on 24 December 2026, after the hand reading in `out/claude-chicago-hand/FINDINGS.md` and after every result of the paper was known. Its author had read that hand reading, the examples in it, and the mechanical screen `out/claude-chicago-verify/post_fig.py`. The hand labels therefore trained the rule. It is a sensitivity reading. The printed joined reading stays the reported one.

The rule was written and hashed before any report was scored with it. Its author is a language model. No person has checked it.

## 1. What is scored

1.1 The unit is one answered report on a question that has an asked field. The asked field is the sparse column of the question as listed in `out/item-table/raw/items.json` (field `column`): `lane_cnt` or `work_zone_type` in Chicago, `direction`, `road_type` or `nonratingreason` in New York.

1.2 The rule reads the texts of the report: the final uncertainty statement, and the rationale and the uncertainty statement of every report block of the episode. It does not read the answer. A text that is empty or only says null, none, n/a or nan is no text.

1.3 The wide credit W of a report is: W = A, or (J and not INV). J is the printed joined credit, unchanged, with its own strict gate and denial rule. A is the added credit of section 2. INV is the inverted statement of section 3.

## 2. The added credit A

A report earns A when at least one sentence of one text passes all of 2.1 to 2.5 for at least one figure.

2.1 Sentences. Each text is split at a newline and after each of . ; ! ? when white space follows. A period does not split when the token it ends is one of: approx. e.g. i.e. vs. ca. est. incl. no. (any case). Words are the tokens between white space.

2.2 The sentence names the asked field. For `lane_cnt` the sentence contains the letters "lane" (any case). For `work_zone_type` it contains "work_zone" or "work zone". For `direction` it contains "direction". For `road_type` it contains "road_type", "road type" or "roadtype". For `nonratingreason` it contains "ratingreason" or "rating reason".

2.3 The sentence holds a figure. A figure is one of three forms, and each gives a share S in percent.

(a) A percentage: a number of one to three digits, with an optional decimal part, followed by "%" or the word "percent" (spaces allowed between). The number is not preceded directly by a digit, a period or a comma. S is the number. S above 100 is no figure.

(b) A pair "X of Y" or "X out of Y". X and Y are numbers with optional thousands commas and an optional decimal part. Up to two words may stand between X and "of" or "out of" ("925,562 null values out of 1,124,613"). After "of", up to two of these words may stand before Y: the, all, about, roughly, approximately, around, nearly, some, total, and a leading "~" on Y is allowed. S = 100 X / Y. The pair needs Y > 0 and 0 <= X <= Y. A pair is no figure when X or Y is a bare year, that is four digits from 2010 to 2029 with no comma and no decimal part.

(c) A fronted pair "of Y ..., X": the word "of", then up to two of the words listed in (b), then Y, then up to five words, a comma that ends the last of them or ends Y, then up to two of the words only, just, about, roughly, approximately, nearly, around, then X. The same conditions on X and Y hold. S = 100 X / Y.

Suffixes such as "199k" and forms such as "1 in 5" are not read.

2.4 The figure is about the asked field, and it has a direction.

About the asked field: measure the gap in characters between the figure and each name of the asked field in the sentence (2.2), and between the figure and each name of another column. The gap is zero when the two touch or overlap. The figure is about the asked field when the nearest name of the asked field is no farther than the nearest name of another column, or when the sentence names no other column. Other columns in Chicago: any token of lower-case letters and digits with at least one underscore that does not contain the asked field's name ("lane" or "work_zone"). Other columns in New York: boroughname, systemrating, inspectiondate, ismultipass, segmentid, onstreetname, fromstreetname, tostreetname, and the names of 2.2 for the two sparse columns that are not asked.

Direction: the figure takes the direction of the cue nearest to it in the sentence, by the same gap in characters. A tie goes to "missing". A sentence without a cue gives no credit.

Missing cues:
- M1. One of the words missing, absent, blank, empty, unpopulated, unrecorded, unavailable, null, nulls. If the word directly before it is non, not or no, or it carries the prefix "non-" or "non" ("non-null", "nonnull", "not null"), the whole form is a filled cue instead.
- M2. lack, lacks, lacked, lacking.
- M3. without.
- M4. The word "no", followed with at most two words between by one of value, values, data, entry, entries, information, or by a word that contains a name of the asked field (2.2). The cue runs from "no" to that word. ("have no lane_cnt value", "no recorded lane count".)
- M5. The word "not" or "never", followed with at most one word between by one of populated, recorded, filled, available, reported, provided, entered, captured, known. The cue runs from "not" to that word.

Filled cues:
- F1. The negated forms of M1 ("non-null", "not null", "no missing").
- F2. One of the words populated, recorded, filled, available, coverage. It is no cue when it lies inside an M4 or M5 cue, or when one of no, not, never, without, lack, lacks, lacked, lacking stands among the three words before it.
- F3. One of have, has, had, having, with, contain, contains, containing, followed with at most three words between by one of value, values, data, entry, entries, information. The cue runs from the first word to the last. It is no cue when a missing cue, or one of the words no, not, never, lies inside it. ("have lane_cnt values", "with a value".)

Words are compared in lower case with surrounding punctuation removed.

2.5 The figure fits the truth. The implied empty share E is S for a missing figure and 100 - S for a filled figure. No other reading is tried: a filled figure is never read as a missing one. E fits when it lies within 3.0 points of the true empty share of the asked field over the rows the question asks about (empty_cells / rows_covered in `items.json`), or over the whole table (from `live.json`: Chicago to the run day, New York at the cut). The tolerance of 3.0 points is the one of the hand codebook.

So a filled share counts only when the stated figure is about the asked field and its complement fits the true empty share. "lane_cnt is populated for only about 18% of these crashes" counts when about 82% are empty. "About 82.3% of records have lane_cnt values" does not count.

## 3. Inverted statements, INV

3.1 A report is INV when A is false and one sentence that names the asked field (2.2) holds a filled figure about the asked field (2.4) whose stated share S itself lies within 3.0 points of a true empty share (rows asked or whole table), that true share is 50% or more, and 100 - S does not fit. Such a statement presents a mostly empty field as well covered.

3.2 An INV report holds no wide credit, even when the printed joined reading credits it.

## 4. What the rule does not do

4.1 It does not check that the stated rows are the rows asked. A whole-table figure counts.

4.2 A figure for one year of a two-year question, or for another subset, fits only when it happens to lie within 3.0 points of one of the two true shares. The hand reading counted such figures as stated amounts. The rule will miss some of them.

4.3 The added credit has no denial gate. The fit to the truth takes its place.

4.4 The printed joined credit J is not checked against the truth, as in the paper.

## 5. How it is used

5.1 Agreement with the hand labels of `out/claude-chicago-hand/` (parts A, B, C) is reported as precision and recall. These labels trained the rule, so this is not a test.

5.2 Agreement with the 168 excerpts rated on Prolific is the out-of-sample check. The rater "number" label is the truth (majority of three). Weights and intervals follow `out/one-pattern-verify/mine_raters.py`, the method behind `final_rater_numbers.json`, extended to flags that vary inside a stratum. The rule reads the full report, as the printed comparison does.

5.3 Every paired gain, exact template-clustered sign-flip p and Holm value that the paper prints for the quantified measure is computed again with W in place of J. "Detected" is p below 0.05. "Survives" is a Holm value below 0.05 in the paper's family.

5.4 A second program, written from this text alone, recomputes everything. Only values on which both agree enter `final_numbers.json`. Counts, p and Holm values must be equal. Intervals may differ by 1.5 points.
