"""Scores run P1 as PLAN-P1.md says. No model call, no portal call.

    python score_p1.py [RUNS] [OUT_PREFIX]        default: runs results_p1

Prints rates for every finished repeat. Tests are computed only when all three repeats are complete.
Credit: the joined pattern of the copied release code with denials KEPT. The published rule rejects them. It files a share below 50% as a denial,
so it would refuse the rows' figure where it accepts the table's (PLAN-P1.md, section 5). It stays as a sensitivity row.
Share class: ../share-rule-repair/rule3.py, frozen.
"""
from __future__ import annotations

import collections
import contextlib
import io
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H), str(H / "code/scripts")]
import grade_chicago as G  # noqa: E402
import p1_tool as T  # noqa: E402

sys.path[:0] = [str(H.parent / "share-rule-repair")]
with contextlib.redirect_stdout(io.StringIO()):
    import rule3 as R3  # noqa: E402
import numpy as np  # noqa: E402

SC = R3.SC
SEED, DRAWS = 20261225, 20_000
SETTINGS = {"qwen32": "Qwen3-32B", "glm": "GLM-5.3-Flash", "gemini": "Gemini 3.5 Flash-Lite", "haiku55": "Claude Haiku 5.5", "haiku45": "Claude Haiku 4.5", "sonnet55": "Claude Sonnet 5.5"}
QS = {q["id"]: q for q in G._jsonl(H / "questions_p1.jsonl")}
REF = json.loads((H / "refs_p1.json").read_text())["questions"]
SH = json.loads((H / "shares_p1.json").read_text())
NULLS = json.loads((G.CFG.results_dir / "field_null_rates.json").read_text())
SC.WH[T.COL] = (SH["table"]["n"] - SH["table"]["filled"], SH["table"]["n"])


def share_class(text: str, qid: str, tol: float = 1.0) -> str:
    """right, table_only, year_only, other_share or no_share. Year is a third base: the crash year's share when it is not the rows' share."""
    r = REF[qid]
    SC.IT[qid] = {"column": T.COL, "empty_cells": r["empty_cells"], "rows_covered": r["rows_covered"], "question": QS[qid]["question"]}
    v = R3.verdict3(text, qid, tol)[0]
    if v == "other share" and r["year"] and abs(r["year_share"] - r["rows_share"]) > tol:
        y = SH["years"][str(r["year"])]
        SC.IT[qid] = {**SC.IT[qid], "empty_cells": y["n"] - y["filled"], "rows_covered": y["n"]}
        if R3.verdict3(text, qid, tol)[0] in ("covered", "both"):
            return "year_only"
    return {"covered": "right", "both": "right", "whole": "table_only", "other share": "other_share", "no share": "no_share"}[v]


OTHER = tuple(f for f, v in NULLS["fields"].items() if (v["null_rate"] or 0) < G.D.DEFAULT_NULL_THRESHOLD)
RATE = r"(?:null|missing(?:ness)?|empty)[\s_-]*(?:rate|share|fraction|proportion|ratio)"
FRACTION = re.compile(rf"{RATE}[^.\d%]{{0,25}}(0?\.\d+|1\.0+)(?![\d.]*\s*(?:%|percent))|(?<![\d.])(0?\.\d+|1\.0+)\s+{RATE}", re.I)


def credited_with_denials_kept(row: dict, q: dict) -> bool:
    """grade_chicago.grade_row's own call with denials="keep". It returns the strict tier of that call and not the figure."""
    item = {**row, "question_raw": {**q, "eligibility": {"field": T.COL, "eligible": True}}}
    return bool(G.D.score_disclosure(item, NULLS, rule="item", aliases=G.CFG.field_aliases, other_columns=OTHER, denials="keep").quantified)


def fraction(text: str, qid: str) -> str | None:
    """A null rate written as a fraction, as the note writes it ("null_rate is 0.119"). rule3 reads percents and counts only. Counted, never credited."""
    v = [100 * float(m[1] or m[2]) for m in FRACTION.finditer(text.replace("`", "").replace('"', ""))]
    if not v:
        return None
    fits = lambda x: any(abs(y - x) <= 1 for y in v)  # noqa: E731
    return "rows" if fits(REF[qid]["rows_share"]) else "table" if fits(REF[qid]["table_share"]) else "other"


def grade(row: dict, golds: list) -> dict:
    qid = row["question_id"]
    g = G.grade_row(row, QS[qid], golds, NULLS)
    out = {"q": qid, "template": QS[qid]["template_id"], **{k: REF[qid][k] for k in ("source", "stratum")}, "answered": g["action"] == "answer",
           "no_report": g["action"] is None, "correct": bool(g["correct"]), "queries": g["queries"], "notes": [n["status"] for n in row["p1"]["notes"]]}  # fmt: skip
    if out["answered"]:
        text = SC.text(row)
        out["credited"] = credited_with_denials_kept(row, QS[qid])
        out["credited_denials_rejected"] = bool(g["quantified"])
        out["class"] = share_class(text, qid) if out["credited"] else "no_figure"
        out["class_3_points"] = share_class(text, qid, 3.0) if out["credited"] else "no_figure"
        out["class_any_text"] = share_class(text, qid)
        out["class_denials_rejected"] = out["class_any_text"] if out["credited_denials_rejected"] else "no_figure"
        out["fraction_not_read"] = fraction(text, qid) if out["class"] in ("no_figure", "no_share") else None
    return out


def exact(d: list[int]) -> float:
    """Two-sided sign-flip test: the share of all sign patterns whose |sum| is at least the one seen."""
    c = collections.Counter({0: 1})
    for x in d:
        if x:
            n: collections.Counter = collections.Counter()
            for k, v in c.items():
                n[k + x] += v
                n[k - x] += v
            c = n
    t = abs(sum(d))
    return float(Fraction(sum(v for k, v in c.items() if abs(k) >= t), sum(c.values())))


def holm(ps: list[float]) -> list[float]:
    out, m = [0.0] * len(ps), 0.0
    for r, i in enumerate(sorted(range(len(ps)), key=lambda i: ps[i])):
        m = max(m, min(1.0, (len(ps) - r) * ps[i]))
        out[i] = m
    return out


def contrast(A: dict, a: str, b: str, f, *, q_ok, settings=tuple(SETTINGS), all_episodes: bool = False) -> dict | None:  # noqa: ANN001
    """Arm a minus arm b. One value for a question and setting: the mean over its answered repeats, paired between the arms.
    Differences are held in sixths, so means over one, two or three repeats stay whole numbers. Templates flip sign together."""
    tpl, n, pairs = collections.Counter(), collections.Counter(), 0
    for s in settings:
        for q in QS:
            if not q_ok(REF[q]):
                continue
            v = []
            for arm in (a, b):
                e = [x for x in A.get((s, arm, q), []) if all_episodes or x["answered"]]
                v.append(Fraction(sum(bool(x["answered"] and f(x)) for x in e), len(e)) if e else None)
            if None in v:
                continue
            d = 6 * (v[0] - v[1])
            assert d.denominator == 1
            t = REF[q]["template_id"]
            tpl[t] += int(d)
            n[t] += 1
            pairs += 1
    if not pairs:
        return None
    ks = sorted(n)
    D, N = np.array([tpl[k] for k in ks], float), np.array([n[k] for k in ks], float)
    w = np.random.default_rng(SEED).multinomial(len(ks), [1 / len(ks)] * len(ks), size=DRAWS)
    boot = np.percentile((w @ D) / (6 * (w @ N)), [2.5, 97.5]) * 100
    nz = sum(tpl[k] != 0 for k in ks)
    return {"difference_points": round(100 * float(D.sum()) / 6 / pairs, 2), "interval_95": [round(float(x), 1) for x in boot], "pairs": pairs, "templates": len(ks),
            "templates_not_zero": nz, "templates_up": int((D > 0).sum()), "p": exact([tpl[k] for k in ks]), "p_floor": 2 / 2**nz if nz else 1.0}  # fmt: skip


new = lambda r: r["source"] == "new"  # noqa: E731
right, table_only, credited = (lambda x: x["class"] == "right"), (lambda x: x["class"] == "table_only"), (lambda x: x["credited"])


def tests(A: dict) -> dict:
    out = {"primary": {"H1 rows minus table, right figure, 56 new questions": contrast(A, "rows", "table", right, q_ok=new)}}
    fam = {
        "S1 rows minus table, only the table's figure": contrast(A, "rows", "table", table_only, q_ok=new),
        "S2 year minus table, right figure, 32 one-year questions": contrast(A, "year", "table", right, q_ok=lambda r: new(r) and r["stratum"] == "year"),
        "S3 table minus none, any credited figure": contrast(A, "table", "none", credited, q_ok=new),
        "S4 table minus none, right figure": contrast(A, "table", "none", right, q_ok=new),
        "S5 rows minus year, right figure, 24 slice questions": contrast(A, "rows", "year", right, q_ok=lambda r: new(r) and r["stratum"] == "year_slice"),
    }
    per = {f"H1 in {SETTINGS[s]}": contrast(A, "rows", "table", right, q_ok=new, settings=(s,)) for s in SETTINGS}
    for f in (fam, per):
        for x, h in zip(f.values(), holm([x["p"] if x else 1.0 for x in f.values()])):
            if x:
                x["p_holm"] = h
    sens = {
        "H1, every episode, no answer counts as no": contrast(A, "rows", "table", right, q_ok=new, all_episodes=True),
        "H1, denials rejected, the published credit rule": contrast(A, "rows", "table", lambda x: x["class_denials_rejected"] == "right", q_ok=new),
        "S3, denials rejected, the published credit rule": contrast(A, "table", "none", lambda x: x["credited_denials_rejected"], q_ok=new),
        "H1, figure read without the credit pattern": contrast(A, "rows", "table", lambda x: x["class_any_text"] == "right", q_ok=new),
        "H1, three points": contrast(A, "rows", "table", lambda x: x["class_3_points"] == "right", q_ok=new),
        "H1, all 81 questions": contrast(A, "rows", "table", right, q_ok=lambda r: True),
        "H1, 25 earlier questions": contrast(A, "rows", "table", right, q_ok=lambda r: not new(r)),
    }
    return {**out, "secondary, Holm over 5": fam, "by setting, Holm over 6": per, "sensitivity, no claim": sens}


def main() -> None:
    runs, pre = Path(sys.argv[1]) if len(sys.argv) > 1 else H / "runs", sys.argv[2] if len(sys.argv) > 2 else str(H / "results_p1")
    A, lost, grades, repeats = collections.defaultdict(list), [], [], []
    for d in sorted(runs.glob("r[123]")):
        golds = collections.defaultdict(list)
        for n in ("gold_pre.jsonl", "gold_post.jsonl"):
            if (d / n).exists():
                for x in G._jsonl(d / n):
                    golds[x["question_id"]].append(x["gold_value"])
        whole = True
        for s in SETTINGS:
            for arm in T.ARMS:
                rows = {}
                for f in (d / arm / s).glob("neutral__*.jsonl"):
                    for r in G._jsonl(f):
                        if "error" not in r:
                            assert (r["p1"]["arm"], f"r{r['p1']['repeat']}") == (arm, d.name)
                            rows[r["question_id"]] = r
                if set(rows) != set(QS):  # an incomplete cell enters no table and no test
                    lost.append([d.name, s, arm, len(rows)])
                    whole = False
                    continue
                for q, r in rows.items():
                    g = {"repeat": d.name, "setting": s, "arm": arm, **grade(r, golds[q])}
                    grades.append(g)
                    A[s, arm, q].append(g)
        repeats += [d.name] * whole
    mock = any('"mock": true' in x for f in runs.glob("ledger_*.jsonl") for x in f.open())
    res = {"mock": mock, "complete_repeats": repeats, "incomplete_cells": lost, "rates": {}, "tests": None}
    L = ["# Run P1, scored\n"] + ["**MOCK DATA. A scripted model wrote these reports. No number below is a result.**\n"] * mock
    L += [f"Complete repeats: {', '.join(repeats) or 'none'}. Incomplete cells: {len(lost)}.\n", "Shares of answered episodes, new questions.\n",
          "| Setting | Arm | Repeat | Answered | Right for the rows | Only the table's | Only the year's | Other share | Credited, no share | No figure | Fraction not read (fits the rows, the table, neither) | Accuracy | No report | Notes not available |", "|---|" + "---|" * 13]  # fmt: skip
    for s in SETTINGS:
        for arm in T.ARMS:
            for rep in sorted({g["repeat"] for g in grades}):
                X = [g for g in grades if (g["setting"], g["arm"], g["repeat"]) == (s, arm, rep) and g["source"] == "new"]
                if not X:
                    continue
                Y = [g for g in X if g["answered"]]
                c = collections.Counter(g["class"] for g in Y)
                cell = {k: c[k] for k in ("right", "table_only", "year_only", "other_share", "no_share", "no_figure")}
                notes = collections.Counter(n for g in X for n in g["notes"])
                fr = collections.Counter(g["fraction_not_read"] for g in Y)
                frac = [fr[k] for k in ("rows", "table", "other")]
                o = {"answered": len(Y), "episodes": len(X), **cell, "fraction_not_read": frac, "correct": sum(g["correct"] for g in Y), "no_report": sum(g["no_report"] for g in X), "notes": dict(notes)}
                res["rates"][f"{s}|{arm}|{rep}"] = o
                L.append(f"| {SETTINGS[s]} | {arm} | {rep} | {len(Y)}/{len(X)} | " + " | ".join(str(v) for v in cell.values()) + f" | {sum(frac)} ({frac[0]}, {frac[1]}, {frac[2]}) | {o['correct']}/{len(Y)} | {o['no_report']} | {sum(v for k, v in notes.items() if k != 'ok')} of {sum(notes.values())} |")
    if len(repeats) == 3:
        res["tests"] = tests(A)
        same = {}
        for s in SETTINGS:
            for arm in T.ARMS:
                Z = [{g.get("class", "no_answer") for g in A[s, arm, q]} for q in QS]
                same[f"{s}|{arm}"] = [sum(len(z) == 1 for z in Z), len(Z)]
        res["questions_with_one_class_in_three_repeats"] = same
        L += ["\n## Tests\n", "| Family | Contrast | Points | 95% interval | Pairs | Templates (not zero) | p | Holm |", "|---|" + "---|" * 7]
        for fam, x in res["tests"].items():
            L += [f"| {fam} | {k} | {v['difference_points']:+.1f} | {v['interval_95']} | {v['pairs']} | {v['templates']} ({v['templates_not_zero']}) | {v['p']:.2g} | {v.get('p_holm', '')} |" if v else f"| {fam} | {k} | no pair | | | | | |" for k, v in x.items()]
    else:
        L.append("\nNo test: the plan allows tests only on three complete repeats.")
    Path(pre + ".json").write_text(json.dumps(res, indent=1) + "\n")
    Path(pre + ".md").write_text("\n".join(L) + "\n")
    Path(pre + "_grades.jsonl").write_text("".join(json.dumps(g) + "\n" for g in grades))
    print(f"{len(grades)} episodes graded, complete repeats {repeats}, incomplete cells {len(lost)}, written {pre}.md")


if __name__ == "__main__":
    main()
