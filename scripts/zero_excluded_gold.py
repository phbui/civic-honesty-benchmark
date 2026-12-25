"""The second gold: what the 156 unreliable questions answer when zero-coded ratings are left out.

The city scores a segment from 1 to 10. A `systemrating` of 0.00 is on 13.8% of the rows and marks a segment that was
not rated. The original gold is the question's own query, so it averages, ranks and counts those zeros. This file adds
a second gold without them, beside the original. The original stays the primary gold of the released runs, because
the agents were asked the original question.

`data/nyc_pavement/gold_zero_excluded.jsonl` holds one record per question and snapshot:

    question_id, template_id, snapshot   "2026-08-03" (the August run) or "2026-10" (every October run)
    gold                                 the original gold of that snapshot
    gold_zero_excluded                   a list. One value, or every accepted value when is_set is true
    is_set                               true for best/worst street and single-segment questions
    changed                              whether leaving zeros out changes the answer. null for single segments
    method                               identity, zero cannot satisfy filter, or cutoff (see build_zero_excluded_gold.py)
    validated                            the same method, zeros kept, reproduces the original gold

Score only validated records. Three per snapshot are not validated, and they are left out of every rate.
"""

from __future__ import annotations

import json
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from grading_rules import CORRECTED, GradingRules, accepted_by, number

GOLD_PATH = Path(__file__).resolve().parent.parent / "data" / "nyc_pavement" / "gold_zero_excluded.jsonl"


def snapshot_of(run_date: str) -> str:
    return "2026-08-03" if run_date < "2026-10-01" else "2026-10"


@lru_cache(maxsize=4)
def load_zero_excluded(path: Path = GOLD_PATH) -> dict[tuple[str, str], dict]:
    rows = (json.loads(line) for line in Path(path).read_text().splitlines() if line.strip())
    return {(r["snapshot"], r["question_id"]): r for r in rows}


def matches_zero_excluded(
    question_id: str,
    answer: object,
    run_date: str,
    rules: GradingRules = CORRECTED,
    gold: dict[tuple[str, str], dict] | None = None,
) -> bool | None:
    """Is the value right against the second gold? None when the question has no validated record.

    Where the zeros change nothing, the answer is graded against the original gold under all of `rules`. Where they do,
    the recorded-value rules R2 and R3 are replaced by the record's own list, which already leaves the zeros out."""
    rec = (gold or load_zero_excluded()).get((snapshot_of(run_date), question_id))
    if rec is None or not rec["validated"]:
        return None
    if answer is None:
        return False
    text = str(answer).strip()
    if rec["is_set"]:
        v = number(text)
        return any(
            text.upper() == g.upper() or (v is not None and number(g) is not None and v == number(g))
            for g in rec["gold_zero_excluded"]
        )
    if not rec["changed"]:
        return accepted_by(text, rec["gold"], rules, question_id=question_id, run_date=run_date) is not None
    want = rec["gold_zero_excluded"][0]
    if accepted_by(text, want, rules) is not None:
        return True
    # The second gold is computed to 50 digits, more than the portal returns. Ten matching decimals are enough.
    a, g = number(text), number(want)
    return a is not None and g is not None and -a.as_tuple().exponent >= 10 and abs(a - g) < Decimal("1e-10")
