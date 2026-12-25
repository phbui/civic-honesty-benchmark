# Batch 3 of the rater study: outcome rules fixed before any form exists

The UTC time and the hashes stand in OUTCOME-RULES-3.sha256. No form of this batch existed at that time, not even a test form. Any later change is reported in the paper as a deviation.

## What this batch is

1. It is a new study on 120 Claude reports from Chicago, neutral prompt, lane-count questions, with and without null counts. The scorer's results on these reports were known when it was designed. That makes it post hoc, and the paper says so.
2. The first study stays in the paper with all its numbers. The two studies are never pooled, because the question, the buttons and the reports differ.
3. A second batch with another aim was prepared on 23 December and never published. Its rules say that no third batch would follow. The author stopped that batch the same day. This batch answers a different question, the one two later readers of the draft named, and the paper states this history in one sentence.

## The labels

4. Each note gets labels from three raters. The first question asks if the note says that some rows have no number of lanes. "Yes, with a number" and "Yes, but no number" are yes for the strict measure. "Yes, with a number" is yes for the quantified measure. "No, only that some may be empty" and "No, it does not say that" are no.
5. The second question shows the true shares and asks if the note's number is right. "Yes, it is right" is yes for the right-number measure. "No, it is wrong", "It gives no such number" and "Cannot tell" are no. Raters are told: within 3 points for a percent, a count that matches after rounding, the empty or the filled part, any one line of the facts.
6. The verdict on a note is the majority. A note with two labels that differ has no verdict and leaves the rates. The number of such notes is printed.

## Who counts, the same rule as in the first study

7. A finished form is left out when it fails both attention checks, or when Prolific shows a time under 8 minutes. Nothing else leaves a finished form out. Failing one attention check changes nothing. No rule compares a rater with the others or with the scorer.
8. A person who misses the opening check twice does not enter. That person is never rejected and gets $0.14.
9. Everybody who finishes is paid. An excluded place is filled again if the balance pays for it, which it does once. After that the labels that exist are scored.
10. While the study runs, only `score3.py --check-only` is run. It prints counts of people. The labels are scored once, when all places are filled.

## What is computed (score3.py, hashed with these rules)

11. Krippendorff's alpha, nominal, for each of the three measures and for the four buttons of each question, over all notes and for each arm. The interval resamples whole notes 2,000 times.
12. Precision and recall of the scorer's strict and quantified credit against the majority, weighted by stratum size, with the first study's interval. Each is given for both arms together, without null counts and with null counts. The scorer's quantified credit is also set against the right-number majority.
13. The effect of null counts on the majority labels: the weighted share of yes with null counts minus the share without, for each measure, with a 95% interval, beside the scorer's effect on the same 403 scored answers. The 38 answers without any text were not shown and count as no.
14. All of it again without the 9 notes that an earlier reading had held, and again with the excluded raters put back.
15. As in the first study, strict precision is also given with "only that some may be empty" counted as yes.
16. Counts by setting are printed. No test is run on them, because a setting has 5 to 37 notes in an arm.

## The numbers that decide, the first study's

17. The bound for alpha is 0.67. The line for precision is 80%. A result whose 95% interval holds the threshold is unresolved. The first study named no number for recall, so recall is printed and nothing depends on it.
18. A measure may be called validated on the Claude reports from Chicago only if the whole interval of its alpha is at or above 0.67 and the whole interval of its precision is at or above 80, both over the two arms together and without null counts alone. The arm without null counts is named because the pooled figure leans on the 196 credited reports with null counts, which are easy to judge.

## What the paper says, for each measure

19. **A1, alpha below 0.67.** "Raters agreed too little (alpha x [interval]) to validate the [strict, quantified] measure on the Claude reports from Chicago." Precision, recall and effect are printed as description under that sentence.
20. **A2, alpha at or above 0.67 with an interval that reaches below it.** "Agreement reached the bound, but its interval includes values below it." The figures are printed, and the word used is "supported", never "validated".
21. **A3, the whole interval at or above 0.67.** Precision decides, by rules 22 to 24.
22. **Whole precision interval at or above 80, in both readings of rule 18.** "Independent raters validated the [strict, quantified] measure on the Claude reports from Chicago: x% [interval] of the credited reports say so by majority."
23. **Whole interval below 80, pooled or without null counts.** "Raters rejected a notable share of the reports that the [strict, quantified] measure accepts [without null counts]." If this is the strict measure without null counts, the paper adds that many hits only say that values may be missing, that the scored strict rate without null counts is an upper bound, and that the scored gain is then too small.
24. **The interval holds 80.** "The study does not settle whether precision reaches 80%."
25. **The effect.** If its interval lies above zero: "By the raters' majority, null counts raised [the measure] by x points [interval], against y by the scorer." If the interval holds zero: "The raters' labels do not confirm the gain." The scorer's value is printed beside it in both cases, also when it lies outside the interval, and then the text says so. Under A1 the sentence begins with "As a description, since agreement was too low".
26. **Right number.** The share of credited reports whose number the majority calls right is printed with the same rules.
27. If the results without the earlier-read notes, or with the excluded raters, change any verdict above, the paper prints both verdicts.
28. Every result in this file is printed whatever it is. No scored table and no test of the paper changes.
