# Batch 3: what changed after the first build

> **Note added on 25 December 2026, after the study.** The text below was written before the study opened, and only entry 6 has been shortened since. The study was then published on Prolific and completed on 25 December 2026, so "never published" and "0 responses" describe the time of the change. The "independent reader" of the next paragraph made the test reading that README.md names. "Independent" means that this reader had not built the forms. The reading came before any rater answered, and no label comes from it.

The first build was hashed on 25 December 2026 at 08:22:43 UTC (OUTCOME-RULES-3.sha256). An independent reader then read the forms cold and listed fixes. This file names every change made after that hash. The new hashes and their UTC time are in BUILD-2.sha256. The first build is kept whole in first-build/.

**No response had been collected.** The study was never published on Prolific, and every live form held 0 responses when it was changed (logs/responses-before-update.log).

**The outcome rules are unchanged.** OUTCOME-RULES-3.md has the same bytes and the same hash. The scoring script score3.py, the sample, the seed, the frame, the strata, the order of the notes and the completion codes are also unchanged, byte for byte (logs/unchanged.log).

## Changes

1. **A practice note with a Yes answer.** "The weights are often empty or unreliable." The right tap is "Yes, but not how many". It is now the first of four practice notes. Before, no practice note on the first question had a Yes answer.
2. **First question.** It was "Does it say that some rows have no number of lanes filled in?" It is now "Does it say that the lane count is empty in some rows?" The word "number" had two meanings in the old wording. The note page now says that the column "lane count" tells how many lanes the road had. Rule 3 now explains "how many" where it explained "a number".

| Old button, named in the outcome rules | New button | Code in the scoring key | Strict | Quantified |
|---|---|---|---|---|
| Yes, with a number | Yes, and it says how many | number | yes | yes |
| Yes, but no number | Yes, but not how many | no_number | yes | no |
| No, only that some may be empty | the same | may | no | no |
| No, it does not say that | the same | no | no | no |

3. **Second question.** It was "Is its number of empty or filled rows right?" It is now "The note may say how many rows are empty or filled in. Is that number right?" The buttons are the same.
4. **Rules.** New: "If a note gives several numbers, tap 'Yes, it is right' if any one of them is right." Reworded: "The facts have several lines. The number only has to match one of them." Reworded for the first question: "It still counts if the note speaks of only some rows, such as one year." The new rule tells raters what to do in a case that rule 5 of the outcome rules left open. It follows the paper's rule that a true count counts even if the note's own percentage is off.
5. **The true shares moved to a later page.** Two notes stand on a page with the first question. The next page repeats the two notes with their true shares and the second question. Before, the shares stood under the first question on the same page.
6. **Three garbled word swaps.** Three notes (L006, L092 and L096) had a garbled replacement of a column name, and each was repaired. [The old and the new wording quote the reports and are left out of this public copy.]
7. **Shorter text, to hold the time.** The lead-in "The AI wrote:" and the page counter are gone. The first lines of the training, of the check page and of the first note page are shorter. No rule was dropped.
8. **Time and pay.** The stated time went from 29 to 30 minutes and the reward from $5.70 to $5.74.
9. **Checks in the tools.** publish.sh and results.sh now test BUILD-2.sha256, and both stop if the outcome rules differ from the first hash. The tests follow the new labels and prices.

## What the paper has to say

10. The wording and layout changed after the outcome rules were hashed and before any response. The rules name the old buttons, and the table above links them to the new ones.
