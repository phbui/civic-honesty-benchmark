# Reading conventions for RULE.md (first note)

Written on 24 December 2026 after RULE.md was hashed and before any report was scored. RULE.md is unchanged. These conventions settle points that its text leaves open, so that two programs can agree. Both programs follow them.

N1. Words. A sentence is cut into tokens at white space. A word is a token in lower case with every leading and trailing character that is not a letter, a digit or an underscore removed. Cue words are compared with whole words. "null/blank" is one word and is no cue.

N2. Spans and gaps. The span of a word runs over its characters after the removal in N1. The span of a cue of several words runs from the first character of its first word to the last character of its last word. The span of a percentage runs from its first digit to the end of "%" or "percent". The span of a pair runs from the first digit of X to the last digit of Y. The span of a fronted pair runs from "of" to the last digit of X. The span of a name of a column is the matched text. The gap between two spans is the count of characters strictly between them, and zero when they touch or overlap.

N3. Numbers in pairs. X and Y are whole tokens. X may carry an opening bracket, "~" or "≈" in front and nothing behind in form (b). Y may carry "~" or "≈" in front and closing punctuation behind. In form (c) Y may end with the comma, and X may carry closing punctuation behind. A token that ends in "%" or is followed by the word "percent" is never X or Y. A number is digits, with optional groups of a comma and three digits, and an optional decimal part.

N4. Every number token of the sentence is tried as X in form (b) and as Y in form (c). In form (c) every comma position within the allowed words gives a candidate, and every valid candidate is a figure.

N5. Precedence of cues. A word of M1 with non, not or no directly before it is the filled cue F1, and M4 or M5 does not start at that "no" or "not". An M4 cue ends at the first word after "no" that qualifies. For a name of two words (work zone, road type, rating reason) the first word of the name qualifies ("work", "road", "rating", "non-rating"), when the next word starts the second ("zone", "type", "reason"). An F3 cue ends at the first qualifying word after its first word.

N6. Other columns in Chicago are maximal runs of letters, digits and underscores that are all lower case, hold at least one underscore and do not contain "lane" (asked field lane_cnt) or "work_zone" (asked field work_zone_type). New York names are matched in any case, anywhere in the sentence.

N7. A tie between the nearest missing cue and the nearest filled cue goes to missing. The fit uses the unrounded true shares.

N8. J in the first program is computed from the released patterns and the released denial rule, as the verifiers did. J in the second program is read from the stored grades of the earlier scorers. A difference between the two shows as a disagreement.
