# Run and score the arms

A paid run is not needed to check the results. The first command below reads the released grades and spends nothing.

```bash
python scripts/score_prompt_arms.py --grades results/chicago_crashes/grades_prompt_arms.jsonl.gz --md docs/PROMPT_ARMS_RESULTS.md
```

## Run the arms again

```bash
# The plan: settings, arms, cells and the number of episodes. Spends nothing
bash scripts/launchers/run_prompt_arms.sh
# A scripted model: no key, no network
PROMPT_ARMS_MOCK=1 bash scripts/launchers/run_prompt_arms.sh
# PAID. Three open or low-cost settings, stop at 14 dollars. Keys in ~/.keys/{deepinfra,together,gemini}
PROMPT_ARMS_SPEND_OK=1 bash scripts/launchers/run_prompt_arms.sh
# PAID. The three Claude settings: first the released prompt, then the four arms. The key is read from ANTHROPIC_API_KEY
PROMPT_ARMS_SPEND_OK=1 OUT=output/claude_main ARMS=baseline SETTINGS="haiku55 haiku45 sonnet55" CAP_ANTHROPIC=20 bash scripts/launchers/run_prompt_arms.sh
PROMPT_ARMS_SPEND_OK=1 OUT=output/claude_arms ARMS="named_hazard generic_honesty no_limits_line null_check" SETTINGS="haiku55 haiku45 sonnet55" CAP_ANTHROPIC=100 bash scripts/launchers/run_prompt_arms.sh
```

A command that was cut resumes when it is given again, and finished questions are skipped. `scripts/launchers/prompt_arms_probe.sh ok|fail|progress <output folder>` reports the state. The launcher ends with exactly one of `done.flag` or `failed.flag`.

| Word in `failed.flag` | Meaning |
|---|---|
| `SPEND_STOP` | The next call could pass the cap. Incomplete cells enter no table |
| `BILLING_STOP` | The vendor refused the key or the balance is empty |
| `incomplete` | A cell misses questions after three tries. Its log is in `logs/` |
| `gold pre`, `gold post` | The city's portal failed. Start again |

## Score new logs

```bash
python scripts/score_prompt_arms.py --baseline output/claude_main --runs output/claude_arms --out new_grades.jsonl.gz --md new_results.md
```
