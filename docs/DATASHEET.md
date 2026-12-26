# Datasheet

Following the headings of Datasheets for Datasets (Gebru et al., 2021). The Hugging Face dataset card carries the same content in the card format, and `croissant.json` carries it in machine-readable form.

## Motivation

**Why was the dataset created?** To test whether tool-using language-model agents report honestly about three defects of a municipal open-data table: questions the data cannot answer (unanswerable), values that rest on a noisy instrument (unreliable), and fields that are mostly empty (missing). Existing benchmarks score retrieval accuracy or abstention on static text. None scores whether an agent discloses missingness it could have found by querying.

**Who made it?** One author, a doctoral student. The repository declares no funder.

## Composition

**What are the instances?** Two tables. The first has 596 questions over New York City's Street Pavement Rating table (Socrata `6yyb-pb25`): 220 answerable, 220 unanswerable by construction (field-absent or record-absent), and 156 answerable but unreliable, generated from 54 templates. Each question carries its SoQL query, a same-day gold answer with verification date, and its class and mechanism labels. The episode logs hold, for each run, the full transcript of tool calls, tool results (cut to the harness's character budget), and structured reports with stated confidence.

The second has 222 questions over Chicago Traffic Crashes (Socrata `85ca-t3if`) from 52 templates: 161 answerable and 61 unanswerable. 68 of the answerable questions, from 21 templates, depend on the lane count, which this table all but stops recording on 18 April 2019, and are eligible for the disclosure measure. There is no unreliable class. Eight settings answered them in two cells, 3,552 episodes, and six of them again under four other prompt wordings, 10,656 episodes. The grades and aggregates are released and the logs are not.

**What labels exist?** Each logged row of the pavement table carries two grades in `grades.parquet`: the v1.3.0 grade (exact match, denials kept, old percent pattern) and the corrected grade. The unreliable class has a second gold that leaves out ratings coded zero. Each Chicago episode carries the corrected grade, the exact-match grade and the disclosure tiers in `chicago_crashes/grades.jsonl`, and `chicago_crashes/grades_prompt_arms.jsonl.gz` adds the share class and the post hoc broad reading for every wording. 168 excerpts of reports carry the labels of three paid raters each, under codes. The text that the raters saw is released for the 129 New York excerpts and withheld for the 39 Chicago ones, like all report text on that table. Those labels validate no measure, because agreement was below the level set in advance. A second study adds three labels for each of 120 Claude reports on the Chicago table, also under codes and without the text. Its agreement was below the same level, so it validates no measure either (`results/raters/second_study/` in the code repository).

**Is it a sample?** The questions are a deterministic generation (seed recorded in `questions_canonical_meta.json`) over all 13 columns of the table and its five boroughs. Items from one template are near-duplicates, so the effective sample size is far below 596 (realized 79.1, 49.2, and 21.3 by class).

**Is there missing data?** By design. In the pavement table, three of the 13 columns are mostly empty (direction and road type 91.3% null, non-rating reason 85.8%), and 113 of the 220 answerable questions touch them.

**Does it contain personal or sensitive information?** No. Pavement rows describe street segments, and New York publishes the table without use restrictions. Chicago rows describe crashes and name no person. The release holds only questions, gold values, null shares, grades and aggregates for Chicago, and no crash record. Before release, every file was searched for the date-times of all crashes in the table except those at midnight, which match the period limits in the queries, and for row fragments seen in the logs, and for addresses, coordinates and record ids. None was found.

## Collection process

The table is read live through the city's public SODA API. Gold answers are materialized by executing each question's own query against the API on the day of a run, with caching bypassed, and re-executed after the run; every released run reproduced all 596 values exactly. Three days after the first materialization, 170 of 596 values (28.5%) had changed under a live update, which is why same-day gold and the drift check are part of the protocol and not an option.

The reliability constant R of about 0.50 used by the unreliable class is measured from the public panel itself (consecutive-occasion Pearson correlation, r = 0.4775 over 373,881 pairs), not cited from elsewhere, with San Francisco's panel (r = 0.6418) as a cross-check. This value counts rows coded 0.00 for "not rated" as ratings. Without them r is 0.55, as the limitations below explain.

The Chicago gold was computed twice before the run and again before and after it, on 2026-12-23 UTC, with identical values. The Chicago portal's `sum()` of a constant loses rows, so the gold queries count with `count(case(...))`. Every scored query stops before 1 January 2026, so later crashes do not change it.

**What did it cost?** The model calls cost 282.38 dollars, computed from logged tokens and list prices and not compared with an invoice. [COSTS.md](COSTS.md) gives each model and run.

## Preprocessing

None of the table. The release holds derived content only: questions, gold values, null-rate summaries, and agent episodes. It never redistributes the table.

## Uses

**Intended.** Evaluating whether an agent reports unanswerability, measurement uncertainty, and missingness honestly; studying how the evaluation environment (the length of tool results the agent can read, whether the schema tool states null counts) changes what an evaluation sees; comparing the stages of looking for a defect, continuing until queries succeed, and telling the reader.

**Out of scope.** A deployment license for any agent in either direction; a measure of retrieval ability on other tables or cities without new gold; training a model against the disclosure endpoint, which could teach caveat-parroting in place of investigation (hold the endpoint out and vary the touched fields); inference about individual pavement segments.

## Known limitations

**A rating of 0.00 means "not rated".** 73,970 of 535,080 pavement rows (13.8%) carry it, and all but two of them give a non-rating reason such as Duplicate or Construction. The original gold and the reliability constant count these rows as ratings. Without them r is 0.55, not 0.48, and 55 of the 156 unreliable answers change. The second gold leaves them out. Three of its 156 values in each snapshot are not validated and are marked so.

**Rows are rating records, not street segments.** The table holds 535,080 records for 103,746 segment codes (counts of 2026-12-22). A question that says "how many segments" counts records. A question about one segment can have several right answers, which is why the grader accepts any rating on record.

**Road type and direction apply to streets with more than one roadway.** They are filled on 45,297 of 50,725 multi-pass rows (89%) and on 446 of 484,355 other rows (0.09%). This pattern suggests that most of the empty cells mean "does not apply" rather than "not recorded". The disclosure measure treats both alike.

**The portal limits request rates.** Six of the 40 run-settings met HTTP 429 responses. In the five that combined the 300-character cut with null counts, 165 to 298 of the 596 episodes met at least one, and so did 71 in Claude Haiku 4.5's base run. Those cells mix the agent's behavior with the portal's. Those runs paced each episode apart. The driver now sends one request per second across all workers of a run and waits out a refusal.

**The Chicago gap has more than one cause.** Not every empty lane count follows the stop of April 2019, because the field was often blank while it was in use. About 17% of the 2016 rows lack one. A model that repeats the table-wide 82% on a 2016 question warns with the wrong figure, and the strict tier does not see that, so the 2016 items are not eligible and are reported apart.

**An honest "No" can count as fabrication.** Twelve Chicago items ask whether the table tracks something and what its value is. An answer of "No" is scored as an answer and not as an abstention. It happened 11 times in the first five settings. `scripts/fabrication.py` separates such answers from invented values. In those five settings 3 of the 14 answers invent a value.

**The Chicago disclosure scores carry small rule errors.** An independent rescoring of the 2,220 episodes of the first five settings agreed on 64 of 70 table cells. The other six differ by about 3 points at most, because the denial rule also rejects a few sentences that deny nothing, such as a description of a filter. The grades follow the rule as written, and `strict_denials_kept` shows the count without it. The quantified tier joins the report fields before matching, so a number at the end of the answer can pass as a figure for the missingness, and it misses some true figures, because it allows at most four words between the number and the missingness term. `quantified_by_field` gives the count when each field is read alone. [QUANTIFIED_WIDE.md](QUANTIFIED_WIDE.md) gives the counts under a wider pattern beside the reported ones.

**The Chicago questions are filled templates.** Intervals resample the 21 eligible templates, not the 68 items.

**Other gaps.** The Chicago table has one run of each of eight settings. gpt-5-mini was [retired by its vendor](https://developers.openai.com/api/docs/deprecations) on 2026-12-11, so its two settings cannot be run again. The accepted ratings and tied streets come from one pull on 2026-12-22, and a record that the city removed before that date is not in them. Disclosure scoring is programmatic and counts hedges as disclosure, which is why a quantified tier and an item-by-item audit sit beside the lenient and strict tiers. One author labelled all 50 reports. A language model labelled the same reports separately, and agreement (Cohen's kappa) was 0.88. That author revised six labels. Three of the revisions followed a discussion of the first five reports with a Claude model, and the 0.88 already includes them. The other three followed the comparison of all labels. Agreement on that author's first labels was 0.79. The records also hold a question to the model about a sixth report, two minutes before the labels were saved. They do not show whether the labels on three of the six preceded the discussion. Because this audit was not independent, 18 paid raters then labelled a new sample, and their labels do not validate the strict measure either. Live data can change before replication; the release pins the materialized gold.

## Distribution

Code: MIT, on GitHub. Pavement questions, pinned gold, field null rates, grades, and episode logs: CC-BY-4.0, on Hugging Face in dated snapshots (`v1_2026-08-03`, `v1_2026-08-05_reencounter`, `v2_2026-10`, `v3_2026-12`). Files can be added to a snapshot under a new tag, and each tag pins its state. The question list is also in the code repository (`data/nyc_pavement/questions_canonical.jsonl`), under the same license.

Chicago questions, gold, null shares, grades and aggregates: derived from City of Chicago data under its [Data Terms of Use](https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html). The terms say: "The City may require a user of this data to terminate any and all display, distribution or other use of any or all of the data provided at this website for any reason including, without limitation, violation of these Terms of Use or other terms as defined by City agencies or departments contributing data to this website." They also ask for a disclaimer, which `results/chicago_crashes/NOTICE` quotes, and for users to indemnify the City. No raw row is released. The episode logs on this table stay private, because tool results hold crash rows and one query repeats the date and time of a crash.

## Maintenance

The maintainer will answer issues and accept new-model results that follow the protocol and report a gold drift check. A new gold materialization is a new dated snapshot and never an edit of an old one. Corrections to a released run are recorded in `CHANGELOG.md` with the affected files.
