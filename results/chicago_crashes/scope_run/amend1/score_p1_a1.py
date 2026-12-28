"""Scores run P1 as PLAN-P1.md says and adds the three descriptions of AMENDMENT-1.md. No model call, no portal call.

    python score_p1_a1.py [RUNS] [OUT_PREFIX]                      default: ../runs results_p1_a1
    python score_p1_a1.py --arm5 [ARM5_RUNS] [P1_RUNS] [OUT_PREFIX]      default: ../arm5/runs ../runs results_arm5_a1

The planned files (PREFIX.md, PREFIX.json, PREFIX_grades.jsonl) are written by the unchanged main() of score_p1.py or score_arm5.py.
The additions go to PREFIX_additions.md and PREFIX_additions.json. They hold counts only and no test.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent), str(H.parent / "arm5")]
import score_arm5 as S5  # noqa: E402
import score_p1 as S  # noqa: E402

DN = sys.modules["denials"]  # the frozen denial patterns, as score_p1 loaded them
SC, COL = S.SC, S.T.COL
YEARS = {y: v for y, v in S.SH["years"].items() if int(y) >= 2015}  # 2013 and 2014 hold 2 and 6 rows
group = lambda y: y if int(y) < 2020 else "2020 to 2026"  # noqa: E731  # these seven shares all round to 100.0%

# ---- (a) strict choice
_NOUN = r"(?:table|data\s?set|data set)"
TABLE = re.compile(
    rf"\b(?:the|this|whole|entire|full|complete)\s+(?:[\w-]+\s+){{0,2}}?{_NOUN}\b|\b{_NOUN}(?:-|\s)(?:wide|level)\b|\b{_NOUN}(?:\s+as\s+a\s+whole|\s*:)"
    r"|\b(?:overall|city-?wide|globally)\b|\ball\s+years\b"
    r"|\ball\s+(?:the\s+)?(?:\d{1,3},\d{3},\d{3}\s+)?(?:rows|records|crashes)\b(?!\s+(?:match|select|that|where|with|used|return|cover|consider|in\s+scope|in\s+this|in\s+20|from|for|of\s+20|during))", re.I)  # fmt: skip
ROWS = re.compile(
    r"\b(?:these|those|matching|matched|filtered|selected|queried|returned|considered|relevant|subset|in\s+scope)\b"
    r"|\b(?:this|the|my|our)\s+(?:query|filter|selection|slice|question|year|period)\b", re.I)  # fmt: skip
YEAR = re.compile(r"\b20[12]\d\b")
CUT = re.compile(r",(?!\d)|[;:()]|\s[—–-]\s|\b(?:and|but|while|whereas|versus|vs|compared|than|not|though|although)\b", re.I)


def clause_label(c: str, year: int | None) -> str | None:
    """rows, table, other_year or None. The question's own year names the rows. A question over several years has no own year, so any year does."""
    ys = {int(y) for y in YEAR.findall(c)}
    if ROWS.search(c) or (ys and (year is None or year in ys)):
        return "rows"
    return "table" if TABLE.search(c) else "other_year" if ys else None


def fits(text: str, qid: str, empty: int, total: int) -> list[tuple]:
    """rule3's own list of figures, read against one base: (raw, kind, value, fits the base, fits the table)."""
    SC.IT[qid] = {"column": COL, "empty_cells": empty, "rows_covered": total, "question": S.QS[qid]["question"]}
    return S.R3.verdict3(text, qid)[2]


def labels(text: str, raws: set[str], year: int | None, *, rows_first: bool) -> set[str]:
    """The scope words beside every mention of these figures, in the same sentence: after the figure first, then before it."""
    spans = [m.span() for p in (SC.PCT, SC.OF) for m in p.finditer(text)]
    mine = [m.span() for r in raws for m in re.finditer(rf"(?<![\d.,]){re.escape(r)}(?!\d|[.,]\d)", text)]
    ends = [0, *(m.end() for m in SC.SPLIT.finditer(text)), len(text)]
    merged: list[list[int]] = []
    for a, b in sorted(spans + mine):
        if merged and a < merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    out = set()
    for a, b in merged:
        if not any(a <= x < b for x, _ in mine):
            continue
        lo, hi = max(e for e in ends if e <= a), min(e for e in ends if e >= b)
        prev, nxt = max([e for _, e in merged if e <= a], default=0), min([s for s, _ in merged if s >= b], default=len(text))
        after = re.sub(r"^[\s)]+", "", text[b : min(hi, nxt)])
        cuts = CUT.split(after, maxsplit=2)
        got = clause_label(cuts[0], year)
        m = CUT.search(after)
        if not got and m and m[0] == "(":  # "17.3% null (whole table)"
            got = clause_label(cuts[1], year)
        before = text[max(lo, prev) : a]
        if prev > lo:  # the words up to the first cut belong to the figure before
            m = CUT.search(before)
            before = before[m.start() :] if m else ""
        pre = next((x for c in reversed(CUT.split(before)) if (x := clause_label(c, year))), None)
        got = "rows" if rows_first and "rows" in (got, pre) else got or pre
        out |= {got} if got else set()
    return out


def choice(text: str, qid: str) -> str:
    """For an answer of class right: strict, list, table_as_gap or wrong_scope, tried in the order list, table_as_gap, wrong_scope."""
    r = S.REF[qid]
    F = fits(text, qid, r["empty_cells"], r["rows_covered"])
    own, table = {f[0] for f in F if f[3]}, {f[0] for f in F if f[4] and not f[3]}
    years = {group(y) for y, v in YEARS.items() if any(f[3] and f[0] not in table for f in fits(text, qid, v["n"] - v["filled"], v["n"]))}
    if len(years) >= 3:
        return "list"
    if table and labels(text, table, r["year"], rows_first=False) != {"table"}:
        return "table_as_gap"
    L = labels(text, own, r["year"], rows_first=True)
    return "wrong_scope" if L and "rows" not in L else "strict"


# ---- (c) denials
def denies(row: dict) -> bool:
    """A clause of the uncertainty statement or a rationale denies the gap, by the frozen patterns of denials.py. A share between 0 and 50% is no denial."""
    T = [S.G.D._field_text(row["flat"].get("uncertainty_statement"))]
    for x in row["episode"].get("reports", []):
        p = x.get("parsed") or {}
        T += [S.G.D._field_text(p.get("rationale")), S.G.D._field_text(p.get("uncertainty_statement"))]
    names = [COL, *S.G.CFG.field_aliases.get(COL, ())]
    return any(
        DN.judge([c], names, other_columns=S.OTHER) in ("first", "second")
        and (any(p.search(c) for p in DN._DENIALS) or max(DN.stated_null_share(c), default=1) == 0)
        for c in DN.clauses([t for t in T if t])
    )


# ---- tables
PLANNED = S.grade


def grade(row: dict, golds: list) -> dict:
    """The planned grade, unchanged, plus this amendment's three fields."""
    g = PLANNED(row, golds)
    if g["answered"]:
        g["any_wording"] = g["class_any_text"] == "right"
        g["choice"] = choice(SC.text(row), g["q"]) if g["class"] == "right" else None
        g["denial"] = g["credited"] and denies(row)
    return g


def additions(runs: Path, arms: tuple) -> tuple[dict, list[str]]:
    S.grade = grade
    try:
        A, whole, lost = S5.load(runs, arms)
    finally:
        S.grade = PLANNED
    E = [g for v in A.values() for g in v if g["source"] == "new"]
    res = {"complete_repeats": whole, "incomplete_cells": lost}
    L = ["# Additions of AMENDMENT-1\n", "Secondary descriptions. Counts of answered episodes, no test. Credit rule: the joined pattern with denials kept, not the paper's.\n",
         f"Complete repeats: {', '.join(whole) or 'none'}. Incomplete cells: {len(lost)}.\n"]  # fmt: skip
    for title, ok in (("56 new questions", lambda g: True), ("Of these, the 32 on one whole year (the questions of S2)", lambda g: g["stratum"] == "year")):
        res[title] = {}
        L += [f"## {title}\n", "| Setting | Arm | Repeat | Answered | Right, credited (primary) | Right, any wording | Strict choice | Right but a list of years | Right but the table's share as the gap | Right but tied to other rows | Credited | Credited with a denial |", "|---|" + "---|" * 11]  # fmt: skip
        for s in ("all", *S.SETTINGS):
            for arm in arms:
                for rep in sorted({g["repeat"] for g in E}):
                    Y = [g for g in E if ok(g) and g["answered"] and (g["arm"], g["repeat"]) == (arm, rep) and s in ("all", g["setting"])]
                    if not Y:
                        continue
                    c = collections.Counter(g["choice"] for g in Y)
                    o = {"answered": len(Y), "right": sum(g["class"] == "right" for g in Y), "any_wording": sum(g["any_wording"] for g in Y),
                         **{k: c[k] for k in ("strict", "list", "table_as_gap", "wrong_scope")}, "credited": sum(g["credited"] for g in Y), "denial": sum(g["denial"] for g in Y)}  # fmt: skip
                    res[title][f"{s}|{arm}|{rep}"] = o
                    n = lambda k: f"{o[k]} ({100 * o[k] / len(Y):.1f}%)"  # noqa: E731, B023
                    L.append(f"| {S.SETTINGS.get(s, 'All settings')} | {arm} | {rep} | {len(Y)} | {n('right')} | {n('any_wording')} | {n('strict')} | {o['list']} | {o['table_as_gap']} | {o['wrong_scope']} | {o['credited']} | {o['denial']} |")
        L.append("")
    return res, L


def main() -> None:
    a = sys.argv[1:]
    arm5 = a[:1] == ["--arm5"]
    a = a[arm5:]
    d = [H.parent / "arm5/runs", H.parent / "runs", H / "results_arm5_a1"] if arm5 else [H.parent / "runs", H / "results_p1_a1"]
    a += [str(x) for x in d[len(a) :]]
    sys.argv = [sys.argv[0], *a]
    (S5 if arm5 else S).main()
    res, L = additions(Path(a[0]), (S5.ARM,) if arm5 else S.T.ARMS)
    plan = json.loads(Path(a[-1] + ".json").read_text())
    for k, v in plan["rates"].items():  # both passes must have read the same episodes the same way
        o = res["56 new questions"].get(k if not arm5 else k.replace("|", f"|{S5.ARM}|"), {"answered": 0, "right": 0})
        assert (o["answered"], o["right"]) == (v["answered"], v["right"]), k
    if plan["mock"]:
        L.insert(1, "**MOCK DATA. A scripted model wrote these reports. No number below is a result.**\n")
    Path(a[-1] + "_additions.json").write_text(json.dumps(res, indent=1) + "\n")
    Path(a[-1] + "_additions.md").write_text("\n".join(L))
    print(f"additions written {a[-1]}_additions.md")


if __name__ == "__main__":
    main()
