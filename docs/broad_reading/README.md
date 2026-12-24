# The broad reading: post hoc

**This reading is post hoc.** It was written on 2026-12-24, after every result was known and from a hand reading of 170 reports by a language model. It is a sensitivity reading. The reported measure of quantified disclosure does not change.

The reported pattern misses statements such as "populated for only 18% of these crashes". The broad reading adds credit when one sentence names the column and gives a share, stated as missing or as filled, that lies within three points of a true empty share. It removes credit from a statement that inverts the figure.

| File | SHA-256 | Hashed, UTC | Status |
|---|---|---|---|
| [RULE.md](RULE.md) | `38aa9f26ca5d69dfa2c817318ac36d9582f9f6bfc32c3ea1813ded383f596d99` | 2026-12-24 13:05:24 | Before any report was scored with it |
| [NOTES-1.md](NOTES-1.md) | `6479a25ac81acd46d9bf844836eeb378172cb5282a75a0cad908d5a01945c97f` | 2026-12-24 13:08:20 | Reading conventions, before any report was scored |
| [RULE-2.md](RULE-2.md) | `5b772a3e5ae2f00930af0db2a4c7c53bf89703b8d110a229f326d3a3774b9fdf` | 2026-12-24 13:12:02 | Amendment after the first scoring run |

The files are the hashed text, which calls the reading "the wide reading" and names working folders that are not in this repository. It is not the wide pattern of [QUANTIFIED_WIDE.md](../QUANTIFIED_WIDE.md). The code is `scripts/broad_reading.py`, and the columns `broad` and `inverted` of `results/chicago_crashes/grades_prompt_arms.jsonl.gz` hold the result for each report.

Two programs gave the same credit for every report. One language model wrote the rule and both programs. No person has checked the rule or read a report for it.
