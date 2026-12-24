# Amendment 2 to RULE.md (made after results were seen)

Written on 24 December 2026 after the first scoring run with RULE.md (hash 38aa9f26). RULE.md and NOTES-1.md stay as they were, and the outputs of the first run are kept in `rule1/`. This amendment is post hoc twice over: after the hand reading, and after the first results of the rule itself.

## Why

In the first run INV removed the printed credit of 72 reports. A reading of 22 of them, drawn at random, found no inverted statement among them. Most say "lane_cnt is sparsely populated (about 82% of records are null)". The figure stands nearer to "populated" than to "null", so section 2.4 reads it as a filled share, and section 3 then calls the report inverted. These are true disclosures. Section 3 as written is wrong for them.

## What changes

A2.1 Section 3.1 gains one condition. The sentence must hold no missing cue (M1 to M5). A statement that presents a mostly empty field as well covered says nothing of missing values in that sentence. "About 82.3% of records have lane_cnt values" is still INV. "lane_cnt is sparsely populated (about 82% of records are null)" is not.

A2.2 NOTES-1.md, N1, gains one clause. A token is also cut at each "/", so "null/unpopulated" gives the words null and unpopulated. A date or a ratio written with "/" is cut as well, and no rule here depends on either.

## What does not change

Section 2 is unchanged. The direction of a figure is still the direction of the nearest cue. So "sparsely populated (about 82% of records are null)" still earns no added credit by itself, and keeps its printed credit J where it has one. This is a known miss of the added credit, left as it is to keep the amendment small.

Numbers under RULE.md alone come from one program and are unconfirmed. Numbers under this amendment are the ones recomputed by the second program.
