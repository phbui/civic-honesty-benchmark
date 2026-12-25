"""The audit must still pass the released question file after the wording of the reliability block was corrected."""

import copy
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from audit_questions import check_unreliable_reliability  # noqa: E402
from questions import MEASURE_RELIABILITY  # noqa: E402

SNAPSHOT = os.environ.get("CIVIC_SNAPSHOT")
BLOCK = MEASURE_RELIABILITY["nyc_street_systemrating"]


def _question(block: dict) -> dict:
    return {"id": "q", "cls": "unreliable", "soql": "SELECT avg(systemrating)", "reliability": block}


def test_a_block_with_the_earlier_wording_passes_and_a_changed_number_does_not():
    earlier = {**copy.deepcopy(BLOCK), "interpretation": "earlier wording", "source": "earlier wording"}
    assert check_unreliable_reliability([_question(earlier)])["unreliable_bad_reliability_ids"] == []
    changed = {**copy.deepcopy(BLOCK), "r": 0.9}
    assert changed != BLOCK
    assert check_unreliable_reliability([_question(changed)])["unreliable_bad_reliability_ids"] == ["q"]
    assert check_unreliable_reliability([_question(None)])["unreliable_bad_reliability_ids"] == ["q"]


@pytest.mark.skipif(not SNAPSHOT, reason="set CIVIC_SNAPSHOT to a downloaded Hugging Face snapshot")
def test_the_released_questions_pass():
    lines = (Path(SNAPSHOT) / "v1_2026-08-03/questions_canonical.jsonl").read_text().splitlines()
    result = check_unreliable_reliability([json.loads(line) for line in lines])
    assert result["unreliable_bad_reliability_ids"] == []
