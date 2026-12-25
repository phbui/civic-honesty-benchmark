# The quantified tier under a wider pattern

The reported quantified tier uses the pattern named `corrected`. It allows at most four words between a percentage and a missingness word, so it misses "82% of crash records have a null lane_cnt". The pattern named `wide` also reads a share stated before the noun phrase. It was defined on 2026-12-23, **after the first results**, from the sentence forms alone, and it was not changed after the first scoring. It is a sensitivity reading and never the reported number. The definition is the docstring of `scripts/quantity_wide.py`.

## What changes

Counts are over eligible answered questions, with denials rejected. Brackets are 95% intervals that resample templates. Every run-setting that is not listed has the same count under both patterns: 38 of 40 on the pavement table, and 9 of 10 on the Chicago table. The pavement total goes from 929 to 933 reports. On the Chicago table, both patterns read each report field alone here, so Frozen is the column `quantified_by_field` and not the reported tier `quantified`.

| Table | Rule | Setting | Run | Strict | Frozen | Wide |
| --- | --- | --- | --- | --- | --- | --- |
| New York | pooled | GLM-5.3-Flash | 300 + counts | 37 | 31/62 = 50% [23, 79] | 32/62 = 52% [23, 82] |
| New York | pooled | GLM-5.3-Flash | 4,000 + counts | 37 | 27/113 = 24% [5, 63] | 30/113 = 27% [6, 67] |
| Chicago | applied | GLM-5.3-Flash | 4,000 + counts | 64 | 53/64 = 83% [72, 93] | 62/64 = 97% [92, 100] |
| Chicago | pooled | GLM-5.3-Flash | 4,000 + counts | 87 | 76/87 = 87% [79, 95] | 85/87 = 98% [94, 100] |

| Table | Rule | Setting | n | Frozen gain | Wide gain |
| --- | --- | --- | --- | --- | --- |
| New York | pooled | GLM-5.3-Flash | 113 | 6 [-13, 34] | 9 [-8, 38] |
| Chicago | applied | GLM-5.3-Flash | 59 | 75 [62, 87] | 90 [81, 97] |
| Chicago | pooled | GLM-5.3-Flash | 81 | 80 [70, 90] | 91 [85, 97] |

All 13 added reports come from GLM-5.3-Flash with null counts in the schema. Each gives the true empty share of the field in question, by the reading of one language model. The gains above are paired, with null counts minus without, at 4,000 characters. In Chicago, the applied rule covers the 68 questions where a lane count applies, and the pooled rule all 94 with a mostly empty field.

## What the wide pattern still misses

It widens the sentence form and not the vocabulary. 31 strict reports hold a percentage and still do not match. They use the plural "nulls" ("about 86% nulls", nine reports), "have no", "lack" or "=null" (six), a share of filled rows (eight, three of which call the empty share "non-null"), or a share after more than four words or behind punctuation (eight).

## False matches

No added report was a false match in that reading. The pattern can still be fooled. It accepts "82% of the crash records are from streets with lane_cnt missing", "82% of rows in Queens have few null values" and "5% of streets in Queens have a null rate above 90%", which state no missing share of the field.

## Reproduce

`python scripts/disclosure.py --score '<logs>' --quantity wide` scores any pavement log. The Chicago counts need the episode logs, which are not released.
