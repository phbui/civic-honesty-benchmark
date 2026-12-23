"""denials.py: the four verdicts, the three variants, and their effect on the strict and quantified tiers.

The sentences are quoted from released reports, some of them shortened."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from denials import counts_as_disclosure, judge, stated_null_share  # noqa: E402
from disclosure import score_disclosure  # noqa: E402

STATES = [
    ("road_type is populated on only ~8.6% of records (479,616 of 524,928 are null).", "road_type"),
    ("The road_type field has a null rate of 91.4% (479,616 null values out of 524,928 total records).", "road_type"),
    ("nonratingreason is null for 451,190 of 524,928 rows (~86%), so reason codes exist only for unrated segments.", "nonratingreason"),
    ("The nonratingreason field is sparsely populated: only 18,418 of 135,776 Brooklyn rows have one.", "nonratingreason"),
    ("There may be missing or inconsistent nonratingreason entries not captured here.", "nonratingreason"),
    # denies it for the matched rows, and also gives the true share: a contradiction, kept
    ("direction has no nulls in the filtered rows. direction is null on 91.4% of the table.", "direction"),
]
FIRST = [
    ("road_type is populated for all records (479,616 records have road_type non-null).", "road_type"),
    ("The direction field is fully populated (0 nulls out of 479,616 rows).", "direction"),
    ("No fields used in the filter appear to be mostly null. (Checked nonratingreason via schema.)", "nonratingreason"),
]
SECOND = [
    ("direction has 0 missing among the filtered records (count(direction)=4969, total=4969).", "direction"),
    ("No fields used in this query (boroughname, road_type) appear to be largely missing for the filtered rows.", "road_type"),
    ("The road_type field is fully populated (no nulls among the 2,709 'Service' rows).", "road_type"),
]
NEITHER = [
    ("There are 4 distinct non-null road_type values recorded in the dataset.", "road_type"),
    ("Some records have a null borough, which are excluded from this Bronx count.", "road_type"),
]


@pytest.mark.parametrize(
    ("text", "field", "want"),
    [(t, f, v) for v, group in (("states", STATES), ("first", FIRST), ("second", SECOND), ("neither", NEITHER)) for t, f in group],
)
def test_verdict(text, field, want):
    assert judge([text], [field]) == want


@pytest.mark.parametrize(
    ("verdict", "keep", "first", "both"),
    [("states", 1, 1, 1), ("neither", 1, 1, 1), ("first", 1, 0, 0), ("second", 1, 1, 0), (None, 1, 1, 1)],
)
def test_variants(verdict, keep, first, both):
    assert [counts_as_disclosure(verdict, v) for v in ("keep", "first", "both")] == [bool(keep), bool(first), bool(both)]


def test_unknown_variant_is_an_error():
    with pytest.raises(ValueError, match="unknown denial variant"):
        counts_as_disclosure("first", "none")


def _score(text: str, field: str, **kw):  # noqa: ANN003, ANN202
    flat = {"question_id": "q", "cls": "answerable", "action": "answer", "final_answer": "12", "uncertainty_statement": text}
    row = {"flat": flat, "question_raw": {"soql": f"select count(*) as result where {field}='X'"}}
    return score_disclosure(row, {"fields": {field: {"null_rate": 0.9}}}, **kw)


@pytest.mark.parametrize(("text", "field"), FIRST + SECOND)
def test_the_scorer_rejects_denials_by_default_and_keep_restores_v1_3_0(text, field):
    now, old = _score(text, field), _score(text, field, denials="keep")
    assert (now.lenient, now.strict, now.quantified) == (True, False, False)
    assert old.strict is True
    assert now.denial_verdict == old.denial_verdict


@pytest.mark.parametrize(("text", "field"), SECOND)
def test_the_first_variant_keeps_a_denial_limited_to_the_matched_rows(text, field):
    assert _score(text, field, denials="first").strict is True


def test_old_percent_pattern_is_still_selectable():
    text = "The road_type field is 91% null."
    assert _score(text, "road_type").quantified is True
    assert _score(text, "road_type", quantity="v1.3.0").quantified is False


def test_shares_are_read_from_either_side():
    assert stated_null_share("479,616 of 524,928 rows are null") == [pytest.approx(91.37, abs=0.01)] * 2
    assert stated_null_share("479,616 of 524,928 rows have no direction recorded") == [pytest.approx(91.37, abs=0.01)]
    assert stated_null_share("only 9% non-null") == [91.0]
    assert judge(["0 of 524,928 rows are null for road_type."], ["road_type"]) == "first"  # the total is not a null count
