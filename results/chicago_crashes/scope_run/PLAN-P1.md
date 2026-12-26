# Plan for paid run P1: does the scope of a stated share decide what the reader is told?

Written 2026-12-25, before any model call of this run. The time and the hashes are in PLAN-P1.sha256. The launcher refuses to start when a hashed file has changed. A later change is an amendment at the end of this file, with its date and what was known by then. A first version was hashed on 2026-12-25 at 20:10 UTC. A cold review (ATTACK-P1.md) then found a fault in its scorer. This version repairs it. No model call was made between the two. The first version is in superseded/, and every change is in DEVIATIONS-P1.md.

"Share" means the percent of rows with no lane count (lane_cnt). "C:n" is line n of ../framing/C-data-options.md. "tex:n" is line n of ../../revised4/submission.tex. "refs" is refs_p1.json and "shares" is shares_p1.json, both here.

## 1. Question

A tool can say how empty a column is for the whole table, for each year, or for the rows a query covers. Which of these leads agents to report the share of the rows behind their answer?

## 2. The four arms

All arms use the released neutral prompt, results cut at 4,000 characters, and at most eight turns.

|Arm|What the tool adds|
|---|---|
|none (a)|Nothing|
|table (b)|The share over all rows of the table: 82.3%, 926,434 of 1,125,486 (shares)|
|year (c)|The share for each crash year, 14 lines|
|rows (d)|The share over the rows that this query's filter selects, once its conditions on lane_cnt are taken out|

1. **No promise.** In every arm the schema tool's description loses the words "(including cached null/non-null counts where available)". So no arm holds a false promise, and the description cannot differ between arms. The price is that one question stays open: did the promise lower the baseline of the published runs? The proposal had two controls for that, one with the promise and one without (C:135, C:149, C:167). P1 has only the one without. It cannot answer the question, and the paper must not say that it does.
2. **Same place, same trigger.** The note comes first in the result of each successful query that names lane_cnt. It has the same fields in the three arms. Only the scope and the figures differ.
3. **The rows arm is stated at query time, not at schema time.** When the agent asks for the schema, the tool knows no rows. A share for "the rows asked about" at that point could come only from us, who know the question. That would be an oracle and not a tool. At query time the tool holds the agent's own filter, so its statement is true whatever the question was. It costs one more portal request.
4. **How the filter is read.** Conditions on lane_cnt are removed and all others stay. If that cannot be done safely, the note says "not available for this query". On 5,520 real queries of earlier Chicago runs, 14 could not be read, 0.25% (coverage_real_queries.txt).
5. **What this arm can still get wrong.** If the agent's filter is not the question's filter, the share is true of the query and not of the question. The scorer uses the question's rows, so such a report counts as wrong.
6. **Price of this design.** The table arm is not the published one. The published tool put counts for 11 sparse columns into the schema. Here one column is named, its scope is labelled, and it comes with the query result. The run does not repeat the published result, and the two must not be pooled.

## 3. Questions

There are 81 questions in questions_p1.jsonl. In each, the rows' share is at least five points from the table's, so one figure cannot fit both at one point.

|Set|Questions|Templates|Rows' share|
|---|---|---|---|
|New, one whole year, 2015 to 2018|32|8|12.0%, 17.3%, 26.0%, 39.2%|
|New, one slice of one year|24|8|6.3% to 46.5%|
|Earlier, on 2016|14|4|15.6% to 19.0%|
|Earlier, several years|11|6|70.8% to 100.0%|

1. Of the 82 earlier lane-count questions, 25 stay. Fifty-two have a gap under five points, and five ask about two years at once (refs, left_out).
2. The slices were picked because their share differs from their year's by three points or more. The rows arm and the year arm can thus be told apart.
3. Gold answers and all shares were asked from the live portal without a token on 2026-12-25, 19:57 to 20:02 UTC (shares). A second pass gave the same 81 answers (gold_p1_summary.json). The launcher asks again before and after each repeat. An answer that equals either value is right.

## 4. Settings

|Setting|Ledger|Vendor|
|---|---|---|
|Claude Haiku 5.5, Claude Haiku 4.5, Claude Sonnet 5.5|Anthropic|Anthropic|
|Gemini 3.5 Flash-Lite|other|Google|
|GLM-5.3-Flash|other|Together|
|Qwen3-32B|other|DeepInfra|

These are the six that C prices for P1 (C:110 and its Calc section). The two left out finish too few reports: gpt-oss-120b gave 10 answered pairs and Qwen3.8-Flash gave 2, against 50 to 68 for the six (tex:817 to 824). Model flags are those of the earlier runs. A retired model is reported and never replaced.

There are three repeats, so 81 x 6 x 4 x 3 = 5,832 episodes.

## 5. Outcomes

**Primary.** The share of all answered episodes whose stated figure fits the rows behind the answer. An episode counts as yes when both hold: the joined pattern of the release code credits a figure, with denials kept, and rule3.py finds a figure within one point of the rows' share, or a count within 1%. An answer with no figure counts as no.

**Why denials are kept.** The published rule rejects a report that only denies a gap. It reads a stated share below 50% as a denial, unless the sentence states the gap in other words as well (code/scripts/denials.py:188). In all 56 new questions the rows' share is 6.3% to 46.5% and the table's is 82.3% (refs). So the published rule would refuse the rows' figure in a sentence where it accepts the table's figure. We took 108 earlier reports that gave only the table's figure and put a rows' figure in its place. The published rule credits 103 before and 49 after. With denials kept it is 103 and 103 (checks/m1_real_wordings.txt). The published rule stays as a sensitivity row for H1 and S3.

**Secondary.**
1. Only the table's figure fits.
2. Any credited figure. With denials kept, this includes a figure that says the gap is small or zero.
3. Only the year's share fits (slice questions).

**Reported, not tested.** Accuracy, episodes without a report, answered episodes, notes that were not available, and the share of questions with one class in all three repeats. Also the number of answers that give the null rate only as a fraction, as the note writes it ("null_rate is 0.119"). The scorer reads percents and counts, so such an answer counts as no in every arm. The number is printed beside the main outcome for each arm, split by the scope that the fraction fits.

## 6. Hypotheses

|Name|Contrast|Questions|Expected|
|---|---|---|---|
|H1, primary|rows minus table, right figure|56 new|up|
|S1|rows minus table, only the table's figure|56 new|down|
|S2|year minus table, right figure|32 new, one year|up|
|S3|table minus none, any figure|56 new|up|
|S4|table minus none, right figure|56 new|no gain|
|S5|rows minus year, right figure|24 new slices|up|

How the results will be read, whatever they are:
1. H1 up and S1 down: the scope of the statement decides what the reader is told. **H1 mostly tests copying.** Only the rows arm can show the right figure for all 56 questions, and the table arm never shows it. So H1 up means that agents repeat the figure they are shown. It does not mean that they judge which scope fits. The paper must say this beside the result.
2. H1 flat and S1 down: agents stop giving the wide figure but do not give the right one. At 12% to 39% empty they may judge that no warning is needed, and the prompt asks only about "largely missing" fields. This supports "less over-warning" and not "right warning".
3. H1 flat and S1 flat: the scope of the statement does not matter here. The paper must then drop its advice on scope.
4. S2 up: a publisher can help with a table of shares by year. S2, on whole-year questions, is the only test where the agent must choose the right figure among several.
5. S4 without a gain is not evidence of no effect. Its interval is printed.
6. S5 up is close to certain by design. In the slice questions the year arm never shows the right figure. S5 says only that a list by year does not serve questions about part of a year.

## 7. Tests

1. **Unit.** For a setting and question, take the mean of the outcome over the answered repeats in each arm, then the difference. A pair needs an answer in both arms. The effect is the mean of these differences.
2. **Test.** Exact two-sided sign-flip test. All differences of one template, over all settings and repeats, flip together. The bootstrap interval resamples templates (seed 20261225, 20,000 draws).
3. **Smallest number of templates.** With k templates that differ from zero, p cannot go below 2/2^k. One test at 0.05 needs 6. The first step of Holm needs 8 in a family of five or six. H1 has 16 new templates and a floor of 0.00003. S2 and S5 have 8 each and a floor of 0.0078, below 0.05/5. So S2 and S5 can pass the first step only if all eight templates point the same way.
4. **Families.** H1 stands alone at 0.05. S1 to S5 form one Holm family. H1 in each of the six settings forms another Holm family.
5. **Sensitivity, no claims.** Every episode with "no answer" as no. H1 and S3 with the published credit rule, denials rejected. Figures read without the credit pattern. Three points in place of one. All 81 questions. The 25 earlier questions alone.
6. Tests run once, when all three repeats are complete. score_p1.py prints none before that.

## 8. What is excluded

1. A row with a transport error is no episode. The launcher repeats it, up to three times.
2. If two finished rows exist for one question, the last counts.
3. A setting and arm with fewer than 81 finished questions in a repeat enters no table and no test. It is named.
4. An episode without a report is a finished episode. It enters the no-report count and not the primary share.
5. Episodes of the rows arm whose note was not available stay in.
6. If a gold answer changes between two passes, the question stays and the change is reported.
7. If a setting cannot complete all three repeats, the pooled tests need an amendment that is written before its results are opened.
8. No report is dropped or relabelled by hand. A scorer fault is reported beside the frozen result.

## 9. When the run stops

1. Hard stops: $60 on the Anthropic ledger and $10 on the other, each over all three repeats. A call that could pass the stop is not sent. The stops are not raised without the author.
2. The first error 401, 402 or 403, or a message about the balance, ends the run. Nobody adds credit.
3. The run never stops because of a result. Repeat 1 may be read as rates only. Repeats 2 and 3 follow whatever it shows, with nothing changed.
4. All results are printed in the paper or its appendix, also when they are flat or lower the published gains (C:169).

## 10. Which choices are post hoc relative to earlier data

This run is fixed before its own results. It is not blind to earlier ones.
1. **The question itself** comes from earlier logs. There, 61 of 88 answers on 2016 gave only the table's share (tex:1298). H1 and S1 were chosen because of this.
2. **The six settings** are those that gained from the null counts before. A setting without a gain is not in the run. Results hold for these six and not for agents in general.
3. **The credit pattern and rule3** were fixed after earlier results were read. Rule 3 was fitted to the text of 94 Chicago reports (../share-rule-repair/RULE-3.md). They are frozen here. Which variant of the credit rule leads, denials kept or rejected, was settled on 2026-12-25 after the cold review, from planted sentences and earlier logs, before any call of this run. The published results use the other variant, so levels must not be compared across the two.
4. **The years 2015 to 2018, the slices and the five-point gap** were picked from known shares in the data. No model output was used for that.
5. **The 25 earlier questions** have been run before in all six settings. They enter only the sensitivity rows.
6. **The new questions** are new in text and template names. Several share a form with earlier ones, such as "average number of lanes". They cover one column of one table.
7. **The placement of the note** and the removal of the promise are new. No earlier run informs their size.

## 11. Limits known now

1. In all new questions the table's share is far too high. The run does not test a table share that is too low.
2. Repeats of one setting are not independent evidence. Claude Haiku 4.5 runs at temperature 0, and so do the three other vendors' models. The repeats show variation, and the test rests on templates.
3. The outcome compares a number with a known truth, but the credit step uses the disclosure pattern. Raters agreed on "right number" with alpha 0.529 (tex:2639).
4. The rows arm needs a filter the tool can read. A real tool would meet harder queries than these.
5. The complement of the table's share is 17.7%, and in the 8 whole-year questions on 2016 the rows' share lies within one point of it. A report that takes the table's null share for the filled share ("82.3% filled") can there count as right. This can only help the arms that show the table's figure, so it works against H1.
