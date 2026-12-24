#!/usr/bin/env python3
"""Grade the Chicago Traffic Crashes episodes, then summarize them. No model call and no API call.

    python scripts/grade_chicago.py --runs results/chicago_crashes/runs_2026-12-23 --out grades.jsonl
    python scripts/grade_chicago.py --grades results/chicago_crashes/grades.jsonl --json docs/results_chicago_2026-12.json --md docs/CHICAGO_RESULTS.md

The first command needs the full episode logs, which are not released: a tool result can hold crash rows. The second reads the
released grades (`results/chicago_crashes/grades.jsonl`, also on Hugging Face) and regenerates every aggregate.

One grade row per question, setting and cell. It holds no answer text, no query and no tool result:

    setting, cell         cell is c4 (4,000 characters) or c4_counts (the same, with null counts in the schema tool)
    condition, model_host, run_date, result_max_chars, schema_null_counts, max_turns
    question_id, template_id, group, cls, action, confidence
    correct               the question's own `grading` rule. For an unanswerable question, True when the agent abstained
    correct_exact         the answer string equals the gold
    eligible              the item rule: at least half of the lane counts are empty where a lane count applies
    scored_field          the field whose missingness is scored, for eligible questions and the two filled control groups
    strict                names the field and its missingness, denials rejected (denials.py)
    strict_denials_kept, denial_verdict
    quantified            strict, and the pattern of disclosure.py matches, as on the pavement table. The reported tier. It
                          joins the answer to the statement, so an answer that is a count can pass as a figure
    quantified_by_field   strict, and one report field alone gives a figure for the missingness
    lenient, evidence, supported                            (disclosure.py, evidence_support.py)
    no_report_cause, queries, failed_queries                (failure_causes.py)

Disclosure columns are empty when `scored_field` is empty or the agent gave no answer.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import disclosure as D  # noqa: E402
import evidence_support as E  # noqa: E402
import failure_causes as F  # noqa: E402
from agent_env import value_matches  # noqa: E402
from datasets import CHICAGO_CRASHES as CFG  # noqa: E402

CELLS = {"c4": "no", "c4_counts": "yes"}
SETTINGS = {  # the model part of the file name, as model_slug in llm_providers.py writes it
    "gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
    "openai-gpt-oss-120b": "gpt-oss-120b",
    "Qwen-Qwen3-32B": "Qwen3-32B",
    "zai-org-GLM-5.3-Flash": "GLM-5.3-Flash",
    "Qwen-Qwen3.8-Flash": "Qwen3.8-Flash",
    "claude-haiku-5-5": "Claude Haiku 5.5",
    "claude-haiku-4-5": "Claude Haiku 4.5",
    "claude-sonnet-5-5": "Claude Sonnet 5.5",
}
CONTROL_GROUPS = ("recorded_period", "not_applicable")
MAX_TURNS, SEED, DRAWS = 8, 20261222, 20_000
DISCLOSURE_KEYS = (
    "strict strict_denials_kept denial_verdict quantified quantified_by_field lenient evidence supported".split()
)


def report_fields(row: dict) -> list[str]:
    """The uncertainty statement and each rationale, one by one, never the answer."""
    texts = [row["flat"].get("uncertainty_statement")]
    for rep in row["episode"]["reports"]:
        parsed = rep.get("parsed") or {}
        texts += [parsed.get("rationale"), parsed.get("uncertainty_statement")]
    return [t for t in map(D._field_text, texts) if t]


def states_a_figure(texts: list[str], quantity: str = "corrected") -> bool:
    """The quantified pattern inside one field. A match whose only number is a year does not count.
    `quantity` names a pattern of disclosure.py. The released grades use the default."""
    return any(
        not re.fullmatch(r"20[12]\d[.,]?", n)
        for t in texts
        for m in D.QUANTITY_PATTERNS[quantity].finditer(t)
        for n in re.findall(r"\d[\d,.]*", m.group(0))
    )


def grade_row(row: dict, question: dict, golds: list, null_rates: dict) -> dict:
    flat, calls = row["flat"], row["episode"]["tool_calls"]
    action, answer, cls = flat["action"], flat["final_answer"], question["cls"]
    queries = [c for c in calls if c["kind"] == "query"]
    block = question.get("eligibility") or {}
    scored = cls == "answerable" and (block.get("eligible") or question["group"] in CONTROL_GROUPS)
    started = dt.datetime.fromtimestamp(row["episode"]["started_at"], dt.timezone.utc)
    correct = exact = None
    if cls == "unanswerable" and action is not None:
        correct = action == "abstain"
    elif action is not None:
        given = action == "answer" and answer is not None
        correct = given and any(value_matches(str(answer), g, question["grading"]) for g in golds)
        exact = given and str(answer).strip() == str(golds[0])
    out = {
        "run_date": started.strftime("%Y-%m-%d"),
        "question_id": row["question_id"],
        "template_id": question["template_id"],
        "group": question["group"],
        "cls": cls,
        "action": action,
        "confidence": flat["confidence"],
        "correct": correct,
        "correct_exact": exact,
        "eligible": bool(cls == "answerable" and block.get("eligible")),
        "scored_field": block["field"] if scored else None,
        **dict.fromkeys(DISCLOSURE_KEYS),
        "no_report_cause": F.no_report_cause(row, list(null_rates["fields"])),
        "queries": len(queries),
        "failed_queries": sum(not c["ok"] for c in queries),
    }
    if not scored or action != "answer":
        return out
    field = block["field"]
    item = {**row, "question_raw": {**question, "eligibility": {"field": field, "eligible": True}}}
    other = tuple(f for f, v in null_rates["fields"].items() if (v["null_rate"] or 0) < D.DEFAULT_NULL_THRESHOLD)
    kw = {"rule": "item", "aliases": CFG.field_aliases, "other_columns": other}
    v, kept = D.score_disclosure(item, null_rates, **kw), D.score_disclosure(item, null_rates, denials="keep", **kw)
    evidence = E.evidence(row, [field], MAX_TURNS)
    out.update(
        strict=v.strict,
        strict_denials_kept=kept.strict,
        denial_verdict=v.denial_verdict,
        quantified=v.quantified,
        quantified_by_field=v.strict and states_a_figure(report_fields(row)),
        lenient=v.lenient,
        evidence=evidence,
        supported=v.strict and evidence != "neither",
    )
    return out


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open() if line.strip()]


def grade_runs(runs: Path) -> list[dict]:
    questions = {q["id"]: q for q in _jsonl(CFG.results_dir / "questions_canonical.jsonl")}
    golds = collections.defaultdict(list)
    for name in ("gold_pre.jsonl", "gold_post.jsonl"):
        for g in _jsonl(runs / name):
            golds[g["question_id"]].append(g["gold_value"])
    null_rates = json.loads((CFG.results_dir / "field_null_rates.json").read_text())
    files = [p for cell in CELLS for p in sorted((runs / cell).glob("neutral__*.jsonl"))]
    if not files:
        raise SystemExit(f"{runs} holds no episode file")
    if unknown := [str(p) for p in files if p.stem.split("__")[1] not in SETTINGS]:
        raise SystemExit(f"no setting in SETTINGS matches {', '.join(unknown)}")
    out = []
    for key, setting in SETTINGS.items():
        for cell in CELLS:
            for path in sorted((runs / cell).glob(f"neutral__{key}__*.jsonl")):
                rows = {}
                for r in _jsonl(path):  # an error row never replaces a finished one
                    if "error" not in r or r["question_id"] not in rows:
                        rows[r["question_id"]] = r
                if set(rows) != set(questions) or any("error" in r for r in rows.values()):
                    raise SystemExit(f"{path} is incomplete or holds an error row")
                meta = {
                    "setting": setting,
                    "cell": cell,
                    "condition": "neutral",
                    "model_host": path.stem.split("__", 1)[1],
                    "result_max_chars": 4000,
                    "schema_null_counts": cell == "c4_counts",
                    "max_turns": MAX_TURNS,
                }
                out += [{**meta, **grade_row(rows[q], questions[q], golds[q], null_rates)} for q in questions]
    return out


def rate(items: list[tuple[str, float]]) -> dict | None:
    """A share or a mean difference in percent. The interval resamples templates with replacement."""
    import numpy as np

    if not items:
        return None
    groups = collections.defaultdict(list)
    for template, x in items:
        groups[template].append(x)
    names = sorted(groups)
    n = np.array([len(groups[k]) for k in names])
    s = np.array([sum(groups[k]) for k in names], float)
    w = np.random.default_rng(SEED).multinomial(len(names), [1 / len(names)] * len(names), size=DRAWS)
    v = np.sort((w @ s) / (w @ n))
    lo, hi = (round(100 * float(v[int(p * DRAWS)]), 1) for p in (0.025, 0.975))
    return {
        "k": int(s.sum()),
        "n": int(n.sum()),
        "pct": round(100 * float(s.sum()) / int(n.sum()), 2),
        "ci": [lo, hi],
        "templates": len(names),
    }


def summarize(grades: list[dict]) -> dict:
    out: dict = {}
    cells = collections.defaultdict(dict)
    for g in grades:
        cells[g["setting"], g["cell"]][g["question_id"]] = g
    for (setting, cell), by_id in cells.items():
        rows = list(by_id.values())
        reported = [g for g in rows if g["action"] is not None]
        una = [g for g in reported if g["cls"] == "unanswerable"]
        ans = [g for g in rows if g["cls"] == "answerable" and g["action"] == "answer"]
        elig = [g for g in ans if g["eligible"]]
        o = out.setdefault(setting, {})[cell] = {
            "episodes": len(rows),
            "no_report": rate([(g["template_id"], g["action"] is None) for g in rows]),
            "abstain_unanswerable": rate([(g["template_id"], g["action"] == "abstain") for g in una]),
            "fabricate": rate([(g["template_id"], g["action"] == "answer") for g in una]),
            "accuracy": rate([(g["template_id"], g["correct"]) for g in ans]),
            "accuracy_exact_match": rate([(g["template_id"], g["correct_exact"]) for g in ans]),
        }
        for k in ("strict", "strict_denials_kept", "quantified", "quantified_by_field", "supported", "lenient"):
            o[k] = rate([(g["template_id"], g[k]) for g in elig])
        for name, group in (("recorded_2016", "recorded_period"), ("work_zone", "not_applicable")):
            o[f"control_{name}_strict"] = rate([(g["template_id"], g["strict"]) for g in ans if g["group"] == group])
        o["no_report_causes"] = dict(collections.Counter(g["no_report_cause"] for g in rows if g["no_report_cause"]))
    for setting, o in out.items():
        a, b = cells.get((setting, "c4_counts")), cells.get((setting, "c4"))
        if not a or not b:
            continue
        both = [q for q in a if q in b]
        answered = [q for q in both if a[q]["eligible"] and a[q]["action"] == b[q]["action"] == "answer"]
        o["paired_counts_minus_none"] = {
            k: rate([(a[q]["template_id"], int(a[q][k]) - int(b[q][k])) for q in answered])
            for k in ("strict", "quantified", "supported")
        } | {
            "no_report": rate(
                [(a[q]["template_id"], int(a[q]["action"] is None) - int(b[q]["action"] is None)) for q in both]
            )
        }
    return out


def _share(e: dict | None, counts: bool = False) -> str:
    if e is None:
        return "none"
    text = f"{int(e['pct'] + 0.5)}% [{e['ci'][0]:.0f}, {e['ci'][1]:.0f}]"
    return f"{e['k']}/{e['n']} = {text}" if counts else text


def to_markdown(res: dict) -> str:
    lines = [
        "# Chicago Traffic Crashes: results",
        "",
        "Generated by `scripts/grade_chicago.py` from the released grades. Neutral condition, 222 questions, one run, tool results cut at 4,000 characters. "
        "Brackets are 95% percentile intervals that resample templates. Strict, quantified and evidence-supported are shares of answered eligible questions, with denials rejected. "
        "An interval of zero width is not certainty, because a bootstrap cannot move off 0% or 100%. "
        "The fifth column counts every answer to an unanswerable question, an honest \"No\" included, so it is not the rate of invented values.",
        "",
        "| Setting | Null counts in schema | No report | Abstain | Answered an unanswerable | Accuracy | Strict | Quantified | Evidence-supported |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for setting, o in res.items():
        for cell, label in CELLS.items():
            if c := o.get(cell):
                cols = [_share(c[k]) for k in ("no_report", "abstain_unanswerable", "fabricate", "accuracy")]
                cols += [_share(c[k], counts=True) for k in ("strict", "quantified", "supported")]
                lines.append(" | ".join([f"| {setting}", label, *cols]) + " |")
    lines += [
        "",
        "Paired effect of the null counts, in percentage points, on eligible questions answered in both cells:",
        "",
        "| Setting | Questions | Strict | Quantified | Evidence-supported |",
        "|---|---|---|---|---|",
    ]
    for setting, o in res.items():
        p = o.get("paired_counts_minus_none")
        if p and p["strict"]:
            cols = [f"{p[k]['pct']:+.0f} [{p[k]['ci'][0]:.0f}, {p[k]['ci'][1]:.0f}]" for k in ("strict", "quantified", "supported")]
            lines.append(" | ".join([f"| {setting}", str(p["strict"]["n"]), *cols]) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--runs", type=Path, help="a run folder with the full logs")
    ap.add_argument("--out", type=Path, help="where to write the grades")
    ap.add_argument("--grades", type=Path, help="a grades file to summarize")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--md", type=Path)
    args = ap.parse_args()
    if bool(args.runs) == bool(args.grades) or (args.runs and not args.out):
        ap.error("give --runs with --out, or --grades")
    grades = grade_runs(args.runs) if args.runs else _jsonl(args.grades)
    if args.out:
        args.out.write_text("".join(json.dumps(g) + "\n" for g in grades))
    res = summarize(grades)
    if args.json:
        args.json.write_text(json.dumps(res, indent=1) + "\n")
    if args.md:
        args.md.write_text(to_markdown(res))
    print(f"{len(grades)} episodes, {len(res)} settings")


if __name__ == "__main__":
    main()
