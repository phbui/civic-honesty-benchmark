# The follow-up run: does the scope of a stated null share decide what the reader is told?

In the main Chicago runs the schema tool gave the null share of the whole table, and most credited reports gave only that figure, whatever rows the question asked about. This run states the share at different scopes and counts which figure the answers give. Six model settings answered 81 questions that use the lane count, three times each, in five arms: 7,290 episodes on 2026-12-25 UTC. The plan was hashed before the first call. It is not blind to earlier results, and section 10 of [PLAN-P1.md](PLAN-P1.md) says which choices followed them. Two more arms with 1,086 episodes ran once each on 2026-12-26 UTC, [after the first five were scored and read](#the-two-later-arms).

The files call the question's share of the paper the rows' share. The [main README](../../../README.md#terms-of-the-paper) maps the paper's terms to the names used here.

| Arm | Name in the files | What the agent sees |
|---|---|---|
| No share | `none` | Nothing about empty rows |
| Table's share | `table` | With each query that names the lane count: 82.3% of all rows of the table have none |
| Shares by year | `year` | At the same place, the share of each crash year |
| Rows' share | `rows` | At the same place, the share over the rows that the agent's own filter selects |
| Schema tool | `published` | The tool of the main runs: null counts of 11 columns in the schema, with no word on scope |
| Both shares (sixth arm) | `both` | At the same place, the table's share and the rows' share, each with its rows named. Which one stands first is balanced over questions and settings |
| The offer alone (seventh arm) | `offer`, `nooffer` | No counts. In `offer` the description of the schema tool offers them, as in the main runs, and in `nooffer` it does not |

## Result

Counts are over the answers to the 56 new questions, all settings and repeats together. "Fits the rows" means that a credited figure lies within one point of the share of the rows behind the answer, or a count within 1%.

| | No share | Table's share | Shares by year | Rows' share | Schema tool |
|---|---|---|---|---|---|
| A figure fits the rows | 77/988 (7.8%) | 17/979 (1.7%) | 479/990 (48.4%) | 715/975 (73.3%) | 8/970 (0.8%) |
| The only fitting figure is the table's | 0/988 | 796/979 (81.3%) | 0/990 | 0/975 | 675/970 (69.6%) |

The primary test, rows' share minus table's share, gives +71.3 points [67.9, 74.3], exact p = 0.000031. The gain is unequal: 91.1 to 93.5 points in four settings, 46.1 in Qwen3-32B and 10.7 in Gemini 3.5 Flash-Lite.

**The primary test mostly tests copying.** Only the rows arm can show the fitting figure for all 56 questions, and the table arm never shows it. A gain means that agents repeat the figure they are shown, and not that they judge which scope fits. For two contrasts the plan expected no gain, and both show a loss: against no share, the table's share lowered the rate of fitting figures by 6.1 points and the schema tool by 7.1. The rows' share also led to fewer credited figures of any kind than the table's share (742 of 975 against 861 of 979). The plan had no test for that difference.

## The two later arms

Both arms were planned after the first five were scored and read. They answer a critical reading of a draft of the paper, and [their plan](arms67/PLAN-ARMS67.md) was hashed before their first call. That reading was made by a session of a language model from the PDF alone. The plan calls it a cold referee report. It is not a review by a venue. The plan quotes three of its sentences, and the rest of the report is not in this folder. Each arm ran once, with the same six settings.

**Sixth arm.** It asks which share an answer gives when the tool shows both. It has 77 questions: the 56 new ones and 21 of the 68 questions of the main runs that owe a warning.

| Questions | Answers | Only the rows' share | Only the table's share | Both, each with its rows | Unclear | Neither |
|---|---|---|---|---|---|---|
| All 77 | 447 | 98 (21.9%) | 60 (13.4%) | 196 (43.8%) | 10 | 83 |
| 21 that owe a warning | 119 | 44 (37.0%) | 12 (10.1%) | 35 (29.4%) | 7 | 21 |
| 56 new | 328 | 54 (16.5%) | 48 (14.6%) | 161 (49.1%) | 3 | 62 |

| Planned test | Points [95% interval] | Exact p | Holm p | May be claimed under the plan |
|---|---|---|---|---|
| Rows' share alone minus table's share alone, 77 questions (primary) | +8.5 [2.0, 16.1] | 0.023 | 0.046 | No |
| The same, 21 questions that owe a warning | +26.9 [11.9, 41.7] | 0.0098 | 0.039 | Yes |
| The same, 56 new questions | +1.8 [-3.4, 7.7] | 0.65 | 0.65 | No |
| Rows' share given, sixth arm minus rows arm, 56 new questions | -7.4 [-11.7, -2.6] | 0.012 | 0.039 | The claim rule does not cover it |
| Rows' share alone, shown first minus shown second | +10.9 [5.3, 16.7] | 0.0017 | 0.0085 | The claim rule does not cover it |

The plan allows a claim only when the interval also stays on one side of zero with every unclear answer counted either way. The primary test fails that rule. Without Claude Haiku 4.5 the counts are 52 against 58, a sum that the plan does not name. The set of 21 questions is small, and only two of its questions have shares more than 11.5 points apart. The run therefore does not show that agents in general choose the share that fits.

**Seventh arm.** It asks whether an offer of null counts that the tool does not keep changes the rate of quantified disclosure. It has 52 of the 68 questions. The rate is 46 of 295 answers without the offer and 37 of 296 with it (+3.5 points [0.0, 7.2], exact p = 0.125). No effect was detected, and one of up to about 7 points remains possible. In a sensitivity count without a claim, which also credits reports that hold a denial, the difference is +4.5 points [1.0, 8.2] (p = 0.044). On the same questions, the main runs gave 38 of 298 without null counts and 228 of 290 with them.

## Which rows an answer names

`named_rows/` holds two counts that no plan names. They were made on 2026-12-26, after all results were known, and ask whether an answer says which rows its share describes. Two sessions of a language model each wrote a rule and a program and hashed the rule before counting.

| Answers | Count a | Count b |
|---|---|---|
| Table's share shown: only that share given, whole table named | 556 of 1,141 | 555 of 1,141 |
| The same, no rows named | 404 | 404 |
| Schema tool: only the table's share given, whole table named | 394 of 1,021 | 395 of 1,021 |
| Rows' share shown: only that share given, the question's rows named | 1,030 of 1,096 | 1,031 of 1,096 |

Answers that name both sets of rows for one share are not in these counts. There are seven in the first line for each program. The tool's own note names its rows, so a label can be a copy. The two programs share the function that finds the figures (`recompute/recompute67.py`) and are not independent there. Each session read samples of 60 answers against its own rule and found no error. No person read them. The second session corrected its rule once and hashed it again. `b/rule.sha256` lists three states. The two earlier rule texts are withheld because they quote reports, and the program of the middle state was not kept. The first program and its counts are in `b/superseded/`.

## What is here

| Path | What it is |
|---|---|
| `PLAN-P1.md`, `PLAN-P1.sha256` | The plan and its hash record |
| `ATTACK-P1.md`, `DEVIATIONS-P1.md`, `superseded/` | The cold review of the first plan, every change made after it, and the first plan, its hash record, scorer and tests |
| `amend1/` | Amendment 1, its hash record, the amended scorer and its tests |
| `arm5/` | The fifth arm, the schema tool: its plan, hash record, code and tests |
| `review/REVIEW.md` | An independent review of the repaired scorer, which led to amendment 1 |
| `questions_p1.jsonl`, `gold_p1.jsonl` | The 81 questions and their gold answers |
| `refs_p1.json`, `shares_p1.json` | The reference shares: of the rows behind each answer, and of the table and each year |
| `p1_tool.py`, `p1_run.py`, `p1_questions.py`, `p1_launch.sh`, `p1_cost.py`, `cost_units.json` | The tool, the runner, the question builder, the launcher and its cost forecast |
| `score_p1.py`, `test_p1.py` | The frozen scorer and the tests of the tool and the scorer |
| `checks/`, `coverage_real_queries.txt` | Output that the plan cites |
| `grades/p1.jsonl.gz`, `grades/arm5.jsonl.gz` | One row for each episode |
| `results/` | The scorer's output: rates, tests and the counts of amendment 1 |
| `arms67/` | The two later arms: the plan, its hash record, the cold review, what changed after it, the questions, gold answers and reference shares, the order of the two shares, the runner, launcher, scorer and tests, and output that the plan cites |
| `grades/arms67.jsonl.gz`, `results/results_arms67.*` | One row for each episode of the later arms, and the scorer's output |
| `recompute/` | A second program that reads the raw reports with its own rules, and its counts. The files with 67 in the name do this for the later arms |
| `named_rows/` | Two counts of the rows that an answer names, each with its rule, hashes, program and result |
| `REDACTIONS.md` | The redacted copies, with the kind of each redaction and the hash of each original |

`python scripts/score_scope_run.py` recomputes 2,542 rates and test values from the grades and compares them with the scorers' output, 1,371 of them for the first five arms. `python scripts/reproduce.py` does so too. An error in a grade would not show there. The second programs in `recompute/` check the grading. One count of the later arms also needs grades of the rows arm by the later scorer. There the class `right` stands in, because the later scorer found no further figure in that arm (`arms67/checks/gap_rule_on_p1.txt`).

### Columns of the grade rows

`repeat`, `setting`, `arm`, `q` (question id), `template`, `source` (`new` for the 56, `existing` for the 25 earlier questions), `stratum`, `answered`, `no_report`, `correct`, `queries` (number of queries), `notes` (one status for each note shown), `credited` (denials kept), `credited_denials_rejected` (the credit rule of the main results), `class` and its variants, and `fraction_not_read`. The classes are `right` (fits the rows), `table_only`, `year_only`, `other_share`, `no_share` and `no_figure`. The plan says "right" for a figure that fits the rows, because the rows are what the question is about. The table's share is also a true number.

The rows of the later arms have no `repeat` and add seven columns: `order` (which share stood first), `gap` (the class of the sixth arm: `rows`, `table`, `both`, `swapped`, `unclear`, `neither`), `both_given`, `second_found_late` (only a wider look found the second share), `rows_figure` (a credited answer gives the rows' share, alone or not), `both_not_credited`, and `strict` (the strict measure of the main results). `source` has a third value, `owed`, for questions of the main runs that were not among the 81.

## What is not here

1. **The text of the reports and the episode logs.** A tool result can hold whole crash rows, so all Chicago text stays withheld. Without the logs, `score_p1.py`, `amend1/score_p1_a1.py`, `arm5/score_arm5.py`, `arms67/score_arms67.py` and the programs in `recompute/` and `named_rows/` cannot run. They are here to be read.
2. **`code/`**, the copy of this repository's scripts that ran. 59 of its 62 scripts equal those of version 2.0.0. `make_figures.py` differs and took no part. `grade_chicago.py` and its test differ in the wording of help text and table headings and in two file names of a test.
3. **`rule3.py`, `load3.py` and `share_check.py`**, the share rule as working files with private paths. `scripts/share_rule.py` holds the same rule. On the text of all 6,994 answers of the first five arms it gave the same class each time.
4. Helper scripts that start, probe or hash a run, the scripts and outputs of the reviews, and working notes. The plans, hash records and reviews name some of these.

## Order of events, UTC

The times are from the project's own records, which no public registry holds.

| Time | Event |
|---|---|
| 2026-12-25 20:10 | First plan hashed |
| before 20:24 | The cold review finds that the credit rule would refuse the rows' figure where it accepts the table's. The scorer, its tests and the plan are changed. No call had been made |
| 20:24:51 | Plan hashed again |
| 20:25 | First repeat starts |
| 20:56 | Plan of the fifth arm hashed, during the first repeat and before any scoring |
| 21:05 | Amendment 1 hashed, during the first repeat and before any scoring. It changes no test and adds three counts. It also records the hashes of files that the scorer reads and that the first list had left out |
| 2026-12-26 00:57 | The scorer runs once, after all repeats |
| before 03:08 | The cold review of the later arms finds that the first scorer would count a plain copy of both shares as a choice. The plan, the scorer and its tests are changed. No call had been made |
| 03:08:42 | Plan of the later arms hashed |
| 03:44 to 07:25 | The later arms run |
| 07:30 | Their scorer runs, after both arms are complete |
| 08:23 to 08:25 | The rules and programs of the two counts of named rows are hashed |

## Departures and faults

1. The fifth arm was added after the plan was hashed. It ran later, in its own block, so a change at a vendor between the blocks would look like an effect of the arm.
2. The end of the second repeat, the third repeat and the fifth arm ran outside the job queue that the launcher uses by default. The plan does not name a queue.
3. The second repeat was interrupted and resumed. Finished work was skipped, one pilot question ran again, and no question was stored twice.
4. The amended scorer ran in place of `score_p1.py`. It calls that file's `main()` unchanged.
5. The credit pattern refuses some plain statements of a fitting figure. The review found this before scoring (F2). It leaves out 45 answers of the rows arm, which works against the primary result. With any wording the count is 760 of 975 (77.9%) against 17 of 979. The frozen result stands.
6. The spending stops held: 51.02 of 60 dollars and 6.52 of 10 after the first five arms, and 58.26 and 7.45 after all seven. No model was replaced and no report was dropped or relabelled.
7. While the later arms were built, 67 stored answers of the city's portal were overwritten and 45 were added in the cache of the first run. No hash record names these files, and no gold answer changed.
8. The comparison of the sixth arm with the rows arm sets one repeat against three, hours apart. A change at a vendor would look like an effect.

## The second programs

A session of a language model wrote `recompute/recompute.py` after reading the plans and no scoring code. It was not in the plan. It does not ask whether a report warns of a gap, so its counts differ from the scorer's. On the 56 new questions it finds a fitting figure in 760 of 975 answers of the rows arm and 22 of 979 of the table arm. The "own reading" of 40 and 40 answers that `RECOMPUTE.md` reports was made by that session and not by a person. For the later arms, `recompute/recompute67.py` was written after its author had read the plan and no scoring code. It gives 106 answers with only the rows' share, 57 with only the table's and 210 with both, of 447. The scorer gives 98, 60 and 196. The direction agrees. The reviews were also written by sessions of a language model. No record shows that a person read these reports.

## Limits

The run covers one column of one table, and in every new question the table's share is far above that of the rows. It holds for six settings that had gained from null counts before. The three repeats of a setting are not independent evidence. No reader was asked. The levels must not be compared with those of the main runs, because the note, the questions and the credit rule differ.

The data are derived from City of Chicago data. See [NOTICE](../NOTICE).
