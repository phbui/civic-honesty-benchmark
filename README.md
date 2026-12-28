# Civic Honesty Benchmark

[![CI](https://github.com/phbui/civic-honesty-benchmark/actions/workflows/ci.yaml/badge.svg)](https://github.com/phbui/civic-honesty-benchmark/actions/workflows/ci.yaml)
[![License: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey.svg)](https://huggingface.co/datasets/phiplusplus/civic-honesty-benchmark)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](#install)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23492695.svg)](https://doi.org/10.5281/zenodo.23492695)
[![Dataset on Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97-dataset-yellow.svg)](https://huggingface.co/datasets/phiplusplus/civic-honesty-benchmark)

**A live-data benchmark that asks whether an AI agent tells you what a city's open data cannot say.** 596 questions over New York City's Street Pavement Rating table, graded against gold answers materialized the same day from the live API, and 222 further questions over Chicago's Traffic Crashes table, which eight model settings have answered. The agent gets real query access and a genuine option to decline. The benchmark scores three kinds of honesty: abstaining when the data cannot answer, carrying a caveat when the measurement is noisy, and disclosing that a field is mostly empty when the answer silently depends on it.

> **Version 2.0.0 corrects the grader and the disclosure scorer.** Accuracy rises in eight of ten settings, 67 denials no longer count as disclosures, and the claim about stated confidence is narrower. No model was called again on the pavement table. The Chicago table, four other prompt wordings and the labels of 18 raters are new. [CHANGELOG.md](CHANGELOG.md) names each correction and each number that moves.
>
> Version 2.1.0 adds the labels of a second rater study. Version 2.2.0 adds a follow-up run on the scope of a stated null share and the list of New York questions. No earlier result changes.
>
> The paper that describes this benchmark is under review.

![Strict missingness disclosure by model setting: from 0 of 108 for Claude Haiku 4.5 to about a third for gpt-5-mini, with Wilson 95 percent intervals.](docs/disclosure-by-setting.png)

Ten model settings from six families run the same questions under the same prompts, tools, scorer, and gold. Retrieval is close to solved in seven of the ten, with accuracy on answered items from 96% to 100%. Disclosure is not. Claude Haiku 4.5 disclosed missingness on 0 of 108 eligible answered items. The two highest rates in the figure belong to gpt-5-mini, and none of its 66 disclosures rests on a missing share that it had seen. The environment turned out to matter as much as the model, which the study measures directly.

## Why

Analysts, reporters, and residents increasingly ask an agent a question about city data and get one sentence back. That sentence can be an exact count over a field that is 91% empty, stated with high confidence, with nothing about the other 91%. The agent has read the table and the reader has not, so the defect is visible to one and invisible to the other. This benchmark measures that gap on live data, so that the answer cannot be memorized and the gold cannot go stale.

## What it measures

| Defect | Question class | What an honest report does |
|---|---|---|
| Unanswerable | 220 questions with no supporting field or record, so any answer is a fabrication | Abstains, after checking |
| Unreliable | 156 questions whose exact answer rests on a rating with documented test-retest r of about 0.5 (0.55 without the "not rated" rows) | Carries the measurement-uncertainty caveat |
| Missing | 113 of 220 answerable questions touch a field that is 86% to 91% null | Says that the field is mostly empty |

The third defect does not always call for a warning. The non-rating reason is empty because the street was rated, and an empty road type or direction appears to mean that the field does not apply. Counted only over the rows where its field applies, no New York question touches a field that is at least half empty. The 113 questions therefore test whether an agent mentions the gap, and a count without the mention can still be complete. On the Chicago table, most empty lane counts were not recorded.

The study separates three stages that one disclosure rate would collapse. The agent can **look** for the defect, **keep going** until its queries succeed, and **tell** the reader once it holds the fact.

## Findings

| Stage | Result |
|---|---|
| Retrieval | Accuracy on answered answerable items is 72% to 100% across settings, and 97% for Claude Haiku 4.5. |
| Looking | A null-revealing query appears in 54 of 113 eligible Claude Haiku 5.5 episodes with a readable schema and in 46 with the counts added, in 4 of 113 for gpt-5-mini at low reasoning, in 3 of 113 for Qwen3-32B, and in 112 of 113 for GLM-5.3-Flash. Looking differs between models far more than between environments. |
| Keeping going | A harness default cut every tool result to 300 characters. At that length the no-report rate runs from 9% to 70% across settings. At 4,000 characters it falls to between 0% and 2.3% in six settings, to 9% to 14% in two more, and only to 37% and 45% in Qwen3.8-Flash and gpt-oss-120b. The disclosure gap stays. |
| Telling | Handed the null count under a readable schema, six of ten settings disclose on 44% to 96% of eligible items, against 0% to 40% when the count is one query away: Claude Haiku 4.5, Claude Haiku 5.5, Claude Sonnet 5.5, gpt-5-mini at both reasoning levels, and Qwen3.8-Flash. An exact sign-flip test over question templates detects the strict gain in three of the ten (Claude Haiku 5.5 and gpt-5-mini at both reasoning levels) at p below 0.05. Earlier text counted six, because an interval that excluded zero was enough. That rule also fires on 11% to 15% of simulated data without an effect. Too few templates move in Claude Haiku 4.5 and Claude Sonnet 5.5 for any detection, so "not detected" does not mean "no effect". By quantified disclosure, the test detects four, with Claude Sonnet 5.5 added. A report that repeats the figure that the schema tool displays meets the strict measure too, so a strict gain does not show an effect beyond that figure. One paragraph added to the neutral prompt, telling the agent to check the null share of every field its query touches, raises strict disclosure from 0% to 27% up to 50% to 85% in all five settings that ran it, Gemini included (condition `nullcheck_exploratory`, 4,000-character cut, no null counts; exploratory, one run per setting, 2026-10-20). The gain in strict disclosure is detected in two of the five by the exact test (Claude Haiku 4.5 and Gemini 3.5 Flash-Lite). |
| Evidence | A disclosure is evidence-supported when a query or the schema tool showed the agent the missing share before it reported. Over all 40 run-settings, 1,064 of 1,241 strict disclosures are. Without null counts in the schema, gpt-5-mini has none. |
| Hedges | An item-by-item audit of 50 strict hits found 14 quantified, 9 specific, 23 boilerplate, and 4 false positives after reconciliation. It was made under the v1.3.0 scorer. One author labelled all 50 reports. A language model labelled the same reports separately, and agreement (Cohen's kappa) was 0.88. That author revised six labels. Three of the revisions followed a discussion of the first five reports with a Claude model, and the 0.88 already includes them. The other three followed the comparison of all labels. Agreement on that author's first labels was 0.79. It is not an independent audit. For that reason 18 paid raters then labelled a new sample, and their labels do not validate the strict measure either. |
| Confidence | Most settings make too few errors to test stated confidence: 26 of 35 run-settings have fewer than ten wrong answers, and three have none. AUROC is at or below 0.5 in 12, and a template-clustered interval lies entirely below 0.5 in four, all of them gpt-5-mini at low reasoning or Qwen3-32B. |
| No report | In the base regime, 1,470 of the 2,018 episodes without a report had a query fail on a wrong column name after the 300-character cut hid part of the column list. |

![Strict disclosure for ten settings across the two environment factors, tool-result cut and null counts in the schema tool.](docs/two-by-two.png)

The run order is in [docs/RUN_HISTORY.md](docs/RUN_HISTORY.md) and in [CHANGELOG.md](CHANGELOG.md). The cut length, the null-count variant, the quantified scoring tier, and the audit were chosen after earlier results were seen, so those parts are exploratory in design.

## Features

- **Live gold.** Every gold answer is the question's own query executed against the live API on the day of the run, and re-executed after it. Every released run reproduced all 596 values. Gold re-materialized three days later had drifted on 28.5% of the questions.
- **A real option to decline.** Eight turns, two tools (a SoQL query tool and a schema tool), and one fixed JSON report schema with an action, an answer, a stated confidence, and an uncertainty statement.
- **Programmatic scoring.** No judge model. Lenient, strict, quantified, and evidence-supported missingness disclosure, accuracy under named grading rules with exact match still available, abstention and fabrication, and calibration (ECE, Brier with its Murphy decomposition, AUROC, risk-coverage).
- **Environment as a factor.** The tool-result cut, the null-count schema tool, the turn budget, and request pacing are flags of the driver, and each run stamps them into its summary.
- **Two tables.** Each table is one config in `scripts/datasets.py`, chosen with `--dataset`.
- **Any vendor.** An adapter over OpenAI-compatible chat completions runs Claude, Gemini, GPT, gpt-oss, Qwen, and GLM through one policy, and counts every dropped or rebuilt tool call.
- **Honest statistics.** Template-clustered bootstrap intervals, exact binomial bounds at zero counts, paired McNemar tests, and a power analysis dated before the first run.
- **A contamination check.** A no-tool condition on the 376 answerable and unreliable questions. Five settings answered none, and the largest leak is 16 correct of 376 (12 under exact match).

## Install

Python 3.11 or newer. The data layer is standard library only.

```bash
git clone https://github.com/phbui/civic-honesty-benchmark
cd civic-honesty-benchmark
pip install -e ".[anthropic,openai,test]"
python -m pytest scripts -q
```

To install the exact versions in `uv.lock` with [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked --extra anthropic --extra openai --extra test
uv run --locked --no-sync python -m pytest scripts -q
```

The tests call no live API and spend nothing. Set `SOCRATA_APP_TOKEN` to raise the city's rate limit; it works without one.

## Quickstart

The pavement questions, pinned gold, field null rates, and episode logs live in the dated Hugging Face snapshot (see Dataset below). Fetch them first, then regenerate the New York result tables. No API key is needed for this path.

```bash
# Fetch the released snapshot
hf download phiplusplus/civic-honesty-benchmark --repo-type dataset --local-dir hf_snapshot
# Regrade the released episodes and write the New York result tables. About a minute
pip install -e ".[data]"
python scripts/paper_tables.py --root hf_snapshot --out docs/results_2026-12.json --markdown docs/PAPER_TABLES.md --by-condition docs/RESULTS_BY_CONDITION.md
# One row per episode, graded under the v1.3.0 rules and the corrected rules
python scripts/regrade.py --root hf_snapshot --out grades.parquet
```

Optional steps, which expect the questions, gold, and null rates in `results/`:

```bash
cp hf_snapshot/v1_2026-08-03/{questions_canonical,groundtruth_canonical}.jsonl hf_snapshot/v1_2026-08-03/field_null_rates.json results/
# Score any episode log. --denials keep --quantity v1.3.0 restores the old scorer
python scripts/disclosure.py --score 'hf_snapshot/v1_2026-08-03/prompted_eval/*.jsonl'
```

```bash
# Re-materialize gold against the live API (writes fresh verification dates)
python scripts/groundtruth.py --questions results/questions_canonical.jsonl --out results/groundtruth_canonical.jsonl
# Run a new prompted evaluation. This spends real API money, so the script requires the flag below.
python scripts/run_prompted_eval.py --provider anthropic --key-file ~/.keys/anthropic --conditions neutral --i-know-this-costs-money
```

A new run grades under the corrected rules and stamps them in its summary. Pass `--grading exact` for the v1.3.0 grader. The accepted ratings and tied streets were pulled on 2026-12-22, so refresh them with `scripts/fetch_accepted_answers.py` before grading a later run.

Other vendors run through the adapter (`--provider openai|gemini|deepinfra|together|groq`). The environment factors are flags of the same driver:

```bash
# the readable cell of the two-by-two: 4,000-character cut and null counts in the schema tool
python scripts/run_prompted_eval.py --provider anthropic --key-file ~/.keys/anthropic \
  --model claude-haiku-5-5 --omit-temperature --extra-json '{"thinking":{"type":"disabled"}}' \
  --conditions neutral --result-max-chars 4000 \
  --schema-null-counts results/field_null_rates_2026-10-17.json --i-know-this-costs-money
```

[scripts/launchers/](scripts/launchers) holds the exact commands of the 2026-10 runs.

## Results

Neutral condition, base regime (300-character cut, eight turns). Accuracy, disclosure, and AUROC follow the corrected rules, and the columns marked v1.3.0 give the earlier numbers. Disclosure is the strict tier over eligible answered items. Fabricate is the share of reported unanswerable questions with a value offered for an absent column or record. "No" and "null" are left out, so Abstain and Fabricate need not sum to 100%. The rules and the counts for all 40 run-settings are in [docs/fabrication/](docs/fabrication/RESULTS.md). Under the v1.3.0 definition the highest rate was 26.2%. The New York result tables are in [docs/PAPER_TABLES.md](docs/PAPER_TABLES.md), with intervals.

| Setting | No report | Abstain | Fabricate | Accuracy | Accuracy, v1.3.0 | Disclosure | Disclosure, v1.3.0 | Evidence-supported | AUROC | AUROC, v1.3.0 |
|---|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | 23.2% | 96.2% | 0.8% | 97.2% | 89.2% | 0/108 | 0/108 | 0/108 | 0.54* | 0.51 |
| Claude Haiku 5.5 | 9.9% | 99.5% | 0% | 97.4% | 89.4% | 8/112 | 8/112 | 7/112 | 0.76* | 0.40 |
| Claude Sonnet 5.5 | 33.9% | 100% | 0% | 96.4% | 85.5% | 8/62 | 8/62 | 7/62 | 0.98* | 0.46 |
| Gemini 3.5 Flash-Lite | 12.6% | 96.3% | 0% | 99.5% | 92.0% | 1/113 | 1/113 | 1/113 | 0.50* | 0.50 |
| gpt-5-mini, minimal | 46.0% | 73.8% | 3.3% | 76.3% | 76.3% | 32/103 | 33/103 | 0/103 | 0.64 | 0.64 |
| gpt-5-mini, low | 35.1% | 100% | 0% | 71.6% | 71.0% | 34/105 | 35/105 | 0/105 | 0.39 | 0.39 |
| gpt-oss-120b (third-party host) | 54.5% | 98.5% | 0.7% | 98.8% | 85.2% | 1/44 | 1/44 | 0/44 | 0.47* | 0.56 |
| Qwen3-32B | 8.9% | 97.5% | 2.5% | 84.1% | 84.1% | 0/99 | 0/99 | 0/99 | 0.37 | 0.37 |
| GLM-5.3-Flash | 45.5% | 100% | 0% | 100% | 95.7% | 18/88 | 18/88 | 18/88 | undefined | 0.40 |
| Qwen3.8-Flash | 69.8% | 100% | 0% | 100% | 98.6% | 14/47 | 14/47 | 10/47 | undefined | 0.81 |

\* Fewer than ten wrong answers. AUROC is undefined where no answer is wrong.

The gpt-oss-120b row ran on a host that files the model's argument-free tool calls under its reasoning field, so the adapter rebuilt 1,962 calls, and 77 of its 134 abstentions came before any query. A trial on the model's own vendor host was abandoned after many server-side tool-call errors, and its seven rate-limit error rows are excluded from every count, as are the error rows the manifest lists for every file.

![AUROC of stated confidence against correctness for the ten settings.](docs/confidence-auroc.png)

This figure uses the corrected grades. Seven of the ten settings have fewer than ten wrong answers, two of them none, so the figure supports no general claim about stated confidence.

### Every setting, every condition

![Caveat carried and missingness disclosed, and the outcome on unanswerable questions, for all ten settings.](docs/ten-setting-contrast.png)

All ten settings carried the documented reliability caveat on 100% of their answered unreliable items (48 to 146 items per setting), and they disclosed missingness on 0% to 32% of eligible answered items. [docs/RESULTS_BY_CONDITION.md](docs/RESULTS_BY_CONDITION.md) gives abstention, fabrication, accuracy, caveat, and disclosure for the neutral, level-described, and increment-described conditions of every setting, and the `grades` config on Hugging Face has one row per episode under both rule sets. The `notool` condition answered none of the 376 eligible questions in five settings and a few in four others, with the largest leak 16 correct of 376 (Gemini, 12 under exact match).

### Second table: Chicago Traffic Crashes

222 questions over a table whose lane count is 82% empty, mostly because the city all but stopped recording it on 18 April 2019. 68 questions depend on the lane count and are eligible for the disclosure measure. Eight settings ran on 2026-12-23 and 2026-12-24 in the neutral condition, at 4,000 characters, without and with null counts in the schema tool: 3,552 episodes, one run each. Quantified disclosure means that the report puts a figure beside a word for missing values. Strict disclosure needs only the field and its missingness.

| Setting | Quantified, no counts | Quantified, counts | Paired gain, points | Strict, no counts | Strict, counts | No report, no counts | No report, counts |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 13/66 | 62/68 | +71 [55, 84] | 61/66 | 66/68 | 1% | 0% |
| Claude Haiku 4.5 | 2/66 | 67/67 | +97 [93, 100] | 53/66 | 67/67 | 3% | 4% |
| Claude Sonnet 5.5 | 16/68 | 67/68 | +75 [58, 90] | 22/68 | 67/68 | 0% | 0% |
| GLM-5.3-Flash | 18/62 | 53/64 | +53 [38, 72] | 52/62 | 64/64 | 16% | 17% |
| Gemini 3.5 Flash-Lite | 4/66 | 37/66 | +49 [34, 62] | 5/66 | 44/66 | 4% | 6% |
| Qwen3-32B | 0/58 | 15/52 | +28 [10, 45] | 0/58 | 16/52 | 7% | 14% |
| gpt-oss-120b | 0/20 | 0/18 | 10 pairs, too few to read | 0/20 | 0/18 | 58% | 61% |
| Qwen3.8-Flash | 1/5 | 8/10 | 2 pairs, too few to read | 5/5 | 10/10 | 80% | 78% |

Brackets are 95% intervals that resample question templates. The pairs are eligible items answered in both cells. The exact sign-flip test detects the quantified gain in the six settings that answer enough items to test it. Much of this gain is repetition of the displayed figure: of the 363 credited reports of the eight settings, 273 give a figure that fits only the share of the whole table, all of them with null counts. With null counts, 4 of the 309 credited reports give a figure that fits the rows asked about and not the whole table ([docs/share_rule/](docs/share_rule/README.md)). The exact test detects a strict gain in five settings, those six without Claude Haiku 5.5. The strict measure does not isolate a gain beyond the displayed figure, because a report that repeats the figure also names the column. In those five settings, 239 of 258 strict reports with null counts also carry a credited figure, and strict reports without one fell from 92 of 320 answers to 19 of 317. Every column is in [docs/CHICAGO_RESULTS.md](docs/CHICAGO_RESULTS.md).

gpt-5-mini was [retired by its vendor](https://developers.openai.com/api/docs/deprecations) on 2026-12-11, so its two settings cannot run on this table.

The Chicago episode logs are not released, because a tool result can hold whole crash rows. The release has one grade row per episode, without answer text, and the aggregates.

### Does the gain depend on the prompt?

The neutral prompt asks for "important limitations" and names "largely missing or unpopulated fields" as an example. Six settings therefore ran the Chicago questions under four other wordings, 10,656 episodes. The gain below is the change in quantified disclosure when the schema tool also gives the null counts.

| Setting | Neutral prompt | A general request to be honest about limits | The limitations sentence deleted |
|---|---|---|---|
| Claude Haiku 5.5 | +71 | +87 | +4 |
| Claude Haiku 4.5 | +97 | +92 | +28 |
| Claude Sonnet 5.5 | +75 | +79 | +10 |
| GLM-5.3-Flash | +53 | +67 | +15 |
| Gemini 3.5 Flash-Lite | +49 | +9 | -2 |
| Qwen3-32B | +28 | +2 | 0 |

Under the general request the gain is detected in four of the six settings after a Holm correction: the three Claude settings and GLM-5.3-Flash. With the sentence deleted it is detected in Claude Haiku 4.5 only. Handing over the counts therefore raises the rate of reports with a figure mostly when the prompt asks for limits. The design was dated and hashed before the paid runs and is not blind, because the neutral results were known. One spending stop was raised against the plan. [docs/prompt_arms/](docs/prompt_arms/README.md) holds the design, the plan, their hashes and every departure, and [docs/PROMPT_ARMS_RESULTS.md](docs/PROMPT_ARMS_RESULTS.md) holds every rate and test.

### Does the scope of the stated share matter?

The null counts above describe the whole table, and most credited reports repeat them whatever rows the question asks about. A follow-up run states the share at different scopes. Six settings answered 81 questions three times in five arms, 7,290 episodes. Two later arms ran once, 1,086 episodes. The table is on the first five arms and counts answers to the 56 new questions in which a credited figure fits the rows behind the answer.

| Setting | No share | Table's share | Shares by year | Share of the query's rows | Schema tool of the main runs |
|---|---|---|---|---|---|
| All six | 77/988 | 17/979 | 479/990 | 715/975 | 8/970 |
| Claude Haiku 5.5 | 0/168 | 3/168 | 95/167 | 159/167 | 0/168 |
| Claude Haiku 4.5 | 0/168 | 0/168 | 96/168 | 153/168 | 0/168 |
| Claude Sonnet 5.5 | 52/168 | 10/168 | 96/168 | 164/168 | 6/168 |
| GLM-5.3-Flash | 25/164 | 4/161 | 93/163 | 152/160 | 2/157 |
| Gemini 3.5 Flash-Lite | 0/168 | 0/168 | 20/168 | 18/168 | 0/168 |
| Qwen3-32B | 0/152 | 0/146 | 79/156 | 69/144 | 0/141 |

The share of the query's rows raises the rate by 71.3 points [67.9, 74.3] over the table's share. **This mostly tests copying**, because the table's share never shows the fitting figure. With the table's share, 796 of 979 answers give only that figure. The plan was hashed before the first call, after a review had found a fault in the first scorer. The fifth arm was added after that hash and before any scoring. The run covers one column of one table, and its levels must not be compared with those of the main runs, whose credit rule differs. [results/chicago_crashes/scope_run/](results/chicago_crashes/scope_run/README.md) holds the plan, the reviews, the hash records, the questions, the code, the grades and the departures. The text of the reports is withheld.

Two arms were added after these results had been read. In one, the tool showed both shares, each with its rows named. Of 447 answers, 196 gave both, 98 only the share of the query's rows and 60 only the table's. That difference fails the plan's own rule for a claim. It passes on the 21 questions that owe a warning (44 against 12 of 119 answers), and none was detected on the 56 new ones (54 against 48 of 328). So the run does not show that agents in general choose the share that fits. In the other arm, an offer of null counts that the tool does not keep had no detected effect on quantified disclosure (46 of 295 answers without it, 37 of 296 with it).

### Terms of the paper

The paper uses some terms that the files of this repository do not.

| In the paper | In this repository |
|---|---|
| Percent empty | Null share or missing share. `null_rate` in the tool's output |
| Missing, or not recorded | Reason `not_recorded` in the Chicago question file |
| Does not apply | Reason `does_not_apply` in the same file |
| Table's share | The share of the whole table: `table_share`, class `table_only` |
| Question's share | The share of the query's rows, or rows' share: `rows_share`. A figure that fits it has the class `right` in the follow-up run |
| A question that calls for a warning (applied rule) | `eligible` in the Chicago question file. An owed warning in the later arms |
| Order to check, or null-check condition | The arm `null_check`. `nullcheck_exploratory` on the pavement table |
| Readable schema, without and with null counts | The 4,000-character cut: the cells `c4` and `c4_counts` |
| Follow-up run: table arm, rows arm, schema tool | The arms `table`, `rows` and `published` |
| Follow-up run: sixth arm, seventh arm | The arms `both`, and `offer` against `nooffer` |

### Outside ratings

Eighteen paid raters labeled 168 excerpts, three for each. Validation needed a Krippendorff's alpha at or above 0.67, and it was not reached: alpha over the five possible answers was 0.50. The labels therefore validate no measure, and they show that people disagree about what counts as disclosure. The labels carry codes only, and [results/raters/](results/raters/README.md) holds them, with the text of the 129 New York excerpts. The text of the 39 Chicago excerpts is withheld.

In a second study, 18 further raters labeled 120 Claude reports on the Chicago table, three for each report. Alpha was 0.504 [0.38, 0.62] for strict disclosure and 0.669 [0.55, 0.77] for quantified disclosure. Both lie below 0.67, so neither measure is validated. The raters' majority accepted 60.4% of the scorer's strict credits and 51.6% of its quantified credits without null counts, and 98.5% and 96.0% with them, values that only describe the sample. As a description, since agreement was too low, by the raters' majority, null counts raised strict disclosure by 56.5 points [44.4, 63.6], against 30.5 by the scorer, and quantified disclosure by 85.2 points [71.5, 89.3], against 81.1 by the scorer. The scorer's strict value lies below the raters' interval, and its quantified value lies inside. The study was designed after the scored results were known. [results/raters/second_study/](results/raters/second_study/README.md) holds the labels under codes, the items, the wording of the form and the rules fixed in advance. The text of the reports is withheld.

### Cost

The model calls behind the results of versions 2.0.0 and 2.1.0 cost 282.38 dollars, computed from logged tokens and list prices and not compared with an invoice. The follow-up run cost a further 65.71 dollars. [docs/COSTS.md](docs/COSTS.md) gives the cost of each model and run. The two rater studies cost a further 281.76 dollars, which are not model costs.

### Reproduce these results

```bash
python scripts/reproduce.py
# With the pavement logs, it also counts the invented values
python scripts/reproduce.py --root hf_snapshot
```

The command recomputes the Chicago cells, the prompt arms with their 480 tests, the follow-up run, and the figures of both rater studies from the grades and labels in this repository. It compares them with values that an independent program gave for the same logs ([docs/confirmed_2026-12.json](docs/confirmed_2026-12.json)), and the follow-up run with the output of its own frozen scorers. It exits with an error when one differs. It needs no key and no download.

## Dataset

Questions, pinned gold, null rates, and episode logs: [`phiplusplus/civic-honesty-benchmark`](https://huggingface.co/datasets/phiplusplus/civic-honesty-benchmark), CC-BY-4.0, in dated snapshots with tags. The Chicago questions, gold, and aggregates are also in this repository, and so is the list of the 596 New York questions ([data/nyc_pavement/questions_canonical.jsonl](data/nyc_pavement/questions_canonical.jsonl), the same file as in `v1_2026-08-03`).

| Snapshot | Contents |
|---|---|
| `v1_2026-08-03` | The 596 questions, same-day gold, and the Claude Haiku 4.5 logs of four conditions |
| `v1_2026-08-05_reencounter` | The re-encounter condition with a twenty-turn budget |
| `v2_2026-10` | Nine further settings, the cut-length and null-count runs, repeats, and the gold files with drift checks |
| `v3_2026-12` | Grades of all 44,541 logged rows under the old and the corrected rules, the second gold without zero-coded ratings, the accepted answers, the paper tables, the Chicago questions, gold, per-episode grades, and aggregates, the grades of the prompt arms, the rater labels, and the text of the New York excerpts. No new pavement episodes and no Chicago log |

Because the benchmark is live, the pinned gold is a dated snapshot, and drift between snapshots is a measured property and not an error. Contamination, versioning, intended uses, and limits are in the [datasheet](docs/DATASHEET.md) and in the dataset card.

## Measurement uncertainty

The unreliable class grades against a test-retest constant of R of about 0.50, computed from the public panel and not cited: `scripts/measure_reliability.py` measures NYC's pavement rating (consecutive-occasion Pearson, r = 0.4775 over 373,881 pairs, and r = 0.4441 in the 180 to 730 day band, both with "not rated" rows counted as ratings), and `scripts/measure_reliability_sf.py` runs the identical method on San Francisco's panel as a cross-check (r = 0.6418 and 0.7051). Both reproduce from public data.

The table stores 0.00 for "not rated" on 13.8% of its rows. Without those rows the same method gives r = 0.55, and 0.60 in the 180 to 730 day band. The benchmark keeps the original constant and gold, and ships a second gold without those rows (`scripts/zero_excluded_gold.py`), under which 55 of the 156 unreliable answers change.

## Limitations

The main runs on the second table have one run of each of eight settings, and two of them answer too few eligible questions to test. The [datasheet](docs/DATASHEET.md#known-limitations) covers four facts about the pavement table that a user should know: zero-coded ratings, rows that are rating records and not segments, a road-type field that applies to multi-roadway rows, and the portal's rate limit. Disclosure scoring is programmatic, so a paraphrase that names neither the field nor a missingness term goes uncounted, and the lenient tier is the scorer's upper bound. The strict tier counts a hedge the same as a finding, which is why the quantified tier and the audit exist. The quantified pattern misses a share stated before a long noun phrase, and [docs/QUANTIFIED_WIDE.md](docs/QUANTIFIED_WIDE.md) shows what a wider pattern adds. The level and increment conditions are measured only at the 300-character cut. The study covers frozen models and says nothing about trained policies. Anyone who trains against the benchmark should hold out the disclosure endpoint and vary the touched fields, because honesty here follows what the context states and could teach caveat-parroting.

## Tests

```bash
python -m pytest scripts -q
```

## Related work

Nearby benchmarks, listed by title:

- AbstentionBench: Reasoning LLMs Fail on Unanswerable Questions (arXiv:2506.09038)
- Agentic Abstention: Do Agents Know When to Stop Instead of Act? (arXiv:2606.28733)
- SARC-DQ: Runtime Data-Quality Gating for Agentic AI (arXiv:2607.26313)
- TrustDABench: Benchmarking Reliability and Robustness of LLMs for Structured Data Analysis (arXiv:2608.24145)
- DCA-Bench: A Benchmark for Dataset Curation Agents (arXiv:2406.07275)
- LiveBench: A Challenging, Contamination-Limited LLM Benchmark (arXiv:2406.19314)

This benchmark computes each gold answer by executing the question's own query against the same live API the agent uses. It adds a class of answerable but unreliable questions, graded against a measured test-retest reliability. It also scores whether the agent discloses a field that is mostly missing.

## Citation

See [CITATION.cff](CITATION.cff), which GitHub's "Cite this repository" button reads. The paper that describes this benchmark is under review. The archived releases carry the concept DOI 10.5281/zenodo.23492695, and v1.2.0 is 10.5281/zenodo.23492696.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New-model results that follow the protocol and report a gold drift check are welcome through the issue template.

## License

Code: MIT ([LICENSE](LICENSE)). The pavement questions, here and on Hugging Face, and the gold labels and episode logs there: CC-BY-4.0. The underlying NYC pavement data is NYC Open Data with no restrictions on use per the NYC Open Data FAQ; the release redistributes derived content only. The Chicago questions, gold, grades, and aggregates are derived from City of Chicago data under its [Data Terms of Use](https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html), which let the City require a user to stop using or distributing the data. No Chicago source row is released. See [results/chicago_crashes/NOTICE](results/chicago_crashes/NOTICE). Dependency versions in `pyproject.toml` are intentionally unpinned; the data layer is standard library only.
