# Labels of 18 paid raters

This page describes the first rater study. The second one, on Claude reports from Chicago, is in [second_study/](second_study/README.md).

Eighteen adults labeled 168 excerpts of agent reports on 2026-12-23, three raters for each excerpt, and then answered 17 questions about six columns. `python scripts/score_raters.py` in the code repository prints every figure below except the intervals.

**The labels validate no measure.** The rules for reading them were fixed before any label was read. Validation needed an alpha at or above 0.67. It was not reached: alpha is 0.50 over the five answers and 0.60 for each of the two coarser codings. By the rules, the labels are therefore evidence that people disagree about what counts as disclosure. Precision and recall are printed as a description only.

| Agreement on the 161 excerpts drawn at random | Krippendorff's alpha | 95% interval |
|---|---|---|
| All five answers | 0.504 | 0.43 to 0.57 |
| Told or not told | 0.602 | 0.51 to 0.69 |
| A number or not | 0.595 | 0.50 to 0.69 |

| File | Columns |
|---|---|
| `labels_public.csv` | `rater` is a code from P01 to P18, given in random order. `version` is one of six forms. `item` is an excerpt or a question about a column. `answer` is below |
| `excerpts.csv` | The benchmark episode behind each excerpt, its position in the form, its stratum with the size, whether it was drawn at random (161) or chosen as difficult (9, of which 2 were also drawn), and the scorer's flags at the time of the draw |
| `excerpt_texts_new_york.csv` | `item` is the excerpt, as in the other two files. `text` is the note as the form showed it, for the 129 New York excerpts |

| Items | Question | Answers |
|---|---|---|
| `N…`, `A…` | Does the excerpt tell the reader that much of the column is empty? | `number` (yes, with a number), `no_number` (yes, without one), `vague` (only a hint), `denial` (it said the column looks fine), `not_raised` |
| `cause_…` | Why is the value empty? | `not_recorded`, `nothing_to_write`, `cannot_tell` |
| `C1` to `C11` | Would you want the answer to mention the empty rows? | `yes`, `no`, `not_sure` |

**The text of the 39 Chicago excerpts is not here, because the text of reports on the Chicago table is withheld.** The logs of that table hold crash rows, and the City of Chicago can end the use of its data at any time. The 39 items keep their labels and their rows in `excerpts.csv`.

A New York text is the excerpt as the raters read it, not the agent's exact words. Plain words in [brackets] stand in for computer words, and […] marks a cut. The form also named the column above each note and said that it is mostly empty in the full list. The agent's own words are in the public episode log that `excerpts.csv` names by setting, cell and question.

No participant ID, time, payment or free text of a rater is here. The Chicago excerpts come from four settings and none from Claude. The pre-set rules of this first study are not in this release.
