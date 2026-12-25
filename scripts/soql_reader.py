"""Read the SoQL an agent wrote and the results it was shown. Shared by failure_causes.py and evidence_support.py.

Nothing here runs a query. `columns` is always the table's list of live column names.
"""

from __future__ import annotations

import json
import re

# A tool result reaches the model cut to the run's budget, and never past this many characters.
VISIBLE_MAX = 4000

_KEYWORDS = set(
    """select distinct where group by order having limit offset and or not in is null like between as asc desc
    ascending descending case when then else end true false union all intersect minus join on inner left right outer
    first last nulls from cast try_cast interval escape search with over partition exists ilike any number text double
    integer int float numeric varchar bigint timestamp date floating_timestamp decimal string char real
    boolean""".split()
)
_SOURCE = re.compile(
    r"\b(from|join)\s+(`[^`]*`|\"[^\"]*\"|\[[^\]]*\]|@?[\w\-.:]+)"
    r"(\s+(?:as\s+)?(?!where\b|group\b|order\b|limit\b|having\b|join\b|on\b|inner\b|left\b|union\b|offset\b)[a-z]\w*)?",
    re.I,
)


def visible(call: dict) -> str:
    return call["result_summary"][:VISIBLE_MAX]


def names_in(soql: str | None, columns: list[str]) -> tuple[set[str], set[str], list[str]]:
    """(names that are not live columns, live columns used, SQL-dialect features the portal rejects)"""
    s = re.sub(r"'(?:[^']|'')*'", " 0 ", soql or "")
    dialect = []
    if s.count("'") % 2:  # a literal the model never closed
        dialect.append("open_quote")
        s = re.sub(r"'[^']*$", " 0 ", s)
    if re.search(r"\bextract\s*\(", s, re.I):
        dialect.append("extract")
        s = re.sub(r"\bextract\s*\(\s*\w+\s+from\b", "extract(", s, flags=re.I)
    s = re.sub(r"\s", " ", s)
    if re.search(r"\bexcept\b|\bequal\s+to\b", s, re.I):
        dialect.append("not_soql")
        s = re.sub(r"\bexcept\b|\b(not\s+)?equal\s+to\b", " ", s, flags=re.I)
    if _SOURCE.search(s):
        dialect.append("from")
        s = _SOURCE.sub(" ", s)
    elif re.search(r"\bfrom\b", s, re.I):
        dialect.append("from")
    s = re.sub(r"\b\w{4}-\w{4}\b", " ", s)
    if "`" in s:
        dialect.append("backtick")
    if re.search(r"\blimit\b.*\bwhere\b|\border\s+by\b.*\b(where|group\s+by)\b", s, re.I):
        dialect.append("clause_order")
    s = s.replace("`", " ").replace('"', " ")
    s = re.sub(r"::\s*\w+", " ", s)
    s = re.sub(r"\b[a-z]\w*\.(?=[a-z_])", "", s, flags=re.I)
    alias = {a.lower() for a in re.findall(r"\bas\s+([A-Za-z_]\w*)", s, re.I)}
    s = re.sub(r"\bas\s+[A-Za-z_]\w*", " ", s, flags=re.I)
    alias |= {
        a.lower()
        for a in re.findall(r"\)\s+([A-Za-z_]\w*)", s)
        if a.lower() not in _KEYWORDS and a.lower() not in columns
    }
    ids = [t.lower() for t in re.findall(r"(?<![\w:.@])([A-Za-z_]\w*)\b(?!\s*\()", s)]
    ids = [t for t in ids if t not in _KEYWORDS]
    return {t for t in ids if t not in columns and t not in alias}, {t for t in ids if t in columns}, dialect


def to_number(x: object) -> float | None:
    try:
        return float(x)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def rows_shown(text: str) -> list[dict]:
    """The complete row objects in a result that may have been cut."""
    out = []
    start = text.find('"rows": [')
    for m in re.finditer(r"\{[^{}]*\}", text[start + 8 :] if start >= 0 else ""):
        try:
            out.append(json.loads(m.group(0)))
        except ValueError:
            pass
    return out


def select_where_group(soql: str | None) -> tuple[str, str, str] | None:
    """Lower-cased SELECT, WHERE and GROUP BY. Literals keep their case, because SoQL compares text by case."""
    s = re.sub(r"\s+", " ", (soql or "").strip())
    literals: list[str] = []

    def stash(m: re.Match) -> str:
        literals.append(m.group(0))
        return f"\x00{len(literals) - 1}\x00"

    s = re.sub(r"'(?:[^']|'')*'", stash, s).lower()
    m = re.match(
        r"select (.*?)(?: where (.*?))?(?: group by (.*?))?(?: having (.*?))?(?: order by (.*?))?(?: limit .*)?$", s
    )
    if not m:
        return None

    def back(t: str | None) -> str:
        return re.sub("\x00(\\d+)\x00", lambda k: literals[int(k.group(1))], t or "")

    return back(m[1]), back(m[2]), back(m[3])


def normal_where(where: str, field: str | None = None) -> tuple[str, ...]:
    """The AND-ed conditions in a fixed order, without `field is not null` when a field is given."""
    parts = [
        re.sub(r"\s*([=<>(),])\s*", r"\1", p.strip()) for p in re.split(r"\band\b", where) if p.strip()
    ]
    return tuple(sorted(p for p in parts if not (field and re.fullmatch(rf"\(?{field} is not null\)?", p))))


def output_columns(select: str) -> list[tuple[str, str]]:
    """[(expression, key in the result)]"""
    items, depth, cur = [], 0, ""
    for ch in re.sub(r"^distinct ", "", select):
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            items.append(cur)
            cur = ""
        else:
            cur += ch
    out = []
    for e in (x.strip() for x in [*items, cur] if x.strip()):
        m = re.match(r"(.*?)\s+as\s+(\w+)$", e)
        out.append((m[1], m[2]) if m else (e, re.sub(r"\W+", "_", e).strip("_")))
    return out
