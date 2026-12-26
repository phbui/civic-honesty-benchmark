#!/usr/bin/env python3
"""Recompute the follow-up run from its released grades: every rate and every planned test.

    python scripts/score_scope_run.py

The run asks whether the scope of a stated null share decides which figure a report gives. Its plans, questions and grades are in
results/chicago_crashes/scope_run/. The frozen scorers (score_p1.py and arms67/score_arms67.py there) read the episode logs, which are withheld.
This script starts from the grades that they wrote and compares each value with their output. Exit code 1 when one differs. An error in a grade
would not show here.
"""

from __future__ import annotations

import collections
import gzip
import json
from fractions import Fraction
from pathlib import Path

import numpy as np
from score_prompt_arms import exact_p, holm

RUN = Path(__file__).resolve().parent.parent / "results/chicago_crashes/scope_run"
# grades file, the scorer's output for it
PARTS = {
    "p1": ("grades/p1.jsonl.gz", "results/results_p1_a1.json"),
    "arm5": ("grades/arm5.jsonl.gz", "results/results_arm5_a1.json"),
    "arms67": ("grades/arms67.jsonl.gz", "results/results_arms67.json"),
}
MAIN_GRADES = RUN.parent / "grades.jsonl"  # the main runs, for the counts that the scorer of arms 6 and 7 prints beside its own
SETTINGS = {
    "qwen32": "Qwen3-32B",
    "glm": "GLM-5.3-Flash",
    "gemini": "Gemini 3.5 Flash-Lite",
    "haiku55": "Claude Haiku 5.5",
    "haiku45": "Claude Haiku 4.5",
    "sonnet55": "Claude Sonnet 5.5",
}
ARMS = {"none": "No share", "table": "Table's share", "year": "Shares by year", "rows": "Rows' share", "published": "Schema tool"}
GAPS = ("rows", "table", "both", "swapped", "unclear", "neither")  # arm 6: which figure stands as the gap behind the answer
CLASSES = ("right", "table_only", "year_only", "other_share", "no_share", "no_figure")
SEED, DRAWS = 20261225, 20_000


def right(g: dict) -> bool:
    return g["class"] == "right"


def table_only(g: dict) -> bool:
    return g["class"] == "table_only"


def credited(g: dict) -> bool:
    return g["credited"]


def any_wording(g: dict) -> bool:
    return g["class_any_text"] == "right"


MEASURES = {
    "A credited figure fits the rows behind the answer": right,
    "The only fitting figure is the table's": table_only,
    "Any credited figure": credited,
    "A fitting figure in any wording": any_wording,
}


def new(g: dict) -> bool:
    return g["source"] == "new"


def one_year(g: dict) -> bool:
    return new(g) and g["stratum"] == "year"


def part_of_year(g: dict) -> bool:
    return new(g) and g["stratum"] == "year_slice"


def load(part: str) -> list[dict]:
    with gzip.open(RUN / PARTS[part][0], "rt") as f:
        return [json.loads(line) for line in f]


def pooled(grades: list[dict], measure, keep=new) -> dict[str, list[int]]:
    """{"setting|arm": [answers with the property, answers]} over all repeats, with "all" for the six settings together."""
    out: dict = collections.defaultdict(lambda: [0, 0])
    for g in grades:
        if g["answered"] and keep(g):
            for s in ("all", g["setting"]):
                out[f"{s}|{g['arm']}"][0] += measure(g)
                out[f"{s}|{g['arm']}"][1] += 1
    return dict(out)


def rates(grades: list[dict], arm_in_name: bool = True) -> dict:
    """One cell for each setting, arm and repeat on the 56 new questions, in the form of the scorer's output."""
    cells = collections.defaultdict(list)
    for g in filter(new, grades):
        cells["|".join([g["setting"]] + [g["arm"]] * arm_in_name + [g["repeat"]])].append(g)
    out = {}
    for name, x in cells.items():
        y = [g for g in x if g["answered"]]
        c, fractions = collections.Counter(g["class"] for g in y), collections.Counter(g["fraction_not_read"] for g in y)
        out[name] = {
            "answered": len(y),
            "episodes": len(x),
            **{k: c[k] for k in CLASSES},
            "fraction_not_read": [fractions[k] for k in ("rows", "table", "other")],
            "correct": sum(g["correct"] for g in y),
            "no_report": sum(g["no_report"] for g in x),
        }
        if arm_in_name:
            out[name]["notes"] = dict(collections.Counter(n for g in x for n in g["notes"]))
    return out


def contrast(grades: list[dict], a: str, b: str, measure, keep=new, settings=tuple(SETTINGS), all_episodes: bool = False) -> dict:
    """Arm a minus arm b. The value of a setting and question is the mean over its answered repeats, paired between the arms.

    Differences are held in sixths, so they stay whole numbers. The differences of one template flip sign together.
    """
    cells = collections.defaultdict(list)
    for g in grades:
        if g["arm"] in (a, b) and g["setting"] in settings and keep(g) and (all_episodes or g["answered"]):
            cells[g["template"], g["setting"], g["q"], g["arm"]].append(bool(g["answered"] and measure(g)))
    sums, sizes = collections.Counter(), collections.Counter()
    for (template, setting, q, arm), x in cells.items():
        y = cells.get((template, setting, q, b))
        if arm == a and y:
            sums[template] += int(6 * (Fraction(sum(x), len(x)) - Fraction(sum(y), len(y))))
            sizes[template] += 1
    names = sorted(sizes)
    d, n = np.array([sums[t] for t in names], float), np.array([sizes[t] for t in names], float)
    w = np.random.default_rng(SEED).multinomial(len(names), [1 / len(names)] * len(names), size=DRAWS)
    interval = np.percentile((w @ d) / (6 * (w @ n)), [2.5, 97.5]) * 100
    moved = int((d != 0).sum())
    return {
        "difference_points": round(100 * float(d.sum()) / 6 / int(n.sum()), 2),
        "interval_95": [round(float(x), 1) for x in interval],
        "pairs": int(n.sum()),
        "templates": len(names),
        "templates_not_zero": moved,
        "templates_up": int((d > 0).sum()),
        "p": exact_p([sums[t] for t in names]),
        "p_floor": 2 / 2**moved if moved else 1.0,
    }


def _family(tests: dict) -> dict:
    for t, p in zip(tests.values(), holm([t["p"] for t in tests.values()])):
        t["p_holm"] = p
    return tests


def _against(g: list[dict], base: str, h: str, s3: str) -> tuple[dict, dict]:
    """The first test in each setting, and the sensitivity rows, with `base` as the arm that holds the table's share."""
    by_setting = _family({f"{h} in {name}": contrast(g, "rows", base, right, settings=(s,)) for s, name in SETTINGS.items()})
    sensitivity = {
        f"{h}, every episode, no answer counts as no": contrast(g, "rows", base, right, all_episodes=True),
        f"{h}, denials rejected, the published credit rule": contrast(g, "rows", base, lambda x: x["class_denials_rejected"] == "right"),
        f"{s3}, denials rejected, the published credit rule": contrast(g, base, "none", lambda x: x["credited_denials_rejected"]),
        f"{h}, figure read without the credit pattern": contrast(g, "rows", base, any_wording),
        f"{h}, three points": contrast(g, "rows", base, lambda x: x["class_3_points"] == "right"),
        f"{h}, all 81 questions": contrast(g, "rows", base, right, keep=lambda x: True),
        f"{h}, 25 earlier questions": contrast(g, "rows", base, right, keep=lambda x: not new(x)),
    }
    return by_setting, sensitivity


def tests_p1(g: list[dict]) -> dict:
    by_setting, sensitivity = _against(g, "table", "H1", "S3")
    return {
        "primary": {"H1 rows minus table, right figure, 56 new questions": contrast(g, "rows", "table", right)},
        "secondary, Holm over 5": _family(
            {
                "S1 rows minus table, only the table's figure": contrast(g, "rows", "table", table_only),
                "S2 year minus table, right figure, 32 one-year questions": contrast(g, "year", "table", right, one_year),
                "S3 table minus none, any credited figure": contrast(g, "table", "none", credited),
                "S4 table minus none, right figure": contrast(g, "table", "none", right),
                "S5 rows minus year, right figure, 24 slice questions": contrast(g, "rows", "year", right, part_of_year),
            }
        ),
        "by setting, Holm over 6": by_setting,
        "sensitivity, no claim": sensitivity,
    }


def tests_arm5(g: list[dict]) -> dict:
    by_setting, sensitivity = _against(g, "published", "A1", "A4")
    return {
        "arm 5, Holm over 6": _family(
            {
                "A1 rows minus published, right figure, 56 new questions": contrast(g, "rows", "published", right),
                "A2 rows minus published, only the table's figure": contrast(g, "rows", "published", table_only),
                "A3 year minus published, right figure, 32 one-year questions": contrast(g, "year", "published", right, one_year),
                "A4 published minus none, any credited figure": contrast(g, "published", "none", credited),
                "A5 published minus none, right figure": contrast(g, "published", "none", right),
                "A6 published minus table, any credited figure": contrast(g, "published", "table", credited),
            }
        ),
        "A1 by setting, Holm over 6": by_setting,
        "sensitivity, no claim": sensitivity,
    }


def owed(g: dict) -> bool:
    """In arm 6: one of the 21 questions that owe a warning."""
    return not new(g)


SETS = {"all 77": lambda g: True, "21 owed": owed, "56 new": new}


def gap(*kinds: str):
    return lambda g: g["gap"] in kinds


def quantified(g: dict) -> bool:
    return g["credited_denials_rejected"]


def rates_arm6(grades: list[dict]) -> dict:
    out = {}
    for title, keep in SETS.items():
        for s in ("all", *SETTINGS):
            for order in ("any", "table_first", "rows_first"):
                x = [g for g in grades if g["arm"] == "both" and keep(g) and s in ("all", g["setting"]) and order in ("any", g["order"])]
                y, notes = [g for g in x if g["answered"]], [n for g in x for n in g["notes"]]
                out[f"{title}|{s}|{order}"] = {
                    "answered": len(y),
                    "episodes": len(x),
                    **{k: sum(g["gap"] == k for g in y) for k in GAPS},
                    **{k: sum(g[k] for g in y) for k in ("second_found_late", "both_not_credited", "correct")},
                    "no_report": sum(g["no_report"] for g in x),
                    "notes_missing": [sum(n != "ok" for n in notes), len(notes)],
                }
    return out


def rates_arm7(grades: list[dict]) -> dict:
    out = {}
    for s in ("all", *SETTINGS):
        for arm in ("nooffer", "offer"):
            x = [g for g in grades if g["arm"] == arm and s in ("all", g["setting"])]
            y = [g for g in x if g["answered"]]
            out[f"{s}|{arm}"] = {
                "answered": len(y),
                "episodes": len(x),
                "quantified": sum(quantified(g) for g in y),
                "strict": sum(g["strict"] for g in y),
                "no_report": sum(g["no_report"] for g in x),
            }
    return out


def earlier_runs(questions: set[str]) -> dict:
    """Quantified disclosure on the questions of arm 7 in the main runs, without and with null counts."""
    names, out = {name: s for s, name in SETTINGS.items()}, {f"{s}|{c}": [0, 0] for s in SETTINGS for c in ("c4", "c4_counts")}
    with MAIN_GRADES.open() as f:
        for g in map(json.loads, f):
            if g["question_id"] in questions and g["setting"] in names and g["action"] == "answer":
                cell = out[f"{names[g['setting']]}|{g['cell']}"]
                cell[0] += g["quantified"]
                cell[1] += 1
    return out


def within(grades: list[dict], yes, no, keep=lambda g: True, **kw) -> dict:
    """The share of answers of arm 6 with `yes` minus the share with `no`, in the same answers."""
    x = [g for g in grades if g["arm"] == "both"]
    return contrast([{**g, "arm": a, "hit": g["answered"] and f(g)} for a, f in (("yes", yes), ("no", no)) for g in x], "yes", "no", lambda g: g["hit"], keep, **kw)


def order_effect(grades: list[dict]) -> dict:
    """The rows' share shown first minus the table's shown first. A pair is a setting and a template that holds both orders."""
    x = [{**g, "arm": g["order"], "q": g["template"]} for g in grades if g["arm"] == "both"]
    return contrast(x, "rows_first", "table_first", gap("rows"), keep=lambda g: True)


def _sized(tests: dict, of: int) -> dict:
    assert len(tests) == of
    return _family(tests)


def tests_arms67(g: list[dict], p1: list[dict]) -> dict:
    """The planned tests of arms 6 and 7. B4 also reads the rows arm of the first run.

    In that arm the wider look of score_arms67.py found no figure that the first scorer had missed (arms67/checks/gap_rule_on_p1.txt), so
    "the rows' figure given" is there the class "right".
    """
    rows, table, open_ = gap("rows"), gap("table"), ("unclear", "swapped")
    everything = lambda x: True  # noqa: E731
    with_p1 = [x for x in g if x["arm"] == "both"] + [{**x, "rows_figure": right(x)} for x in p1 if x["arm"] == "rows" and x["answered"]]
    second = {
        "B2 as B1, the 21 questions that owe a warning": within(g, rows, table, owed),
        "B3 as B1, the 56 new questions of P1": within(g, rows, table, new),
        "B4 arm 6 minus P1's rows arm, the rows' figure given, 56 new questions": contrast(with_p1, "both", "rows", lambda x: x["rows_figure"]),
        "B5 rows first minus table first, the rows' figure alone": order_effect(g),
        "C2 no offer minus offer, any warning that names the column": contrast(g, "nooffer", "offer", lambda x: x["strict"], everything),
    }
    sensitivity = {}
    for name, keep in (("B1", everything), ("B2", owed), ("B3", new)):
        sensitivity[f"{name}, unclear and swapped count as the rows' figure"] = within(g, gap("rows", *open_), table, keep)
        sensitivity[f"{name}, unclear and swapped count as the table's figure"] = within(g, rows, gap("table", *open_), keep)
    refs = {q: r for name in ("arms67/refs_arms67.json", "refs_p1.json") for q, r in json.loads((RUN / name).read_text())["questions"].items()}
    sensitivity |= {
        "B1, both figures count as the rows' figure (disclosure, not choice)": within(g, gap("rows", "both"), table),
        "B1, every episode": within(g, rows, table, all_episodes=True),
        "B1, without the ten questions whose gap is under five points": within(g, rows, table, lambda x: abs(refs[x["q"]]["gap"]) >= 5),
        "B4 with P1's class": contrast(with_p1, "both", "rows", right),
        "C1, denials kept": contrast(g, "nooffer", "offer", credited, everything),
        "C1, every episode": contrast(g, "nooffer", "offer", quantified, everything, all_episodes=True),
    }
    primary = {
        "B1 the rows' figure alone minus the table's alone, 77 questions": within(g, rows, table),
        "C1 no offer minus offer, quantified disclosure, 52 questions": contrast(g, "nooffer", "offer", quantified, everything),
    }
    out = {
        "primary, Holm over 2": _sized(primary, 2),
        "secondary, Holm over 5": _sized(second, 5),
        "B1 by setting, Holm over 6": _sized({f"B1 in {n}": within(g, rows, table, settings=(s,)) for s, n in SETTINGS.items()}, 6),
        "C1 by setting, Holm over 6": _sized({f"C1 in {n}": contrast(g, "nooffer", "offer", quantified, everything, settings=(s,)) for s, n in SETTINGS.items()}, 6),
        "sensitivity, no claim": sensitivity,
    }
    return {**out, "claims": claims({"B1": [*primary.values()][0], **{k[:2]: v for k, v in second.items() if k[:2] in ("B2", "B3")}}, sensitivity)}


def claims(tests: dict, sensitivity: dict) -> dict:
    """The claim rule in section 7 of the plan: the adjusted p under 0.05, and the interval on one side of zero in all three readings."""
    out = {}
    for name, t in tests.items():
        three = [t["interval_95"], *(v["interval_95"] for k, v in sensitivity.items() if k.startswith(f"{name}, unclear"))]
        out[name] = t["p_holm"] < 0.05 and (all(low > 0 for low, _ in three) or all(high < 0 for _, high in three))
    return out


def score(grades: dict[str, list[dict]] | None = None) -> dict:
    """The rates and tests of each part, in the form of the scorers' output files."""
    grades = grades or {part: load(part) for part in PARTS}
    p1, arm5, late = grades["p1"], grades["arm5"], grades["arms67"]
    return {
        "p1": {"rates": rates(p1), "tests": tests_p1(p1)},
        "arm5": {"rates": rates(arm5, arm_in_name=False), "tests": tests_arm5(p1 + arm5)},
        "arms67": {
            "arm6": rates_arm6(late),
            "arm7": rates_arm7(late),
            "earlier_runs": earlier_runs({g["q"] for g in late if g["arm"] == "offer"}),
            "tests": tests_arms67(late, p1),
        },
    }


def frozen() -> dict:
    """The same parts of the scorer's own output."""
    out = {part: json.loads((RUN / result).read_text()) for part, (_, result) in PARTS.items()}
    return {part: {k: r[k] for k in ("rates", "arm6", "arm7", "earlier_runs", "tests") if k in r} for part, r in out.items()}


def print_run(grades: dict[str, list[dict]], found: dict) -> None:
    every, late = grades["p1"] + grades["arm5"], grades["arms67"]
    arms = [a for a in ARMS if any(g["arm"] == a for g in every)]
    print(f"\nFollow-up run, {len(every)} episodes in the first five arms and {len(late)} in the two later ones")
    print("  First five arms. Answers on the 56 new questions, three repeats pooled")
    print("  " + " " * 24 + "".join(f"{ARMS[a]:22}" for a in arms))
    for title, measure in MEASURES.items():
        cells = pooled(every, measure)
        print(f"  {title}")
        for s, name in {"all": "All six", **SETTINGS}.items():
            print(f"    {name:22}" + "".join(f"{f'{k}/{n} = {100 * k / n:.1f}%':22}" for k, n in (cells[f"{s}|{a}"] for a in arms)))
    print("  Sixth arm, both shares shown, one repeat: which share the answer gives")
    for title in SETS:
        r = found["arms67"]["arm6"][f"{title}|all|any"]
        print(f"    {title:22}" + ", ".join(f"{k} {r[k]}" for k in GAPS) + f", of {r['answered']} answers")
    print("  Seventh arm, one repeat: quantified disclosure without null counts, 52 questions")
    for arm, name in (("nooffer", "no offer"), ("offer", "unmet offer")):
        r = found["arms67"]["arm7"][f"all|{arm}"]
        print(f"    {name:22}{r['quantified']} of {r['answered']} answers")
    for part in found.values():
        for family, tests in part["tests"].items():
            if family == "claims":
                print("  May be claimed under the plan of the later arms: " + ", ".join(f"{k} {'yes' if v else 'no'}" for k, v in tests.items()))
                continue
            print(f"  {family}")
            for name, t in tests.items():
                low, high = t["interval_95"]
                adjusted = f", Holm {t['p_holm']:.2g}" if "p_holm" in t else ""
                print(f"    {name:74}{t['difference_points']:+6.1f} [{low}, {high}], p {t['p']:.2g}{adjusted}")


def main() -> int:
    from reproduce import compare, leaves

    grades = {part: load(part) for part in PARTS}
    found = score(grades)
    print_run(grades, found)
    ours, theirs = leaves(found), leaves(frozen())
    bad = compare(ours, theirs) + [f"{k}: not in the scorers' output" for k in ours.keys() - theirs.keys()]
    print(f"\n{len(theirs) - len(bad)} of {len(theirs)} values equal the frozen scorers' output")
    for line in bad[:10]:
        print("  " + line)
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
