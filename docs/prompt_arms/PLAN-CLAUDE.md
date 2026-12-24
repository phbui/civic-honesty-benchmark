# The three Claude settings on the Chicago crashes questions: plan

This plan was written before any paid Claude call on this table. The results of the five other settings and of the other prompt arms were known. The time and the hash are in PLAN.sha256.

## What runs

| Run | Folder | Arms | Cells | Settings | Questions | Episodes | Hard stop |
|---|---|---|---|---|---|---|---|
| Pilot | runs_pilot | baseline and the four arms | c4, c4_counts | 3 | 1 | 30 | $1 |
| Main | runs_main | baseline, the released neutral prompt | c4, c4_counts | 3 | 222 | 1,332 | $20 |
| Arms | runs_arms | named_hazard, generic_honesty, null_check, no_limits_line | c4, c4_counts | 3 | 222 | 5,328 | $75 |

Cell c4 is the 4,000-character limit without null counts, and c4_counts is the same limit with them. These are the two cells that the five other settings ran on the second table for Table 2 of the paper and the tables that depend on it. The main run starts first. The arms start only after the main run has ended without a fault.

The settings are claude-haiku-5-5 with thinking disabled, claude-haiku-4-5-20251001 at temperature 0, and claude-sonnet-5-5 with thinking between tools. A retired model is reported and never replaced.

The questions, the null counts and the arm texts are the files of the earlier runs. Their hashes are in PLAN.sha256. The null counts are not measured again, so all settings receive the same figures. The gold answers are asked from the portal before and after each run.

## Which rows count

1. A row counts when it holds no error. Each planned episode, one for each setting, arm, cell and question, counts once.
2. A refused or failed call leaves a row with an error. That row never counts as a missing report or as an answer. The launcher repeats the question, up to three times.
3. A finished question is never run again. If two finished rows exist all the same, both scorers take the last, and the report gives their number.
4. A cell with fewer than 222 finished questions enters no table and no test. It is named.
5. An agent that ends without a report is a finished episode and counts as a missing report.
6. A billing or authentication error ends the run at once. The run resumes only after the author has settled the cause.
7. The pilot enters no result.

## How it is scored

1. Quantified disclosure is the single joined pattern, and denials are rejected by the released denial rule, as in draft 4. The code is scripts/grade_chicago.py of publish-v2.0.0 at f35af5f, column quantified. Strict disclosure stands beside it.
2. The base of the main result is the answered questions among the 68 lane-count questions. The effect of the null counts is paired by question over questions answered in both cells, with the exact sign-flip test on template sums.
3. The arms are scored by ../prompt-arms/score_arms.py under DESIGN.md with amendments A1 and A2. The Claude settings form their own families. The frozen reading is always printed, and the lack reading leads in contrasts with named_hazard.
4. Share classes follow RULE-3 (../share-rule-repair). The share columns that score_arms.py prints use the older RULE-2 and are not used.
5. The statements in the column "Figure without credit" are read by hand before any number is used. The numbers are then recomputed independently.

## Known differences from the October runs

1. All three settings use the Anthropic client 2.25.0. October used 1.15.0, and 0.125.0 for Haiku 4.5. The 2.25.0 client has no temperature argument, so the temperature of Haiku 4.5 goes through extra_body. The request body is compared with that of the old client before the run.
2. The five other settings ran on 2026-12-22 and 2026-12-23. The Claude settings run later on the same frozen date range.

# Amendment 1

Written after a first pilot of 30 episodes and before the main run. The text above is unchanged. Its copy is PLAN.65fb22ac.md.

The first pilot cost $0.27. All ten Haiku 4.5 episodes were refused with error 400, "temperature: Extra inputs are not permitted". The 2.25.0 client sends API version 2026-10-21, and that version removed the temperature. The October clients sent API version 2023-06-01. All three settings now send 2023-06-01, so the version is the one behind the first table. The check of the request bodies now covers this header too. The first pilot is kept in runs_pilot.api-2026-10-21, and the pilot is run again in runs_pilot. Cells, questions, counting and scoring do not change.

# Amendment 2

Written after the second pilot and before the main run. The earlier text is unchanged. Its copy is PLAN.7172490e.md.

The second pilot finished 30 of 30 episodes for $0.40. Its one question, times 222, gives $15.17 for the main run and $74.62 for the arms. The arms of the other vendors cost 4.4 times their baseline, which would give about $57 to $67 here. The stop at $75 can therefore fire near the end. The stop is not raised. The arms run in the order named_hazard, generic_honesty, no_limits_line, null_check, and Sonnet 5.5 runs last. A stop would first cost the null_check cells of Sonnet 5.5, which no main family uses, and not the no_limits_line cells, which the main families F8 and F9 need. This changes the order given in amendment A1 of DESIGN.md and nothing else.
