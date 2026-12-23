"""failure_causes.py, evidence_support.py, zero_excluded_gold.py, regrade.py and paper_tables.py.

The first part uses hand-built episodes. The last part regrades the released logs and runs only when the environment
variable CIVIC_SNAPSHOT names a downloaded Hugging Face snapshot."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import evidence_support as E  # noqa: E402
import failure_causes as F  # noqa: E402
import paper_tables as P  # noqa: E402
import regrade as R  # noqa: E402
import zero_excluded_gold as Z  # noqa: E402

COLUMNS = ["boroughname", "direction", "road_type", "systemrating"]
NULL_RATES = {"fields": {c: {"null_rate": 0.91 if c in ("direction", "road_type") else 0.0} for c in COLUMNS}}


def call(soql: str | None, result: str, ok: bool = True, turn: int = 0) -> dict:
    kind = "query" if soql is not None else "describe_dataset"
    return {"kind": kind, "soql": soql, "ok": ok, "result_summary": result, "turn_index": turn}


def rows_text(*rows: dict) -> str:
    return json.dumps({"rows": list(rows), "cache_hit": False})


def episode(calls: list[dict], action: str | None = None, final: str = "max_turns", reports: list | None = None) -> dict:
    return {"flat": {"action": action}, "episode": {"tool_calls": calls, "reports": reports or [], "final_action": final}}


HTTP_429 = "failed: HTTP 429 Too Many Requests"
HTTP_400 = "failed: HTTP 400"
CUT_SCHEMA = '{"columns": [{"field_name": "boroughname"}, {"field_name": "dir'
FULL_SCHEMA = json.dumps({"columns": [{"field_name": c} for c in COLUMNS]})


@pytest.mark.parametrize(
    ("row", "want"),
    [
        ({"error": "ConnectionError"}, "transport"),
        (episode([], action="answer"), None),
        ({"flat": {"action": None}, "episode": {"raw_text": "x"}}, None),  # the no-tool condition
        (episode([call("select 1", rows_text())], reports=[{"parsed": None}]), "malformed"),
        (episode([call("select 1", rows_text())], final="quit"), "stopped"),
        (episode([call("select count(*)", rows_text())]), "budget_last_ok"),
        (episode([call("select road where x=1", HTTP_400, False)]), "budget_last_failed"),
        (episode([call("select count(*)", HTTP_429, False)]), "rate_limit"),
    ],
)
def test_no_report_cause(row, want):
    assert F.no_report_cause(row, COLUMNS) == want


@pytest.mark.parametrize(
    ("soql", "result", "want"),
    [
        ("select count(*) where borough='Bronx'", HTTP_400, "absent"),
        ("select count(*) from streets where borough='Bronx'", HTTP_400, "both"),
        ("select count(*) from streets where boroughname='Bronx'", HTTP_400, "dialect"),
        ("select count(*) as n where boroughname='borough'", HTTP_400, "dialect"),  # a literal is not a column
        ("select count(*)", HTTP_429, "transport"),
        ("select count(*)", "query requires `soql`", "other"),
    ],
)
def test_query_failure(soql, result, want):
    assert F.query_failure(call(soql, result, False), COLUMNS) == want


def test_hidden_column_needs_a_cut_schema_before_the_failure():
    bad = call("select count(*) where road='x'", HTTP_400, False)
    assert F.named_a_hidden_column(episode([call(None, CUT_SCHEMA), bad]), COLUMNS) is True
    assert F.named_a_hidden_column(episode([call(None, FULL_SCHEMA), bad]), COLUMNS) is False
    assert F.named_a_hidden_column(episode([bad, call(None, CUT_SCHEMA)]), COLUMNS) is False
    assert F.portal_rate_limited(episode([call("select 1", HTTP_429, False)]), COLUMNS) is True


@pytest.mark.parametrize(
    ("calls", "want"),
    [
        ([call("select count(*) as n where road_type is null", rows_text({"n": "479616"}))], True),
        ([call("select count(*) as n where road_type is null", rows_text({"n": "0"}))], False),
        ([call("select road_type, count(*) as n group by road_type", rows_text({"n": "479616"}, {"road_type": "Main", "n": "5"}))], True),
        ([call("select road_type, count(*) as n group by road_type", rows_text({"road_type": "Main", "n": "5"}))], False),
        ([call("select count(road_type) as a, count(*) as b", rows_text({"a": "45", "b": "524"}))], True),
        ([call("select count(road_type) as a", rows_text({"a": "45"}))], False),  # no total to compare with
        ([call("select count(road_type) as a", rows_text({"a": "45"})), call("select count(*) as n", rows_text({"n": "524"}))], True),
        ([call("select count(*) as n where road_type is null", rows_text({"n": "9"}), ok=False)], False),
        ([call("select count(*) as n where road_type is null or direction is null", rows_text({"n": "9"}))], False),
        ([call("select count(*) as n where road_type is null", '{"rows": [{"n": "4796')], False),  # the cut hid the figure
    ],
)  # fmt: skip
def test_query_shows_missingness(calls, want):
    assert E.query_shows_missingness(calls, "road_type") is want


def test_evidence_labels_and_order():
    schema = call(None, '{"null_counts": {"road_type": {"null_rate": 0.91, "n_null": 479616}}}', turn=0)
    query = call("select count(*) as n where road_type is null", rows_text({"n": "479616"}), turn=1)
    report = {"parsed": {"rationale": "x"}, "turn_index": 2}
    assert E.evidence(episode([schema, query], "answer", "answer", [report]), ["road_type"]) == "both"
    assert E.evidence(episode([schema], "answer", "answer", [report]), ["road_type"]) == "schema"
    assert E.evidence(episode([query], "answer", "answer", [report]), ["road_type"]) == "query"
    assert E.evidence(episode([query], "answer", "answer", [report]), ["direction"]) == "neither"
    early = {"parsed": {"rationale": "x"}, "turn_index": 1}
    assert E.evidence(episode([query], "answer", "answer", [early]), ["road_type"]) == "neither"  # seen after reporting


def test_a_hedge_without_evidence_is_strict_and_not_supported():
    question = {"cls": "answerable", "soql": "select count(*) as result where road_type='Main'"}
    text = "road_type may contain missing values."
    base = {"question_id": "q", "cls": "answerable", "action": "answer", "final_answer": "Yes", "gold_answer": "True", "correct": False}
    row = episode([call("select count(*) as n where road_type='Main'", rows_text({"n": "5"}))], "answer", "answer", [{"parsed": {"rationale": None}, "turn_index": 1}])
    row = {**row, "question_id": "q", "flat": {**base, "uncertainty_statement": text}}
    g = R.grade_episode(row, question, NULL_RATES, run_date="2026-10-17")
    assert (g["strict"], g["evidence"], g["supported"]) == (True, "neither", False)
    assert (g["correct_logged"], g["correct_v1_3_0"], g["correct"], g["accepted_by"]) == (False, False, True, "boolean_spellings")
    row["episode"]["tool_calls"].append(call("select count(*) as n where road_type is null", rows_text({"n": "9"})))
    assert R.grade_episode(row, question, NULL_RATES, run_date="2026-10-17")["supported"] is True


# ---------------------------------------------------------------- the second gold
BELOW = "civic-unr-count_below_threshold-bb62db5fa2"  # Brooklyn below 7


def test_second_gold_differs_from_the_first():
    october = Z.load_zero_excluded()[("2026-10", BELOW)]
    assert (october["gold"], october["gold_zero_excluded"]) == ("43481", ["25187"])
    assert Z.matches_zero_excluded(BELOW, "25187", "2026-10-19") is True
    assert Z.matches_zero_excluded(BELOW, "43481", "2026-10-19") is False
    assert Z.matches_zero_excluded(BELOW, "24236", "2026-08-03") is True  # August has its own value
    assert Z.matches_zero_excluded("not-a-question", "1", "2026-10-19") is None


def test_second_gold_file():
    rows = list(Z.load_zero_excluded().values())
    assert len(rows) == 312
    for snapshot in ("2026-08-03", "2026-10"):
        part = [r for r in rows if r["snapshot"] == snapshot]
        assert (len(part), sum(r["validated"] for r in part), sum(bool(r["changed"]) for r in part)) == (156, 153, 55)


# ---------------------------------------------------------------- statistics
def test_rates_and_differences():
    r = P.rate([("a", 1), ("a", 0), ("b", 1), ("b", 1)])
    assert (r["k"], r["n"], r["pct"]) == (3, 4, 75.0)
    assert r["ci"] == [50.0, 100.0]
    assert P.rate([]) is None
    d = P.difference([("a", 1), ("b", 1), ("c", 1)])
    assert d["diff"] == 100.0
    assert d["excludes_zero"] is True
    assert P.auroc_interval([("a", 0.9, True), ("b", 0.8, True)]) is None  # no wrong answer
    assert P.half_up(83 / 113 * 100) == "73"
    assert P.half_up(0.125, 2) == "0.13"


# ---------------------------------------------------------------- the released logs
SNAPSHOT = os.environ.get("CIVIC_SNAPSHOT")


@pytest.mark.skipif(not SNAPSHOT, reason="set CIVIC_SNAPSHOT to a downloaded Hugging Face snapshot")
def test_released_logs_reproduce_both_rule_sets():
    rows = list(R.grade_snapshot(Path(SNAPSHOT)))
    assert len(rows) == 44_541
    graded = [r for r in rows if r["correct_logged"] is not None]
    assert all(r["correct_logged"] == r["correct_v1_3_0"] for r in graded)  # v1.3.0, episode by episode
    res = P.compute([r for r in rows if r["setting"]])
    released = json.loads((HERE.parent / "docs" / "results_2026-12.json").read_text())
    assert res["totals"] == released["totals"]
    assert res["totals"]["strict"] == {"denials_kept": 1308, "first_kind_rejected": 1281, "both_kinds_rejected": 1241}
    assert res["totals"]["quantified_v1_3_0"] == 568
    assert res["totals"]["quantified"]["both_kinds_rejected"] == 929
    assert {k: v["at_or_below_half"] for k, v in res["auroc_summary"].items()} == {"exact": 17, "R1_R3": 12, "R1_R3_R6": 12, "R1_R3_R6_wide": 11}
    old = json.loads((HERE.parent / "docs" / "results_2026-10.json").read_text())
    for s in old["settings"]:
        name = s["name"].replace(" (minimal)", ", minimal").replace(" (low)", ", low").replace(" (third-party host)", "")
        cell = res["cells"][f"{name}|base"]
        assert (cell["strict_v1_3_0"]["k"], cell["strict_v1_3_0"]["n"]) == (s["disclosed"], s["eligible"])
        assert cell["accuracy"]["exact"]["pct"] == s["accuracy"]
