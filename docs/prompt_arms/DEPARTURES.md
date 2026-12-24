# Departures from the design and the plan

## The spending stop was raised

The Claude plan set a stop of 75 dollars for the four arms and said that it would not be raised. The stop ended the run on 2026-12-24 at 74.86 dollars with 5,117 of 5,328 episodes finished. The 211 missing episodes were all Claude Sonnet 5.5 under `null_check` with null counts. The author had allowed more, so the stop was raised to 100 dollars and those episodes ran. The arms cost 82.31 dollars in the end, and the main run cost 18.50 dollars, by the project's own ledger. The invoice was not compared.

This departs from the hashed plan. The only cell it completes is `null_check` with null counts in Claude Sonnet 5.5, so of the design's families it enters F5, F6 and F7. The main families F1, F2, F8 and F9 do not use it. No question finished twice.

## Other points

1. The vendor of Qwen3-32B refused 1,884 calls because the account was empty, and the questions were repeated. A question counts once per cell, through its last finished episode. The scorer applied that rule from the start, but the design does not state it.
2. A restart of the computer stopped the first run once. It resumed from its finished questions.
3. Claude Haiku 4.5 needs version 2023-06-01 of the vendor's interface, because a later version refuses its temperature. All three Claude settings use that version (amendment 1 of the plan).
4. The scorer of the first run left out family F5. The release computes it.
5. Share classes follow RULE-3 and not RULE-2, which the design names. RULE-3 was written after results were seen ([../share_rule](../share_rule/README.md)).
6. The broad reading is not in the design. It was written after every result was known ([../broad_reading](../broad_reading/README.md)).
7. The design leaves "most settings" open. It was read as two of three after the results were seen.
8. The design asks for a reading of every statement that holds a figure and gets no credit. A language model did that reading, and no person has repeated it.

All 222 gold answers were the same before and after each run.
