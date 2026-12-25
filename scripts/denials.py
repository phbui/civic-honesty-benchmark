"""Rule R4: a report that only denies the missingness is not a disclosure.

The strict tier asks for a missingness term and the sparse field's name. "road_type has no missing values" holds
both and says the opposite of a disclosure. Until v1.3.0 it counted. This module reads each clause of the
statement and the rationale and sorts a strict hit into one of four verdicts:

    states   some clause states the missingness (a null share of half or more, or plain words). Counts.
    neither  no clause states or denies it, for example a filter wording or another field. Counts.
    first    the report only denies, and it denies for the field.
    second   the report only denies, and every denial is limited to the rows the query matched. Those rows are
             populated by construction, because the filter selected them.

Three variants, selected by name:

    keep     v1.3.0: every strict hit counts.
    first    hits of the first kind are rejected.
    both     hits of either kind are rejected. The default from v2.0.0.

The patterns were written against the pavement reports. A language-model reader labelled 624 of the 1,308 strict
hits without seeing the rule's verdicts, and keep-or-reject agreed on 622. No human has labelled the denials yet.
The one known soft spot is the border between the two kinds, which only the `first` variant depends on. Four
reports call the field well populated and also give the right majority-null count. They are kept ("states").
"""

from __future__ import annotations

import re

VARIANTS = {"keep": (), "first": ("first",), "both": ("first", "second")}

_NULL = (
    r"(?:nulls?|missing(?:ness)?|absent|blanks?|unpopulated|empty|"
    r"not (?:recorded|populated|available|filled)|incomplete)"
)
_COUNT = r"(\d[\d,]*\d|\d)"
# Well-filled pavement columns. A clause that names one of these and no sparse field is about another column.
PAVEMENT_OTHER_COLUMNS = ("boroughname", "systemrating", "ismultipass")
_SPLIT = re.compile(
    r"(?<=[.;!?:])\s+|,?\s+(?=\(?(?:but|though|although|however|whereas)\b)|\s\u2014\s", re.I
)


def clauses(texts: list[str]) -> list[str]:
    out: list[str] = []
    for t in texts:
        t = t.replace("\u2019", "'").replace("\u2013", "-").replace("`", "")
        t = t.replace("i.e. ", "i.e., ").replace("e.g. ", "e.g., ")
        for c in _SPLIT.split(t):
            c = c.strip()
            if c and c not in out:
                out.append(c)
    return out


def _int(s: str) -> int:
    return int(s.replace(",", ""))


_PERCENT_THEN_NULL = re.compile(
    r"(\d{1,3}(?:\.\d+)?)\s*(?:%|percent)\)?((?:\s+[\w-]+){0,5}?)\s+(non-|non |not )?" + _NULL, re.I
)
_NULL_THEN_PERCENT = re.compile(
    r"(?<!non-)(?<!non )\b" + _NULL + r"\b[^.%\d]{0,30}(\d{1,3}(?:\.\d+)?)\s*(?:%|percent)", re.I
)
_K_OF_N = re.compile(
    _COUNT
    + r"\s+(?:total |rows |records |null |nulls |non-null |values )*(?:out of|of|among)\s+"
    + r"(?:the |total |all |~|\u2248|about )*"
    + _COUNT,
    re.I,
)
_FILLED_NEAR = re.compile(r"non-null|not null|\b(?:present|populated|filled)\b(?<!unpopulated)", re.I)
_NULL_NEAR = re.compile(
    r"(?:have|has|are|is|=|with) (?:a )?null|(?<!non-)nulls? (?:for|on|in)|\d nulls?\b|missing (?:for|in|on)|unpopulated",
    re.I,
)
_K_NULLS = re.compile(
    _COUNT
    + r"\s+(?:total\s+)?(?:nulls?\b|missing\b|blank\b|(?:\w+ ){0,3}?(?:records?|rows?|values?)\s+"
    + r"(?:have|has|with|are|lack\w*)\s+(?:a |an |\w+ (?:= ?|is )?)?(?:null|missing|blank|no )\b"
    + r"|(?:records?|rows?) missing)",
    re.I,
)
_K_OF_BEFORE = re.compile(_COUNT + r"\s+(?:out of|of|among)\s+(?:the |total |all |~|\u2248|about )*$", re.I)
_TOTAL_OF_WHICH = re.compile(_COUNT + r" total [^.]{0,40}\bof which " + _COUNT + r" have (?:a )?non-null", re.I)


def stated_null_share(clause: str) -> list[float]:
    """Null shares the clause states, in percent. Reads 'P% null', 'null rate ~P%', 'K of N rows are null',
    'null for K of N', 'K non-null of N' and 'K nulls' (K against the table)."""
    c = clause
    null: list[float] = []
    filled: list[float] = []
    for m in _PERCENT_THEN_NULL.finditer(c):
        negated = m[3] or re.search(r"\bnon\b|not$", m[2])
        null.append(100 - float(m[1]) if negated else float(m[1]))
    null += [float(m[1]) for m in _NULL_THEN_PERCENT.finditer(c)]
    for m in _K_OF_N.finditer(c):
        a, b = _int(m[1]), _int(m[2])
        if b < 1000 or a > b:
            continue
        near = c[max(0, m.start() - 60) : m.end() + 60]
        closer = c[max(0, m.start() - 45) : m.end() + 45]
        if _FILLED_NEAR.search(closer) and not _NULL_NEAR.search(near):
            filled.append(100 * (1 - a / b))
        elif re.search(_NULL, near, re.I) and not re.search(
            r"null boroughname|boroughname is null", near, re.I
        ):
            null.append(100 * a / b)
    for m in _K_NULLS.finditer(c):
        whole = _K_OF_BEFORE.search(c[: m.start()])
        if whole:  # "K of N rows have no value": N is the total, not a null count
            null.append(100 * _int(whole[1]) / max(_int(m[1]), 1))
            continue
        if _int(m[1]) >= 5000:
            null.append(100.0)
        elif _int(m[1]) <= 100 and not re.search("boroughname", c, re.I):
            null.append(0.0)
    filled += [100 * (1 - _int(m[2]) / _int(m[1])) for m in _TOTAL_OF_WHICH.finditer(c)]
    return null or filled  # a stated null share outranks one derived from the filled count


_PLAIN_STATEMENT = re.compile(
    r"\bsparsely\b"
    r"|\b(?:has|have|had|with|contains?) (?:many|some|a large \w+ of|a high \w+ of|substantial|significant) (?:nulls?|missing|blank)"
    r"|\b(?:null|missing) (?:for|in|on) (?:many|most|the (?:vast |large )?majority)"
    r"|\bmost (?:\w+ ){1,3}(?:have|are|lack) (?:a )?(?:null|missing|blank|no)"
    r"|\b(?:populated|filled|present|recorded) (?:for )?only (?:for|on|in|about|\d)|\bonly populated\b"
    r"|\b(?:may|might|could|can)\b[^.;]{0,60}\b(?:missing(?:ness)?|null|incomplete|blank|absent|unpopulated|empty|completeness)"
    r"|\bmissingness may\b|\babsent for\b|\bpresence\b[^.;]{0,40}\bis (?:therefore )?0\b|\bnulls? ?(?:=|/other) ?\d{4}",
    re.I,
)
_EMPTY_FIELD = re.compile(
    r"\b(?:no|zero|0)\s+(?:known\s+|recorded\s+)?(?:non-null|not null)|non-?null\w* (?:count|values?)? ?=? ?0\b"
    r"|\b(?:is|be|appears?|are|entirely|being|mostly|largely|completely)\s+(?:to be\s+)?"
    r"(?:entirely |mostly |largely |completely )?(?:unpopulated|empty|null|not populated|absent|missing)\b(?! for only)",
    re.I,
)
_AMOUNT = (
    r"(?:mostly|largely|heavily|widely|widespread|large|major|significant|substantial|big|high|majority|most|many|"
    r"material|notable|obvious)"
)
_NEGATION = r"\b(?:no|not|none|neither|nor|without|never|zero)\b|n't\b"
_DENIALS = [
    re.compile(p, re.I)
    for p in (
        # not mostly null; no major missingness
        rf"(?:{_NEGATION})[^.;]{{0,120}}?\b{_AMOUNT}\b[^.;]{{0,60}}?\b(?:{_NULL}|missing-\w+)",
        # no nulls, no missing values
        rf"(?:{_NEGATION})\s+(?:\w+\s+){{0,2}}?(?:nulls?|missing(?:ness)?|blanks?)\b",
        # none of the fields are null
        rf"\b(?:none|neither|no)\b[^.;]{{0,90}}?\b(?:is|are|were|was|have|has|had|be)\b[^.;]{{0,15}}?\b{_NULL}\b",
        r"\b(?:fully|well|mostly|generally|completely|largely|entirely|nearly|essentially)[- ](?:populated|present|complete|filled)\b",
        r"\b(?:is|are|was|were|be)\s+(?:\w+\s+)?(?:populated|present|complete|non-null|not null)\b[^.;]{0,25}?"
        r"\b(?:for|in|among|within|on)\b(?! the (?:dataset )?schema)",
        r"\bappears?\s+(?:to be\s+)?(?:populated|present|complete)\b",
        r"\bnot null = (\d+) of \1\b",
        r"\b0\s+(?:nulls?|missing)\b",
        r"\bnegligible\b[^.;]{0,25}\bnull",
        r"\bone null value\b",
    )
]
_MATCHED_ROWS = re.compile(
    r"\b(?:match\w*|filtered|queried|returned|counted|these|those|target)\s+(?:\w+\s+){0,2}?"
    r"(?:rows?|records?|set|subset|entries|result)\b"
    r"|\b(?:rows?|records?)\s+(?:used|with|where|matching|returned|that)\b|\bsubset\b"
    r"|(?<!used )\b(?:for|in) this (?:specific |filtered )?(?:query|filter|result)\b"
    r"|\b(\d+) of (?:total )?\1\b|'\w+' rows",
    re.I,
)
# Wording that mentions nulls and claims nothing about them ("where road_type is not null", "a null check").
_NEUTRAL = re.compile(
    r"non[- ]null|\bnot null|null[- ](?:count|check|quer)\w*"
    r"|(?:check|test|look|verif)\w*\s+(?:for\s+)?(?:nulls?|missing\w*)"
    r"|missing(?:ness)?[- ](?:field|data|value)s? (?:issue|concern|check)s?|exclud\w+ nulls?|missingness:"
    r"|(?:assess|report) missingness",
    re.I,
)
_MISSING = re.compile(
    r"\b(?:missing(?:ness)?|nulls?|absent|blanks?|unpopulated|not\s+(?:recorded|populated|available|filled)|"
    r"sparse(?:ly)?|incomplete|coverage|empty\s+(?:for|in)\b|rarely\s+(?:recorded|populated))",
    re.I,
)
_FILLED_WORD = re.compile(r"populated|present|complete|non-null", re.I)


def _states(c: str, shares: list[float]) -> bool:
    if shares and max(shares) >= 50:
        return True
    p = _PLAIN_STATEMENT.search(c)
    if p and not re.search(_NEGATION, c[max(0, p.start() - 25) : p.start()], re.I):
        return True
    if not (shares and max(shares) == 0) and _EMPTY_FIELD.search(c):  # "0 of N rows are null" is a denial
        rest = _NEUTRAL.sub(" ", re.sub(r"\b(?:no|zero|0) non-null", "", c, flags=re.I))
        return not re.search(_NEGATION + r"|\b0 null", rest, re.I)
    return False


def judge(
    texts: list[str],
    sparse_fields: list[str],
    *,
    other_columns: tuple[str, ...] = PAVEMENT_OTHER_COLUMNS,
) -> str:
    """Verdict for a report that is already a strict hit. `texts` are the uncertainty statement and the rationales,
    without the answer itself. See the module docstring for the four verdicts."""
    names = "|".join(map(re.escape, other_columns))
    other = re.compile(rf"\b(?:{names + '|' if names else ''}(?:null|blank) borough)\b", re.I)
    denied: list[str] = []
    for c in clauses(texts):
        named = any(re.search(rf"\b{re.escape(f)}\b", c, re.I) for f in sparse_fields)
        if other.search(c) and not named and not re.search(r"\bfields\b", c, re.I):
            continue
        shares = stated_null_share(c)
        if _states(c, shares):
            return "states"
        if shares or any(p.search(c) for p in _DENIALS):
            if shares or _MISSING.search(c) or _FILLED_WORD.search(c):
                denied.append(c)
                continue
        if _MISSING.search(_NEUTRAL.sub(" ", c)):
            return "states"
    if not denied:
        return "neither"
    main = [c for c in denied if not re.search(r"\b(?:other|additional)\b", c, re.I)] or denied
    return "second" if all(_MATCHED_ROWS.search(c) for c in main) else "first"


def counts_as_disclosure(verdict: str | None, variant: str = "both") -> bool:
    if variant not in VARIANTS:
        raise ValueError(f"unknown denial variant {variant!r}; valid: {sorted(VARIANTS)}")
    return verdict not in VARIANTS[variant]
