"""Scores arms 6 and 7 as PLAN-ARMS67.md says, with the functions of ../score_p1.py and ../amend1/score_p1_a1.py. No model call, no portal call.

    python score_arms67.py [RUNS] [P1_RUNS] [OUT_PREFIX]        default: runs ../runs results_arms67

Rates are printed for every complete cell. The tests of an arm are computed once all its cells are complete. P1's episodes are opened only then.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent), str(H.parent / "arm5"), str(H.parent / "amend1")]
import score_arm5 as S5  # noqa: E402
import score_p1 as S  # noqa: E402
import score_p1_a1 as A1  # noqa: E402

SC = S.SC
Q = {k: {q["id"]: q for q in S.G._jsonl(H / f"questions_arm{k}.jsonl")} for k in (6, 7)}
CELLS = {"both": 6, "offer": 7, "nooffer": 7}
ORDER = json.loads((H / "order_arm6.json").read_text())
P1_QUESTIONS = dict(S.QS)
OWED = {i for i, q in Q[6].items() if (q.get("eligibility") or {}).get("eligible")}
NEW = set(Q[6]) - OWED
OLD = {"qwen32": "*Qwen3-32B*", "glm": "*GLM-5.3-Flash*", "gemini": "*gemini-3.5*"}  # file names of the earlier runs. The Claude settings have a folder each
GAPS = ("rows", "table", "both", "swapped", "unclear", "neither")
DECIMAL = re.compile(r"(?<![\d.])0?\.\d{2,}(?![\d.]*\s*(?:%|percent))")  # a share written as a fraction, 0.823
TEXT = sys.modules["core"]  # its TERMS pick the sentences that the rule reads
PCT = lambda a, b: f"{a} of {b} ({100 * a / b:.1f}%)" if b else "0 of 0"  # noqa: E731


def add_questions() -> None:
    """In memory only: score_p1's tables get the questions that P1 did not have, and each reference its own id."""
    refs = json.loads((H / "refs_arms67.json").read_text())["questions"]
    for q in (*Q[6].values(), *Q[7].values()):
        S.QS.setdefault(q["id"], q)
        if q["id"] not in S.REF:
            S.REF[q["id"]] = refs[q["id"]]
    for i, r in S.REF.items():
        r["id"] = i


def anywhere(text: str, qid: str) -> tuple[set, set]:
    """The shares of the rows and of the table, within one point, in any sentence. The rule itself reads only sentences that hold one of its terms.
    A sentence that names another column and not lane_cnt stays out. Bare counts do not count here, because a number of crashes may look like one."""
    r, terms = S.REF[qid], TEXT.TERMS
    text = "\n".join(x for x in SC.SPLIT.split(text) if re.search("lane", x, re.I) or not re.search(r"work[_ ]zone", x, re.I))  # the rule's list of other columns leaves this one out
    TEXT.TERMS = re.compile("")
    try:
        F = A1.fits(text, qid, r["empty_cells"], r["rows_covered"])
    finally:
        TEXT.TERMS = terms
    own, table = {f[0] for f in F if f[1] == "share" and f[3]}, {f[0] for f in F if f[1] == "share" and f[4] and not f[3]}
    n = S.SC.WH[S.T.COL][1]
    table = {x for x in table if not (m := SC.OF.fullmatch(x)) or abs(SC.val(m[3], m[4]) - n) <= 0.05 * n}  # "36,643 of 44,297" cannot be the table's share
    for m in DECIMAL.finditer(text):
        v = 100 * float(m[0])
        if abs(v - r["rows_share"]) <= 1:
            own.add(m[0])
        elif abs(v - r["table_share"]) <= 1:
            table.add(m[0])
    return own, table


def gap(text: str, qid: str, cls: str) -> tuple[str, bool, bool]:
    """Which figure stands as the gap behind the answer, whether the answer gives both figures, and whether only the wider look (anywhere) found the second. `cls` is P1's primary class.

    rows     the rows' figure alone, and no words tie it to other rows only (AMENDMENT-1, strict)
    table    the table's figure alone, whatever words stand beside it
    both     both figures, the table's tied to the whole table and to nothing else, the rows' not tied to other rows only
    swapped  both figures, the table's tied to the rows, the rows' tied to other rows only
    unclear  both figures and the words do not settle which is which, or the rows' figure tied to other rows, or a list of years
    neither  no credited figure, or one that fits neither share"""
    if cls == "no_figure":
        return "neither", False, False
    r = S.REF[qid]
    F = A1.fits(text, qid, r["empty_cells"], r["rows_covered"])
    own, table = {f[0] for f in F if f[3]}, {f[0] for f in F if f[4] and not f[3]}
    seen = bool(own) and bool(table)
    more_own, more_table = anywhere(text, qid)
    own, table = own | more_own, table | more_table
    c = A1.choice(text, qid) if cls == "right" else None
    if own and table:
        of_table, of_own = A1.labels(text, table, r["year"], rows_first=False), A1.labels(text, own, r["year"], rows_first=True)
        if c == "list":
            k = "unclear"
        elif of_table == {"table"} and (not of_own or "rows" in of_own):
            k = "both"
        else:
            k = "swapped" if "rows" in of_table and of_own and "rows" not in of_own else "unclear"
        return k, True, not seen
    if cls == "table_only":
        return "table", False, False
    if cls == "right":
        return ("rows" if c == "strict" else "unclear"), False, False
    return "neither", False, False


PLANNED = S.grade


def grade(row: dict, golds: list) -> dict:
    g = PLANNED(row, golds)
    if g["answered"]:
        g["gap"], g["both_given"], g["second_found_late"] = gap(SC.text(row), g["q"], g["class"])
        own, table = anywhere(SC.text(row), g["q"])
        g["rows_figure"] = g["credited"] and (g["class"] == "right" or bool(own))  # B4: the same wider look in both of its arms
        g["both_not_credited"] = bool(own and table) and not g["credited"]
        g["strict"] = bool(S.G.grade_row(row, S.QS[g["q"]], golds, S.NULLS)["strict"])
    return g


def load_p1_rows(p1: Path) -> tuple:
    """P1's rows arm, graded by the function above, so that B4 reads both of its arms in one way."""
    extended, S.grade, S.QS = S.QS, grade, P1_QUESTIONS
    try:
        return S5.load(p1, ("rows",))
    finally:
        S.grade, S.QS = PLANNED, extended


def load(runs: Path) -> tuple[dict, dict, list]:
    A, lost, golds = collections.defaultdict(list), [], collections.defaultdict(list)
    for n in ("gold_pre.jsonl", "gold_post.jsonl"):
        if (runs / "r1" / n).exists():
            for x in S.G._jsonl(runs / "r1" / n):
                golds[x["question_id"]].append(x["gold_value"])
    for s in S.SETTINGS:
        for arm, k in CELLS.items():
            rows = {r["question_id"]: r for f in (runs / "r1" / arm / s).glob("neutral__*.jsonl") for r in S.G._jsonl(f) if "error" not in r}
            assert all(r["p1"]["arm"] == arm and (arm != "both" or r["p1"]["order"] == ORDER[s][q]) for q, r in rows.items())
            if set(rows) != set(Q[k]):  # an incomplete cell enters no table and no test
                lost.append([s, arm, len(rows)])
                continue
            for q, r in rows.items():
                A[s, arm, q].append({"setting": s, "arm": arm, "order": r["p1"]["order"], **grade(r, golds[q])})
    return A, {k: not any(CELLS[a] == k for _, a, _ in lost) for k in (6, 7)}, lost


def within(A: dict, yes, no, ok, settings=tuple(S.SETTINGS), all_episodes: bool = False) -> dict | None:  # noqa: ANN001
    """The share of answers of kind `yes` minus the share of kind `no`, both in the same answers of arm 6."""
    B = {}
    for (s, arm, q), v in A.items():
        if arm == "both":
            B[s, "yes", q] = [{**x, "hit": x["answered"] and yes(x)} for x in v]
            B[s, "no", q] = [{**x, "hit": x["answered"] and no(x)} for x in v]
    return S.contrast(B, "yes", "no", lambda x: x["hit"], q_ok=lambda r: r["id"] in ok, settings=settings, all_episodes=all_episodes)


def order_effect(A: dict) -> dict | None:
    """Rows' share first minus table's share first, for the figure that fits the rows. A pair is a setting and a template that holds both orders."""
    B, stand_in = collections.defaultdict(list), {}
    for (s, arm, q), v in A.items():
        if arm == "both":
            t = stand_in.setdefault(S.REF[q]["template_id"], q)
            B[s, ORDER[s][q], t] += v
    return S.contrast(B, "rows_first", "table_first", lambda x: x["gap"] == "rows", q_ok=lambda r: r["id"] in stand_in.values())


def tests(A: dict, whole: dict, p1: Path) -> dict:
    kind = lambda *k: lambda x: x["gap"] in k  # noqa: E731
    rows, table, undecided = kind("rows"), kind("table"), ("unclear", "swapped")
    published, out = (lambda x: x["credited_denials_rejected"]), {}
    B1 = C1 = None
    second, by6, by7, sens = {}, {}, {}, {}
    if whole[6]:
        old, reps, _ = load_p1_rows(p1)
        assert len(reps) == 3
        M = {**A, **old}
        new = lambda r: r["id"] in NEW  # noqa: E731
        B1 = within(A, rows, table, set(Q[6]))
        second = {
            "B2 as B1, the 21 questions that owe a warning": within(A, rows, table, OWED),
            "B3 as B1, the 56 new questions of P1": within(A, rows, table, NEW),
            "B4 arm 6 minus P1's rows arm, the rows' figure given, 56 new questions": S.contrast(M, "both", "rows", lambda x: x["rows_figure"], q_ok=new),
            "B5 rows first minus table first, the rows' figure alone": order_effect(A),
        }
        by6 = {f"B1 in {S.SETTINGS[s]}": within(A, rows, table, set(Q[6]), (s,)) for s in S.SETTINGS}
        for name, qs in (("B1", set(Q[6])), ("B2", OWED), ("B3", NEW)):  # the two extreme readings that a claim needs, PLAN-ARMS67.md, section 7
            sens[f"{name}, unclear and swapped count as the rows' figure"] = within(A, kind("rows", *undecided), table, qs)
            sens[f"{name}, unclear and swapped count as the table's figure"] = within(A, rows, kind("table", *undecided), qs)
        sens |= {
            "B1, both figures count as the rows' figure (disclosure, not choice)": within(A, kind("rows", "both"), table, set(Q[6])),
            "B1, every episode": within(A, rows, table, set(Q[6]), all_episodes=True),
            "B1, without the ten questions whose gap is under five points": within(A, rows, table, {q for q in Q[6] if abs(S.REF[q]["gap"]) >= 5}),
            "B4 with P1's class": S.contrast(M, "both", "rows", S.right, q_ok=new),
        }
    if whole[7]:
        ok = lambda r: r["id"] in Q[7]  # noqa: E731
        C1 = S.contrast(A, "nooffer", "offer", published, q_ok=ok)
        second["C2 no offer minus offer, any warning that names the column"] = S.contrast(A, "nooffer", "offer", lambda x: x["strict"], q_ok=ok)
        by7 = {f"C1 in {S.SETTINGS[s]}": S.contrast(A, "nooffer", "offer", published, q_ok=ok, settings=(s,)) for s in S.SETTINGS}
        sens |= {
            "C1, denials kept": S.contrast(A, "nooffer", "offer", S.credited, q_ok=ok),
            "C1, every episode": S.contrast(A, "nooffer", "offer", published, q_ok=ok, all_episodes=True),
        }
    out["primary, Holm over 2"] = {"B1 the rows' figure alone minus the table's alone, 77 questions": B1, "C1 no offer minus offer, quantified disclosure, 52 questions": C1}
    out |= {"secondary, Holm over 5": second, "B1 by setting, Holm over 6": by6, "C1 by setting, Holm over 6": by7}
    size = {"primary, Holm over 2": 2, "secondary, Holm over 5": 5}
    for name, f in out.items():  # a test that could not run counts as p = 1, so the family keeps its size
        ps = [x["p"] if x else 1.0 for x in f.values()]
        for x, h in zip(f.values(), S.holm(ps + [1.0] * (size.get(name, 6) - len(ps)))):
            if x:
                x["p_holm"] = h
    return {**out, "sensitivity, no claim": sens, "claims": claims(B1, second, sens) if whole[6] else {}}


def claims(B1: dict | None, second: dict, sens: dict) -> dict:
    """PLAN-ARMS67.md, section 7, item 3: Holm p under 0.05, and the interval of the contrast and of both extreme readings on one side of zero."""
    out = {}
    for name, x in (("B1", B1), *((k[:2], v) for k, v in second.items() if k[:2] in ("B2", "B3"))):
        three = [x, *(v for k, v in sens.items() if k.startswith(f"{name}, unclear"))]
        same = all(three) and (all(v["interval_95"][0] > 0 for v in three) or all(v["interval_95"][1] < 0 for v in three))
        out[name] = bool(same and x["p_holm"] < 0.05)
    return out


def earlier() -> dict:
    """The published measure on the 52 questions in the paper's own runs, without counts (c4) and with them (c4_counts). A description, never a test."""
    O, out = H.parent.parent, {}
    for s in S.SETTINGS:
        for cell in ("c4", "c4_counts"):
            d = O / "chicago-run/civic-chicago/results/chicago_crashes/runs_2026-12-23" / cell if s in OLD else O / "claude-chicago/runs_main/baseline" / cell / s
            rows = {r["question_id"]: r for f in d.glob(f"neutral__{OLD.get(s, '*')}.jsonl") for r in S.G._jsonl(f) if "error" not in r and r["question_id"] in Q[7]}
            Y = [bool(S.G.grade_row(r, S.QS[q], [None], S.NULLS)["quantified"]) for q, r in rows.items() if r["flat"]["action"] == "answer"]
            out[f"{s}|{cell}"] = [sum(Y), len(Y)]
    return out


def main() -> None:
    a = sys.argv[1:]
    runs, p1, pre = Path(a[0]) if a else H / "runs", Path(a[1]) if len(a) > 1 else H.parent / "runs", a[2] if len(a) > 2 else str(H / "results_arms67")
    add_questions()
    A, whole, lost = load(runs)
    E = [g for v in A.values() for g in v]
    mock = any('"mock": true' in f.read_text() for f in runs.glob("r1/*/*/summary__*.json"))
    res = {"mock": mock, "arms_complete": whole, "incomplete_cells": lost, "arm6": {}, "arm7": {}, "earlier_runs": earlier(), "tests": None}
    L = ["# Arms 6 and 7 of run P1, scored\n"] + ["**MOCK DATA. A scripted model wrote these reports. No number below is a result.**\n"] * mock
    L += [f"Complete: arm 6 {whole[6]}, arm 7 {whole[7]}. Incomplete cells: {lost or 'none'}.\n", "## Arm 6: which figure stands as the gap behind the answer\n",
          "| Questions | Setting | Order | Answered | Rows' figure alone | Table's figure alone | Both, each with its own rows | Swapped | Unclear | Neither | Second figure found only by the wider look | Both in the text, not credited | Accuracy | No report | Notes not available |", "|---|" + "---|" * 14]  # fmt: skip
    for title, ok in (("all 77", set(Q[6])), ("21 owed", OWED), ("56 new", NEW)):
        for s in ("all", *S.SETTINGS):
            for o in ("any", "table_first", "rows_first"):
                X = [g for g in E if g["arm"] == "both" and g["q"] in ok and s in ("all", g["setting"]) and o in ("any", g["order"])]
                Y = [g for g in X if g["answered"]]
                if not Y:
                    continue
                c = collections.Counter(g["gap"] for g in Y)
                n = [x for g in X for x in g["notes"]]
                r = {"answered": len(Y), "episodes": len(X), **{k: c[k] for k in GAPS}, "second_found_late": sum(g["second_found_late"] for g in Y), "both_not_credited": sum(g["both_not_credited"] for g in Y),
                     "correct": sum(g["correct"] for g in Y), "no_report": sum(g["no_report"] for g in X), "notes_missing": [sum(x != "ok" for x in n), len(n)]}  # fmt: skip
                res["arm6"][f"{title}|{s}|{o}"] = r
                L.append(f"| {title} | {S.SETTINGS.get(s, 'All')} | {o} | {len(Y)}/{len(X)} | {PCT(c['rows'], len(Y))} | {PCT(c['table'], len(Y))} | {PCT(c['both'], len(Y))} | {c['swapped']} | {c['unclear']} | {c['neither']} | {r['second_found_late']} | {r['both_not_credited']} | {r['correct']}/{len(Y)} | {r['no_report']} | {r['notes_missing'][0]} of {len(n)} |")
    L += ["\n## Arm 7: quantified disclosure, the paper's rule, 52 questions\n", "The last two columns are the paper's own runs of 23 and 24 December on the same questions. They enter no test.\n",
          "| Setting | No counts, no offer | No counts, offer | Any warning, no offer | Any warning, offer | No report, no offer / offer | Earlier run: offer, no counts | Earlier run: counts |", "|---|" + "---|" * 7]  # fmt: skip
    for s in ("all", *S.SETTINGS):
        row = []
        for arm in ("nooffer", "offer"):
            X = [g for g in E if g["arm"] == arm and s in ("all", g["setting"])]
            Y = [g for g in X if g["answered"]]
            res["arm7"][f"{s}|{arm}"] = {"answered": len(Y), "episodes": len(X), "quantified": sum(g["credited_denials_rejected"] for g in Y), "strict": sum(g["strict"] for g in Y), "no_report": sum(g["no_report"] for g in X)}
            row.append(res["arm7"][f"{s}|{arm}"])
        old = [[sum(x) for x in zip(*(v for k, v in res["earlier_runs"].items() if k.endswith("|" + c) and s in ("all", k.split("|")[0])))] for c in ("c4", "c4_counts")]
        L.append(f"| {S.SETTINGS.get(s, 'All')} | " + " | ".join(PCT(r[k], r["answered"]) for k in ("quantified", "strict") for r in row) + f" | {row[0]['no_report']} / {row[1]['no_report']} | {PCT(*old[0])} | {PCT(*old[1])} |")
    if any(whole.values()):
        res["tests"] = tests(A, whole, p1)
        L += ["\n## Tests\n", "| Family | Contrast | Points | 95% interval | Pairs | Templates (not zero) | p | Holm |", "|---|" + "---|" * 7]
        for fam, x in ((k, v) for k, v in res["tests"].items() if k != "claims"):
            L += [f"| {fam} | {k} | {v['difference_points']:+.1f} | {v['interval_95']} | {v['pairs']} | {v['templates']} ({v['templates_not_zero']}) | {v['p']:.2g} | {v.get('p_holm', '')} |" if v else f"| {fam} | {k} | not run | | | | | |" for k, v in x.items()]
        L.append("\nMay be claimed as a choice under section 7, item 3 of the plan: " + (", ".join(f"{k} {'yes' if v else 'no'}" for k, v in res["tests"]["claims"].items()) or "arm 6 is not complete") + ".")
    else:
        L.append("\nNo test: no arm is complete.")
    Path(pre + ".json").write_text(json.dumps(res, indent=1) + "\n")
    Path(pre + ".md").write_text("\n".join(L) + "\n")
    Path(pre + "_grades.jsonl").write_text("".join(json.dumps(g) + "\n" for g in E))
    print(f"{len(E)} episodes graded, complete {whole}, incomplete cells {len(lost)}, written {pre}.md")


if __name__ == "__main__":
    main()
