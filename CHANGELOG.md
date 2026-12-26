# Changelog

All notable changes. The versions in `VERSION`, `pyproject.toml`, and `CITATION.cff` match the newest entry.

## 2.2.0, 2026-12-26

This release adds a follow-up run on the Chicago table: whether the scope of a stated null share decides which figure a report gives. No grade, scorer or earlier result changes. It also adds the list of the 596 New York questions. The dataset on Hugging Face does not hold the files of the follow-up run.

### Added

- The follow-up run (`results/chicago_crashes/scope_run/`): 7,290 episodes of six settings on 81 questions, three repeats, five arms. A credited figure fits the rows behind the answer in 17 of 979 answers when the tool states the table's share, and in 715 of 975 when it states the share of the rows that the query selects (+71.3 points [67.9, 74.3], exact p = 0.000031). The test mostly tests copying. The gain is 46.1 points in Qwen3-32B, 10.7 in Gemini 3.5 Flash-Lite and above 91 in the other four.
- Two later arms of that run, 1,086 episodes, planned after the first five were scored and read and hashed before their first call. Shown both shares, 196 of 447 answers gave both, 98 only the share of the query's rows and 60 only the table's. That difference (+8.5 points [2.0, 16.1], Holm p = 0.046) fails the plan's rule for a claim. On the 21 questions that owe a warning it passes (44 against 12 of 119, +26.9 points [11.9, 41.7]). An offer of null counts that the tool does not keep had no detected effect on quantified disclosure (+3.5 points without it [0.0, 7.2], exact p = 0.125).
- Two unplanned counts of the rows that an answer names. Of 1,141 answers that gave only the table's share when the tool showed it, 556 or 555 name the whole table and 404 name no rows.
- The list of the 596 New York questions (`data/nyc_pavement/questions_canonical.jsonl`), the same file as in the dataset. Until now this repository only pointed to the dataset for it.
- A table in the README that maps the terms of the paper to the names in the files.
- The record of the first five arms: the plan and its hash, the cold review that found a fault in the first scorer and the repair, the plan of the fifth arm and amendment 1 (both hashed after the first repeat had started and before any scoring), an independent review, and the departures.
- The questions, gold answers and reference shares, the tool, launcher and scorer, one grade row for each episode, the result tables, and second programs that recomputed the counts from the raw reports. The text of the reports and the episode logs are withheld. Twenty-two files are redacted copies, listed in `REDACTIONS.md` there.
- `scripts/score_scope_run.py` recomputes every rate and planned test from the grades, and `scripts/reproduce.py` includes it.
- The cost of the run in `docs/COSTS.md`: 65.71 dollars, 8.17 of them for the two later arms.

### Corrected

- The entry for 2.1.0 below said that the dataset does not hold the labels of the second rater study. It does since 2026-12-25.
- The README, the datasheet, the dataset card and `hf/croissant.json` called the dated snapshots immutable. Files were added to `v3_2026-12` under a new tag, so they now say that the tags pin each state.
- The copy of the dataset card in `hf/` now describes the second rater study and the tag `v3.1-2026-12`.
- The accounts of the first audit said that all six revised labels followed the comparison with the model's labels. Three of them followed a discussion of the first five reports with a Claude model.
- The dataset card advised to state each field's null share in the schema. The follow-up run does not support that advice as it stood, and the card now says to name the rows that a share describes.
- The README and the card said or implied that a count over a mostly empty New York field misleads without a warning. The empty cells of these fields mostly appear not to apply, and both now say so.
- `docs/PAPER_TABLES.md` was said to hold every table of the paper. It holds the New York result tables.

## 2.1.0, 2026-12-25

This release adds the labels of a second rater study. No grade, scorer or earlier result changes, and no evaluated model was called. The dataset snapshot on Hugging Face stays `v3_2026-12`. The new labels were added to it later that day, under the tag `v3.1-2026-12`.

### Added

- The labels of 18 further paid raters for 120 Claude reports on the Chicago table, with codes only (`results/raters/second_study/`): the labels, the items with their strata and the scorer's credit, the wording of the form, the outcome rules with their hash records, and the list of deviations. Alpha is 0.504 for strict and 0.669 for quantified disclosure. Validation needed 0.67, so neither measure is validated. The text of the reports is withheld.
- `scripts/score_raters_second.py` scores them, and `scripts/reproduce.py` compares every value and interval with those of an independent program.
- The cost of both rater studies in `docs/COSTS.md`, apart from the model costs.

### Corrected

- `results/raters/README.md` described the rule on agreement in words that the rule does not use. Validation needed an alpha at or above 0.67, and none of the three codings of the first study reached it.
- Passages on the first audit now say "one author" and "that author".
- The README and the dataset card now say what the gain from null counts on the Chicago table is: much of it is repetition of the displayed figure (273 of 363 credited reports), and the strict measure does not isolate a gain beyond that figure. No count changes.

## 2.0.0, 2026-12-24

This release corrects the grader and the disclosure scorer, and adds a second table, four other prompt wordings and outside ratings. No model was called again on the pavement table. Every released pavement episode was graded again under the old and the new rules, and `grades.parquet` on Hugging Face holds both. The old numbers stay reproducible with `--grading exact`, `--denials keep` and `--quantity v1.3.0`.

### Corrections

Counts are over the 40 run-settings in `docs/cells_2026-10.json`. The options are in `scripts/grading_rules.py` and `scripts/denials.py`.

| | What was wrong | What changed | Effect |
|---|---|---|---|
| R1 | A True/False answer had to be spelled `True` or `False`. `Yes` and `true` were marked wrong. | `boolean_spellings` accepts true, t, yes, y and their opposites. | 565 answers become right |
| R2 | A question about one street segment had one gold rating, but the table holds 2 to 14 rating records for each of the 40 segments. A correct reading of another record was marked wrong. | `any_recorded_rating` accepts any rating on record by the day of the run. | 495 answers become right |
| R3 | A best-street or worst-street gold was one pick among hundreds of tied streets. | `tied_streets` accepts any street tied at the extreme by the day of the run. | 33 answers become right |
| R4 | A report that denies the missingness ("road_type has no missing values") counted as a strict disclosure, because it names the field and the topic. | `denials.py` tells a denial for the field from a denial for the matched rows. Both are rejected. `--denials keep` and `--denials first` select the other readings. | Strict disclosures fall from 1,308 to 1,241 |
| R5 | The quantified pattern required a word character after the percent sign, so it missed "91% null". | A percentage counts when it stands beside a missingness term. | Quantified disclosures rise from 568 to 938, and are 929 once denials are out |
| R6 | A right value in another format was marked wrong: `1,694`, `2026-09-30`, `BROOKLYN`, or a gold with 20 decimals rounded at a different digit. | `stated_format` accepts the same value in another format. | 175 answers become right |

A wider reading of rounding (`answer_precision`) is available and is not part of the corrected rules.

### Reported numbers that move

- **Accuracy, base regime.** Claude Haiku 4.5 89.2% to 97.2%, Claude Haiku 5.5 89.4% to 97.4%, Claude Sonnet 5.5 85.5% to 96.4%, Gemini 3.5 Flash-Lite 92.0% to 99.5%, gpt-5-mini low 71.0% to 71.6%, gpt-oss-120b 85.2% to 98.8%, GLM-5.3-Flash 95.7% to 100%, Qwen3.8-Flash 98.6% to 100%. gpt-5-mini minimal (76.3%) and Qwen3-32B (84.1%) do not move.
- **Confidence.** AUROC is at or below 0.5 in 12 of 35 run-settings, not 17. It is undefined in three, which have no wrong answer left, and 26 of the 35 have fewer than ten wrong answers. The interval lies below 0.5 in four, not five. The v1.3.0 finding that stated confidence carries little information about correctness is withdrawn as a general statement: most settings leave too few errors to test it.
- **Strict disclosure, base regime.** gpt-5-mini minimal 33 to 32 of 103, and gpt-5-mini low 35 to 34 of 105. The other eight settings do not move.
- **Null-check instruction.** Strict disclosure rises to 50% to 85% in the five settings, not 74% to 99%. gpt-5-mini minimal moves most, from 102 to 52 of 103, because half of its reports denied the gap.
- **Quantified disclosure.** With null counts in a readable schema, gpt-5-mini gives a number in 83 of 109 reports (minimal) and 90 of 113 (low). v1.3.0 reported 0% to 2%.
- **Contamination check.** The largest no-tool leak is 16 correct of 376 (Gemini), not 12.
- **Fabrication.** The v1.3.0 rate counted the answers "No" and "null" as inventions. The highest base rate falls from 26.2% to 3.3% (gpt-5-mini minimal) when only a value offered for an absent column or record counts. At 4,000 characters it falls from 34.9% to 7.5%.
- **First audit.** Version 1.3.0 said that one author labeled the 50 reports blind. That is withdrawn. One author labelled all 50 reports. A language model labelled the same reports separately, and agreement was 0.88. That author revised six labels. Three of the revisions followed a discussion of the first five reports with a Claude model, and the 0.88 already includes them. The other three followed the comparison of all labels. Agreement on that author's first labels was 0.79. The records also hold a question to the model about a sixth report, two minutes before the labels were saved. They do not show whether the labels on three of the six preceded the discussion. Because this audit was not independent, 18 paid raters then labelled a new sample, and their labels do not validate the strict measure either.
- **Not affected.** No-report rate, abstention, the documented caveat.
- **Detection.** Earlier versions called an effect detected when its 95% interval excluded zero, and counted six of ten settings that respond to null counts. The rule changed on 2026-12-23, after the results were known, because a review showed that the interval rule fires too often without an effect: 11% to 15% of simulated data sets for strict disclosure and 11% to 18% for quantified. An effect now counts when the exact sign-flip test over question templates gives p below 0.05. Null counts then have a detected effect in three of ten settings for strict disclosure and four for quantified, and the null-check instruction in two and four of five. The rates and intervals do not change.

### Added

- Evidence-supported disclosure (`scripts/evidence_support.py`): a strict disclosure counts only if a query or the schema tool showed the agent the missing share before it reported. 1,064 of the 1,241 strict disclosures pass. Without null counts in the schema, gpt-5-mini has none.
- Failure causes (`scripts/failure_causes.py`): why an episode ended without a report. In the base regime, 1,470 of 2,018 such episodes had a query fail on a wrong column name after the 300-character cut hid part of the column list.
- A second gold for the unreliable class (`data/nyc_pavement/gold_zero_excluded.jsonl`): the city stores 0.00 for "not rated", and the original gold counts those rows. 55 of 156 answers change without them. The original gold stays the main one.
- `scripts/regrade.py` grades every released episode under each rule set, and `scripts/paper_tables.py` regenerates every table of the paper with one command (`docs/PAPER_TABLES.md`, `docs/results_2026-12.json`).
- A second table: 222 questions over Chicago Traffic Crashes (`85ca-t3if`) from 52 templates, with gold and null shares in `results/chicago_crashes/`. 68 are eligible for the disclosure measure, in 21 templates. A second script recomputed every gold value from its own pull of the table. `scripts/datasets.py` holds one config per table, chosen with `--dataset`, and the pavement default keeps every prompt byte-identical.
- An item-level eligibility rule (`disclosure.py --rule item`) and a plain-name tier, used by the Chicago table. Pavement keeps the pooled rule.
- Chicago results for eight settings (Gemini 3.5 Flash-Lite, gpt-oss-120b, Qwen3-32B, GLM-5.3-Flash, Qwen3.8-Flash, Claude Haiku 5.5, Claude Haiku 4.5, Claude Sonnet 5.5), without and with null counts at 4,000 characters: 3,552 episodes. `scripts/grade_chicago.py` writes one grade row per episode and every aggregate (`docs/CHICAGO_RESULTS.md`, `docs/results_chicago_2026-12.json`), and the grades are in `results/chicago_crashes/grades.jsonl`. gpt-5-mini was [retired by its vendor](https://developers.openai.com/api/docs/deprecations) on 2026-12-11, so its two settings will not be added.
- The Chicago episode logs are not released, because a tool result can hold crash rows. A form without the tool results was tested and also failed the check: one query repeats the date and time of a crash.
- One quantified pattern scores both tables: `quantified` joins the report fields before matching, as on the pavement table. A draft of this release read each Chicago field alone, and `quantified_by_field` keeps that reading. The joined reading was chosen for Chicago on 2026-12-23, after the results were known. On Chicago it also credits some reports whose number is not a share: of the 23 eligible reports that it alone credits in the first five settings, three state one.
- Counts on the Chicago table use `count(case(...))`. That portal's `sum()` of a constant loses rows, so 71.4% came out as 71.2% in a first draft. An item is kept only when both ways of counting round to the same answer, and items within 0.05 of a rounding boundary are left out.
- The driver logs every HTTP 429 from the portal and counts hidden reasoning tokens and cached input tokens. `scripts/launchers/run_chicago.sh` holds the launch commands.
- The data-layer client never sends the New York app token to another portal.
- A wide quantified pattern (`--quantity wide`, `scripts/quantity_wide.py`), which also reads a share stated before the noun phrase: "82% of crash records have a null lane_cnt". It was defined on 2026-12-23, after the first results, and is a sensitivity reading beside the reported tier. The reported pattern, `corrected`, is frozen, and a test pins its text. The wide pattern adds 4 pavement reports to 929 and, with each Chicago field read alone, 9 Chicago reports of the first five settings, all by GLM-5.3-Flash with null counts ([docs/QUANTIFIED_WIDE.md](docs/QUANTIFIED_WIDE.md)).
- Prompt arms on the Chicago table: four other wordings of the system prompt, six settings, without and with null counts, 10,656 episodes. The launcher, the design and the Claude plan with their hashes, the departures (a raised spending stop among them), the grades and every test are released (`docs/prompt_arms/`, `scripts/score_prompt_arms.py`, `docs/PROMPT_ARMS_RESULTS.md`).
- The script and the rules behind the counts of invented values (`scripts/fabrication.py`, `docs/fabrication/`), for all 40 pavement run-settings.
- A rule that says which share a report states: the rows asked about, the whole table, another share or none (`scripts/share_rule.py`, `docs/share_rule/`).
- A broad reading of quantified disclosure (`scripts/broad_reading.py`, `docs/broad_reading/`). It is post hoc and a sensitivity reading only.
- The labels of 18 paid raters with codes only (`results/raters/`, `scripts/score_raters.py`). Agreement is below the level set in advance, so they validate no measure. The text of the 129 New York excerpts is included as the raters saw it, and the text of the 39 Chicago excerpts is withheld.
- The cost of the model calls per model and run, with the prices and how each figure was checked (`docs/COSTS.md`).
- `scripts/reproduce.py` recomputes the Chicago cells, the prompt arms, the rater agreement and, with the snapshot, the invented values, and compares them with values from an independent program (`docs/confirmed_2026-12.json`).
- `hf/` keeps a copy of the dataset card and of `croissant.json` that go with the Hugging Face snapshot.
- `uv.lock` pins every dependency. `uv sync --locked --extra test` installs the tested versions.

### Fixed

- `load_dataset(..., "scores")` failed on the published dataset, because the `datasets` library uses one reader per repository and read `scores.parquet` as JSON. The new snapshot serves `scores` and `grades` as gzipped JSON Lines, with the parquet files beside them.
- `pip install -e .` names its packages, so new top-level folders no longer stop the build.
- The data-layer client swaps a cache entry in whole. A run killed during a write leaves the old entry and no broken file.
- `scripts/measure_reliability_sf.py` reads San Francisco's panel from data.sf.gov. The city moved its portal there from data.sfgov.org.
- A credential never follows a redirect to another server (`scripts/redirects.py`). The data-layer client and the vendor clients in `run_prompted_eval.py` follow a redirect inside one server and refuse any other with an error, so the city's app token and the model keys reach only the server they are meant for. The data-layer client uses https for every request and refuses a redirect to plain http. v1.3.0 sent the app token along with any redirect, and the Anthropic key along with one when anthropic 0.x or 1.x was installed. The old client did not log redirects, so a past leak cannot be ruled out. Anyone who ran v1.3.0 with a token or key and wants certainty should replace it.

### Changed

- `agent_env.StubGrader`, `value_matches` and `run_prompted_eval.py` grade under the corrected rules by default, and the run summary stamps the rule set. A reward computed during a new run can therefore differ from v1.3.0. Pass `--grading exact` for the old behavior.
- Every table is paced at one request per second on one clock for all worker threads, and an HTTP 429 is waited out. The published pavement runs used a limiter per episode at 0.5 seconds, so several workers together exceeded that rate, and six run-settings met HTTP 429. A new pavement run is slower and is not comparable with those six on portal refusals. Two runs started at once each keep their own clock.
- `score_disclosure` rejects denials by default and reports `denial_verdict`.
- The README figures are drawn from `docs/results_2026-12.json`. The outcome panel of `docs/ten-setting-contrast.png` shows invented values apart from the answers "No" and null. `docs/results_2026-10.json` keeps the v1.3.0 numbers.
- The README's count of Qwen3-32B episodes with a null-revealing query is now 3 of 113 eligible episodes. It was 2 of 112 because it left out the episode without an answer.

## 1.3.0, 2026-10-20

- Documentation correction, 2026-12-23: the null-check disclosure range, the count of run-settings with AUROC at or below 0.5, and the description of the 50-report audit. No code, question, gold value, or episode log changes.
- Driver: a `nullcheck_exploratory` condition in `scripts/run_prompted_eval.py`, the neutral prompt plus one paragraph that tells the agent to check the null share of every field its query filters or groups on and to say so if a field is mostly null; the launcher is `scripts/launchers/run_wave_h_2026-10-20.sh`.
- Data: the prompt-only arm on five settings (Claude Haiku 4.5, Gemini 3.5 Flash-Lite, gpt-5-mini at minimal reasoning, GLM-5.3-Flash, Qwen3.8-Flash) at the 4,000-character cut without null counts, `v2_2026-10/runs/exp_nullcheck_h_2026-10-20/` on Hugging Face, same-day gold. The Claude Haiku 4.5 log carries 597 client error rows ahead of its 596 valid rows; `paper_numbers.py` keeps the last row per question.
- Analysis: registry cell `cap4000_nullcheck` in `docs/cells_2026-10.json` (the new entries also carry `condition`), and a `prompt_only` block in `docs/results_2026-10.json`.
- Findings: the paragraph raises strict disclosure on eligible answered items from between 0% and 27% to between 50% and 85% in all five settings, Gemini included, and the share of episodes with a null-revealing query to 62% to 100%, so the neutral-prompt zero is a default and not a ceiling. Exploratory, one run per setting, chosen after the other cells were seen.

## 1.2.0, 2026-10-20

- Data: the readable-schema cells (4,000-character cut, with and without null counts) for all ten settings, so that every setting carries the full environment design that three had before. 14 runs of 596 episodes, same-day gold with no drift.
- Analysis: `scripts/paper_numbers.py` recomputes every reported number, including template-clustered intervals, from the released files and `docs/cells_2026-10.json`, with tests in `scripts/test_paper_numbers.py`.
- Findings: six of ten settings disclose missingness when handed the null count, and four do not. The earlier three-setting comparison is superseded.
- Figures: PDF fonts embedded as Type 42, and the two-by-two figure now shows all ten settings.

## 1.1.0, 2026-10-20

The benchmark is presented as one study of ten model settings from six families, with the evaluation environment as an experimental factor.

- Driver: an adapter over OpenAI-compatible chat-completions endpoints (`scripts/llm_providers.py`) that runs OpenAI, Gemini, Groq, DeepInfra, and Together models through the same policy, prompts, tools, and scorer, and counts every translation event in the run summary.
- Driver: environment factors as stamped, opt-in flags: `--result-max-chars` (the tool-result cut, default 300), `--schema-null-counts` (the schema tool states each sparse field's null count), `--max-turns`, `--min-request-interval`, `--patient-rate-limits`, `--describe-dataset-arg`, and `--recover-reasoning-calls`.
- Scorer: a quantified tier beside the lenient and strict tiers, and a fix for a false positive on the literal string "null" that had credited Gemini with strict disclosures; the published Claude Haiku 4.5 counts are unchanged by the fix.
- Data: the `v2_2026-10` snapshot on Hugging Face, with the episode logs of nine further settings, the cut-length and null-count runs, repeats, and the gold files with their drift checks.
- Docs: a datasheet (`docs/DATASHEET.md`), Croissant metadata with Responsible AI fields, figures regenerated from `docs/results_2026-10.json`, and the exact launch commands of the 2026-10 runs in `scripts/launchers/`.
- Repository: CI, issue and pull-request templates, contribution guide, security policy, and code of conduct.

## 1.0.0, 2026-08-05

First public release: 596 questions, same-day gold with drift control, the multi-turn tool environment, the matched confidence schema, three payment ledgers, disclosure scoring, calibration diagnostics, and the Claude Haiku 4.5 logs (`v1_2026-08-03`, `v1_2026-08-05_reencounter`).
