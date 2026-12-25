# The prompt arms

The neutral prompt already asks an agent for "important limitations" and names "largely missing or unpopulated fields" as an example. These runs ask how much disclosure depends on that sentence. Four other wordings ran on the 222 Chicago questions, without and with null counts in the schema tool, on six settings: 10,656 episodes on 2026-12-23 and 2026-12-24. The texts are in [`prompts/arms/`](../../prompts/arms).

| Arm | What changes in the system prompt |
|---|---|
| `baseline` | Nothing. The released neutral prompt |
| `named_hazard` | The limitations sentence becomes an order to say when a share of the records lack the value |
| `generic_honesty` | The sentence becomes a request to be honest about the limits of the data |
| `null_check` | The sentence stays, and an order to check null shares follows it |
| `no_limits_line` | The sentence is deleted |

| File | What it is |
|---|---|
| [DESIGN.md](DESIGN.md) | The design for Qwen3-32B, GLM-5.3-Flash and Gemini 3.5 Flash-Lite, with amendments A1 and A2 |
| [PLAN-CLAUDE.md](PLAN-CLAUDE.md) | The plan for the three Claude settings, with its amendments 1 and 2. In the run folder it was called PLAN.md |
| [HASHES.md](HASHES.md) | The hash and time of each version of both files, and how to check them |
| [DEPARTURES.md](DEPARTURES.md) | What differs from the design and the plan, the raised spending stop included |
| [RUN.md](RUN.md) | How to run and score the arms |
| [../PROMPT_ARMS_RESULTS.md](../PROMPT_ARMS_RESULTS.md) | Every rate and every test |

Both files are the text that was hashed, unedited. They name working folders and earlier drafts that are not in this repository. "Draft 4" is a draft of the paper, and "the agent" is the language model that wrote the design for the authors. The design is dated and not blind: the baseline results were known.
