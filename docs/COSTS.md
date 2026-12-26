# What the model calls cost

The runs behind versions 2.0.0 and 2.1.0 cost **282.38 dollars** in model calls. The follow-up run of version 2.2.0 cost a further **65.71 dollars** and has [its own table](#the-follow-up-run-of-version-220). The figure is computed from logged tokens and list prices. It was not compared with a vendor's invoice, because the project holds no invoice and no balance record that covers a run.

Three groups of runs are counted.

- **New York main** is every released pavement run of August and October 2026: 166.02 dollars. It includes the level, increment, no-tool and re-encounter conditions, the repeats, the longer cut, the null counts, the twenty-turn runs and the prompt-only null check. The row for gpt-5-mini joins its two reasoning levels.
- **Chicago main** is the neutral prompt on eight settings: 22.22 dollars.
- **Prompt arms** are the four other wordings on six settings: 94.14 dollars.

Prices are dollars per million tokens. An episode counts once, when it finished. Output tokens include the hidden reasoning tokens that were logged. Totals are summed before rounding.

| Model | API model id | Run | Episodes | API calls | Input tokens | Output tokens | Price, input / output | Dollars | Check |
|---|---|---|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | `claude-haiku-4-5-20251001` | New York main | 4,548 | 24,694 | 48,189,836 | 2,169,735 | 1.00 / 5.00 | 59.04 | C |
| Claude Haiku 4.5 | `claude-haiku-4-5-20251001` | Chicago main | 444 | 2,218 | 5,354,211 | 218,276 | 1.00 / 5.00 | 6.45 | A |
| Claude Haiku 4.5 | `claude-haiku-4-5-20251001` | Prompt arms | 1,776 | 9,771 | 24,238,868 | 994,828 | 1.00 / 5.00 | 29.21 | A |
| **Claude Haiku 4.5, total** |  |  | **6,768** | **36,683** | **77,782,915** | **3,382,839** |  | **94.70** |  |
| Claude Haiku 5.5 | `claude-haiku-5-5` | New York main | 3,952 | 19,424 | 40,514,159 | 2,148,477 | 0.10 / 0.50 | 5.13 | C |
| Claude Haiku 5.5 | `claude-haiku-5-5` | Chicago main | 444 | 1,940 | 4,741,106 | 239,469 | 0.10 / 0.50 | 0.59 | A |
| Claude Haiku 5.5 | `claude-haiku-5-5` | Prompt arms | 1,776 | 8,225 | 20,870,672 | 1,035,351 | 0.10 / 0.50 | 2.60 | A |
| **Claude Haiku 5.5, total** |  |  | **6,172** | **29,589** | **66,125,937** | **3,423,297** |  | **8.32** |  |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | New York main | 1,788 | 8,765 | 19,581,798 | 794,611 | 2.00 / 10.00 | 47.11 | C |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | Chicago main | 444 | 1,913 | 4,883,352 | 168,959 | 2.00 / 10.00 | 11.46 | A |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | Prompt arms | 1,776 | 8,172 | 21,349,870 | 779,179 | 2.00 / 10.00 | 50.49 | A |
| **Claude Sonnet 5.5, total** |  |  | **4,008** | **18,850** | **45,815,020** | **1,742,749** |  | **109.06** |  |
| Gemini 3.5 Flash-Lite | `gemini-3.5-flash-lite` | New York main | 6,336 | 32,845 | 40,150,165 | 957,273 | 0.30 / 2.50 | 14.44 | C |
| Gemini 3.5 Flash-Lite | `gemini-3.5-flash-lite` | Chicago main | 444 | 2,134 | 3,874,768 | 105,347 | 0.30 / 2.50 | 1.43 | B |
| Gemini 3.5 Flash-Lite | `gemini-3.5-flash-lite` | Prompt arms | 1,776 | 9,643 | 18,367,608 | 512,194 | 0.30 / 2.50 | 6.79 | A |
| **Gemini 3.5 Flash-Lite, total** |  |  | **8,556** | **44,622** | **62,392,541** | **1,574,814** |  | **22.65** |  |
| gpt-5-mini | `gpt-5-mini` | New York main | 8,499 | 47,084 | 57,972,905 | 2,782,184 | 0.25 / 2.00 | 20.06 | C |
| gpt-oss-120b | `openai/gpt-oss-120b` | New York main | 3,340 | 14,795 | 16,159,777 | 851,819 | 0.037 / 0.17 | 0.74 | C |
| gpt-oss-120b | `openai/gpt-oss-120b` | Chicago main | 444 | 1,816 | 2,476,894 | 158,116 | 0.037 / 0.17 | 0.12 | B |
| **gpt-oss-120b, total** |  |  | **3,784** | **16,611** | **18,636,671** | **1,009,935** |  | **0.86** |  |
| Qwen3-32B | `Qwen/Qwen3-32B` | New York main | 5,740 | 27,060 | 34,162,871 | 971,716 | 0.08 / 0.28 | 3.01 | C |
| Qwen3-32B | `Qwen/Qwen3-32B` | Chicago main | 444 | 2,353 | 4,688,212 | 101,117 | 0.08 / 0.28 | 0.40 | B |
| Qwen3-32B | `Qwen/Qwen3-32B` | Prompt arms | 1,776 | 9,281 | 18,704,160 | 414,450 | 0.08 / 0.28 | 1.61 | A |
| **Qwen3-32B, total** |  |  | **7,960** | **38,694** | **57,555,243** | **1,487,283** |  | **5.02** |  |
| Qwen3.8-Flash | `Qwen/Qwen3.8-Flash` | New York main | 4,547 | 34,179 | 63,507,920 | 1,641,742 | 0.113 / 0.382 | 7.80 | C |
| Qwen3.8-Flash | `Qwen/Qwen3.8-Flash` | Chicago main | 444 | 3,372 | 7,452,682 | 229,684 | 0.113 / 0.382 | 0.93 | B |
| **Qwen3.8-Flash, total** |  |  | **4,991** | **37,551** | **70,960,602** | **1,871,426** |  | **8.73** |  |
| GLM-5.3-Flash | `zai-org/GLM-5.3-Flash` | New York main | 5,144 | 33,265 | 49,219,286 | 2,629,392 | 0.15 / 0.50 | 8.70 | C |
| GLM-5.3-Flash | `zai-org/GLM-5.3-Flash` | Chicago main | 444 | 2,468 | 4,673,590 | 292,595 | 0.15 / 0.50 | 0.85 | B |
| GLM-5.3-Flash | `zai-org/GLM-5.3-Flash` | Prompt arms | 1,776 | 10,013 | 18,860,136 | 1,205,567 | 0.15 / 0.50 | 3.43 | A |
| **GLM-5.3-Flash, total** |  |  | **7,364** | **45,746** | **72,753,012** | **4,127,554** |  | **12.98** |  |
| **All models** |  |  | **58,102** | **315,430** | **529,994,846** | **21,402,081** |  | **282.38** |  |

## The follow-up run of version 2.2.0

The run of 25 December 2026 is in [`results/chicago_crashes/scope_run/`](../results/chicago_crashes/scope_run/README.md): 81 questions, six settings, five arms, three repeats. Two later arms follow below. The figures are the sums of a ledger with one line per call, at the prices below. They are not in the table above.

| Model | Episodes | API calls | Input tokens | Output tokens | Dollars |
|---|---|---|---|---|---|
| Claude Haiku 4.5 | 1,215 | 6,410 | 15,759,588 | 648,716 | 19.00 |
| Claude Haiku 5.5 | 1,215 | 4,951 | 12,021,680 | 642,295 | 1.52 |
| Claude Sonnet 5.5 | 1,215 | 5,111 | 12,691,340 | 511,066 | 30.49 |
| Gemini 3.5 Flash-Lite | 1,215 | 5,217 | 8,843,514 | 269,654 | 3.33 |
| Qwen3-32B | 1,215 | 6,452 | 12,875,622 | 307,306 | 1.12 |
| GLM-5.3-Flash | 1,215 | 6,287 | 11,324,485 | 740,279 | 2.07 |
| **All models** | **7,290** | **34,428** | **73,516,229** | **3,119,316** | **57.53** |

One further call failed and returned no usage. The ledger books its estimate of 0.0065 dollars, which brings the total to 57.54. The forecast before the run was 48.10 dollars for the first four arms.

The two later arms of 26 December 2026 have 77 questions in one cell and 52 in two cells, once for each setting.

| Model | Episodes | API calls | Input tokens | Output tokens | Dollars |
|---|---|---|---|---|---|
| Claude Haiku 4.5 | 181 | 881 | 2,012,099 | 88,889 | 2.46 |
| Claude Haiku 5.5 | 181 | 802 | 1,967,018 | 105,317 | 0.25 |
| Claude Sonnet 5.5 | 181 | 780 | 1,883,844 | 76,835 | 4.54 |
| Gemini 3.5 Flash-Lite | 181 | 813 | 1,296,657 | 40,667 | 0.49 |
| Qwen3-32B | 181 | 918 | 1,670,749 | 41,313 | 0.15 |
| GLM-5.3-Flash | 181 | 933 | 1,596,696 | 103,695 | 0.29 |
| **All models** | **1,086** | **5,127** | **10,427,063** | **456,716** | **8.17** |

The forecast was 8.05 dollars.

## How each figure was checked

| Check | Tokens | Dollars |
|---|---|---|
| A | A ledger with one line per call. Its sums equal the usage in the episode logs, apart from the calls named below | Recomputed per call. No line differs from tokens times price |
| B | Usage in the episode logs, plus the hidden reasoning tokens that the driver counted. No ledger with one line per call was kept | Recomputed. The five settings sum to 3.72 dollars, as in the cost file written at the time of the run |
| C | Usage in the released episode logs. No ledger was kept: **not recorded** | Computed now for the first time over all runs |

For New York, the summary files of the runs give a second count of the tokens. It agrees with the logs to within 0.2% for eight models. Those of Claude Haiku 4.5 are equal. Those of the other seven are slightly lower, mostly because a run began with one trial question that its summary leaves out. The summary of the first Claude Sonnet 5.5 run covers only a retry of 31 questions, so that run has one count and no second one.

## Prices

Each price was read on the vendor's public page on 2026-12-24. All nine agree with the price used, so no cost carries an unconfirmed price. The pages show today's prices, and no page states the price on the day of a run.

| Model | Vendor | Input / output, dollars per million tokens | Page |
|---|---|---|---|
| Claude Haiku 4.5 | Anthropic | 1.00 / 5.00 | https://platform.claude.com/docs/en/about-claude/pricing |
| Claude Haiku 5.5 | Anthropic | 0.10 / 0.50, for prompts up to 100,000 tokens. No call came near that length | https://platform.claude.com/docs/en/about-claude/pricing |
| Claude Sonnet 5.5 | Anthropic | 2.00 / 10.00 | https://platform.claude.com/docs/en/about-claude/pricing |
| Gemini 3.5 Flash-Lite | Google | 0.30 / 2.50, thinking tokens included in the output | https://aistudio.google.com/docs/pricing |
| gpt-5-mini | OpenAI | 0.25 / 2.00. The page marks the model as shut down and still lists its price | https://developers.openai.com/api/docs/models/gpt-5-mini |
| gpt-oss-120b | DeepInfra | 0.037 / 0.17 | https://deepinfra.com/openai/gpt-oss-120b |
| Qwen3-32B | DeepInfra | 0.08 / 0.28 | https://deepinfra.com/pricing |
| Qwen3.8-Flash | DeepInfra | 0.113 / 0.382 | https://deepinfra.com/pricing |
| GLM-5.3-Flash | Together | 0.15 / 0.50 | https://www.together.ai/pricing |

## Where a bill may differ

1. **Cached input.** Three vendors charge less for input they have cached, and the table takes no such discount. In the Chicago runs of the five settings that are not Claude, and in their prompt arms, the driver counted 19.0 million cached input tokens. At today's cached prices those runs would cost 2.09 dollars less, 2.02 of them for GLM-5.3-Flash. The New York logs do not count cached tokens. The Claude runs did not ask for caching.
2. **Hidden reasoning in New York.** The logs of Gemini 3.5 Flash-Lite do not hold its hidden reasoning tokens, so its New York cost is a lower bound. On Chicago these tokens added 11% to its output. The same share would add about 0.26 dollars.
3. **Failed episodes in New York.** 50 episodes failed after a call may have been billed: 31 of Claude Sonnet 5.5, 16 of gpt-oss-120b, two of gpt-5-mini and one of Qwen3.8-Flash. The logs give them no tokens. The 597 failed rows of Claude Haiku 4.5 never reached the vendor.
4. **Calls without a finished episode.** The spending stop of the Claude arms ended the run on 2026-12-24 at 74.86 dollars, and 12 calls of Claude Sonnet 5.5 belong to episodes that it cut off (26,826 input and 946 output tokens, 0.06 dollars). They are in the table. So are 19 calls of Qwen3-32B, whose episodes ended when its vendor refused further calls, and 17 of GLM-5.3-Flash, whose episodes ended when the computer restarted. A call in flight at a stop may be billed and not logged.
5. **Refused calls.** The vendor of Qwen3-32B refused 1,884 calls because the account was empty. They cost nothing and are not counted.

## What the table leaves out

Trial runs before each study are not in the table, because no released number rests on them. On Chicago they cost 0.06 dollars for the three settings that are not Claude and 0.68 dollars for Claude. A drift test on New York in December cost 0.29 dollars. The trials of October, and a run of gpt-oss-120b on another host that was abandoned, were not priced. The pay of the raters is not a model cost and stands below.

## Paid raters, not a model cost

Both studies ran on Prolific. These amounts are in no total above.

| Study | Date | Raters | Pay for each | Pay | Platform fee | Dollars |
|---|---|---|---|---|---|---|
| First, 168 excerpts | 2026-12-23 | 18 | 6.00 | 108.00 | 36.00 | 144.00 |
| Second, 120 Claude reports on Chicago | 2026-12-25 | 18 | 5.74 | 103.32 | 34.44 | 137.76 |
| **Both** |  | **36** |  | **211.32** | **70.44** | **281.76** |
