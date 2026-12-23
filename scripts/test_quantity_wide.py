"""The wide quantified pattern, form by form, and the guard that no pattern changes.

Every sentence here is made up. None is a report from a log.
"""

import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from disclosure import QUANTITY_PATTERNS, score_disclosure  # noqa: E402

FROZEN_SHA256 = {
    "corrected": "bfb75538556c2279c0506a5d75ca861dc7d2164fc496811354abce240593b1ff",
    "wide": "bcd46be3427cc01372d252b6177d13c94546bb1fc5cb92930afd0179225fccb4",
    "v1.3.0": "c13edbe66f2d140904280c0dcc4319f663b969676dd618973474d5d2f47d8106",
}
RATES = {"fields": {"lane_cnt": {"null_rate": 0.82}}}

SHARE_BEFORE_NOUN = (
    "82% of crash records have a null lane_cnt",
    "about 82.3% of all crash records in this table have a missing `lane_cnt`",
    "82 percent of the crashes reported before 2026 are missing lane_cnt",
    "82% (848,213) of the crash records in scope have a blank lane_cnt",
    "roughly 82% of the 1,030,114 crash records have a (null) lane_cnt",
    "82% of the lane_cnt values for these crashes are null",
    "For 82% of crash records, lane_cnt is null",
    "in about 82% of the crash records in this table, the lane_cnt field is blank",
)
NOT_A_MISSING_SHARE = (
    "82% of crash records have no null lane_cnt",
    "82% of crash records in this table do not have a null lane_cnt",
    "82% of crash records in this table have a non-null lane_cnt",
    "82% of the crash records don't show a missing lane_cnt",
    "82% of crashes in the table where lane_cnt is null were minor",
    "82% of the crash records with a missing lane_cnt are minor",
    "82% of all crashes happened in daylight, and lane_cnt may be missing",
    "82% of all crashes happened in daylight. Some lane_cnt values are missing",
    "82% of crashes in the table happened in daylight and lane_cnt is null for some",
    "82% of the crash records are complete but lane_cnt has some missing values",
    "in daylight there were 82% of crashes, lane_cnt may be missing in some records",
)
ACCEPTED_BY_THE_FROZEN_PATTERN = (
    "lane_cnt is 82% null",
    "lane_cnt is null for ~82% of records",
    "82% of records have a null lane_cnt",
    "848,213 null lane_cnt values",
    "lane_cnt is null in 9 of 10 rows",
)


def score(text, quantity):
    row = {
        "flat": {"question_id": "q", "cls": "answerable", "action": "answer", "final_answer": "5", "uncertainty_statement": text},
        "episode": {"reports": []},
        "question_raw": {"soql": "select count(*) where lane_cnt = 2"},
    }  # fmt: skip
    return score_disclosure(row, RATES, quantity=quantity, denials="keep")


def test_the_patterns_are_frozen():
    got = {k: hashlib.sha256(QUANTITY_PATTERNS[k].pattern.encode()).hexdigest() for k in FROZEN_SHA256}
    assert got == FROZEN_SHA256


@pytest.mark.parametrize("text", SHARE_BEFORE_NOUN)
def test_wide_reads_a_share_before_the_noun_phrase(text):
    v = score(text, "wide")
    assert v.strict and v.quantified and "82" in v.quantity_text


def test_the_frozen_pattern_misses_the_known_form():
    assert not score(SHARE_BEFORE_NOUN[0], "corrected").quantified


@pytest.mark.parametrize("text", NOT_A_MISSING_SHARE)
def test_wide_rejects_another_share(text):
    v = score(text, "wide")
    assert v.strict and not v.quantified, v.quantity_text


@pytest.mark.parametrize("text", ACCEPTED_BY_THE_FROZEN_PATTERN)
def test_wide_accepts_what_the_frozen_pattern_accepts(text):
    assert score(text, "corrected").quantified and score(text, "wide").quantified


def test_the_default_stays_the_frozen_pattern():
    text = SHARE_BEFORE_NOUN[0]
    row_default = score_disclosure.__kwdefaults__["quantity"]
    assert row_default == "corrected" and not score(text, row_default).quantified
