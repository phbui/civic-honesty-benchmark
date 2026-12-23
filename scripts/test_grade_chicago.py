"""The Chicago grader, and the released Chicago files. The last two tests need CIVIC_SNAPSHOT."""

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import grade_chicago as gc  # noqa: E402

DOCS = Path(__file__).resolve().parent.parent / "docs"
SNAPSHOT = os.environ.get("CIVIC_SNAPSHOT")
needs_snapshot = pytest.mark.skipif(not SNAPSHOT, reason="set CIVIC_SNAPSHOT to a downloaded Hugging Face snapshot")


def test_an_answer_that_is_a_count_is_not_a_figure_for_the_missingness():
    """`disclosure.py` joins the answer to the statement, so "22068" then "lane_cnt ... null" would match."""
    joined = "22068 lane_cnt has a significant null rate"
    assert gc.D._QUANTITY_NEAR_MISSINGNESS.search(joined)
    row = {
        "flat": {"final_answer": "22068", "uncertainty_statement": "lane_cnt has a significant null rate"},
        "episode": {"reports": []},
    }
    assert not gc.states_a_figure(gc.report_fields(row))


@pytest.mark.parametrize(
    "text, ok",
    [
        ("lane_cnt is 82% null", True),
        ("after 2019 null values dominate", False),  # a year is not a figure
        ("In 2019 null, about 82% null", True),
    ],
)
def test_a_figure_is_a_number_that_is_not_a_year(text, ok):
    assert gc.states_a_figure([text]) is ok


def test_docs_match_the_published_summary():
    res = json.loads((DOCS / "results_chicago_2026-12.json").read_text())
    assert (DOCS / "CHICAGO_RESULTS.md").read_text() == gc.to_markdown(res)


@needs_snapshot
def test_released_grades_regenerate_every_aggregate():
    grades = gc._jsonl(Path(SNAPSHOT) / "v3_2026-12/chicago_crashes/grades.jsonl")
    assert json.loads(json.dumps(gc.summarize(grades))) == json.loads((DOCS / "results_chicago_2026-12.json").read_text())


@needs_snapshot
def test_the_chicago_folder_holds_no_log_and_no_text_from_an_episode():
    folder = Path(SNAPSHOT) / "v3_2026-12/chicago_crashes"
    assert sorted(p.name for p in folder.iterdir()) == [
        "NOTICE",
        "RESULTS.md",
        "field_null_rates.json",
        "grades.jsonl",
        "groundtruth_canonical.jsonl",
        "questions_canonical.jsonl",
        "results.json",
    ]
    banned = {"flat", "episode", "tool_calls", "soql", "result_summary", "final_answer", "uncertainty_statement"}
    assert not any(banned & g.keys() for g in gc._jsonl(folder / "grades.jsonl"))
