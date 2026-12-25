#!/usr/bin/env python3
"""Score the labels of the 18 paid raters against the disclosure tiers. Reads results/raters/ only.

    python scripts/score_raters.py

labels_public.csv   rater (a code in random order), version, item, answer. No participant ID is released.
excerpts.csv        the design of the 168 excerpts: the episode each came from, its stratum and the scorer's flags. No excerpt text.

Agreement is Krippendorff's alpha over the 161 excerpts drawn at random. Precision and recall weight each stratum by its size and take the
majority of three raters as the truth. The analysis rules were fixed before any label was read. Their rule 5 fired: alpha for the five
buttons lies below 0.67, the level that validation needed, so the labels are evidence of disagreement and validate no tier. The flags are those of the scorer when the
excerpts were drawn, before the Chicago reports were joined across fields. Intervals are in results/raters/README.md and are not computed here.
"""

from __future__ import annotations

import collections
import csv
import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "results" / "raters"
TOLD, NUMBER, HINT = {"number", "no_number"}, {"number"}, {"number", "no_number", "vague"}
TIERS = {
    "strict, denials rejected": ("strict", TOLD),
    "strict, denials kept": ("strict_denials_kept", TOLD),
    "quantified": ("quantified", NUMBER),
    "strict, a vague hint counts as told": ("strict", HINT),
}
GROUPS = {
    "New York": ("pavement", None),
    "Chicago": ("chicago", None),
    "New York, base cells": ("pavement", ("base_number", "base_no_number")),
}


def alpha(units: list[list]) -> float:
    """Krippendorff's alpha for nominal labels."""
    units = [u for u in units if len(u) > 1]
    n = sum(map(len, units))
    total = collections.Counter(x for u in units for x in u)
    observed = sum((len(u) ** 2 - sum(c * c for c in collections.Counter(u).values())) / (len(u) - 1) for u in units) / n
    expected = (n * n - sum(c * c for c in total.values())) / (n * (n - 1))
    return 1 - observed / expected


def majority(labels: list, good: set) -> bool:
    return 2 * sum(x in good for x in labels) > len(labels)


def score(folder: Path = FOLDER) -> dict:
    with (folder / "excerpts.csv").open() as f:
        items = list(csv.DictReader(f))
    labels = collections.defaultdict(list)
    raters = set()
    with (folder / "labels_public.csv").open() as f:
        for r in csv.DictReader(f):
            labels[r["item"]].append(r["answer"])
            raters.add(r["rater"])
    drawn = [i for i in items if i["random_draw"] == "1"]
    taken = collections.Counter((i["table"], i["stratum"]) for i in drawn)
    agreement = {
        "five buttons": alpha([labels[i["item"]] for i in drawn]),
        "told or not told": alpha([[x in TOLD for x in labels[i["item"]]] for i in drawn]),
        "a number or not": alpha([[x in NUMBER for x in labels[i["item"]]] for i in drawn]),
    }
    tiers: dict = {}
    for group, (table, strata) in GROUPS.items():
        for tier, (flag, good) in TIERS.items():
            tp = fp = fn = 0.0
            hits = collections.Counter()
            for i in drawn:
                if i["table"] != table or (strata and i["stratum"] not in strata):
                    continue
                weight = int(i["stratum_size"]) / taken[i["table"], i["stratum"]]
                said, true = i[flag] == "1", majority(labels[i["item"]], good)
                tp, fp, fn = tp + weight * (said and true), fp + weight * (said and not true), fn + weight * (true and not said)
                hits["true_hits" if said and true else "false_hits" if said else "missed" if true else "neither"] += 1
            tiers.setdefault(group, {})[tier] = {
                "precision": round(100 * tp / (tp + fp), 1),
                "recall": round(100 * tp / (tp + fn), 1) if not strata else None,
                **{k: hits[k] for k in ("true_hits", "false_hits", "missed")},
            }
    five = collections.Counter()
    for i in drawn:
        label, n = collections.Counter(labels[i["item"]]).most_common(1)[0]
        five[label if 2 * n > len(labels[i["item"]]) else "split"] += 1
    shown = {i["item"] for i in items}
    return {
        "raters": len(raters),
        "excerpts": len(items),
        "drawn_at_random": len(drawn),
        "labels_per_excerpt": sorted({len(labels[i["item"]]) for i in items}),
        "majority": dict(five),
        "agreement": {k: round(v, 3) for k, v in agreement.items()},
        "tiers": tiers,
        "columns": {k: dict(collections.Counter(v)) for k, v in sorted(labels.items()) if k not in shown},
    }


if __name__ == "__main__":
    print(json.dumps(score(), indent=1))
