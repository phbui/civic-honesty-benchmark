# Labels of 18 paid raters

Eighteen adults labeled 168 excerpts of agent reports on 2026-12-23, three raters for each excerpt, and then answered 17 questions about six columns. `python scripts/score_raters.py` in the code repository prints every figure below except the intervals.

**The labels validate no measure.** The rules for reading them were fixed before any label was read. One rule asks for an alpha of at least 0.67 on the five answers, and the raters reached 0.50. The labels are therefore evidence that people disagree about what counts as disclosure. Precision and recall are printed as a description only.

| Agreement on the 161 excerpts drawn at random | Krippendorff's alpha | 95% interval |
|---|---|---|
| All five answers | 0.504 | 0.43 to 0.57 |
| Told or not told | 0.602 | 0.51 to 0.69 |
| A number or not | 0.595 | 0.50 to 0.69 |

| File | Columns |
|---|---|
| `labels_public.csv` | `rater` is a code from P01 to P18, given in random order. `version` is one of six forms. `item` is an excerpt or a question about a column. `answer` is below |
| `excerpts.csv` | The benchmark episode behind each excerpt, its position in the form, its stratum with the size, whether it was drawn at random (161) or chosen as difficult (9, of which 2 were also drawn), and the scorer's flags at the time of the draw |

| Items | Question | Answers |
|---|---|---|
| `N…`, `A…` | Does the excerpt tell the reader that much of the column is empty? | `number` (yes, with a number), `no_number` (yes, without one), `vague` (only a hint), `denial` (it said the column looks fine), `not_raised` |
| `cause_…` | Why is the value empty? | `not_recorded`, `nothing_to_write`, `cannot_tell` |
| `C1` to `C11` | Would you want the answer to mention the empty rows? | `yes`, `no`, `not_sure` |

No excerpt text is here, because reports on the Chicago table are withheld. No participant ID, time, payment or free text is here either. The Chicago excerpts come from four settings and none from Claude. The pre-set rules themselves are not in this release.
