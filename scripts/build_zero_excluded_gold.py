#!/usr/bin/env python3
"""Rebuild data/nyc_pavement/gold_zero_excluded.jsonl. Needs pandas. Calls no API.

    python scripts/build_zero_excluded_gold.py --panel panel.csv --questions .../questions_canonical.jsonl \
        --gold-august .../groundtruth_canonical.jsonl --gold-october .../gold_2026-10-20.jsonl --out gold_zero_excluded.jsonl

`--panel` is a full export of the pavement table (6yyb-pb25) with at least the columns oftcode, inspection,
systemrating, boroughname, road_type, direction and onstreetna. The release does not redistribute the table.

Three methods. `identity`: borough counts, averages and shares follow by arithmetic from the original golds, because
those hold five rating bands per borough and so give the number of zeros. `zero cannot satisfy filter`: the question's
own filter already excludes zero. `cutoff`: the panel is cut at one inspection date per snapshot, and the question is
validated only if the same query with zeros kept reproduces the original gold.
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from decimal import Decimal as D
from decimal import InvalidOperation, getcontext
from pathlib import Path

BOROUGHS = ["Bronx", "Brooklyn", "Manhattan", "Queens", "Staten Island"]
CUTOFF = {"2026-08-03": "2026-07-31", "2026-10": "2026-09-30"}


def average(values) -> D | None:  # noqa: ANN001
    v = [D(z) for z in values]
    return sum(v) / len(v) if v else None


def as_decimal(v: object) -> D | None:
    try:
        return D(str(v))
    except InvalidOperation:
        return None


def same(a, b) -> bool:  # noqa: ANN001
    if isinstance(a, list):
        return any(same(k, b) for k in a)
    x, y = as_decimal(a), as_decimal(b)
    return abs(x - y) < D("1e-12") if x is not None and y is not None else str(a) == str(b)


def borough_identities(questions: list[dict], gold: dict) -> dict[str, dict]:
    known: dict[str, dict] = collections.defaultdict(dict)
    for q in questions:
        p, t, v = q["params"], q["template_id"], gold[q["id"]]
        b = p.get("borough")
        if t == "count_below_threshold":
            known[b][f"lt{p['threshold']}"] = int(v)
        elif t == "count_in_rating_range":
            known[b][f"r{p['lo']}"] = int(v)
        elif t == "avg_rating_by_borough":
            known[b]["avg"] = D(v)
        elif t.startswith("proportion"):
            known[b]["prop"] = D(v)
    out = {}
    for b in BOROUGHS:
        k = known[b]
        zeros = k["lt3"] - k["r1"]
        rated = k["r1"] + k["r3"] + k["r5"] + k["r7"] + k["r9"]
        n = rated + zeros
        assert k["lt5"] - k["r1"] - k["r3"] == zeros and k["lt7"] - k["r1"] - k["r3"] - k["r5"] == zeros, b
        assert abs(D(k["lt5"]) / n - k["prop"]) < D("1e-12"), b
        low = {3: k["r1"], 5: k["r1"] + k["r3"], 7: k["r1"] + k["r3"] + k["r5"]}
        out[b] = {
            "avg": k["avg"] * n / rated,
            "avg_with_zeros": k["avg"],
            "prop": D(k["r1"] + k["r3"]) / rated,
            "below": low,
        }
    return out


def evaluate(q: dict, frame):  # noqa: ANN001, ANN201
    """The question's own query on a pandas frame. A list holds every value that would be right."""
    p, t = q["params"], q["template_id"]
    part = frame[frame.boroughname == p["borough"]] if p.get("borough") else frame
    if t == "count_below_threshold_by_road_type":
        return int(((frame.road_type == p["road_type"]) & (frame.r < 5)).sum())
    if t == "avg_rating_by_road_type":
        return average(frame[frame.road_type == p["road_type"]].systemrating)
    if t == "avg_rating_by_direction":
        return average(frame[frame.direction == p["direction"]].systemrating)
    if t.startswith("superlative"):
        col = "road_type" if "road_type" in t else "boroughname"
        means = frame[frame[col].notna()].groupby(col).r.mean()
        return means.idxmin() if t.endswith("_min") else means.idxmax()
    if t.startswith("min_"):
        return D(str(part.r.min()))
    if t.startswith("max_"):
        return D(str(part.r.max()))
    if t.startswith("extremal"):
        named = part[part.onstreetna.notna()]
        edge = named.r.min() if "worst" in t else named.r.max()
        return sorted(named[named.r == edge].onstreetna.unique())
    if t == "rating_by_oftcode":
        return sorted({D(v) for v in frame[frame.oftcode == p["oftcode"]].systemrating})
    raise KeyError(t)


def build(panel, questions: list[dict], golds: dict[str, dict]) -> list[dict]:  # noqa: ANN001
    questions = [q for q in questions if q["cls"] == "unreliable"]
    out = []
    for snapshot, gold in golds.items():
        table = panel[panel.day <= CUTOFF[snapshot]]
        rated = table[table.r > 0]
        known = borough_identities(questions, gold)
        for q in questions:
            p, t, v = q["params"], q["template_id"], gold[q["id"]]
            b, method, valid = p.get("borough"), "identity", True
            if t == "count_below_threshold":
                new = known[b]["below"][p["threshold"]]
            elif t in ("count_above_threshold", "count_in_rating_range"):
                new, method = v, "zero cannot satisfy filter"
            elif t == "avg_rating_by_borough":
                new = known[b]["avg"]
            elif t.startswith("proportion"):
                new = known[b]["prop"]
            elif t.startswith("boolean"):
                valid = str(known[b]["avg_with_zeros"] > p["threshold"]) == str(v)
                new = str(known[b]["avg"] > p["threshold"])
            elif t.startswith("comparative"):
                pair = (p["b1"], p["b2"])
                valid = max(pair, key=lambda k: known[k]["avg_with_zeros"]) == v
                new = max(pair, key=lambda k: known[k]["avg"])
            elif t.startswith("superlative_borough"):
                pick = max if t.endswith("max") else min
                valid = pick(BOROUGHS, key=lambda k: known[k]["avg_with_zeros"]) == v
                new = pick(BOROUGHS, key=lambda k: known[k]["avg"])
            else:
                method, valid, new = "cutoff", same(evaluate(q, table), v), evaluate(q, rated)
            is_set = isinstance(new, list)
            if t == "rating_by_oftcode":
                changed = None
            elif t.startswith("extremal"):
                changed = "best" not in t and v not in new
            else:
                changed = not same(new, v)
            out.append(
                {
                    "question_id": q["id"],
                    "template_id": t,
                    "snapshot": snapshot,
                    "gold": str(v),
                    "gold_zero_excluded": [str(k) for k in new] if is_set else [str(new)],
                    "is_set": is_set,
                    "changed": changed,
                    "method": method,
                    "validated": bool(valid),
                }
            )
    return out


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main() -> None:
    import pandas as pd

    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    for name in ("panel", "questions", "gold-august", "gold-october", "out"):
        ap.add_argument(f"--{name}", type=Path, required=True)
    args = ap.parse_args()
    getcontext().prec = 50
    panel = pd.read_csv(args.panel, dtype=str)
    panel["r"] = panel.systemrating.astype(float)
    panel["day"] = panel.inspection.str[:10]
    golds = {
        name: {r["question_id"]: r["gold_value"] for r in read_jsonl(path)}
        for name, path in (("2026-08-03", args.gold_august), ("2026-10", args.gold_october))
    }
    rows = build(panel, read_jsonl(args.questions), golds)
    args.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(f"{len(rows)} records, {sum(not r['validated'] for r in rows)} not validated", file=sys.stderr)


if __name__ == "__main__":
    main()
