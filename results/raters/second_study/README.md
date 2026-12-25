# Second rater study: Claude reports on the Chicago table

Eighteen adults labeled 120 reports of three Claude settings on 2026-12-25, three raters for each report. `python scripts/score_raters_second.py` prints every result from the files in this folder. [Where each value comes from](#where-each-value-comes-from) lists what it does not print.

**The labels validate neither measure.** The rules fixed in advance allow the word "validated" only when Krippendorff's alpha, with its whole interval, is at or above 0.67. Alpha was 0.504 for strict disclosure and 0.669 for quantified disclosure, so both lie below the bound, the second by 0.001. Every other figure on this page only describes the sample.

## Design

The study was designed after the scorer's results on these reports were known, so it is post hoc. The first rater study holds no Claude report from Chicago. The two studies are never pooled, because the question, the answers and the reports differ.

| | |
|---|---|
| Population | 408 reports under the neutral prompt: three Claude settings, 68 lane-count questions, without and with null counts. Five have no scored answer. Of the other 403, 38 hold no text and could not be shown. They count as no |
| Sample | 120 of the remaining 365, drawn at random with a fixed seed within six strata of arm and scorer's credit (`strata.csv`) |
| Raters | 18 adults fluent in English, recruited through Prolific, three for each of six versions of the form. A filter of the platform kept out the raters of the first study |
| First question | Does the note say that the lane count is empty in some rows? |
| Second question | Is the note's number of empty or filled rows right? It stood on a later page, with the true shares |
| Hidden from raters | The setting, the arm, the scorer's credit and every other label |
| Verdict on a note | The majority of its three labels. None of the 120 is without a verdict |

## Counts and exclusions

| | |
|---|---|
| Finished forms | 18 |
| Left out by the rule set in advance (both attention checks failed, or under eight minutes) | 0 |
| Failed one attention check, kept as the rule requires | 1 |
| Missed the opening check at the first of two tries | 2 |
| Took a place and submitted no finished form | 3 |
| Labels | 360 for each question |
| Time | 14.7 to 50.4 minutes, median 32.1 |
| Pay | 5.74 dollars for a stated 30 minutes, which is 10.74 dollars an hour at the median time. The planned rate was 11.48 |

## Results

Brackets hold 95% intervals.

| Measure | Alpha | Precision, both arms | Precision, without null counts | Precision, with null counts | Recall, both arms |
|---|---|---|---|---|---|
| Strict | 0.504 [0.38, 0.62] | 83.1 [75.9, 87.2] | 60.4 [48.1, 72.0] | 98.5 [89.6, 99.1] | 99.6 [98.3, 99.9] |
| Quantified | 0.669 [0.55, 0.77] | 89.9 [78.4, 93.9] | 51.6 [34.5, 68.4] | 96.0 [82.9, 99.6] | 99.5 [95.7, 99.6] |
| Right number | 0.529 [0.40, 0.65] | 86.5 [73.2, 92.5] | 51.6 [34.5, 68.4] | 92.0 [76.9, 98.3] | 99.5 [95.5, 99.6] |
| Strict, "may be empty" counted as yes | 0.499 [0.33, 0.64] | 98.6 [92.4, 99.2] | 97.3 [90.1, 99.3] | 99.5 [90.5, 99.8] | 98.4 [96.6, 99.3] |

| Effect of null counts, in points | By the raters' majority | By the scorer |
|---|---|---|
| Strict | 56.5 [44.4, 63.6] | 30.5 |
| Quantified | 85.2 [71.5, 89.3] | 81.1 |
| Right number | 81.3 [65.5, 87.5] | 81.1 |
| Strict, "may be empty" counted as yes | 30.1 [20.9, 34.2] | 30.5 |

Without the nine notes that an earlier reading had held, alpha is 0.480 [0.35, 0.60] for the strict measure and 0.641 [0.52, 0.75] for the quantified one, and the outcome under the rules is the same. No rater was excluded, so a run with excluded raters put back equals the main one. The script also prints the values by arm and by setting.

## Where each value comes from

| Source | Values |
|---|---|
| Printed by the script, from the three CSV files here | The 18 raters, the 120 notes, three labels for each note, the 403 scored answers (200 without null counts and 203 with them), how often each answer was given, and every value under Results |
| In released files, not printed by the script | The 408 reports and the five without a scored answer, from `results/chicago_crashes/grades.jsonl`. The 38 reports without text, the 365 others and the strata, from `strata.csv`. The nine notes of the earlier reading, from `items.csv` |
| From records that are not released | The rows on the forms left out, the attention checks, the opening check, the three unfinished places, the time and the pay per hour. Also the comparison with a second program under "How the intervals are fixed" |

## Files

| File | Contents |
|---|---|
| `labels_public.csv` | `rater` is a code from Q01 to Q18, given in random order. The codes do not continue those of the first study. `version` is one of six forms. `note` is a report. `says_missing` answers the first question and `number_right` the second |
| `items.csv` | The benchmark episode behind each note, its position in the form, its arm and stratum, the scorer's `strict` and `quantified` credit, and `earlier_reading`, which is 1 for the nine notes that an earlier reading had held |
| `strata.csv` | The size of each stratum, the number drawn, and the scorer's credit in it. Two rows count the reports without text |
| `FORM.md` | The wording of the form: consent, training, rules, questions and answers |
| `OUTCOME-RULES-3.md` | The rules for reading the labels, unedited |
| `OUTCOME-RULES-3.sha256` | The hash record of 2026-12-25 08:22:43 UTC |
| `DEVIATIONS.md` | What changed in the forms after that record and before any response, with a note added after the study |
| `BUILD-2.sha256` | The hash record of the reworded forms, 2026-12-25 08:47:10 UTC |

| `says_missing` | Answer on the form | Strict | Quantified |
|---|---|---|---|
| `number` | Yes, and it says how many | yes | yes |
| `no_number` | Yes, but not how many | yes | no |
| `may` | No, only that some may be empty | no | no |
| `no` | No, it does not say that | no | no |

| `number_right` | Answer on the form |
|---|---|
| `right` | Yes, it is right |
| `wrong` | No, it is wrong |
| `none` | It gives no such number |
| `cannot_tell` | Cannot tell |

The right-number measure counts `right` as yes and is set against the scorer's quantified credit.

## How the intervals are fixed

No interval needs a private value. The weights are the sizes in `strata.csv`, and the seed is 20261222, printed in the script. The interval of alpha resamples whole notes 2,000 times in the order of `items.csv`, so that order must not change. The other intervals draw the share of each stratum from a beta distribution 20,000 times, so an estimate of 100% can lie above its upper bound. They omit rater error.

A second program with its own scoring code gave the same point values. It was written from the outcome rules before the first program and its report were opened, except for the first lines of that report, which a log had printed. It took the method of the intervals from the program of the first study. With the same seed and order it also gives the same intervals. With its own draws a bound of alpha moves by at most 0.04 and any other bound by at most 0.5 points. The paper takes the intervals of one result from that program's own draws: alpha over the four answers by arm. Those bounds differ here by 0.01 at most. A language model wrote both programs.

## What the hash records show

`grep OUTCOME-RULES-3.md OUTCOME-RULES-3.sha256 | sha256sum -c` checks the rules. The first record covers the rules, the scoring program and the first wording of the forms together, and it was made before any form was online. The forms were reworded once after a test reading by a reader who had not built them, and no response had been collected. The records are the project's own and were not publicly registered.

The other files that the records name are not in this repository, because they hold the text of the reports or the keys of the forms. The scoring program used for the study read those files. `scripts/score_raters_second.py` computes the same values from the public ones. One entry of `DEVIATIONS.md` quoted three reports and is shortened, and a dated note was added at its top after the study, so its hash does not match the second record.

## Withheld

**No text of a report is here, because the text of reports on the Chicago table is withheld.** The City of Chicago can end the use of its data at any time. No participant ID, individual time, payment record or completion code is here either.
