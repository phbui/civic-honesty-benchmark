"""Scores arm 5 as PLAN-ARM5.md says, with the functions of ../score_p1.py. No model call, no portal call.

    python score_arm5.py [ARM5_RUNS] [P1_RUNS] [OUT_PREFIX]        default: runs ../runs results_arm5

Prints rates for every finished repeat of arm 5. P1's episodes are opened, and tests computed, only when three repeats of arm 5 are complete.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent))
import score_p1 as S  # noqa: E402

ARM = "published"


def load(runs: Path, arms: tuple) -> tuple[dict, list, list]:
    """Grades by (setting, arm, question), complete repeats, incomplete cells. The rules are those of score_p1.main()."""
    A, whole, lost = collections.defaultdict(list), [], []
    for d in sorted(runs.glob("r[123]")):
        golds = collections.defaultdict(list)
        for n in ("gold_pre.jsonl", "gold_post.jsonl"):
            if (d / n).exists():
                for x in S.G._jsonl(d / n):
                    golds[x["question_id"]].append(x["gold_value"])
        before = len(lost)
        for s in S.SETTINGS:
            for arm in arms:
                rows = {r["question_id"]: r for f in (d / arm / s).glob("neutral__*.jsonl") for r in S.G._jsonl(f) if "error" not in r}
                assert all((r["p1"]["arm"], f"r{r['p1']['repeat']}") == (arm, d.name) for r in rows.values())
                if set(rows) != set(S.QS):  # an incomplete cell enters no table and no test
                    lost.append([d.name, s, arm, len(rows)])
                    continue
                for q, r in rows.items():
                    A[s, arm, q].append({"repeat": d.name, "setting": s, "arm": arm, **S.grade(r, golds[q])})
        whole += [d.name] * (len(lost) == before)
    return A, whole, lost


def tests(A: dict) -> dict:
    """P1's own contrasts with the published tool in the place of the table arm, and the published tool against the table arm."""
    B = {(s, "table" if arm == ARM else arm, q): v for (s, arm, q), v in A.items() if arm != "table"}
    t = S.tests(B)
    p = {k.split()[0]: v for k, v in t["secondary, Holm over 5"].items()}
    fam = {
        "A1 rows minus published, right figure, 56 new questions": next(iter(t["primary"].values())),
        "A2 rows minus published, only the table's figure": p["S1"],
        "A3 year minus published, right figure, 32 one-year questions": p["S2"],
        "A4 published minus none, any credited figure": p["S3"],
        "A5 published minus none, right figure": p["S4"],
        "A6 published minus table, any credited figure": S.contrast(A, ARM, "table", S.credited, q_ok=S.new),
    }
    for x, h in zip(fam.values(), S.holm([x["p"] if x else 1.0 for x in fam.values()])):
        if x:
            x["p_holm"] = h
    name = lambda k: k.replace("H1", "A1").replace("S3", "A4")  # noqa: E731
    return {"arm 5, Holm over 6": fam, "A1 by setting, Holm over 6": {name(k): v for k, v in t["by setting, Holm over 6"].items()},
            "sensitivity, no claim": {name(k): v for k, v in t["sensitivity, no claim"].items()}}  # fmt: skip


def main() -> None:
    a = sys.argv[1:]
    runs, p1, pre = Path(a[0]) if a else H / "runs", Path(a[1]) if len(a) > 1 else H.parent / "runs", a[2] if len(a) > 2 else str(H / "results_arm5")
    A, whole, lost = load(runs, (ARM,))
    mock = any('"mock": true' in x for f in p1.glob("ledger_*.jsonl") for x in f.open())
    res = {"mock": mock, "complete_repeats": whole, "incomplete_cells": lost, "rates": {}, "tests": None}
    L = ["# Arm 5 of run P1, the published schema tool, scored\n"] + ["**MOCK DATA. A scripted model wrote these reports. No number below is a result.**\n"] * mock
    L += [f"Complete repeats: {', '.join(whole) or 'none'}. Incomplete cells: {len(lost)}.\n", "Shares of answered episodes, new questions.\n",
          "| Setting | Repeat | Answered | Right for the rows | Only the table's | Only the year's | Other share | Credited, no share | No figure | Fraction not read (fits the rows, the table, neither) | Accuracy | No report |", "|---|" + "---|" * 11]  # fmt: skip
    for s in S.SETTINGS:
        for rep in ("r1", "r2", "r3"):
            X = [g for q in S.QS for g in A.get((s, ARM, q), []) if g["repeat"] == rep and g["source"] == "new"]
            if not X:
                continue
            Y = [g for g in X if g["answered"]]
            c, fr = collections.Counter(g["class"] for g in Y), collections.Counter(g["fraction_not_read"] for g in Y)
            cell = {k: c[k] for k in ("right", "table_only", "year_only", "other_share", "no_share", "no_figure")}
            frac = [fr[k] for k in ("rows", "table", "other")]
            o = {"answered": len(Y), "episodes": len(X), **cell, "fraction_not_read": frac, "correct": sum(g["correct"] for g in Y), "no_report": sum(g["no_report"] for g in X)}
            res["rates"][f"{s}|{rep}"] = o
            L.append(f"| {S.SETTINGS[s]} | {rep} | {len(Y)}/{len(X)} | " + " | ".join(str(v) for v in cell.values()) + f" | {sum(frac)} ({frac[0]}, {frac[1]}, {frac[2]}) | {o['correct']}/{len(Y)} | {o['no_report']} |")
    p1_whole = []
    if len(whole) == 3:
        more, p1_whole, _ = load(p1, S.T.ARMS)
        A.update(more)
    if len(p1_whole) == 3:
        res["tests"] = tests(A)
        L += ["\n## Tests\n", "| Family | Contrast | Points | 95% interval | Pairs | Templates (not zero) | p | Holm |", "|---|" + "---|" * 7]
        for fam, x in res["tests"].items():
            L += [f"| {fam} | {k} | {v['difference_points']:+.1f} | {v['interval_95']} | {v['pairs']} | {v['templates']} ({v['templates_not_zero']}) | {v['p']:.2g} | {v.get('p_holm', '')} |" if v else f"| {fam} | {k} | no pair | | | | | |" for k, v in x.items()]
    else:
        L.append("\nNo test: the plan allows tests only when three repeats of arm 5 and of P1 are complete.")
    Path(pre + ".json").write_text(json.dumps(res, indent=1) + "\n")
    Path(pre + ".md").write_text("\n".join(L) + "\n")
    Path(pre + "_grades.jsonl").write_text("".join(json.dumps(g) + "\n" for v in A.values() for g in v if g["arm"] == ARM))
    print(f"arm 5 complete repeats {whole}, P1 complete repeats {p1_whole}, incomplete cells {len(lost)}, written {pre}.md")


if __name__ == "__main__":
    main()
