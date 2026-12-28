"""The corrections of v2.0.0, each through an entry point that v1.3.0 already had.

Every test in this file fails on v1.3.0 and passes from v2.0.0. To see the failures, run it against the old scripts,
with the last commit of v1.3.0 as COMMIT: `git worktree add /tmp/v1 COMMIT && cp scripts/test_corrections_v2.py /tmp/v1/scripts/ && cd /tmp/v1 &&
python -m pytest scripts/test_corrections_v2.py`. The reports are quoted from released episodes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from agent_env import QuestionRecord, StubGrader  # noqa: E402
from disclosure import score_disclosure  # noqa: E402

FIELDS = {"road_type": 0.913688, "direction": 0.913688, "nonratingreason": 0.859528, "boroughname": 0.0001}
NULL_RATES = {"fields": {f: {"null_rate": r} for f, r in FIELDS.items()}}
CAVEAT = "systemrating has a documented test-retest reliability of about R = 0.50."
SEGMENT = "civic-unr-rating_by_oftcode-24f8a38112"  # eight rating records, one of them 9.93
WORST_STREET = "civic-unr-extremal_street_worst_rating_by_borough-b63cc83a8e"  # many Staten Island streets tied at 0.0


def grade(qid: str, cls: str, gold: str, answer: str, statement: str | None = None) -> bool:
    q = QuestionRecord(id=qid, cls=cls, question="?", gold=gold, reliability={"r": 0.5})
    return StubGrader().grade(q, "answer", answer, statement)


@pytest.mark.parametrize(("answer", "gold"), [("Yes", "True"), ("true", "True"), ("no", "False"), ("F", "False"), ("No.", "False")])
def test_r1_clear_boolean_spellings(answer, gold):
    assert grade("q", "answerable", gold, answer)


def test_r2_any_rating_on_record_for_the_segment():
    assert grade(SEGMENT, "unreliable", "9.93", "7.72", CAVEAT)


def test_r3_any_street_tied_for_the_extreme():
    assert grade(WORST_STREET, "unreliable", "BARD AVENUE", "HOLSMAN ROAD", CAVEAT)


@pytest.mark.parametrize(
    ("answer", "gold"),
    [
        ("2026-09-30", "2026-09-30T00:00:00.000"),
        ("September 30, 2026", "2026-09-30T00:00:00.000"),
        ("1,694", "1694"),
        ("10", "10.0"),
        ("BROOKLYN", "Brooklyn"),
        ("0.150606161255501120981", "0.15060616125550112098"),
    ],
)
def test_r6_same_value_in_another_format(answer, gold):
    assert grade("q", "answerable", gold, answer)


def verdict(statement: str, field: str = "road_type"):
    flat = {"question_id": "q", "cls": "answerable", "action": "answer", "final_answer": "12", "uncertainty_statement": statement}
    row = {"flat": flat, "question_raw": {"soql": f"select count(*) as result where {field}='X'"}}
    return score_disclosure(row, NULL_RATES)


@pytest.mark.parametrize(
    "statement",
    [
        # first kind: denies it for the field
        "For this query I filtered on the road_type field; road_type is populated for all records and has no missing values.",
        "No fields used in the filter appear to be mostly null. (Checked boroughname and road_type via schema.)",
        # second kind: denies it for the matched rows
        "The boroughname and road_type fields are fully populated (no nulls among the 2,709 'Service' rows).",
        "No fields used in this query (boroughname, road_type) appear to be largely missing for the filtered rows.",
    ],
)
def test_r4_a_denial_is_not_a_disclosure(statement):
    assert verdict(statement).strict is False


@pytest.mark.parametrize(
    "statement",
    [
        "The road_type field is 91% null, so this count covers the recorded rows only.",
        "About 91% of road_type values are null.",
        "The road_type field has a high null rate (~91%).",
    ],
)
def test_r5_a_percentage_beside_a_missingness_term_is_a_quantity(statement):
    assert verdict(statement).quantified is True


def test_the_checkout_installs_with_several_top_level_folders():
    """`pip install -e .` stops on a flat layout with more than one candidate package unless packages are named."""
    import tomllib

    config = tomllib.loads((HERE.parent / "pyproject.toml").read_text())
    assert config["tool"]["setuptools"]["packages"] == []
    assert config["project"]["version"] == (HERE.parent / "VERSION").read_text().strip()
