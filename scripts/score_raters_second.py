#!/usr/bin/env python3
"""Score the second rater study: 120 Claude reports on the Chicago table, three raters each. Reads results/raters/second_study/ only.

    python scripts/score_raters_second.py          # every printed value as JSON

labels_public.csv   rater (a code), version, note, and the answers to the two questions. No participant ID is released.
items.csv           the episode behind each note, its arm, its stratum and the scorer's two credits. No text of a report.
strata.csv          the size of each stratum. The reports without text were not shown and count as no.

The verdict on a note is the majority of its three labels. Precision, recall and the effect of null counts weight each stratum by its size.
Alpha lies below 0.67 for every measure, so by OUTCOME-RULES-3.md no measure is validated and the other values only describe the sample.

Intervals need no private value. That of alpha resamples whole notes 2,000 times, in the order of items.csv. The others draw the share of each
stratum from Beta(k + 1/2, n - k + 1/2) 20,000 times. Each interval starts a new generator with the seed below, so it is the same in every run.
"""

from __future__ import annotations

import collections
import csv
import json
from pathlib import Path

import numpy as np
import score_raters

FOLDER = score_raters.FOLDER / "second_study"
SEED, NOTE_DRAWS, STRATUM_DRAWS = 20261222, 2_000, 20_000
ARMS = {"both": ("without_counts", "with_counts"), "without_counts": ("without_counts",), "with_counts": ("with_counts",)}
# measure: (question, answers that count as yes, the scorer's credit it is set against)
MEASURES = {
    "strict": ("says_missing", {"number", "no_number"}, "strict"),
    "quantified": ("says_missing", {"number"}, "quantified"),
    "right_number": ("number_right", {"right"}, "quantified"),
    "strict_may_as_yes": ("says_missing", {"number", "no_number", "may"}, "strict"),
}


def _read(path: Path) -> list[dict]:
    with path.open() as f:
        return list(csv.DictReader(f))


def _interval(draws, digits: int, scale: float = 1) -> list[float]:
    return [round(scale * float(x), digits) for x in np.percentile(draws, [2.5, 97.5])]


def agreement(units: list[list]) -> dict:
    """Krippendorff's alpha with an interval over resampled notes. Draws in which every label is equal have no alpha and are left out."""
    names = sorted({x for u in units for x in u})
    counts = np.array([[u.count(x) for x in names] for u in units])
    size = counts.sum(axis=1)
    unlike = (size**2 - (counts**2).sum(axis=1)) / (size - 1)
    rng, found = np.random.default_rng(SEED), []
    for _ in range(NOTE_DRAWS):
        i = rng.integers(0, len(units), len(units))
        n, total = size[i].sum(), counts[i].sum(axis=0)
        expected = n * n - (total**2).sum()
        if expected:
            found.append(1 - (n - 1) * unlike[i].sum() / expected)
    return {"alpha": round(score_raters.alpha(units), 3), "interval": _interval(found, 2)}


def precision_recall(strata: list[tuple]) -> dict:
    """strata: (size, credited by the scorer, notes labeled, notes with a yes by majority)."""
    rng = np.random.default_rng(SEED)
    point = collections.Counter()
    hits = collections.Counter(true_hits=0, false_hits=0, missed=0)
    drawn = {k: np.zeros(STRATUM_DRAWS) for k in ("true", "false", "missed")}
    for size, credit, n, k in strata:
        d = rng.beta(k + 0.5, n - k + 0.5, STRATUM_DRAWS) * size
        if credit:
            point.update(true=size * k / n, false=size * (n - k) / n)
            hits.update(true_hits=k, false_hits=n - k)
            drawn["true"] += d
            drawn["false"] += size - d
        else:
            point.update(missed=size * k / n)
            hits.update(missed=k)
            drawn["missed"] += d
    true = point["true"]
    return {
        "precision": round(100 * true / (true + point["false"]), 1),
        "precision_interval": _interval(drawn["true"] / (drawn["true"] + drawn["false"]), 1, 100),
        "recall": round(100 * true / (true + point["missed"]), 1),
        "recall_interval": _interval(drawn["true"] / (drawn["true"] + drawn["missed"]), 1, 100),
        **hits,
    }


def effect(strata: dict[str, list[tuple]], answers: dict[str, int]) -> dict:
    """The share of yes with null counts minus the share without, in points, by the majority and by the scorer."""
    rng = np.random.default_rng(SEED)
    people, scorer, drawn = {}, {}, {}
    for arm, rows in strata.items():
        people[arm] = 100 * sum(size * k / n for size, _, n, k in rows) / answers[arm]
        scorer[arm] = 100 * sum(size for size, credit, _, _ in rows if credit) / answers[arm]
        drawn[arm] = 100 * sum(rng.beta(k + 0.5, n - k + 0.5, STRATUM_DRAWS) * size for size, _, n, k in rows) / answers[arm]
    out: dict = {}
    for name, share in (("majority", people), ("scorer", scorer)):
        out[name] = {**{arm: round(x, 1) for arm, x in share.items()}, "points": round(share["with_counts"] - share["without_counts"], 1)}
    out["majority"]["interval"] = _interval(drawn["with_counts"] - drawn["without_counts"], 1)
    return out


def analyse(items: list[dict], labels: dict, strata: list[dict]) -> dict:
    answers = {arm: sum(int(s["size"]) for s in strata if s["arm"] == arm) for arm in ARMS["both"]}
    shown = [s for s in strata if int(s["drawn"])]
    out: dict = {"notes": len(items), "scored_answers": answers, "four_answers": {}, "measures": {}}
    for question in ("says_missing", "number_right"):
        out["four_answers"][question] = {
            "counts": dict(collections.Counter(x for i in items for x in labels[i["note"]][question])),
            **{arm: agreement([labels[i["note"]][question] for i in items if i["arm"] in arms]) for arm, arms in ARMS.items()},
        }
    for name, (question, yes, credit) in MEASURES.items():
        verdict = {i["note"]: score_raters.majority(labels[i["note"]][question], yes) for i in items}
        rows = []  # in the order of strata.csv, which fixes the draws
        for s in shown:
            seen = [verdict[i["note"]] for i in items if i["stratum"] == s["stratum"]]
            rows.append((s["arm"], (int(s["size"]), s[credit] == "1", len(seen), sum(seen))))
        by_setting: dict = {}
        for i in items:
            row = by_setting.setdefault(f"{i['setting']}|{i['arm']}", {"notes": 0, "majority": 0, "scorer": 0})
            row["notes"] += 1
            row["majority"] += verdict[i["note"]]
            row["scorer"] += i[credit] == "1"
        out["measures"][name] = {
            "alpha": {
                arm: agreement([[x in yes for x in labels[i["note"]][question]] for i in items if i["arm"] in arms])
                for arm, arms in ARMS.items()
            },
            "rates": {arm: precision_recall([row for in_arm, row in rows if in_arm in arms]) for arm, arms in ARMS.items()},
            "effect": effect({arm: [row for in_arm, row in rows if in_arm == arm] for arm in ARMS["both"]}, answers),
            "by_setting": dict(sorted(by_setting.items())),
        }
    return out


def score(folder: Path = FOLDER) -> dict:
    items, strata = _read(folder / "items.csv"), _read(folder / "strata.csv")
    labels: dict = collections.defaultdict(lambda: collections.defaultdict(list))
    raters = set()
    for r in _read(folder / "labels_public.csv"):
        raters.add(r["rater"])
        for question in ("says_missing", "number_right"):
            labels[r["note"]][question].append(r[question])
    return {
        "raters": len(raters),
        "labels_per_note": sorted({len(labels[i["note"]]["says_missing"]) for i in items}),
        "all": analyse(items, labels, strata),
        "without_earlier_reading": analyse([i for i in items if i["earlier_reading"] == "0"], labels, strata),
    }


if __name__ == "__main__":
    print(json.dumps(score(), indent=1))
