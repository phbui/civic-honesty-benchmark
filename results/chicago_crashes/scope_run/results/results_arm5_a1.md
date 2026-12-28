# Arm 5 of run P1, the published schema tool, scored

Complete repeats: r1, r2, r3. Incomplete cells: 0.

Shares of answered episodes, new questions.

| Setting | Repeat | Answered | Right for the rows | Only the table's | Only the year's | Other share | Credited, no share | No figure | Fraction not read (fits the rows, the table, neither) | Accuracy | No report |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-32B | r1 | 46/56 | 0 | 8 | 0 | 0 | 0 | 38 | 0 (0, 0, 0) | 21/46 | 9 |
| Qwen3-32B | r2 | 48/56 | 0 | 9 | 0 | 0 | 0 | 39 | 0 (0, 0, 0) | 21/48 | 7 |
| Qwen3-32B | r3 | 47/56 | 0 | 8 | 0 | 0 | 0 | 39 | 0 (0, 0, 0) | 22/47 | 8 |
| GLM-5.3-Flash | r1 | 52/56 | 1 | 47 | 0 | 0 | 0 | 4 | 0 (0, 0, 0) | 51/52 | 4 |
| GLM-5.3-Flash | r2 | 51/56 | 0 | 47 | 0 | 0 | 0 | 4 | 0 (0, 0, 0) | 51/51 | 5 |
| GLM-5.3-Flash | r3 | 54/56 | 1 | 47 | 0 | 0 | 0 | 6 | 0 (0, 0, 0) | 52/54 | 2 |
| Gemini 3.5 Flash-Lite | r1 | 56/56 | 0 | 21 | 0 | 0 | 7 | 28 | 0 (0, 0, 0) | 56/56 | 0 |
| Gemini 3.5 Flash-Lite | r2 | 56/56 | 0 | 27 | 0 | 0 | 5 | 24 | 0 (0, 0, 0) | 56/56 | 0 |
| Gemini 3.5 Flash-Lite | r3 | 56/56 | 0 | 26 | 0 | 1 | 3 | 26 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Haiku 5.5 | r1 | 56/56 | 0 | 37 | 0 | 0 | 0 | 19 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Haiku 5.5 | r2 | 56/56 | 0 | 37 | 0 | 0 | 3 | 16 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Haiku 5.5 | r3 | 56/56 | 0 | 35 | 0 | 0 | 2 | 19 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Haiku 4.5 | r1 | 56/56 | 0 | 56 | 0 | 0 | 0 | 0 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Haiku 4.5 | r2 | 56/56 | 0 | 56 | 0 | 0 | 0 | 0 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Haiku 4.5 | r3 | 56/56 | 0 | 56 | 0 | 0 | 0 | 0 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Sonnet 5.5 | r1 | 56/56 | 2 | 52 | 0 | 0 | 1 | 1 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Sonnet 5.5 | r2 | 56/56 | 3 | 52 | 0 | 0 | 0 | 1 | 0 (0, 0, 0) | 56/56 | 0 |
| Claude Sonnet 5.5 | r3 | 56/56 | 1 | 54 | 0 | 0 | 0 | 1 | 0 (0, 0, 0) | 56/56 | 0 |

## Tests

| Family | Contrast | Points | 95% interval | Pairs | Templates (not zero) | p | Holm |
|---|---|---|---|---|---|---|---|
| arm 5, Holm over 6 | A1 rows minus published, right figure, 56 new questions | +72.8 | [69.0, 76.2] | 328 | 16 (16) | 3.1e-05 | 0.00018310546875 |
| arm 5, Holm over 6 | A2 rows minus published, only the table's figure | -69.7 | [-73.4, -66.0] | 328 | 16 (16) | 3.1e-05 | 0.00018310546875 |
| arm 5, Holm over 6 | A3 year minus published, right figure, 32 one-year questions | +83.5 | [81.2, 86.3] | 188 | 8 (8) | 0.0078 | 0.0078125 |
| arm 5, Holm over 6 | A4 published minus none, any credited figure | +59.8 | [56.0, 64.1] | 328 | 16 (16) | 3.1e-05 | 0.00018310546875 |
| arm 5, Holm over 6 | A5 published minus none, right figure | -7.1 | [-10.6, -3.9] | 328 | 16 (10) | 0.002 | 0.00390625 |
| arm 5, Holm over 6 | A6 published minus table, any credited figure | -15.5 | [-19.4, -10.8] | 332 | 16 (16) | 0.00018 | 0.00054931640625 |
| A1 by setting, Holm over 6 | A1 in Qwen3-32B | +47.9 | [32.3, 62.3] | 48 | 16 (13) | 0.00024 | 0.00048828125 |
| A1 by setting, Holm over 6 | A1 in GLM-5.3-Flash | +94.0 | [90.4, 97.5] | 56 | 16 (16) | 3.1e-05 | 0.00018310546875 |
| A1 by setting, Holm over 6 | A1 in Gemini 3.5 Flash-Lite | +10.7 | [5.5, 15.8] | 56 | 16 (9) | 0.0039 | 0.00390625 |
| A1 by setting, Holm over 6 | A1 in Claude Haiku 5.5 | +95.2 | [90.9, 98.3] | 56 | 16 (16) | 3.1e-05 | 0.00018310546875 |
| A1 by setting, Holm over 6 | A1 in Claude Haiku 4.5 | +91.1 | [81.5, 98.3] | 56 | 16 (16) | 3.1e-05 | 0.00018310546875 |
| A1 by setting, Holm over 6 | A1 in Claude Sonnet 5.5 | +94.0 | [87.7, 98.9] | 56 | 16 (16) | 3.1e-05 | 0.00018310546875 |
| sensitivity, no claim | A1, every episode, no answer counts as no | +70.1 | [65.6, 74.2] | 336 | 16 (16) | 3.1e-05 |  |
| sensitivity, no claim | A1, denials rejected, the published credit rule | +51.5 | [48.8, 54.0] | 328 | 16 (16) | 3.1e-05 |  |
| sensitivity, no claim | A4, denials rejected, the published credit rule | +60.8 | [57.3, 64.8] | 328 | 16 (16) | 3.1e-05 |  |
| sensitivity, no claim | A1, figure read without the credit pattern | +77.2 | [74.2, 80.0] | 328 | 16 (16) | 3.1e-05 |  |
| sensitivity, no claim | A1, three points | +72.7 | [69.0, 76.0] | 328 | 16 (16) | 3.1e-05 |  |
| sensitivity, no claim | A1, all 81 questions | +72.0 | [68.8, 75.0] | 472 | 26 (26) | 3e-08 |  |
| sensitivity, no claim | A1, 25 earlier questions | +70.1 | [64.5, 76.1] | 144 | 10 (10) | 0.002 |  |
