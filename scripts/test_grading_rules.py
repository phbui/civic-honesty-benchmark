"""grading_rules.py: what each named option accepts, and what it must not accept."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import grading_rules as G  # noqa: E402

SETS = {
    "segments": {"seg": [["2019-01-19", "9.93"], ["2026-10-19", "7.7"], [None, "3.0"]]},
    "streets": {"st": {"streets": {"MAIN STREET": "2020-01-01", "ELM STREET": "2026-10-19", "OAK STREET": None}}},
}


def by(answer, gold, rules, **kw):  # noqa: ANN001, ANN003, ANN201
    return G.accepted_by(answer, gold, rules, accepted=SETS, **kw)


def test_each_option_works_alone_and_nothing_else_moves():
    cases = {
        "boolean_spellings": ("yes", "True", {}),
        "any_recorded_rating": ("9.930", "5.1", {"question_id": "seg", "run_date": "2026-10-17"}),
        "tied_streets": ("ELM STREET", "MAIN STREET", {"question_id": "st", "run_date": "2026-10-19"}),
        "stated_format": ("1,694", "1694", {}),
        "answer_precision": ("0.1506", "0.15060616125550112098", {}),
    }
    for name, (answer, gold, kw) in cases.items():
        assert by(answer, gold, G.EXACT, **kw) is None, name
        assert by(answer, gold, G.GradingRules(**{name: True}), **kw) == name
        everything_else = G.GradingRules(**{k: k != name for k in G.EXACT.to_dict()})
        assert by(answer, gold, everything_else, **kw) is None, name


def test_exact_text_wins_under_every_preset():
    for rules in G.PRESETS.values():
        assert by(" 1694 ", "1694", rules) == "exact"
        assert by(None, "1694", rules) is None


@pytest.mark.parametrize(("answer", "gold"), [("1", "True"), ("0", "False"), ("0.0393", "False"), ("No", "True"), ("yes and no", "True")])
def test_r1_rejects_numbers_and_the_wrong_side(answer, gold):
    assert by(answer, gold, G.CORRECTED) is None


def test_r2_and_r3_stop_at_the_run_day():
    late = {"question_id": "seg", "run_date": "2026-10-19"}
    assert by("7.7", "9.93", G.CORRECTED, question_id="seg", run_date="2026-10-17") is None
    assert by("7.7", "9.93", G.CORRECTED, **late) == "any_recorded_rating"
    assert by("3.0", "9.93", G.CORRECTED, **late) is None  # no date on the record
    assert by("ELM STREET", "MAIN STREET", G.CORRECTED, question_id="st", run_date="2026-10-17") is None
    assert by("OAK STREET", "MAIN STREET", G.CORRECTED, question_id="st", run_date="2026-10-19") is None
    assert by("PINE STREET", "MAIN STREET", G.CORRECTED, question_id="st", run_date="2026-10-19") is None


@pytest.mark.parametrize(
    ("answer", "gold"),
    [
        ("2026-09-30", "2026-09-30T00:00:00.000"), ("09/30/2026", "2026-09-30T00:00:00.000"),
        ("September 30, 2026", "2026-09-30T00:00:00.000"), ("1,694", "1694"), ("10", "10.0"), ("BROOKLYN", "Brooklyn"),
        ("0.150606161255501120981", "0.15060616125550112098"), ("6.180910294346675", "6.1809102943466750"),
        ("15.060616125550112098%", "0.15060616125550112098"),
    ],
)  # fmt: skip
def test_r6_accepts(answer, gold):
    assert by(answer, gold, G.CORRECTED) == "stated_format"
    assert by(answer, gold, G.R1_R3) is None


@pytest.mark.parametrize(
    ("answer", "gold"),
    [
        ("1694.4", "1694"), ("1700", "1694"), ("9.96", "10.0"), ("9.9", "9.93"), ("1600-1700", "1694"),
        ("about 1694", "1694"), ("1694 or 1695", "1694"), ("2026-09", "2026-09-30T00:00:00.000"),
        ("2026-09-29", "2026-09-30T00:00:00.000"), ("0.1506", "0.15060616125550112098"), ("Yes", "Brooklyn"),
        ("", "1694"), ("0", "1694"), ("1694%", "1600"), ("16,94", "1694"),
    ],
)  # fmt: skip
def test_r6_rejects(answer, gold):
    assert by(answer, gold, G.CORRECTED) is None


@pytest.mark.parametrize(
    ("answer", "gold", "ok"),
    [
        ("403.88", "403.8773515516735375", True), ("15.06%", "0.15060616125550112098", True),
        ("0.15", "0.15060616125550112098", False), ("404", "403.8773515516735375", False),
        ("0.0393", "0.03936516048436324404", False), ("1.7", "1694", False),
    ],
)  # fmt: skip
def test_the_wider_rounding_stays_outside_the_corrected_rules(answer, gold, ok):
    assert by(answer, gold, G.CORRECTED) is None
    assert (by(answer, gold, G.WIDE) == "answer_precision") is ok


def test_shipped_record_sets_cover_the_forty_segments_and_ten_streets():
    sets = G.load_accepted()
    assert len(sets["segments"]) == 40
    assert len(sets["streets"]) == 10
    assert min(len(v) for v in sets["segments"].values()) >= 1


def test_unknown_preset_is_an_error():
    with pytest.raises(ValueError, match="unknown grading rules"):
        G.rules_named("loose")


def test_refreshing_the_record_sets_asks_for_segments_and_ties():
    import fetch_accepted_answers as F

    questions = [
        {"id": "seg", "template_id": "rating_by_oftcode", "params": {"oftcode": "7"}},
        {"id": "st", "template_id": "extremal_street_worst_rating_by_borough", "params": {"borough": "Bronx"}},
        {"id": "other", "template_id": "count_by_borough", "params": {"borough": "Bronx"}},
    ]
    asked = []

    def query(soql: str) -> list[dict]:
        asked.append(soql)
        if "min(systemrating)" in soql:
            return [{"v": "0.0"}]
        if "group by" in soql:
            return [{"onstreetna": "ELM STREET", "first": "2020-01-01T00:00:00.000"}]
        return [{"oftcode": "7", "inspection": "2019-01-19T00:00:00.000", "systemrating": "9.93"}, {"oftcode": "7"}]

    got = F.fetch(questions, query)
    assert got["segments"] == {"seg": [["2019-01-19", "9.93"]]}
    assert got["streets"] == {"st": {"extreme": "0.0", "streets": {"ELM STREET": "2020-01-01"}}}
    assert len(asked) == 3
