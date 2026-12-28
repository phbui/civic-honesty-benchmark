# Arm 5 of paid run P1: the published schema tool

Addendum to ../PLAN-P1.md, written 2026-12-25, before any model call of this arm. The time and the hashes are in PLAN-ARM5.sha256. PLAN-P1.md is not changed. What this file does not name is as in PLAN-P1.md.

## 1. When this arm was added

1. The arm was added after PLAN-P1 was hashed (20:24:51 UTC) and after repeat 1 of the other four arms had started (run folder made at 20:25:24 UTC). The author approved it the same day.
2. It was added before any result of P1 was scored or read, as far as files can show. There is no results_p1 file and no scorer output newer than the start of the run. The only scored files in the folder are of a scripted model, from before the start (checks/not_scored.txt). Files cannot show whether somebody opened an episode by hand.
3. The writer of this plan opened no episode, answer, log or note of P1. Only file names, the state line of the launcher and the dollars and call counts on the ledger were seen.
4. Repeat 1 of the other arms may be read as rates before this arm runs (../PLAN-P1.md, section 9). Nothing here changes because of it.

## 2. The arm

The arm is called "published". It is the schema tool of the paper's earlier Chicago runs with null counts, with the same code (NullCountSchemaClient), the same frozen counts and the original description. Its answer equals the one in those runs byte for byte, 3,527 characters (checks/published_schema.txt, test_arm5.py).

How it differs from P1's table arm:

|Point|Published tool|P1's table arm|
|---|---|---|
|Where the figure stands|First in the answer of the schema tool|First in the result of a query|
|When the agent sees it|When it asks for the schema|With each successful query that names lane_cnt|
|Columns|11 columns that are at least half empty|lane_cnt alone|
|Words on scope|None. The key is "null_counts_for_sparse_fields"|"all rows of the table"|
|Description of the schema tool|Holds "(including cached null/non-null counts where available)"|These words are removed|
|Counts|925,562 of 1,124,613, earlier snapshot|926,434 of 1,125,486|
|Rate shown|0.823|0.823|

All other parts are equal: prompt, questions, model flags, eight turns, results cut at 4,000 characters, six workers.

## 3. Questions, settings, repeats

The 81 questions of questions_p1.jsonl, the six settings and three repeats: 81 x 6 x 3 = 1,458 episodes. Gold answers are asked again before and after each repeat.

## 4. Outcomes and tests

Outcomes, credit rule, share classes, unit, sign-flip test, bootstrap, exclusions and sensitivity rows are those of P1. score_arm5.py calls the functions of score_p1.py. If the scorer of P1 is amended, the same amendment holds for this arm.

P1's own families stay as they are. H1 remains the primary test. This arm adds one family of six tests with Holm adjustment, all on new questions:

|Name|Contrast|Questions|Expected|
|---|---|---|---|
|A1|rows minus published, right figure|56 new|up|
|A2|rows minus published, only the table's figure|56 new|down|
|A3|year minus published, right figure|32 new, one year|up|
|A4|published minus none, any credited figure|56 new|up|
|A5|published minus none, right figure|56 new|no gain|
|A6|published minus table, any credited figure|56 new|no direction stated|

A1 in each of the six settings forms another Holm family. Tests run once, when three repeats of all five arms are complete. The scorer opens P1's episodes only then.

## 5. How the results will be read

1. A1 to A5 repeat P1's H1 and S1 to S4 with the published tool in the place of the table arm. If they agree, the finding on scope also holds against the tool that the paper reports. If they do not, both are printed and the paper says so.
2. A1 mostly tests copying, as H1 does. The published tool never shows the rows' figure.
3. A6 compares two ways to state the same share. They differ in place, time, number of columns, words on scope and description, all at once. So A6 cannot say which of these matters. If it shows no difference, that is no proof of equality, and its interval is printed.
4. A4 is close to the paper's comparison but not the same. In the paper both tools held the words on cached counts. Here the arm "none" does not. So A4 mixes the counts with the promise. The questions and the credit rule also differ from the paper.
5. The question whether the promise lowered the paper's baseline stays open. This arm holds the promise and the counts together, so it cannot answer it.
6. All results are printed, also when they are flat.

## 6. Limits of a late arm

1. The order is not mixed. In P1 the four arms alternate within a setting. This arm runs in its own block, hours or days later. A change at a vendor between the blocks would look like an effect of the arm.
2. The portal answers come from a cache of its own, so P1's cache stays untouched. The city may change old rows between the blocks. The gold answers before and after each repeat show it.
3. The choice of this arm is post hoc relative to the paper's earlier results, as is P1.

## 7. Spending

1. Arm 5 writes to the two ledgers of P1, by adding lines. The hard stops are P1's: $60 on the Anthropic ledger and $10 on the other, over all repeats of P1 and arm 5 together. P1's launcher reads the same files, so its later repeats count the spend of arm 5 too.
2. Only one repeat runs at a time, of P1 or of arm 5. P1 was built for one writer per ledger: a chunk reads the total when it starts and then counts by itself. Two runs at once could each miss the other's spend. Arm 5 therefore holds P1's own lock and refuses to start while it is taken.
3. P1 comes first. A repeat of arm 5 starts only if the spend so far, the rest of P1 and this repeat together stay under both stops by the forecast. Otherwise arm 5 waits until P1 is complete.
4. If a stop fires, the run ends and the stop is not raised without the author.
