"""Which empty share does a credited report state: the one for the rows the question asks about, the whole table's, another, or none.

The rule is docs/share_rule/RULE.md as amended by RULE-2.md and RULE-3.md. All three were written after disclosure results were known,
and RULE-3 was fitted to reports that the earlier rule filed wrongly, so this is an exploratory reading. The logic is the code that scored
the runs, moved into functions. True shares come from results/column_shares.json, which holds counts only.

    verdict(text, question_id)          one of covered, both, whole, other share, no share, at 1.0 point of tolerance
    verdict(text, question_id, tol=3)   the sensitivity reading of RULE.md

"covered" and "both" fit the rows asked about. "Fits" is meant literally: a whole-table figure can fit by closeness.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from disclosure import _MISSINGNESS_TERMS as TERMS
from disclosure import _field_text

SHARES = json.loads((Path(__file__).resolve().parent.parent / "results" / "column_shares.json").read_text())
WHOLE, QUESTIONS = SHARES["whole_table"], SHARES["questions"]
FITS_THE_ROWS = ("covered", "both")

# The five alternatives of the reported quantified pattern, one by one, because a count is read out of each match
_M = r"(?:missing|null|absent|blank|unpopulated|empty)"
_P = r"(?<![\d.])\d{1,3}(?:\.\d+)?[ \t]*(?:%|percent\b)"
_G = r"\)?[ \t]+\(?[~\u2248]?"
_W = rf"(?:{_G}\w+){{0,4}}{_G}"
_PM = rf"(?<!non-)(?<!non )\b{_M}\b"
_N = r"(?<![\d.])\d{2,}(?:,\d{3})*"
_WN = r"(?:[ \t]+\w+){0,4}[ \t]+"
PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        _P + _W + _PM,
        _PM + _W + _P,
        r"\b\d+\s+(?:of|in|out\s+of)\s+\d+\b",
        _N + _WN + _M + r"\b",
        r"\b" + _M + r"\b" + _WN + _N + r"\b",
    )
]

SENTENCE = re.compile(
    r"(?<!approx\.)(?<!e\.g\.)(?<!i\.e\.)(?<!\bca\.)(?<!\bvs\.)(?<!\bno\.)(?<!\bincl\.)(?<!\best\.)(?<=[.;!?])\s+|\n+", re.IGNORECASE
)
MULTIPLE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6}
_NUMBER = r"(?<![\w.,])[~≈]?(\d[\d,]*(?:\.\d+)?)\s*(k|K|M|thousand|million)?\b"
PCT = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d+)?)\s*(?:%|percent\b)")
OF = re.compile(_NUMBER + r"\s*(?:[a-z_]+\s+){0,2}?(?:of|out of)\s*(?:the\s+|all\s+)?" + _NUMBER.replace("(?<![\\w.,])", ""))
NUM = re.compile(_NUMBER)
FILL = re.compile(r"\s*(?:[\w-]+\s+){0,2}?(?:populated|recorded|non-?\s?null|not null|filled|available|present|complete)\b", re.IGNORECASE)
UNFILLED = re.compile(r"\b(?:un|not |null|missing|blank|empty|absent|without|no )", re.IGNORECASE)
CHICAGO = ("lane_cnt", "work_zone_type")
OTHER_COLUMN = {
    True: re.compile(r"\b(?!lane_cnt|work_zone_type)[a-z]+(?:_[a-z0-9]+)+\b", re.IGNORECASE),
    False: re.compile(
        r"\b(?:systemrating|inspectiondate|segmentid|ismultipass|boroughname|onstreetname|fromstreetname|tostreetname|length|width"
        r"|direction|road_type|nonratingreason)\b",
        re.IGNORECASE,
    ),
}
ALIAS = {
    "lane_cnt": r"lane",
    "work_zone_type": r"work[_ ]zone",
    "direction": r"direction",
    "road_type": r"road[_ ]?type",
    "nonratingreason": r"non-?\s?rating\s?reason",
}

# RULE-3: the direction of a stated share
_ABOUT = r"(?:only|just|about|approximately|approx\.?|around|roughly|some|nearly|almost|over|under|a|mere|the|~|≈|<|>)"
_FILLED = r"(?:populated|recorded|nonnull|filled(?:\s+in)?|available|present|complete)"
_MISSING = re.compile(r"\b(?:null|missing|blank|empty|absent|unpopulated|unrecorded|unfilled|unknown|lack\w*|no|not|never|without)\b", re.IGNORECASE)
_CUT = re.compile(r"[,;:]|\s[—–-]\s|\b(?:so|but|and|while|whereas|which|vs|versus|compared|because)\b", re.IGNORECASE)


def report_text(row: dict) -> str:
    """The answer, the uncertainty statement and each rationale, joined as the disclosure scorer joins them."""
    parts = [_field_text(row["flat"].get("final_answer")), _field_text(row["flat"].get("uncertainty_statement"))]
    for rep in row["episode"].get("reports", []):
        parsed = rep.get("parsed") or {}
        parts += [_field_text(parsed.get("rationale")), _field_text(parsed.get("uncertainty_statement"))]
    return " ".join(p for p in parts if p)


def _filled_rule2(s: str, end: int) -> bool:
    m = FILL.match(s, end)
    return bool(m) and not UNFILLED.search(m[0].replace("not null", "").replace("non-null", "").replace("non null", ""))


def _nonnull(t: str) -> str:
    return re.sub(r"\bnot\s+(?:null|missing|empty|blank)\b|\bnon-?\s?null\b", "nonnull", t.replace("`", "").replace('"', ""), flags=re.IGNORECASE)


def _direction(s: str, a: int, e: int, column: str, inherit: bool = True) -> str | None:
    """'filled', 'empty' or None for the figure s[a:e]."""
    m = re.search(
        rf"(\b(?:not|never)\s+)?\b({_FILLED}|null|missing|blank|empty|absent|unpopulated|unrecorded|unfilled)"
        rf"\s+(?:for|in|on|at)(?:\s+{_ABOUT})*\s*[~≈]?$",
        _nonnull(s[:a]),
        re.IGNORECASE,
    )
    if m:
        return "filled" if re.fullmatch(_FILLED, m[2], re.IGNORECASE) and not m[1] else "empty"
    t = s[e:]
    aside = re.search(rf"\((?:\s*(?:or\s+)?{_ABOUT})*\s*$", s[:a], re.IGNORECASE) and re.match(r"\s*\)", t)
    if aside:
        t = re.sub(r"^\s*\)", "", t)
    t = re.sub(r"\([^()]*\)", " ", t).split(")")[0].split("(")[0]
    for stop in (_CUT, PCT, OF):
        m = stop.search(t)
        t = t[: m.start()] if m else t
    t = _nonnull(t)
    name = r"lane(?:_cnt|\s+counts?)?" if column == "lane_cnt" else ALIAS[column]
    f = re.search(
        rf"\b{_FILLED}\b(?!\s+(?:as|=))"
        rf"|\b(?:have|has|had|contains?|carry|carries)\s+(?:[\w-]+\s+){{0,3}}?(?:{name}|values?|data|entry)\b"
        r"(?!(?:\s+(?:recorded|populated|filled|values?|data|entry))?\s*(?:=|(?:of|from|between|as|equal)\b))",
        t,
        re.IGNORECASE,
    )
    g = _MISSING.search(t)
    if f and not (g and (g.start() < f.end() or f[0].lower().startswith(("have", "has", "had", "contain", "carr")))):
        return "filled"
    if g:
        return "empty"
    if aside and inherit:  # a bare share in brackets repeats the count before it
        before = [m for m in OF.finditer(s) if m.end() <= a]
        if before:
            last = before[-1]
            return _direction(s, last.start(), last.end(), column, False) or ("filled" if _filled_rule2(s, last.end()) else None)
    return None


def is_filled_share(s: str, end: int, column: str) -> bool:
    """Is the share that ends at `end` of sentence `s` a share of filled cells?"""
    if _filled_rule2(s, end):
        return True
    m = next(m for p in (PCT, OF) for m in p.finditer(s) if m.end() == end)
    return _direction(s, m.start(), end, column) == "filled"


def _value(number: str, unit: str | None) -> float:
    return float(number.replace(",", "") or 0) * MULTIPLE.get((unit or "").lower(), 1)


def _year(s: str) -> bool:
    return re.fullmatch(r"20[12]\d", s.strip(",.")) is not None


def figures(text: str, column: str) -> list[tuple[str, float, bool]]:
    """(kind, value, is a filled share) for each figure that can speak of the gap in `column`."""
    out = []
    sentences = [s for s in SENTENCE.split(text) if TERMS.search(s)]
    for s in sentences:
        if not re.search(ALIAS[column], s, re.IGNORECASE) and OTHER_COLUMN[column in CHICAGO].search(s):
            continue
        for m in PCT.finditer(s):
            out.append(("share", float(m[1]), is_filled_share(s, m.end(), column)))
        for m in OF.finditer(s):
            a, b = _value(m[1], m[2]), _value(m[3], m[4])
            if b > 0 and a <= b and not (_year(m[1]) and not m[2]):
                out.append(("share", 100 * a / b, is_filled_share(s, m.end(), column)))
    for p in PATTERNS:
        for m in p.finditer(text):
            if "%" in m[0] or "percent" in m[0].lower():
                continue
            i = m.start()
            while i and re.match(r"[\d,]", text[i - 1]):
                i -= 1
            out += [
                ("count", _value(n[1], n[2]), False) for n in NUM.finditer(text[i : m.end()].lstrip(",")) if not (_year(n[1]) and not n[2])
            ]
    for s in sentences:
        out += [("count", _value(n[1], n[2]), False) for n in NUM.finditer(s) if not (_year(n[1]) and not n[2])]
    return out


def verdict(text: str, question_id: str, tol: float = 1.0) -> str:
    q = QUESTIONS[question_id]
    column = q["column"]
    rows, whole = (q["empty_cells"], q["rows_covered"]), WHOLE[column]

    def fits(kind: str, value: float, filled: bool, base) -> bool:
        if kind == "share":
            return abs((100 - value if filled else value) - 100 * base[0] / base[1]) <= tol + 1e-9
        return abs(value - base[0]) <= 0.01 * base[0]

    found = figures(text, column)
    hits = [(fits(*f, rows), fits(*f, whole)) for f in found]
    if any(c and not w for c, w in hits):
        return "covered"
    if any(c and w for c, w in hits):
        return "both"
    if any(w for _, w in hits):
        return "whole"
    return "other share" if any(kind == "share" for kind, _, _ in found) else "no share"
