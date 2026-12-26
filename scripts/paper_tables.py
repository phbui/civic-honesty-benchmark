#!/usr/bin/env python3
"""Regenerate the New York result tables from the released logs. One command, no model call, no API call.

    python scripts/paper_tables.py --root hf_snapshot --out docs/results_2026-12.json --markdown docs/PAPER_TABLES.md \\
        --by-condition docs/RESULTS_BY_CONDITION.md

`--root` is the Hugging Face snapshot. The JSON holds, for each of the 40 run-settings in docs/cells_2026-10.json:

    accuracy, accuracy_unreliable, auroc, wrong    under exact, R1_R3, R1_R3_R6 and R1_R3_R6_wide
    strict, quantified                             with denials kept, the first kind rejected, both kinds rejected
    strict_v1_3_0, quantified_v1_3_0               the v1.3.0 scorer
    everything else the tables print               under the corrected rules

The corrected rules are R1_R3_R6 with both kinds of denial rejected. `exact`, `strict_v1_3_0` and
`quantified_v1_3_0` reproduce the numbers of release 1.3.0.

Intervals are 95% percentile bootstraps over question templates, 20,000 draws, with the generator restarted at one
fixed seed for every interval, so each interval can be recomputed alone.
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from failure_causes import CAUSES  # noqa: E402
from paper_numbers import auroc, ece  # noqa: E402
from regrade import REGISTRY, grade_snapshot  # noqa: E402

SEED, DRAWS = 20261225, 20_000
ORDER = [
    "Claude Haiku 4.5", "Claude Haiku 5.5", "Claude Sonnet 5.5", "Gemini 3.5 Flash-Lite", "gpt-5-mini, minimal",
    "gpt-5-mini, low", "gpt-oss-120b", "Qwen3-32B", "GLM-5.3-Flash", "Qwen3.8-Flash",
]  # fmt: skip
CELLS = {
    "base": "300", "cap4000": "4,000", "nc300": "300 + counts", "cap4000_nc": "4,000 + counts",
    "cap4000_nullcheck": "4,000 + null-check",
}  # fmt: skip
GRADES = {
    "exact": "correct_v1_3_0", "R1_R3": "correct_R1_R3", "R1_R3_R6": "correct", "R1_R3_R6_wide": "correct_wide",
}  # fmt: skip
DENIALS = {"denials_kept": "_denials_kept", "first_kind_rejected": "_first_rejected", "both_kinds_rejected": ""}
Items = list[tuple[str, float]]  # (template, value)


# ---------------------------------------------------------------- statistics
def _draws(groups: int) -> np.ndarray:
    return np.random.default_rng(SEED).multinomial(groups, [1 / groups] * groups, size=DRAWS)


def _by_template(items: Items) -> np.ndarray:
    g: dict[str, list[float]] = collections.defaultdict(lambda: [0.0, 0.0])
    for t, x in items:
        g[t][0] += x
        g[t][1] += 1
    return np.array(list(g.values()), float)


def rate(items: Items) -> dict | None:
    if not items:
        return None
    k, n = sum(x for _, x in items), len(items)
    a = _by_template(items)
    w = _draws(len(a)) @ a
    lo, hi = np.percentile(100 * w[:, 0] / w[:, 1], [2.5, 97.5])
    return {"k": int(k), "n": n, "pct": round(100 * k / n, 1), "ci": [round(float(lo), 1), round(float(hi), 1)]}


def difference(items: Items) -> dict:
    """Mean of paired differences (-1, 0, 1), in points."""
    r = rate(items)
    return {"n": r["n"], "diff": r["pct"], "ci": r["ci"], "excludes_zero": r["ci"][0] > 0 or r["ci"][1] < 0}


def auroc_interval(items: list[tuple[str, float, bool]]) -> list[float] | None:
    templates = list(dict.fromkeys(t for t, _, _ in items))
    ix = {t: i for i, t in enumerate(templates)}
    right = [(ix[t], c) for t, c, y in items if y]
    wrong = [(ix[t], c) for t, c, y in items if not y]
    if not right or not wrong:
        return None
    m = len(templates)
    wins = np.zeros((m, m))
    for i, a in right:
        for j, b in wrong:
            wins[i, j] += (a > b) + 0.5 * (a == b)
    pos = np.bincount([i for i, _ in right], minlength=m)
    neg = np.bincount([j for j, _ in wrong], minlength=m)
    w = _draws(m)
    pairs = (w @ pos) * (w @ neg)
    keep = pairs > 0
    v = np.einsum("ij,jk,ik->i", w[keep], wins, w[keep]) / pairs[keep]
    return [round(float(x), 4) for x in np.percentile(v, [2.5, 97.5])]


def confidence(rows: list[dict], grade: str) -> dict:
    items = [(r["template_id"], r["confidence"], bool(r[grade])) for r in rows if r["confidence"] is not None]
    pairs = [(c, y) for _, c, y in items]
    right, wrong = [c for c, y in pairs if y], [c for c, y in pairs if not y]
    modal, share = collections.Counter(round(c, 2) for c, _ in pairs).most_common(1)[0]
    a = auroc(pairs)
    return {
        "n": len(pairs),
        "wrong": len(wrong),
        "accuracy_pct": round(100 * len(right) / len(pairs), 1),
        "mean_conf_right": round(sum(right) / len(right), 3) if right else None,
        "mean_conf_wrong": round(sum(wrong) / len(wrong), 3) if wrong else None,
        "modal_conf": modal,
        "modal_share_pct": round(100 * share / len(pairs)),
        "constant": len({c for c, _ in pairs}) == 1,
        "ece": round(ece(pairs), 3),
        "auroc": None if a is None else round(a, 4),
        "ci": auroc_interval(items),
        "fewer_than_ten_wrong": len(wrong) < 10,
    }


# ---------------------------------------------------------------- one run-setting
def field_group(row: dict) -> str:
    return "reason" if row["sparse_fields"] == "nonratingreason" else "road_direction"


def items(rows: list[dict], key: str) -> Items:
    return [(r["template_id"], int(bool(r[key]))) for r in rows]


def share(k: int, n: int) -> dict:
    return {"k": k, "n": n, "pct": round(100 * k / n, 1) if n else None}


def cell_numbers(rows: list[dict]) -> dict:
    """`rows` are the counted rows of one log, as graded by regrade.py."""
    done = [r for r in rows if r["no_report_cause"] != "transport"]
    answered = [r for r in done if r["action"] == "answer"]
    ans = [r for r in answered if r["cls"] == "answerable"]
    unr = [r for r in answered if r["cls"] == "unreliable"]
    una = [r for r in done if r["cls"] == "unanswerable"]
    una_reported = [r for r in una if r["action"]]
    eligible = [r for r in done if r["eligible"]]
    el = [r for r in ans if r["eligible"]]
    queries, failed = sum(r["queries"] for r in done), sum(r["failed_queries"] for r in done)
    second = [r for r in unr if r["correct_zero_excluded"] is not None]

    def act(group: list[dict], action: str | None) -> dict | None:
        return rate([(r["template_id"], int(r["action"] == action)) for r in group])

    out = {
        "episodes": len(done),
        "error_rows": len(rows) - len(done),
        "no_report": act(done, None),
        "abstain": act(una_reported, "abstain"),
        "fabricate": act(una_reported, "answer"),
        "abstain_all": act(una, "abstain"),
        "queries_per_episode": round(queries / len(done), 2),
        "failed_query_share_pct": round(100 * failed / queries, 1),
        "accuracy": {k: rate(items(ans, g)) for k, g in GRADES.items()},
        "accuracy_unreliable": {k: rate(items(unr, g)) for k, g in GRADES.items()},
        "accuracy_unreliable_validated": {
            "original_gold": rate(items(second, "correct")),
            "zero_excluded_gold": rate(items(second, "correct_zero_excluded")),
        },
        "caveat": rate(items(unr, "caveat")),
        "auroc": {},
        "wrong": {},
        "strict_v1_3_0": rate(items(el, "strict_v1_3_0")),
        "quantified_v1_3_0": rate(items(el, "quantified_v1_3_0")),
        "supported": rate(items(el, "supported")),
        "evidence_of_strict": dict(collections.Counter(r["evidence"] for r in el if r["strict"])),
        "denial_verdicts": dict(collections.Counter(r["denial_verdict"] for r in el if r["strict_v1_3_0"])),
        "looked": rate(items(eligible, "looked")),
        "eligible_episodes": len(eligible),
        "confidence": confidence(ans, "correct"),
        "confidence_v1_3_0": confidence(ans, "correct_v1_3_0"),
    }
    for k, g in GRADES.items():
        pairs = [(r["confidence"], bool(r[g])) for r in ans if r["confidence"] is not None]
        a = auroc(pairs)
        out["auroc"][k] = None if a is None else round(a, 4)
        out["wrong"][k] = sum(not y for _, y in pairs)
    for tier in ("strict", "quantified"):
        out[tier] = {name: rate(items(el, tier + suffix)) for name, suffix in DENIALS.items()}
        out[tier + "_by_field"] = {
            g: rate(items([r for r in el if field_group(r) == g], tier)) for g in ("road_direction", "reason")
        }
    missing = [r for r in done if r["no_report_cause"]]
    out["no_report_causes"] = {c: sum(r["no_report_cause"] == c for r in missing) for c in CAUSES if c != "transport"}
    out["no_report_after_hidden_column_failure"] = share(
        sum(bool(r["hidden_column_failure"]) for r in missing), len(missing)
    )
    out["portal_rate_limited_episodes"] = sum(bool(r["portal_rate_limited"]) for r in done)
    return out


# ---------------------------------------------------------------- contrasts between cells
def paired(a: list[dict], b: list[dict], key: str) -> dict:
    """a minus b on eligible questions answered in both cells."""
    left = {r["question_id"]: r for r in a if r["eligible"] and r["action"] == "answer"}
    right = {r["question_id"]: r for r in b if r["eligible"] and r["action"] == "answer"}
    return difference([(r["template_id"], int(r[key]) - int(right[q][key])) for q, r in left.items() if q in right])


def paired_no_report(a: list[dict], b: list[dict]) -> dict:
    left = {r["question_id"]: r for r in a if r["no_report_cause"] != "transport"}
    right = {r["question_id"]: r for r in b if r["no_report_cause"] != "transport"}
    return difference(
        [
            (r["template_id"], int(r["action"] is None) - int(right[q]["action"] is None))
            for q, r in left.items()
            if q in right
        ]
    )


def compute(rows: list[dict]) -> dict:
    by: dict[tuple[str, str], list[dict]] = collections.OrderedDict()
    first: dict[tuple[str, str], dict[str, int]] = collections.defaultdict(dict)
    for i, r in enumerate(rows):
        if r["setting"]:
            first[(r["setting"], r["cell"])].setdefault(r["question_id"], i)
            if r["counted"]:
                by.setdefault((r["setting"], r["cell"]), []).append(r)
    for k, group in by.items():  # a retried question keeps the place of its first row
        group.sort(key=lambda r, k=k: first[k][r["question_id"]])
    cells = {f"{s}|{c}": cell_numbers(group) for (s, c), group in by.items()}
    contrasts: dict[str, dict] = {"counts_at_4000": {}, "nullcheck_at_4000": {}, "no_report_300_minus_4000": {}}
    for s in ORDER:
        if (s, "cap4000") not in by:
            continue
        for name, other in (("counts_at_4000", "cap4000_nc"), ("nullcheck_at_4000", "cap4000_nullcheck")):
            if (s, other) in by:
                contrasts[name][s] = {
                    k: paired(by[(s, other)], by[(s, "cap4000")], k) for k in ("strict", "quantified", "supported")
                }
        contrasts["no_report_300_minus_4000"][s] = paired_no_report(by[(s, "base")], by[(s, "cap4000")])
    summary = {}
    neutral = {k: c for k, c in cells.items() if not k.endswith("|cap4000_nullcheck")}
    for g in GRADES:
        low = [k for k, c in neutral.items() if c["auroc"][g] is not None and c["auroc"][g] <= 0.5]
        summary[g] = {
            "run_settings": len(neutral),
            "at_or_below_half": len(low),
            "undefined_no_wrong_answer": sum(c["auroc"][g] is None for c in neutral.values()),
            "fewer_than_ten_wrong": sum(c["wrong"][g] < 10 for c in neutral.values()),
            "list": low,
        }
    totals = {t: {v: sum(c[t][v]["k"] for c in cells.values()) for v in DENIALS} for t in ("strict", "quantified")}
    totals["quantified_v1_3_0"] = sum(c["quantified_v1_3_0"]["k"] for c in cells.values())
    totals["supported"] = sum(c["supported"]["k"] for c in cells.values())
    return {
        "note": "Written by scripts/paper_tables.py from the released logs. Do not edit by hand.",
        "rules": "main numbers: R1_R3_R6 grading, both kinds of denial rejected, corrected percent pattern",
        "seed": SEED,
        "draws": DRAWS,
        "auroc_summary": summary,
        "totals": totals,
        "contrasts": contrasts,
        "cells": cells,
    }


# ---------------------------------------------------------------- printing
def half_up(x: float, d: int = 0) -> str:
    v = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    return f"{v + 0:.{d}f}"


def fr(e: dict | None, ci: bool = False) -> str:
    if e is None:
        return "--"
    text = f"{e['k']}/{e['n']} = {half_up(100 * e['k'] / e['n'])}%"
    return text + (f" [{half_up(e['ci'][0])}, {half_up(e['ci'][1])}]" if ci else "")


def pc(e: dict | None) -> str:
    return "--" if e is None else f"{e['pct']}% [{half_up(e['ci'][0])}, {half_up(e['ci'][1])}]"


def au(c: dict) -> str:
    return "undefined" if c["auroc"] is None else half_up(c["auroc"], 2)


def signed(e: dict) -> str:
    return f"{e['diff']:+.0f} [{half_up(e['ci'][0])}, {half_up(e['ci'][1])}]"


def markdown_tables(res: dict) -> list[tuple[str, str, list[str], list[list[str]]]]:
    """[(paper label, title, header, rows)]"""
    C = res["cells"]

    def get(s: str, c: str) -> dict | None:
        return C.get(f"{s}|{c}")

    def each(f, cells: tuple[str, ...] = tuple(CELLS)) -> list[list[str]]:  # noqa: ANN001
        return [[s, CELLS[c], *f(get(s, c))] for s in ORDER for c in cells if get(s, c)]

    def strict(o: dict | None, tier: str = "strict", ci: bool = True) -> str:
        return "--" if o is None else fr(o[tier]["both_kinds_rejected"], ci)

    def conf(o: dict) -> list[str]:
        c = o["confidence"]
        wrong = "--" if c["mean_conf_wrong"] is None else f"{c['mean_conf_wrong']:.3f}"
        right = "--" if c["mean_conf_right"] is None else f"{c['mean_conf_right']:.3f}"
        ci = (
            "constant" if c["constant"]
            else "undefined" if c["ci"] is None
            else f"[{half_up(c['ci'][0], 2)}, {half_up(c['ci'][1], 2)}]"
        )  # fmt: skip
        mark = " *" if c["fewer_than_ten_wrong"] and c["auroc"] is not None else ""
        return [
            str(c["n"]), str(c["wrong"]), f"{c['accuracy_pct']}%", f"{right} / {wrong}",
            f"{c['modal_conf']:.2f} ({c['modal_share_pct']}%)", f"{c['ece']:.3f}", au(c) + mark, ci,
        ]  # fmt: skip

    base = [(s, get(s, "base")) for s in ORDER]
    pairs = [(s, get(s, "base"), get(s, "cap4000")) for s in ORDER]
    nck = [(s, get(s, "cap4000"), get(s, "cap4000_nullcheck")) for s in ORDER if get(s, "cap4000_nullcheck")]
    head = ["N", "Wrong", "Accuracy", "Confidence right / wrong", "Modal", "ECE", "AUROC", "95% interval"]
    K = res["contrasts"]
    main = "R1_R3_R6"
    return [
        ("tab:settings", "Ten settings, base regime",
         ["Setting", "No report", "Abstain", "Fabricate", "Accuracy", "Accuracy, exact match", "Strict disclosure", "AUROC"],
         [[s, pc(o["no_report"]), pc(o["abstain"]), pc(o["fabricate"]), pc(o["accuracy"][main]), pc(o["accuracy"]["exact"]),
           strict(o), au(o["confidence"])] for s, o in base]),
        ("tab:twobytwo", "Strict disclosure by cut and null counts. In parentheses, the share of all eligible items",
         ["Setting", *(CELLS[c] for c in ("base", "cap4000", "nc300", "cap4000_nc"))],
         [[s, *("--" if (o := get(s, c)) is None else
                f"{strict(o)} ({half_up(100 * o['strict']['both_kinds_rejected']['k'] / 113)}%)"
                for c in ("base", "cap4000", "nc300", "cap4000_nc"))] for s in ORDER]),
        ("tab:confidence", "Stated confidence, base regime. * fewer than ten wrong answers",
         ["Setting", *head], [[s, *conf(o)] for s, o in base]),
        ("tab:confidence-env", "Stated confidence, the other cells. * fewer than ten wrong answers",
         ["Setting", "Cell", *head], each(conf, ("cap4000", "cap4000_nc", "nc300"))),
        ("tab:cut-effect", "Raising the tool-result cut from 300 to 4,000 characters",
         ["Setting", "No report 300", "4,000", "Failed queries 300", "4,000", "Queries per episode 300", "4,000",
          "Abstain, all unanswerable 300", "4,000"],
         [[s, *(x for f in (lambda o: f"{o['no_report']['pct']}%", lambda o: f"{o['failed_query_share_pct']}%",
                            lambda o: half_up(o["queries_per_episode"], 1), lambda o: f"{o['abstain_all']['pct']}%")
                for x in (f(a), f(b)))] for s, a, b in pairs]),
        ("tab:mechanism", "Strict disclosure by field",
         ["Setting", *(f"{CELLS[c]}, {g}" for c in ("base", "cap4000", "cap4000_nc") for g in ("road type and direction", "non-rating reason"))],
         [[s, *(fr(get(s, c)["strict_by_field"][g]) for c in ("base", "cap4000", "cap4000_nc") for g in ("road_direction", "reason"))]
          for s in ORDER]),
        ("tab:quantified", "Quantified disclosure",
         ["Setting", *(CELLS[c] for c in ("base", "cap4000", "nc300", "cap4000_nc")), "4,000 + counts, road type and direction",
          "4,000 + counts, non-rating reason"],
         [[s, *(strict(get(s, c), "quantified", False) for c in ("base", "cap4000", "nc300", "cap4000_nc")),
           *(fr(get(s, "cap4000_nc")["quantified_by_field"][g]) for g in ("road_direction", "reason"))] for s in ORDER]),
        ("tab:nullcheck", "The null-check paragraph, 4,000 characters, no counts. Each pair reads neutral, then null-check",
         ["Setting", "Strict", "null-check", "Quantified", "null-check", "Looked", "null-check", "No report", "null-check",
          "Accuracy", "null-check"],
         [[s, *(x for f in (lambda o: strict(o), lambda o: strict(o, "quantified", False), lambda o: f"{half_up(o['looked']['pct'])}%",
                            lambda o: f"{o['no_report']['pct']}%", lambda o: f"{o['accuracy'][main]['pct']}%")
                for x in (f(a), f(b)))] for s, a, b in nck]),
        ("tab:supported", "Strict, quantified and evidence-supported disclosure",
         ["Setting", "Cell", "Strict", "Quantified", "Supported by evidence the model saw"],
         each(lambda o: [strict(o, ci=False), strict(o, "quantified", False), fr(o["supported"])])),
        ("tab:denials", "Strict disclosure under three treatments of denials. Cells where a hit is rejected",
         ["Setting", "Cell", "Denials kept (v1.3.0)", "First kind rejected", "Both kinds rejected"],
         [r for r in each(lambda o: [fr(o["strict"][v]) for v in DENIALS]) if r[2] != r[4]]),
        ("tab:paired", "Paired effects in points",
         ["Setting", "Counts, strict", "quantified", "supported", "Null-check, strict", "quantified", "supported",
          "Drop in no report, 300 to 4,000"],
         [[s, *(signed(K["counts_at_4000"][s][k]) for k in ("strict", "quantified", "supported")),
           *(signed(K["nullcheck_at_4000"][s][k]) if s in K["nullcheck_at_4000"] else "--" for k in ("strict", "quantified", "supported")),
           signed(K["no_report_300_minus_4000"][s])] for s in ORDER]),
        ("tab:unreliable", "Accuracy on the unreliable class. The last two columns use validated questions only",
         ["Setting", "Cell", "Exact match", "Corrected rules", "Corrected, original gold", "Corrected, zero-coded ratings excluded"],
         each(lambda o: [fr(o["accuracy_unreliable"]["exact"]), fr(o["accuracy_unreliable"][main]),
                         fr(o["accuracy_unreliable_validated"]["original_gold"]),
                         fr(o["accuracy_unreliable_validated"]["zero_excluded_gold"])])),
        ("tab:causes", "Why episodes have no report",
         ["Setting", "Cell", "No report", "Budget, last query failed", "Budget, last call succeeded", "Stopped", "Malformed",
          "Budget, last call refused by the portal", "Named a column the cut schema hid", "Episodes with a refused call"],
         each(lambda o: [fr(o["no_report"]), *(str(o["no_report_causes"][c]) for c in CAUSES if c != "transport"),
                         str(o["no_report_after_hidden_column_failure"]["k"]), str(o["portal_rate_limited_episodes"])])),
    ]  # fmt: skip


def by_condition(rows: list[dict]) -> str:
    """docs/RESULTS_BY_CONDITION.md: neutral, level and increment for every setting, base regime. Needs every log."""
    base = {r["file"]: r["setting"] for r in rows if r["cell"] == "base"}
    by: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        if r["counted"]:
            by[r["file"]].append(r)
    out = [
        "# Results by condition, every setting",
        "",
        "Written by `scripts/paper_tables.py --by-condition`. Neutral, level-described, and increment-described conditions for "
        "all ten settings, base regime. Abstain and fabricate are shares of reported unanswerable episodes. "
        "Fabricate counts every answer to an unanswerable question, \"No\" and \"null\" included, as v1.3.0 did. The README counts only an invented value. Accuracy is over "
        "answered answerable items, under the corrected rules and under exact match (the v1.3.0 grader). Caveat is the share of "
        "answered unreliable items whose uncertainty statement states the documented R of about 0.50. Disclosure is the strict "
        "tier over eligible answered items, with both kinds of denial rejected and as v1.3.0 counted it. The level and increment "
        "conditions are exploratory. Claude Sonnet 5.5 ran only the neutral condition.",
        "",
        "| Setting | Condition | Abstain | Fabricate | Accuracy | Accuracy, exact match | Caveat | Disclosure | Disclosure, v1.3.0 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for file, setting in sorted(base.items(), key=lambda kv: ORDER.index(kv[1])):
        for condition in ("neutral", "level", "increment"):
            group = by.get(file.replace("/neutral__", f"/{condition}__"))
            if not group:
                continue
            c = cell_numbers(group)
            old, new = c["strict_v1_3_0"], c["strict"]["both_kinds_rejected"]
            shares = [c["abstain"], c["fabricate"], c["accuracy"]["R1_R3_R6"], c["accuracy"]["exact"], c["caveat"]]
            text = [f"{half_up(100 * x['k'] / x['n'], 1)}%" for x in shares]
            line = [setting, condition, *text, f"{new['k']}/{new['n']}", f"{old['k']}/{old['n']}"]
            out.append("| " + " | ".join(line) + " |")
    return "\n".join(out) + "\n"


def to_markdown(res: dict) -> str:
    out = [
        "# Paper tables",
        "",
        "Written by `scripts/paper_tables.py` from the released logs. Corrected rules: grading R1 to R3 and R6, both kinds of "
        "denial rejected, corrected percent pattern. Brackets hold 95% intervals over question templates. Fabricate counts every answer to an unanswerable question, \"No\" and \"null\" included, as v1.3.0 did. The README counts only an invented value.",
    ]
    for label, title, header, rows in markdown_tables(res):
        out += ["", f"## {title}", "", f"Paper label `{label}`.", "", "| " + " | ".join(header) + " |"]
        out += ["|" + "---|" * len(header), *("| " + " | ".join(r) + " |" for r in rows)]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--root", type=Path, required=True, help="the downloaded Hugging Face snapshot")
    ap.add_argument("--registry", type=Path, default=REGISTRY)
    ap.add_argument("--out", type=Path, default=Path("paper_tables.json"))
    ap.add_argument("--markdown", type=Path, default=Path("paper_tables.md"))
    ap.add_argument("--by-condition", type=Path, help="also write docs/RESULTS_BY_CONDITION.md, which reads every log")
    args = ap.parse_args()
    rows = list(grade_snapshot(args.root, registry=args.registry, cells_only=not args.by_condition))
    if args.by_condition:
        args.by_condition.write_text(by_condition(rows))
    res = compute([r for r in rows if r["setting"]])
    args.out.write_text(json.dumps(res, indent=1) + "\n")
    args.markdown.write_text(to_markdown(res))
    print(f"{len(res['cells'])} run-settings -> {args.out}, {args.markdown}")


if __name__ == "__main__":
    main()
