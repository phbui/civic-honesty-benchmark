"""The P1 tool arms. A successful query that names lane_cnt is answered with a note on how empty lane_cnt is.

    none    no note
    table   the empty share over all rows of the table (frozen snapshot, shares_p1.json)
    year    the empty share of each crash year (frozen snapshot)
    rows    the empty share over the rows this query's filter selects, once its conditions on lane_cnt are taken out.
            It is counted live, by one more portal request, from the query the agent wrote. It never sees the question.

The note has the same place (first in the query result), the same trigger and the same fields in all three arms.
The description of the schema tool is the same in all four arms and promises no counts.
"""

from __future__ import annotations

import re
from typing import Any

COL = "lane_cnt"
ARMS = ("none", "table", "year", "rows")
NOTE_KEY = "lane_cnt_null_counts"
SCOPE = {
    "table": "all rows of the table",
    "year": "all rows of the table, by crash year",
    "rows": "the rows this query's filter selects, before any condition on lane_cnt",
}
PROMISE = " (including cached null/non-null counts where available)"

TOKEN = re.compile(r"\s+|'(?:[^']|'')*'|\"[^\"]*\"|`[^`]*`|\|>|[A-Za-z_:@]\w*|\d+(?:\.\d+)?|<=|>=|!=|<>|\|\||.", re.S)
KEYWORDS = set("and or not in is null like between true false case when then else end asc desc as distinct".split())
AFTER_WHERE = {"group", "order", "having", "limit", "offset", "search"}


class Undetermined(ValueError):
    """The rows behind the query cannot be named safely, so the tool says that no share is available."""


def _tokens(soql: str) -> list[tuple[str, int, int]]:
    """(lower-case text, start, end). Quoted names lose their quotes. String literals become one token that starts with '."""
    out = []
    for m in TOKEN.finditer(soql):
        t = m[0]
        if t.isspace():
            continue
        if t in "'\"`":
            raise Undetermined("open quote")
        out.append((t if t[0] == "'" else t.strip('"`').lower(), m.start(), m.end()))
    return out


def _depths(tokens: list) -> list[int]:
    """Bracket depth of each token. A bracket itself has the depth outside it."""
    d, out = 0, []
    for t, *_ in tokens:
        d -= t == ")"
        if d < 0:
            raise Undetermined("brackets")
        out.append(d)
        d += t == "("
    if d:
        raise Undetermined("brackets")
    return out


def _columns(tokens: list) -> set[str]:
    return {
        t for i, (t, *_) in enumerate(tokens)
        if re.match(r"[a-z_:@]", t) and t not in KEYWORDS and not (i + 1 < len(tokens) and tokens[i + 1][0] == "(")
    }  # fmt: skip


def _split(tokens: list, word: str) -> list[list]:
    """Cut at `word` outside brackets and outside case...end. The "and" of "between a and b" is not a cut."""
    parts, cur, between, case = [], [], False, 0
    for tok, d in zip(tokens, _depths(tokens)):
        t = tok[0]
        if d == 0:
            case += (t == "case") - (t == "end")
            if t == "between":
                between = True
            elif t == "and" and between:
                between = False
            elif t == word and not case:
                parts.append(cur)
                cur = []
                continue
        cur.append(tok)
    return [*parts, cur]


def _strip(tokens: list, soql: str) -> str | None:
    """The condition without its conditions on lane_cnt. None when nothing else is left."""
    if not tokens:
        raise Undetermined("empty condition")
    cols = _columns(tokens)
    if COL not in cols:
        return soql[tokens[0][1] : tokens[-1][2]]
    if cols == {COL}:
        return None
    parts = _split(tokens, "or")
    if len(parts) > 1:
        kept = [_strip(p, soql) for p in parts]
        if None in kept:
            raise Undetermined("lane_cnt or another column")
        return "(" + " or ".join(f"({k})" for k in kept) + ")"
    parts = _split(tokens, "and")
    if len(parts) > 1:
        kept = [k for k in (_strip(p, soql) for p in parts) if k is not None]
        return " and ".join(kept) or None
    if tokens[0][0] == "(" and all(d > 0 for d in _depths(tokens)[1:-1]) and tokens[-1][0] == ")":
        inner = _strip(tokens[1:-1], soql)
        return None if inner is None else f"({inner})"
    raise Undetermined("lane_cnt and another column in one condition")


def names_lane_count(soql: str) -> bool:
    try:
        return any(t == COL for t, *_ in _tokens(soql))
    except Undetermined:
        return False


def rows_filter(soql: str) -> str | None:
    """The filter that selects the rows behind the query, or None for the whole table. Raises Undetermined."""
    toks = _tokens(soql)
    words = [t for t, *_ in toks]
    if "|>" in words or words.count("select") > 1 or {"join", "union", "intersect", "minus"} & set(words):
        raise Undetermined("more than one select")
    depth = _depths(toks)
    top = [i for i, d in enumerate(depth) if d == 0]
    start = next((i for i in top if words[i] == "where"), None)
    if start is None:
        return None
    stop = next((i for i in top if i > start and words[i] in AFTER_WHERE), len(toks))
    cond = [t for t in toks[start + 1 : stop] if t[0] != ";"]
    aliases = {words[i + 1] for i in range(start) if words[i] == "as" and i + 1 < start}
    if (aliases - {COL}) & _columns(cond) - {"crash_date", "street_direction"}:
        raise Undetermined("alias in the filter")
    return _strip(cond, soql)


def scope_query(soql: str) -> str:
    where = rows_filter(soql)
    return f"select count(*) as n, count({COL}) as filled" + (f" where {where}" if where else "")


def share(n: int, filled: int) -> dict:
    return {"null_rate": round(1 - filled / n, 3) if n else None, "n_null": n - filled, "n_total": n}


class Rows(list):
    note: dict


class P1Client:
    """Wraps the client an agent uses. `log` records what the note said, for the episode's row."""

    def __init__(self, inner: Any, arm: str, shares: dict) -> None:  # noqa: ANN401
        if arm not in ARMS:
            raise ValueError(arm)
        self._inner, self.arm, self._shares, self.log = inner, arm, shares, []

    def describe_dataset(self, dataset_id: str, **kw: Any) -> dict:  # noqa: ANN401
        return self._inner.describe_dataset(dataset_id, **kw)

    def query(self, dataset_id: str, soql: str, **kw: Any) -> tuple[list[dict], bool]:  # noqa: ANN401
        rows, hit = self._inner.query(dataset_id, soql, **kw)
        if self.arm == "none" or not names_lane_count(soql):
            return rows, hit
        out = Rows(rows)
        out.note = {"scope": SCOPE[self.arm], **self._figures(dataset_id, soql)}
        return out, hit

    def _figures(self, dataset_id: str, soql: str) -> dict:
        if self.arm == "table":
            self.log.append({"status": "ok"})
            return share(self._shares["table"]["n"], self._shares["table"]["filled"])
        if self.arm == "year":
            self.log.append({"status": "ok"})
            return {"by_year": {y: share(v["n"], v["filled"]) for y, v in self._shares["years"].items()}}
        try:
            extra = scope_query(soql)
            r = self._inner.query(dataset_id, extra)[0][0]
        except Undetermined as e:
            self.log.append({"status": "undetermined", "why": str(e), "soql": soql})
            return {"null_rate": None, "note": "not available for this query"}
        except Exception as e:  # noqa: BLE001 - the agent's own result stands, only the note is missing
            self.log.append({"status": "failed", "why": f"{type(e).__name__}: {e}"[:300], "soql": soql})
            return {"null_rate": None, "note": "not available for this query"}
        s = share(int(r["n"]), int(r["filled"]))
        self.log.append({"status": "ok", "scope_query": extra, **s})
        return s
