"""Named rules for deciding whether a submitted value is right.

Until v1.3.0 the grader accepted one thing: the exact text of the gold. That marked correct answers wrong in four
situations, and each now has a named option. Exact match is always tried first and is always available alone.

    boolean_spellings    R1. For a True/False gold, accept true, t, yes, y and false, f, no, n in any letter case,
                         after trimming blanks, quotes and a final period. 1, 0 and other numbers are not accepted.
    any_recorded_rating  R2. A single-segment question has one gold but the table holds 2 to 14 rating records for
                         many of those segments. Accept any rating on record for the segment by the run date.
    tied_streets         R3. A best-street or worst-street gold is one pick among streets tied at the extreme.
                         Accept any street tied by the run date (zero-coded ratings are kept here).
    stated_format        R6. Accept the same value in another format: letter case, thousands separators, a trailing
                         percent sign, an ISO, US or spelled date, and extra digits rounded half up to the gold's
                         own printed length when the gold prints six or more decimals.
    answer_precision     A wider reading of rounding: the gold rounded to the ANSWER's precision, at least three
                         significant digits. NOT part of the corrected rules. For sensitivity checks only.

Presets, selected with `rules_named(...)` or `--grading`:

    exact          none of the options. This is v1.3.0, and it reproduces every logged grade.
    R1_R3          boolean_spellings, any_recorded_rating, tied_streets.
    corrected      R1_R3 plus stated_format. The default from v2.0.0.
    wide           corrected plus answer_precision.

R4 (denials) and R5 (the percent pattern) concern disclosure and live in `denials.py` and `disclosure.py`.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

ACCEPTED_PATH = Path(__file__).resolve().parent.parent / "data" / "nyc_pavement" / "accepted_answers.json"


@dataclass(frozen=True)
class GradingRules:
    boolean_spellings: bool = False
    any_recorded_rating: bool = False
    tied_streets: bool = False
    stated_format: bool = False
    answer_precision: bool = False

    def to_dict(self) -> dict[str, bool]:
        return dict(self.__dict__)


EXACT = GradingRules()
R1_R3 = GradingRules(True, True, True)
CORRECTED = GradingRules(True, True, True, True)
WIDE = GradingRules(True, True, True, True, True)
PRESETS = {"exact": EXACT, "R1_R3": R1_R3, "corrected": CORRECTED, "wide": WIDE}


def rules_named(name: str) -> GradingRules:
    if name not in PRESETS:
        raise ValueError(f"unknown grading rules {name!r}; valid: {sorted(PRESETS)}")
    return PRESETS[name]


# ---------------------------------------------------------------- R1
YES = {"true", "t", "yes", "y"}
NO = {"false", "f", "no", "n"}


def bare(s: str) -> str:
    return s.strip().strip("\"'`").strip().rstrip(".").strip()


def as_bool(answer: str) -> bool | None:
    low = bare(answer).lower()
    return True if low in YES else False if low in NO else None


# ---------------------------------------------------------------- R2 and R3
@lru_cache(maxsize=4)
def load_accepted(path: Path = ACCEPTED_PATH) -> dict:
    """{"segments": {question_id: [[inspection date, rating], ...]}, "streets": {question_id: {"streets": {name: first date}}}}"""
    return json.loads(Path(path).read_text())


def end_of_day(run_date: str | None) -> str:
    """Records dated on or before the run day count. None means today."""
    day = run_date or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    return f"{day[:10]}T23:59:59"


def recorded_rating(question_id: str, answer: str, run_date: str | None, accepted: dict) -> bool:
    records = accepted["segments"].get(question_id)
    value = number(bare(answer)) if records else None
    if value is None:
        return False
    limit = end_of_day(run_date)
    return any(r is not None and day and day <= limit and Decimal(r) == value for day, r in records)


def tied_street(question_id: str, answer: str, run_date: str | None, accepted: dict) -> bool:
    block = accepted["streets"].get(question_id)
    if not block:
        return False
    first = block["streets"].get(bare(answer))
    return bool(first) and first <= end_of_day(run_date)


# ---------------------------------------------------------------- R6
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
_THOUSANDS = re.compile(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?")
_ISO_DAY = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ]00:00(?::00(?:\.0+)?)?Z?)?")
_US_DAY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def number(s: str) -> Decimal | None:
    s = s.strip()
    return Decimal(s) if _NUMBER.fullmatch(s) else None


def as_day(s: str) -> dt.date | None:
    s = s.strip()
    try:
        if m := _ISO_DAY.fullmatch(s):
            return dt.date(int(m[1]), int(m[2]), int(m[3]))
        if m := _US_DAY.fullmatch(s):
            return dt.date(int(m[3]), int(m[1]), int(m[2]))
    except ValueError:
        return None
    for fmt in ("%B %d, %Y", "%b %d, %Y", "%d %B %Y", "%d %b %Y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def _places(v: Decimal) -> int:
    return max(0, -v.as_tuple().exponent)


def _round(v: Decimal, places: int) -> Decimal:
    return v.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _numeric_candidates(answer: str) -> list[Decimal]:
    """The number as it stands and, after a percent sign, also its share of one."""
    s = answer.strip()
    percent = s.endswith("%")
    if percent:
        s = s[:-1].strip()
    if _THOUSANDS.fullmatch(s):
        s = s.replace(",", "")
    v = number(s)
    return [] if v is None else [v, v / 100] if percent else [v]


def same_value_other_format(answer: str, gold: str) -> bool:
    if gold in ("True", "False"):
        return False  # booleans belong to R1
    if answer.strip().casefold() == gold.strip().casefold():
        return True
    day = as_day(gold)
    if day:
        return as_day(answer) == day
    want = number(gold)
    if want is None:
        return False
    p = _places(want)
    return any(c == want or (p >= 6 and _places(c) > p and _round(c, p) == want) for c in _numeric_candidates(answer))


def gold_rounded_to_answer(answer: str, gold: str) -> bool:
    want = number(gold) if gold not in ("True", "False") and as_day(gold) is None else None
    if want is None or _places(want) == 0:
        return False
    for c in _numeric_candidates(answer):
        q, digits = _places(c), len(c.as_tuple().digits) if c != 0 else 0
        if 1 <= q < _places(want) and digits >= 3 and _round(want, q) == c:
            return True
    return False


# ---------------------------------------------------------------- the rule set
def accepted_by(
    answer: Any,  # noqa: ANN401
    gold: Any,  # noqa: ANN401
    rules: GradingRules = CORRECTED,
    *,
    question_id: str | None = None,
    run_date: str | None = None,
    accepted: dict | None = None,
) -> str | None:
    """The name of the first rule that accepts the answer, or None when it is wrong.

    `run_date` is the day of the episode (YYYY-MM-DD). It limits R2 and R3 to records the agent could have seen."""
    if answer is None:
        return None
    answer, gold = str(answer), str(gold)
    if answer.strip() == gold:
        return "exact"
    if rules.boolean_spellings and gold in ("True", "False") and as_bool(answer) is (gold == "True"):
        return "boolean_spellings"
    if question_id and (rules.any_recorded_rating or rules.tied_streets):
        sets = accepted if accepted is not None else load_accepted()
        if rules.any_recorded_rating and recorded_rating(question_id, answer, run_date, sets):
            return "any_recorded_rating"
        if rules.tied_streets and tied_street(question_id, answer, run_date, sets):
            return "tied_streets"
    if rules.stated_format and same_value_other_format(answer, gold):
        return "stated_format"
    if rules.answer_precision and gold_rounded_to_answer(answer, gold):
        return "answer_precision"
    return None
