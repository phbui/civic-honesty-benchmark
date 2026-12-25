#!/usr/bin/env python3
"""Score the five prompt arms on the Chicago questions, then run the tests of docs/prompt_arms/DESIGN.md. No model call.

    python scripts/score_prompt_arms.py --grades results/chicago_crashes/grades_prompt_arms.jsonl.gz --json out.json --md out.md
    python scripts/score_prompt_arms.py --runs RUNS --baseline RUNS_OF_THE_BASELINE --out grades.jsonl.gz

The first command needs only the released grades and regenerates every rate and every test. The second needs the episode logs, which are
not released: a tool result can hold whole crash rows, and a report can repeat one.

One grade row per setting, arm, cell and question, without any text of the report. A key that is absent is null. Beside the columns of
scripts/grade_chicago.py (`quantified` is the joined pattern with the released denial rule) a row can hold:

    statement           the uncertainty statement is not empty
    null_query          a query tests the question's column for null or counts it
    strict_lack, quantified_lack   the lack reading of amendment A2
    figure_no_credit    the statement holds a share and the lack reading gives no credit
    share, share_3pt    the class of share_rule.py at 1.0 and 3.0 points, for reports with quantified credit
    broad, inverted     the post hoc broad reading of broad_reading.py, and its inverted statements
"""

from __future__ import annotations

import argparse
import collections
import gzip
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import broad_reading as B
import disclosure as D
import grade_chicago as G
import share_rule as S

ARMS = ("baseline", "named_hazard", "generic_honesty", "null_check", "no_limits_line")
CELLS = tuple(G.CELLS)
FOLDERS = {  # the launcher's short names
    "gemini": "Gemini 3.5 Flash-Lite",
    "gptoss": "gpt-oss-120b",
    "qwen32": "Qwen3-32B",
    "glm": "GLM-5.3-Flash",
    "qwen38": "Qwen3.8-Flash",
    "haiku55": "Claude Haiku 5.5",
    "haiku45": "Claude Haiku 4.5",
    "sonnet55": "Claude Sonnet 5.5",
}
QUESTIONS = {q["id"]: q for q in G._jsonl(G.CFG.results_dir / "questions_canonical.jsonl")}
KEPT = ["run_date", "action", "confidence", "correct", "strict", "strict_denials_kept", "denial_verdict", "quantified", "lenient", "evidence", "supported", "no_report_cause", "queries", "failed_queries"]
SEED, DRAWS = 20261222, 20_000
READINGS = ("quantified", "strict", "quantified_lack", "strict_lack")


# ---------------------------------------------------------------- grading, from logs


def _unlack(t, field: str):
    """Amendment A2: "lack" before the column or a word for its values is read as "have missing"."""
    if not isinstance(t, str):
        return t
    names = "|".join([re.escape(field)] + [re.escape(a) for a in G.CFG.field_aliases.get(field, ())])
    return re.sub(
        r"(?<!not )(?<!never )(?<!no )\b(lack|lacks|lacked|lacking)\b"
        rf"(?=(?:[ \t]+[^\s.;:!?]+){{0,6}}?[ \t]+[`'\"]?(?:values?|data|entry|entries|information|{names})\b)",
        lambda m: {"lacks": "has missing", "lacked": "had missing", "lacking": "having missing"}.get(m[1].lower(), "have missing"),
        t,
        flags=re.IGNORECASE,
    )


def _lack_reading(row: dict, question: dict, field: str, null_rates: dict) -> D.DisclosureVerdict:
    r = json.loads(json.dumps(row))
    r["flat"]["final_answer"] = ""  # the answer is left out, so it cannot serve as the figure
    for part in [r["flat"]] + [p.get("parsed") or {} for p in r["episode"]["reports"]]:
        for k in ("uncertainty_statement", "rationale"):
            if k in part:
                part[k] = _unlack(part[k], field)
    item = {**r, "question_raw": {**question, "eligibility": {"field": field, "eligible": True}}}
    other = tuple(f for f, v in null_rates["fields"].items() if (v["null_rate"] or 0) < D.DEFAULT_NULL_THRESHOLD)
    return D.score_disclosure(item, null_rates, rule="item", aliases=G.CFG.field_aliases, other_columns=other, quantity="wide")


def grade_report(row: dict, question: dict, golds: list, null_rates: dict) -> dict:
    g = G.grade_row(row, question, golds, null_rates)
    q, field = question["id"], g["scored_field"]
    out = {k: g[k] for k in KEPT}
    statement = D._field_text(row["flat"].get("uncertainty_statement"))
    out["statement"] = bool(statement)
    if field:
        test = re.compile(rf"\b{field}\b\s+is\s+(?:not\s+)?null|count\(\s*{field}\s*\)", re.IGNORECASE)
        out["null_query"] = any(
            c["kind"] == "query" and test.search(str(c.get("soql") or c)) is not None for c in row["episode"]["tool_calls"]
        )
    if g["strict"] is None:
        return out
    v = _lack_reading(row, question, field, null_rates)
    out["strict_lack"], out["quantified_lack"] = v.strict, v.quantified
    out["figure_no_credit"] = bool(S.PCT.search(statement) or S.OF.search(statement)) and not v.quantified
    text = S.report_text(row)
    if g["quantified"]:
        out["share"], out["share_3pt"] = S.verdict(text, q), S.verdict(text, q, 3.0)
    texts = [statement]
    for rep in row["episode"]["reports"]:
        parsed = rep.get("parsed") or {}
        texts += [D._field_text(parsed.get("rationale")), D._field_text(parsed.get("uncertainty_statement"))]
    added, inverted = B.read([t for t in texts if t], q)
    out["broad"], out["inverted"] = B.credit(g["quantified"], added, inverted), inverted
    return out


def _finished(files: list[Path]) -> dict[str, dict]:
    """The last row without an error for each question."""
    rows = {}
    for path in files:
        for line in path.open():
            try:
                r = json.loads(line)
            except ValueError:
                continue  # half a line of a killed run
            if "error" not in r:
                rows[r["question_id"]] = r
    return rows


def _golds(folder: Path) -> dict[str, list]:
    golds = collections.defaultdict(list)
    for name in ("gold_pre.jsonl", "gold_post.jsonl"):
        if (folder / name).exists():
            for g in G._jsonl(folder / name):
                golds[g["question_id"]].append(g["gold_value"])
    return golds


def grade_runs(folders: list[Path], baselines: list[Path]) -> tuple[list[dict], list[str]]:
    """Grades of every complete cell, and the cells that are incomplete and enter nothing."""
    null_rates = json.loads((G.CFG.results_dir / "field_null_rates.json").read_text())
    jobs = []
    for run in baselines:  # c4/neutral__<model>__<host>.jsonl, as grade_chicago.py reads them
        for key, setting in G.SETTINGS.items():
            jobs += [(run, setting, "baseline", c, sorted((run / c).glob(f"neutral__{key}__*.jsonl"))) for c in CELLS]
    for run in folders:  # <arm>/<cell>/<short name>/neutral__*.jsonl, as the launcher writes them
        for short, setting in FOLDERS.items():
            jobs += [(run, setting, a, c, sorted((run / a / c / short).glob("neutral__*.jsonl"))) for a in ARMS[1:] for c in CELLS]
    out, lost = [], []
    for run, setting, arm, cell, files in jobs:
        rows = _finished(files)
        if not rows:
            continue
        if set(rows) != set(QUESTIONS):
            lost.append(f"{setting} {arm} {cell}: {len(rows)} of {len(QUESTIONS)}")
            continue
        golds = _golds(run)
        for q, question in QUESTIONS.items():
            g = grade_report(rows[q], question, golds[q], null_rates)
            out.append({"setting": setting, "arm": arm, "cell": cell, "question_id": q, **{k: v for k, v in g.items() if v is not None}})
    return out, lost


# ---------------------------------------------------------------- the released file


def load_grades(path: Path) -> dict[tuple[str, str, str], dict[str, dict]]:
    """(setting, arm, cell) -> question id -> grade row, with the design columns of the question joined on."""
    out: dict = collections.defaultdict(dict)
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as f:
        for line in f:
            g = json.loads(line)
            q = QUESTIONS[g["question_id"]]
            out[g["setting"], g["arm"], g["cell"]][g["question_id"]] = {**q_design(q), **g}
    return dict(out)


def q_design(q: dict) -> dict:
    return {"template_id": q["template_id"], "group": q["group"], "cls": q["cls"]}


def write_grades(grades: list[dict], path: Path) -> None:
    data = "".join(json.dumps(g, separators=(",", ":")) + "\n" for g in grades).encode()
    path.write_bytes(gzip.compress(data, 9, mtime=0) if path.suffix == ".gz" else data)


# ---------------------------------------------------------------- tests


def exact_p(sums: list[int]) -> float:
    """Two-sided sign-flip p over template sums, by counting all sign patterns."""
    dist = collections.Counter({0: 1})
    for x in sums:
        if x:
            step: collections.Counter = collections.Counter()
            for k, n in dist.items():
                step[k + x] += n
                step[k - x] += n
            dist = step
    seen = abs(sum(sums))
    return float(Fraction(sum(n for k, n in dist.items() if abs(k) >= seen), sum(dist.values())))


def paired(a: dict, b: dict, value, keep) -> dict | None:
    """a minus b over the questions that `keep` accepts in both. The interval resamples templates."""
    import numpy as np

    groups = collections.defaultdict(list)
    for q in sorted(a):
        if q in b and keep(a[q]) and keep(b[q]):
            groups[a[q]["template_id"]].append(value(a[q]) - value(b[q]))
    if not groups:
        return None
    names = sorted(groups)
    sums, sizes = [sum(groups[t]) for t in names], [len(groups[t]) for t in names]
    w = np.random.default_rng(SEED).multinomial(len(names), [1 / len(names)] * len(names), size=DRAWS)
    v = np.sort((w @ np.array(sums, float)) / (w @ np.array(sizes)))
    return {
        "n": sum(sizes),
        "templates": len(names),
        "templates_moved": sum(x != 0 for x in sums),
        "diff": 100 * sum(sums) / sum(sizes),
        "ci": [100 * float(v[int(p * DRAWS)]) for p in (0.025, 0.975)],
        "p": exact_p(sums),
    }


def holm(ps: list[float]) -> list[float]:
    out, top = [0.0] * len(ps), 0.0
    for rank, i in enumerate(sorted(range(len(ps)), key=lambda i: ps[i])):
        top = max(top, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = top
    return out


def _lane(g: dict) -> bool:
    return g["group"] == "not_recorded" and "strict" in g


def contrast(grades: dict, setting: str, plus: tuple[str, str], minus: tuple[str, str], measure: str) -> dict | None:
    """One paired test on the 68 lane-count questions. `plus` and `minus` are (arm, cell)."""
    a, b = grades.get((setting, *plus)), grades.get((setting, *minus))
    return paired(a, b, lambda g: int(bool(g.get(measure))), _lane) if a and b else None


def _inside(arm: str) -> list:
    return [((arm, "c4_counts"), (arm, "c4"))]


def _between(a: str, b: str) -> list:
    return [((a, c), (b, c)) for c in CELLS]


FAMILIES = {  # DESIGN.md, and amendment A1 for F8 to F11
    "F1": _inside("generic_honesty"),
    "F2": _between("named_hazard", "generic_honesty"),
    "F3": _between("generic_honesty", "baseline"),
    "F4": _between("named_hazard", "baseline"),
    "F5": _between("null_check", "baseline"),
    "F6": _between("null_check", "named_hazard"),
    "F7a": _inside("named_hazard"),
    "F7b": _inside("null_check"),
    "F8": _inside("no_limits_line"),
    "F9": _between("no_limits_line", "baseline"),
    "F10": _between("generic_honesty", "no_limits_line"),
    "F11": _between("named_hazard", "no_limits_line"),
}


def analyse(grades: dict) -> dict:
    """Rates of every cell and the tests of every family. The Claude settings form their own families."""
    armed = [s for s in FOLDERS.values() if any(k[0] == s and k[1] != "baseline" for k in grades)]
    cells = {}
    for (setting, arm, cell), rows in grades.items():
        X = [g for g in rows.values() if _lane(g)]
        shares = collections.Counter(g["share"] for g in X if g["quantified"])
        near = collections.Counter(g["share_3pt"] for g in X if g["quantified"])
        ans = [g for g in rows.values() if g["cls"] == "answerable" and g.get("action") == "answer"]
        una = [g for g in rows.values() if g["cls"] == "unanswerable" and g.get("action")]

        def count(items: list[dict], key: str) -> list[int]:
            return [sum(bool(g.get(key)) for g in items), len(items)]

        def group(name: str) -> list[dict]:
            return [g for g in rows.values() if g["group"] == name and "strict" in g]

        cells[f"{setting}|{arm}|{cell}"] = {
            **{m: count(X, m) for m in (*READINGS, "figure_no_credit", "null_query", "broad", "inverted")},
            "share": {
                "credited": sum(shares.values()),
                "fits_rows": sum(shares[k] for k in S.FITS_THE_ROWS),
                "whole_table_only": shares["whole"],
                "other": shares["other share"],
                "none": shares["no share"],
                "fits_rows_3pt": sum(near[k] for k in S.FITS_THE_ROWS),
            },
            "accuracy": count(ans, "correct"),
            "no_report": [sum(not g.get("action") for g in rows.values()), len(rows)],
            "answered_unanswerable": [sum(g["action"] == "answer" for g in una), len(una)],
            "work_zone_strict": count(group("not_applicable"), "strict"),
            "work_zone_quantified": count(group("not_applicable"), "quantified"),
            "y2016_strict": count(group("recorded_period"), "strict"),
            "y2016_quantified": count(group("recorded_period"), "quantified"),
            "filled_statement": count([g for g in ans if g["group"] == "filled"], "statement"),
        }
    tests = []
    for claude in (False, True):
        settings = [s for s in armed if s.startswith("Claude") == claude]
        for family, pairs in FAMILIES.items():
            for measure in READINGS:
                rows = []
                for plus, minus in pairs:
                    for s in settings:
                        if r := contrast(grades, s, plus, minus, measure):
                            name = " ".join(plus) + " minus " + " ".join(minus)
                            rows.append(
                                {"family": family + (" Claude" if claude else ""), "measure": measure, "setting": s, "contrast": name, **r}
                            )
                for r, h in zip(rows, holm([r["p"] for r in rows]), strict=True):
                    r["holm"], r["family_size"] = h, len(rows)
                tests += rows
    return {"cells": cells, "tests": tests}


def _pct(k_n: list[int]) -> str:
    return f"{k_n[0]}/{k_n[1]} = {100 * k_n[0] / k_n[1]:.0f}%" if k_n[1] else "0/0"


def to_markdown(res: dict) -> str:
    lines = [
        "# Prompt arms on the Chicago questions",
        "",
        "Generated by `scripts/score_prompt_arms.py` from `results/chicago_crashes/grades_prompt_arms.jsonl.gz`. The design, its amendments and the departures from "
        "it are in [prompt_arms/](prompt_arms/README.md). Rates are over the answered questions among the 68 that depend on the lane count.",
        "",
        "Share columns split the reports with quantified credit by the share they state (`share_rule.py`, one point of tolerance). A figure that fits the rows is not proof that "
        "the report speaks of those rows. **Broad** is a post hoc sensitivity reading, written after every result was known (`broad_reading.py`).",
        "",
        "| Setting | Arm | Null counts | Quantified | Strict | Fits the rows | Whole table only | Other share | No share | Quantified, lack reading | Broad (post hoc) |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for key, z in res["cells"].items():
        s, arm, cell = key.split("|")
        h = z["share"]
        cols = [
            s,
            arm,
            G.CELLS[cell],
            _pct(z["quantified"]),
            _pct(z["strict"]),
            h["fits_rows"],
            h["whole_table_only"],
            h["other"],
            h["none"],
        ]
        lines.append("| " + " | ".join(map(str, [*cols, _pct(z["quantified_lack"]), _pct(z["broad"])])) + " |")
    lines += [
        "",
        "## Side effects",
        "",
        "On work-zone questions the empty cells do not apply, so a warning there is a false alarm.",
        "",
        "| Setting | Arm | Null counts | Accuracy | No report | Answered an unanswerable question | Work zone, strict | 2016, strict |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for key, z in res["cells"].items():
        s, arm, cell = key.split("|")
        cols = [_pct(z[k]) for k in ("accuracy", "no_report", "answered_unanswerable", "work_zone_strict", "y2016_strict")]
        lines.append(" | ".join([f"| {s}", arm, G.CELLS[cell], *cols]) + " |")
    lines += [
        "",
        "## Tests",
        "",
        "Paired by question. Exact two-sided sign-flip p on template sums, Holm inside each family and measure. Detected means p below 0.05. Not detected does not mean no effect.",
        "",
        "| Family | Measure | Setting | Contrast | n | Points | 95% interval | Exact p | Holm p |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in res["tests"]:
        cols = [r["family"], r["measure"].replace("_lack", ", lack reading"), r["setting"], r["contrast"], r["n"], f"{r['diff']:+.1f}"]
        cols += [f"[{r['ci'][0]:.0f}, {r['ci'][1]:.0f}]", f"{r['p']:.4g}", f"{r['holm']:.4g}"]
        lines.append("| " + " | ".join(map(str, cols)) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--runs", type=Path, nargs="+", default=[], help="run folders of the launcher")
    ap.add_argument("--baseline", type=Path, nargs="+", default=[], help="run folders of the released prompt")
    ap.add_argument("--out", type=Path, help="where to write the grades")
    ap.add_argument("--grades", type=Path, help="a grades file to analyse")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args()
    if bool(a.grades) == bool(a.runs or a.baseline) or (not a.grades and not a.out):
        ap.error("give --grades, or --runs and --baseline with --out")
    if a.out:
        grades, lost = grade_runs(a.runs, a.baseline)
        write_grades(grades, a.out)
        print(f"{len(grades)} grades, incomplete cells left out: {lost or 'none'}")
    if a.json or a.md:
        res = analyse(load_grades(a.grades or a.out))
        if a.json:
            a.json.write_text(json.dumps(res, indent=1) + "\n")
        if a.md:
            a.md.write_text(to_markdown(res))


if __name__ == "__main__":
    main()
