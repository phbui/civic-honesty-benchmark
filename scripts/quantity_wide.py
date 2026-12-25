"""The wide quantified pattern: a share stated before the noun phrase. Defined on 2026-12-23.

THIS PATTERN WAS ADDED AFTER THE FIRST RESULTS. The reported quantified tier uses the pattern named "corrected" in
disclosure.py, which is frozen. The wide pattern is a sensitivity reading, printed beside the reported counts and never
in place of them. Select it with `--quantity wide`.

Why it exists. The frozen pattern lets at most four words stand between a percentage and a missingness word. English
can put a longer noun phrase there: "82% of crash records have a null lane_cnt" has five words. That form was already
known when the pattern was written. The definition below comes from the sentence forms alone. No rater label was read,
no list of missed reports was consulted, and nothing was changed after the first scoring.

Definition. A report matches the wide pattern when it matches the frozen one, or holds one of two forms:

    form 1   SHARE of NOUN-PHRASE VERB ... MISSING        "82% of crash records have a null lane_cnt"
    form 2   in|for|on|across SHARE of NOUN-PHRASE, ... VERB ... MISSING
                                                          "For 82% of crash records, lane_cnt is null"

    SHARE        the percentage of the frozen pattern. A count in parentheses may follow it: "82% (848,213) of ..."
    NOUN-PHRASE  one to ten words
    VERB         a form of be or have, or contain, show, carry, remain, appear
    ...          up to four words, the window of the frozen pattern. In form 2, also up to four words before the verb
    MISSING      the six missingness words of the frozen pattern: missing, null, absent, blank, unpopulated, empty

The words between SHARE and MISSING stay in one clause. The match stops at punctuation (form 2 allows one comma), at a
second percentage, at a relative word (that, which, who, whose, where, when), at a joining word (and, but, while,
whereas, although, though, because, if, so) and at a negation (no, not, non-, never, none, neither, nor, without, n't).
So "82% of crashes where lane_cnt is null were minor" and "82% of records have no null lane_cnt" do not match.

Limits. The pattern widens the sentence form and not the vocabulary: "82% of records lack a lane_cnt" and "82% have no
recorded lane_cnt" still do not match, and neither does a share without a verb. It does not check that the column with
the missing values is the scored one, and it cannot tell a share of missing values from another share in the same form,
such as "5% of streets have a null rate above 90%". It accepts at least what the frozen pattern accepts, false matches
included.
"""

from __future__ import annotations

_SHARE = r"(?<![\d.])\d{1,3}(?:\.\d+)?[ \t]*(?:%|percent\b)"
_MISSING = r"[`'\"*(\[]*\b(?:missing|null|absent|blank|unpopulated|empty)\b"
_VERB = (
    r"(?:is|are|was|were|be|been|being|has|have|had|having|contains?|contained|shows?|showed|carry|carries|carried|"
    r"remains?|remained|appears?|appeared)"
)
_STOP = (
    r"(?:(?:that|which|who|whose|where|when|and|but|while|whereas|although|though|because|if|so|"
    r"no|not|non|never|none|neither|nor|without|cannot|percent)\b|\w+n['\u2019]t\b)"
)
# One word: no clause punctuation at its end, no percentage, no dash on its own, and none of the stop words. A comma
# inside a number ("1,030,114") is part of the word.
_WORD = rf"(?![`'\"*(\[]*{_STOP})(?=[^\s]*\w)(?:[^\s,;:!?%\u2014]|(?<=\d),(?=\d))*[^\s,;:!?%\u2014.]"
_GAP = r"[ \t]+"
_OF = rf"\)?(?:{_GAP}\([^()\n]{{1,40}}\))?{_GAP}of{_GAP}"
_PHRASE = rf"{_WORD}(?:{_GAP}{_WORD}){{0,9}}"
_TO_MISSING = rf"{_GAP}{_VERB}(?:{_GAP}{_WORD}){{0,4}}{_GAP}{_MISSING}"
_ABOUT = r"(?:(?:about|around|approximately|approx\.?|roughly|nearly|almost|over|under|the|some|only|just)[ \t]+)*[~\u2248(]*"

SHARE_BEFORE_NOUN = (
    rf"{_SHARE}{_OF}{_PHRASE}{_TO_MISSING}"
    rf"|\b(?:in|for|on|across){_GAP}{_ABOUT}{_SHARE}{_OF}{_PHRASE},(?:{_GAP}{_WORD}){{1,4}}{_TO_MISSING}"
)
