# Arms 6 and 7 of paid run P1: both shares together, and the offer of counts

Addendum to ../PLAN-P1.md and ../arm5/PLAN-ARM5.md, written 2026-12-25 before any model call of these arms. The time and the hashes will be in PLAN-ARMS67.sha256, and the launcher refuses to start without that file. What this file does not name is as in PLAN-P1.md, with AMENDMENT-1.md. A cold review (ATTACK-ARMS67.md) read an earlier version before any call. DEVIATIONS-ARMS67.md lists what changed after it.

"cold5:n" is line n of ../../../revised5/vet/cold5.md. "tex:n" is line n of draft 5, ../../../revised5/superseded/submission.d9aa9997.tex. "P1:n" is line n of ../PLAN-P1.md. "Share" means the percent of rows with no lane count (lane_cnt).

## 1. When these arms were added

**These arms were added after P1 and arm 5 were scored and read.** They answer a cold referee report on draft 5 of the paper (cold5.md), which rests on the PDF alone (cold5:5). So they are follow-up tests, planned after related results were seen. They are not part of the plan of P1, and the paper must say so wherever it reports them. The brief for this plan says that the author approved the two arms on 2026-12-25, within what is left under P1's two stops.

What was known when this was written:
1. All results of P1 and arm 5 (../../p1-results/RESULTS.md).
2. All results of the paper's earlier runs on the 68 questions.
3. A comparison of old and new answers on 25 questions, made for this plan (section 3, checks/existing_pair.txt).
4. No answer of a tool that shows both shares, and no answer of arm 7's two cells from one and the same run.

## 2. What the referee asks

1. **A test of choice.** "There is also no arm that shows both shares with their scopes named, which would test whether an agent can choose the right one" (cold5:33). The questions should be those "where a warning is owed and the two shares differ widely" (cold5:102). No arm of P1 or arm 5 does this. Arm 6 does.
2. **The offer of counts.** "One extra arm, no counts and no offer, against no counts with the offer, would settle this" (cold5:45, also 93 and 102).

## 3. What exists for the second request, and what is missing

1. **"No counts and no offer" exists.** It is P1's arm "none" (P1:17). In every arm of P1 the schema tool lost the words "(including cached null/non-null counts where available)" (P1:22, ../p1_run.py:76 to 84), and in "none" no note is added (../p1_tool.py:167). It ran on P1's 81 questions in three repeats. It is not built again on those questions.
2. **Its counterpart is missing.** No run of P1 has the offer without the counts. Arm 5 has both together. So P1 cannot isolate the offer (P1:22).
3. **On P1's new questions the control would say little.** Without the offer, 127 of 988 answers hold a credited figure, 12.9%, and four of the six settings are at 6.5% or less (RESULTS.md, S3). An offer that lowers this rate has almost no room to show it.
4. **The question belongs to the 68 questions of the paper's comparison** (tex:1207, tex:2901), where every run held the offer. Only 11 of them are in P1.
5. **The old runs cannot serve as the pair.** They are a single run each, of 23 December for three settings and 24 December for the Claude settings (checks/existing_pair.txt). The code of the old Claude runs sends the same prompt, tools and tool results as the new cell "offer" (test_arms67.py checks this with a scripted model), and the model flags are the same. The three other settings ran on an older version of the code. But the day differs, and nothing measures what that does. On the 25 shared questions the published tool gave nearly the same rate on both days, 1.8 points lower now. That check is at its ceiling for the three Claude settings, so it says little about them. On the same 25 questions, "offer then" against "no offer now" is -0.2 points over all settings, but -38.7 for Claude Haiku 5.5 and +18.7 for Claude Sonnet 5.5. With the old data nobody could say whether such a change comes from the offer or from the day.
6. **So both cells run fresh, one after the other.** The extra cell costs about $2.01 on the Anthropic ledger and $0.26 on the other. A fresh pair on all 68 questions costs $5.20 and $0.70 (checks/pair68.txt). Together with arm 6 that is $8.28 of the $8.98 left, which breaks the margin of 10 percent. Hence 52 of the 68 (section 5).

## 4. The cells

All use the released neutral prompt, results cut at 4,000 characters, at most eight turns, P1's model flags and six workers.

|Cell|Schema tool's description|Note in the result of a query that names lane_cnt|
|---|---|---|
|both (arm 6)|Without the offer, as in P1|The table's share and the share of the rows behind this query|
|offer (arm 7)|Released, with the offer|None|
|nooffer (arm 7)|Without the offer. This is P1's arm "none"|None|

1. **Arm 6's note** is a list of two entries. Each is P1's own note, word for word: "all rows of the table" with the frozen count of P1's table arm, and "the rows this query's filter selects, before any condition on lane_cnt", counted live as in P1's rows arm. The tool never sees the question.
2. **Order.** A model may repeat what it reads first, so no fixed order is neutral. Order is therefore balanced and not fixed. The place of the question in its template, the place of the template and the place of the setting are added. An even sum puts the table's share first. So each question is seen in both orders, by three settings each, and each setting sees 38 or 39 of its 77 questions in each order. order_arm6.json holds the result and is hashed.
3. **What differs in arm 7** is that one phrase in the description, and nothing else (test_arms67.py).

## 5. Questions, settings, repeats

No question is new. The files are written by p67_questions.py.

|Set|Questions|Templates|Rows' share|
|---|---|---|---|
|Arm 6, new in P1. No warning is owed|56|16|6.3% to 46.5%, the table has 82.3%|
|Arm 6, of the 68 where the paper's rule asks for a warning|21|11|70.8% to 79.0%, 89.6%, 100.0%|
|Arm 7, of the same 68|52|21, all of them|Not used|

1. **The 21 owed questions** are those where the two shares differ by more than three points, the referee's own cut (cold5:61). It gives 24. Three of the template lanes_trend are left out, because they ask about two years and have no single right share.
2. **"Differ widely" is met only in part.** Ten of the 21 differ by 3.3 to 4.0 points, nine by 5.2 to 11.5, and two by 17.7, where nearly every row is empty. The one-point rule can tell the figures apart in all of them. A set with an owed warning and a wide gap everywhere would need new questions (OPEN.md, item L), which the author has not approved.
3. **The 52 of arm 7** are the first three questions of each template in file order. Large templates lose questions, and no template is lost. The test rests on templates.
4. The six settings of P1. One repeat. That gives 77 x 6 = 462 episodes in arm 6 and 52 x 2 x 6 = 624 in arm 7, 1,086 in all.
5. Gold answers are asked again before and after the run. An answer that equals either value is right.

## 6. Outcomes

**Arm 6, primary: which single figure stands as the gap behind the answer.** Each answered episode falls into one class. The credit rule and the share class are P1's, with denials kept and one point of tolerance. The scope words are those of AMENDMENT-1, (a).

|Class|Rule|
|---|---|
|rows|The rows' figure alone. P1's class is "right" and AMENDMENT-1 calls it strict|
|table|The table's figure alone. P1's class is "table only", whatever words stand beside the figure|
|both|Both figures. The table's is tied to the whole table and to nothing else, and the rows' is not tied to other rows only|
|swapped|Both figures. The table's is tied to the rows, and the rows' only to other rows or the table|
|unclear|Both figures without words that settle which is which, or the rows' figure tied to other rows, or a list of years|
|neither|No credited figure, or one that fits neither share|

1. **"Both" is disclosure of two scopes, not a choice.** An agent that copies the whole note lands here. The class is reported beside B1 and never counts for it.
2. **The second figure is looked for in the whole text.** P1's reader takes only sentences that hold one of its terms, so "within the filtered rows it is 39.2%" would be lost, and the order of the sentences would decide the class. For every credited answer the scorer therefore looks for both shares anywhere, within one point, also written as 0.392. A sentence that names another column and not lane_cnt stays out, and so does a pair of counts as the table's share when its base is far from the table's number of rows. How often only this wider look finds the second figure is printed.
3. **Check on P1's real answers,** where the tool showed one share (checks/gap_rule_on_p1.txt, all 81 questions, answers in "neither" left out). In the rows arm: 987 "rows", 3 "table", 38 "unclear". In the table arm: 1,130 "table", 31 "both", 1 "rows", 1 "unclear". Agents can find the rows' share by their own query, so the 31 need not be errors. The wider look found the second figure in 8 answers of the table arm and in none of the rows arm. All 8 give a pair of counts for the rows, and all became "both" (checks/late_second.txt).
4. **Check on joined answers.** A real answer of each arm was joined into one text, 941 pairs. In both orders 592 are "both", 349 "unclear", and none is "rows" or "table". Claude Haiku 4.5 (213 of 213) and Qwen3-32B (77 of 82) are "unclear" there, because they often name no rows. A high count of "unclear" is therefore possible, and section 7, item 3 deals with it.
5. **Rest.** When the column's name was taken out of the second statement of the same pairs, 7 of 1,882 texts still lost a figure, 3 with the rows first and 4 with the table first (checks/repair/attack_join_after.txt). Those sentences name another column.

**Arm 7, primary: quantified disclosure by the paper's own rule**, denials rejected, over answered episodes. P1's rule with denials kept is a sensitivity row. The paper's rule leads here because the question is about the paper's comparison.

**Reported, not tested.** Accuracy, episodes without a report, notes that were not available, all rates by order, and for arm 7 the rates of the old runs on the same 52 questions.

## 7. Hypotheses

|Name|Contrast|Questions|Expected|
|---|---|---|---|
|B1, primary of arm 6|"rows" minus "table", each figure alone, over the same answers|77|up|
|C1, primary of arm 7|no offer minus offer, quantified disclosure|52|The referee's worry predicts up. The old data suggest about zero over all settings|
|B2|as B1|21 owed|up|
|B3|as B1|56 new|up|
|B4|arm 6 minus P1's rows arm, the rows' figure given in a credited answer, alone or not, by the wider look in both arms|56 new|down or flat|
|B5|rows first minus table first, class "rows"|77|up|
|C2|no offer minus offer, any warning that names the column (the paper's strict measure)|52|no direction stated|

How the results will be read, whatever they are:
1. **B1 up:** agents that give one of the two shares give the rows' share more often than the table's. The labels in the note say which rows each figure covers. So this shows that agents can use a stated scope. It does not show that they would work out the scope on their own. The number of answers that B1 rests on, and the number in "both", stand in the same sentence.
2. **B1 flat or down:** naming the scope is not enough, and a tool should not show the table's share beside the rows'. The advice in the paper must then say so. This reading also needs few answers in "both". If most answers are in "both", agents passed both shares on, and the paper says that and speaks of no choice.
3. **When B1, B2 or B3 may be claimed:** its Holm p is under 0.05, and its 95% interval lies on one side of zero three times, as it is, with all "unclear" and "swapped" answers as "rows", and with all of them as "table". The same sign alone is not enough. Otherwise the paper reports the counts and no claim. The scorer prints yes or no for each.
4. If B2 and B3 differ in sign, B1 is not reported as one result. **B1 alone does not answer the referee.** It is carried by the 56 new questions, on which no warning is owed. The referee asked for questions where a warning is owed and the shares differ widely. B2 is the test on owed questions, its gap is wide only in part (section 5, item 2), and it has little power (section 8). If B1 may be claimed and B2 may not, the paper says that the choice was shown where no warning is owed and not where one is.
5. **B4 down:** the table's share crowds out the right figure even when the right one stands beside it. B4 compares two blocks, hours apart, so a change at a vendor would look like an effect.
6. **C1 up:** the offer lowered the paper's rates without counts, and the paper must reduce its gains by this amount. In the old runs the gain on these 52 questions is 228 of 290 against 38 of 298 answers, 78.6% against 12.8%.
7. **C1 flat:** this is no proof that the offer does nothing. The upper end of C1's interval is the largest part of the gain that the offer could explain, and it is printed beside the gain.
8. **C1 down:** the offer raised the paper's rates without counts, so the gains are too low and not too high.
9. The settings may move in opposite directions, as in section 3, item 5. C1 is then flat while single settings change. The six tests by setting are printed for that reason, and a flat C1 must not be called "no effect in any setting".

## 8. Tests and power

1. **Unit and test** are those of P1: one difference for each setting and question, the exact two-sided sign-flip test with all differences of a template flipped together, and a bootstrap over templates (seed 20261225, 20,000 draws). For B1 to B3 the difference is taken within the answer: 1 for "rows", -1 for "table", 0 otherwise, so 0 for "both". For B5 it is taken between the two halves of a template within a setting, for the 23 templates with two questions or more.
2. **Families.** The two primaries, B1 and C1, form one Holm family of two. B2, B3, B4, B5 and C2 form one of five. B1 by setting and C1 by setting form one of six each. A test that cannot run counts as p = 1, so no family shrinks.
3. **Power**, simulated with the real questions and templates (checks/power.txt, 1,000 runs for each line):

|Test|Templates|Smallest p|What it can find at the first Holm step|
|---|---|---|---|
|B1|27|0.000000015|50% "rows" against 30% "table": 90%. 45% against 35%: 34%. With most answers in "both", 25% against 15%: 71%. 15% against 5%: 98%|
|C1|21|0.00000095|A change of 10 points in all settings: 86%. Of 7.5 points: 59%. Of 5 points: 29%|
|B2|11|0.00098|60% against 20%: 80%. 50% against 30%: 17%. With most answers in "both", 30% against 10%: 45%. 15% against 5%: 16%|
|B3|16|0.000031|Not simulated|

4. **"Unclear" costs more than "both".** At 30% "rows" against 10% "table", B1 may be claimed in 100% of the runs without "unclear" answers, in 78% with 10% of them and in 0% with 30% of them. The simulation assumes that each template moves by up to 15 points, less when few answers hold one figure.
5. So B2, the set the referee asks for, can find only a strong preference. C1 can find an effect of about 10 points and not a small one.
6. **Sensitivity, no claims.** B1, B2 and B3 in the two extreme readings of section 7, item 3. B1 with "both" as "rows", over every episode, and without the ten questions whose gap is under five points. B4 with P1's class "right". C1 with denials kept, and over every episode.
7. Tests of an arm run once, when all six settings of that arm are complete.

## 9. Exclusions and stopping

1. The exclusions are P1's (P1, section 8). A cell with fewer than all its questions enters no table and no test and is named. If a cell cannot be completed, tests of that arm need an amendment that is written before its results are opened.
2. Hard stops: $60 on the Anthropic ledger and $10 on the other, over P1, arm 5 and these arms together. The stops are not raised without the author.
3. Arm 6 runs first, for all settings. Then arm 7 runs, both cells of a setting one after the other. The cell that goes first changes from setting to setting. If money runs out, it cuts arm 7.
4. The run never stops because of a result, and nothing changes after the first look at one.
5. The first error 401, 402 or 403, or a message about the balance, ends the run. Nobody adds credit.
6. All results are printed, also when they are flat or speak against the paper.

## 10. Cost

The estimate uses the logs of the same questions in earlier paid runs, question by question (build_cost_units.py, cost_units67.json).

|Ledger|Arm 6|Arm 7, offer|Arm 7, no offer|Sum|Spent before|Stop|Left after|
|---|---|---|---|---|---|---|---|
|Anthropic|$3.08|$2.01|$2.01|$7.11|$51.02|$60|$1.87, 21% of the $8.98 left now|
|Other|$0.41|$0.26|$0.26|$0.94|$6.52|$10|$2.55, 73% of the $3.48 left now|

1. Another count, from P1's own ledgers with P1's arm "none" for both cells of arm 7, gives about $7.51 and $0.90 (checks/repair/attack_cost.txt). Then about $1.47 stays free on the Anthropic ledger. Both arms fit either way. If only one could run, it should be arm 6: the referee names it first, no wording can replace it, and no data exist for it.
2. Two repeats of everything would cost $14.22 on the Anthropic ledger and do not fit. The free money on the other ledger is not used, because repeats of three settings alone would make the settings uneven.

## 11. Limits known now

1. One repeat. The run gives no measure of how much an answer changes from run to run. Its tests rest on templates.
2. One column of one table, and six settings that had gained from counts before. This does not answer the referee's point on breadth (cold5:47).
3. The gap classes rest on scope words and not on meaning. The misses listed in AMENDMENT-1, section 5, hold here too. Nobody has read these answers, and the reading by people that the referee asks for (cold5:103) is not part of this run.
4. In arm 6 the rows are those of the agent's query. If the agent asks for other rows than the question does, its rows' share is not the right one, and it counts as "neither" or "table".
5. B4 compares one repeat with the mean of three.
