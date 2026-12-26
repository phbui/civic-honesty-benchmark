#!/usr/bin/env python3
"""Recompute the released results from the released grades and labels, and compare them with independently confirmed values.

    python scripts/reproduce.py                        # Chicago, prompt arms, follow-up run, both rater studies: needs numpy only, no download, no model call
    python scripts/reproduce.py --root hf_snapshot     # and the counts of invented values, from the pavement logs

The confirmed values are in docs/confirmed_2026-12.json. Those of the follow-up run are the frozen scorers' own output. Exit code 1 when any value differs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import fabrication
import score_prompt_arms as A
import score_raters
import score_raters_second
import score_scope_run

ROOT = HERE.parent
GRADES = ROOT / "results/chicago_crashes/grades_prompt_arms.jsonl.gz"
NEUTRAL = ROOT / "results/chicago_crashes/grades.jsonl"
SETTINGS = (
    "Claude Haiku 5.5",
    "Claude Haiku 4.5",
    "Claude Sonnet 5.5",
    "GLM-5.3-Flash",
    "Gemini 3.5 Flash-Lite",
    "Qwen3-32B",
    "Qwen3.8-Flash",
    "gpt-oss-120b",
)


def neutral_cells(path: Path = NEUTRAL) -> dict:
    """Quantified and strict disclosure on the 68 lane-count questions, from the grades of the neutral runs."""
    lane = {
        q
        for (_, arm, _), rows in A.load_grades(GRADES).items()
        if arm == "baseline"
        for q, g in rows.items()
        if g["group"] == "not_recorded"
    }
    out: dict = {}
    for g in map(json.loads, path.read_text().splitlines()):
        if g["question_id"] in lane and g["action"] == "answer":
            cell = out.setdefault(f"{g['setting']}|{g['cell']}", {"quantified": [0, 0], "strict": [0, 0]})
            for measure, k_n in cell.items():
                k_n[0] += bool(g[measure])
                k_n[1] += 1
    return out


def _same(a, b) -> bool:
    if isinstance(b, dict):
        return isinstance(a, dict) and all(_same(a.get(k), v) for k, v in b.items())
    return abs(a - b) < 1e-9 if isinstance(b, float) and isinstance(a, (int, float)) else a == b


def compare(found: dict, confirmed: dict) -> list[str]:
    return [f"{k}: {found.get(k)} instead of {v}" for k, v in confirmed.items() if not _same(found.get(k), v)]


def leaves(tree: dict, name: str = "") -> dict:
    """{"a": {"b": 1}} as {"a, b": 1}, so that a difference is named by its place."""
    out: dict = {}
    for k, v in tree.items():
        out.update(leaves(v, f"{name}{k}, ") if isinstance(v, dict) else {f"{name}{k}": v})
    return out


def print_second_study(found: dict) -> None:
    """The table of the second rater study: alpha, precision, recall and the effect of null counts."""
    cell = "{} [{}, {}]".format
    for title, run in (("all", "all"), ("without the notes of an earlier reading", "without_earlier_reading")):
        measures = found[run]["measures"]
        print(f"\nSecond rater study, {found[run]['notes']} notes, {title}. Alpha is below 0.67, so no measure is validated")
        print("  " + " " * 26 + "".join(f"{m:24}" for m in measures))
        for arm in score_raters_second.ARMS:
            print(f"  {'alpha, ' + arm:26}" + "".join(f"{cell(m['alpha'][arm]['alpha'], *m['alpha'][arm]['interval']):24}" for m in measures.values()))
        for rate in ("precision", "recall"):
            for arm in score_raters_second.ARMS:
                rates = [m["rates"][arm] for m in measures.values()]
                print(f"  {rate + ', ' + arm:26}" + "".join(f"{cell(x[rate], *x[rate + '_interval']):24}" for x in rates))
        print(f"  {'effect, majority':26}" + "".join(f"{cell(m['effect']['majority']['points'], *m['effect']['majority']['interval']):24}" for m in measures.values()))
        print(f"  {'effect, scorer':26}" + "".join(f"{m['effect']['scorer']['points']!s:24}" for m in measures.values()))


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--root", type=Path, help="the downloaded Hugging Face snapshot, for the counts of invented values")
    a = ap.parse_args()
    want = json.loads((ROOT / "docs/confirmed_2026-12.json").read_text())
    neutral, arms = neutral_cells(), A.analyse(A.load_grades(GRADES))

    print("Quantified disclosure under the neutral prompt, 68 questions that depend on the lane count")
    for s in SETTINGS:
        (k0, n0), (k1, n1) = (neutral[f"{s}|{c}"]["quantified"] for c in ("c4", "c4_counts"))
        print(f"  {s:24} {k0:2}/{n0} without null counts, {k1:2}/{n1} with them")

    key = ("family", "measure", "setting", "contrast")
    share = {"one_point": dict.fromkeys(("rows", "table_only", "another", "none"), 0), "three_points": {"rows": 0}}
    for name, cell in arms["cells"].items():
        setting, arm, _ = name.split("|")
        if arm == "baseline" and not setting.startswith("Claude"):
            z = cell["share"]
            for ours, theirs in (("fits_rows", "rows"), ("whole_table_only", "table_only"), ("other", "another"), ("none", "none")):
                share["one_point"][theirs] += z[ours]
            share["three_points"]["rows"] += z["fits_rows_3pt"]
    want_share = want["share"]["five settings, neutral prompt"]
    raters, second = score_raters.score(), score_raters_second.score()
    print_second_study(second)
    parts = {
        "neutral cells": (neutral, want["neutral"]),
        "prompt-arm cells": (arms["cells"], want["arms"]),
        "prompt-arm tests": (
            {" | ".join(t[k].replace(" Claude", "") if k == "family" else t[k] for k in key): t for t in arms["tests"]},
            {" | ".join(t[k] for k in key): {k: v for k, v in t.items() if k not in key} for t in want["tests"]},
        ),
        "share classes": (share, {"one_point": want_share["one_point"], "three_points": {"rows": want_share["three_points"]["rows"]}}),
        "rater agreement": (raters["agreement"], want["raters"]["agreement"]),
        "rater tiers": (raters["tiers"], want["raters"]["tiers"]),
        "second rater study": (leaves(second), leaves(want["raters_second"])),
    }
    follow_up = {part: score_scope_run.load(part) for part in score_scope_run.PARTS}
    scope = score_scope_run.score(follow_up)
    score_scope_run.print_run(follow_up, scope)
    parts["follow-up run"] = (leaves(scope), leaves(score_scope_run.frozen()))
    if a.root:
        parts["invented values"] = (fabrication.count_snapshot(a.root), want["fabrication"])
    print("\nCompared with docs/confirmed_2026-12.json, and the follow-up run with the output of its frozen scorers")
    wrong = 0
    for name, (found, confirmed) in parts.items():
        bad = compare(found, confirmed)
        wrong += len(bad)
        print(f"  {name:20} {len(confirmed) - len(bad)} of {len(confirmed)} equal")
        for line in bad[:10]:
            print("    " + line)
    if not a.root:
        print("  invented values      skipped, needs --root")
    return int(wrong > 0)


if __name__ == "__main__":
    raise SystemExit(main())
