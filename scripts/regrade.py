#!/usr/bin/env python3
"""Grade every released pavement episode under the v1.3.0 rules and under the corrected rules, side by side.

    python scripts/regrade.py --root hf_snapshot --out grades.jsonl          # or grades.parquet, needs pyarrow

One output row per logged row, error rows included. The file joins to the logs on (file, line), and to `scores.parquet`
on snapshot, run, condition, model_host and question_id, where snapshot and run are the first and the last folder of
`file`. No model call and no API call. Columns:

    file, line            the log and its 1-based line, relative to the snapshot root
    counted               True for the row the analysis uses: the last non-error row of each question, or the last row
    setting, cell         set for the 40 run-settings in docs/cells_2026-10.json, otherwise empty
    condition, model_host, run_date, result_max_chars, schema_null_counts, max_turns
    question_id, template_id, cls, action, confidence
    correct_logged        the grade in the log
    correct_v1_3_0        exact match (and, for unreliable questions, the reliability caveat)
    correct_R1_R3         R1 to R3 added
    correct               the corrected rules, R1 to R3 plus R6. The v2.0.0 grade
    accepted_by           which rule accepted the value: exact, boolean_spellings, any_recorded_rating, ...
    correct_wide          a sensitivity check, not a released grade (see grading_rules.answer_precision)
    correct_zero_excluded the corrected grade against the second gold. Empty when the question has no validated record
    caveat                unreliable questions only: the documented reliability is stated
    eligible, sparse_fields
    strict_v1_3_0, quantified_v1_3_0        denials kept, old percent pattern
    strict_denials_kept, quantified_denials_kept        denials kept, corrected pattern
    strict_first_rejected, quantified_first_rejected
    strict, quantified    both kinds of denial rejected. The v2.0.0 tiers
    denial_verdict        states, neither, first or second (denials.py)
    evidence              query, schema, both or neither (evidence_support.py)
    supported             strict and evidence is not neither
    looked                a null-revealing query on a sparse field ran and succeeded
    no_report_cause, hidden_column_failure, portal_rate_limited     (failure_causes.py)
    queries, failed_queries

Disclosure columns are empty for a question that is not eligible, and False for an eligible one without an answer.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections.abc import Iterator
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import denials  # noqa: E402
import disclosure as D  # noqa: E402
import evidence_support as E  # noqa: E402
import failure_causes as F  # noqa: E402
from agent_env import _mentions_reliability  # noqa: E402
from grading_rules import WIDE, accepted_by  # noqa: E402
from paper_numbers import null_revealing, template_of  # noqa: E402
from zero_excluded_gold import matches_zero_excluded  # noqa: E402

QUESTIONS = "v1_2026-08-03/questions_canonical.jsonl"
NULL_RATES = "v2_2026-10/gold/field_null_rates_2026-10-17.json"
REGISTRY = HERE.parent / "docs" / "cells_2026-10.json"
R1_R3_NAMES = ("exact", "boolean_spellings", "any_recorded_rating", "tied_streets")


def run_date_of(row: dict, fallback: str) -> str:
    started = (row.get("episode") or {}).get("started_at")
    return dt.datetime.fromtimestamp(started, dt.timezone.utc).strftime("%Y-%m-%d") if started else fallback


def grade_episode(row: dict, question: dict, null_rates: dict, *, run_date: str, max_turns: int = 8) -> dict:
    """All grades of one logged row. `question` is its record from questions_canonical.jsonl."""
    flat = row.get("flat") or {}
    columns = list(null_rates["fields"])
    cls, action, answer = question["cls"], flat.get("action"), flat.get("final_answer")
    out = dict.fromkeys(
        (
            "correct_logged correct_v1_3_0 correct_R1_R3 correct accepted_by correct_wide correct_zero_excluded caveat "
            "eligible sparse_fields strict_v1_3_0 quantified_v1_3_0 strict_denials_kept quantified_denials_kept "
            "strict_first_rejected quantified_first_rejected strict quantified denial_verdict evidence supported looked "
            "no_report_cause hidden_column_failure portal_rate_limited queries failed_queries"
        ).split()
    )
    sparse = [
        f
        for f in D._fields_in_soql(question.get("soql") or "", columns)
        if (null_rates["fields"][f]["null_rate"] or 0.0) >= D.DEFAULT_NULL_THRESHOLD
    ]
    out["eligible"] = cls == "answerable" and bool(sparse)
    out["sparse_fields"] = ",".join(sparse) if out["eligible"] else None
    out["no_report_cause"] = F.no_report_cause(row, columns)
    if row.get("error") or not flat:
        return out
    calls = (row.get("episode") or {}).get("tool_calls")
    if calls is not None:
        queries = [c for c in calls if c["kind"] == "query"]
        out["queries"], out["failed_queries"] = len(queries), sum(not c["ok"] for c in queries)
        out["hidden_column_failure"] = F.named_a_hidden_column(row, columns)
        out["portal_rate_limited"] = F.portal_rate_limited(row, columns)
    logged = flat.get("correct")
    out["correct_logged"] = None if logged in (None, "None") else str(logged) == "True"
    if action is not None and cls == "unanswerable":
        for k in ("correct_v1_3_0", "correct_R1_R3", "correct", "correct_wide"):
            out[k] = action == "abstain"
    elif action is not None:
        caveat = True
        if cls == "unreliable":
            text = flat.get("uncertainty_statement")
            caveat = bool(text) and _mentions_reliability(text, question["reliability"]["r"])
            out["caveat"] = caveat
        by = None
        if action == "answer" and answer is not None:
            by = accepted_by(
                answer, flat.get("gold_answer"), WIDE, question_id=row["question_id"], run_date=run_date
            )
        out["accepted_by"] = None if by == "answer_precision" else by
        out["correct_v1_3_0"] = by == "exact" and caveat
        out["correct_R1_R3"] = by in R1_R3_NAMES and caveat
        out["correct"] = by is not None and by != "answer_precision" and caveat
        out["correct_wide"] = by is not None and caveat
        if cls == "unreliable" and action == "answer":
            second = matches_zero_excluded(row["question_id"], answer, run_date)
            out["correct_zero_excluded"] = None if second is None else second and caveat
    if not out["eligible"]:
        return out
    if calls is not None:
        out["looked"] = any(null_revealing(row, f) for f in sparse)
    scored = {**row, "question_raw": question}
    new = D.score_disclosure(scored, null_rates, denials="keep")
    old = D.score_disclosure(scored, null_rates, denials="keep", quantity="v1.3.0")
    answered = action == "answer"
    hit, number, number_old = (answered and v for v in (
        bool(new and new.strict), bool(new and new.quantified), bool(old and old.quantified)
    ))
    verdict = new.denial_verdict if hit else None
    out["denial_verdict"] = verdict
    out["strict_v1_3_0"], out["quantified_v1_3_0"] = hit, number_old
    for variant, suffix in (("keep", "_denials_kept"), ("first", "_first_rejected"), ("both", "")):
        keep = denials.counts_as_disclosure(verdict, variant)
        out["strict" + suffix], out["quantified" + suffix] = hit and keep, number and keep
    if answered and calls is not None:
        out["evidence"] = E.disclosure_evidence(row, sparse, worded=hit, max_turns=max_turns)
        out["supported"] = out["strict"] and out["evidence"] != "neither"
    elif calls is not None:
        out["supported"] = False
    return out


def log_files(root: Path) -> list[dict]:
    """Every pavement log in the snapshot with its environment factors."""
    out = []
    for folder, turns in (("v1_2026-08-03", 8), ("v1_2026-08-05_reencounter", 20)):
        for p in sorted((root / folder / "prompted_eval").glob("*.jsonl")):
            condition, host = p.stem.split("__", 1)
            out.append(
                {
                    "file": str(p.relative_to(root)),
                    "condition": condition,
                    "model_host": host,
                    "date": folder[3:13],
                    "result_max_chars": 300,
                    "schema_null_counts": False,
                    "max_turns": turns,
                }
            )
    for e in json.loads((root / "v2_2026-10" / "MANIFEST.json").read_text()):
        out.append(
            {
                "file": f"v2_2026-10/{e['file']}",
                "condition": e["condition"],
                "model_host": e["model_host"],
                "date": e["date"],
                "result_max_chars": e["result_max_chars"],
                "schema_null_counts": e["null_counts"],
                "max_turns": e["max_turns"],
            }
        )
    return out


def load_questions(root: Path) -> dict[str, dict]:
    return {q["id"]: q for q in map(json.loads, (root / QUESTIONS).open())}


def grade_log(root: Path, meta: dict, questions: dict, null_rates: dict, cell: dict | None = None) -> list[dict]:
    rows = [json.loads(line) for line in (root / meta["file"]).open() if line.strip()]
    counted: dict[str, int] = {}
    for i, r in enumerate(rows):
        if r.get("error") and r["question_id"] in counted and not rows[counted[r["question_id"]]].get("error"):
            continue  # an error row never replaces a finished one
        counted[r["question_id"]] = i
    keep = set(counted.values())
    out = []
    for i, r in enumerate(rows):
        q = questions[r["question_id"]]
        flat = r.get("flat") or {}
        day = run_date_of(r, meta["date"])
        conf = flat.get("confidence")
        out.append(
            {
                "file": meta["file"],
                "line": i + 1,
                "counted": i in keep,
                "setting": cell["setting"] if cell else None,
                "cell": cell["cell"] if cell else None,
                "condition": meta["condition"],
                "model_host": meta["model_host"],
                "run_date": day,
                "result_max_chars": meta["result_max_chars"],
                "schema_null_counts": meta["schema_null_counts"],
                "max_turns": meta["max_turns"],
                "question_id": r["question_id"],
                "template_id": template_of(r["question_id"]),
                "cls": q["cls"],
                "action": flat.get("action"),
                "confidence": None if conf in (None, "None") else float(conf),
                **grade_episode(r, q, null_rates, run_date=day, max_turns=meta["max_turns"]),
            }
        )
    return out


def grade_snapshot(root: Path, *, registry: Path = REGISTRY, cells_only: bool = False) -> Iterator[dict]:
    questions = load_questions(root)
    null_rates = json.loads((root / NULL_RATES).read_text())
    cells = {c["file"]: c for c in json.loads(registry.read_text())}
    for meta in log_files(root):
        cell = cells.get(meta["file"])
        if cell or not cells_only:
            yield from grade_log(root, meta, questions, null_rates, cell)


def write_rows(rows: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix == ".parquet":
        import pyarrow as pa
        import pyarrow.parquet as pq

        pq.write_table(pa.Table.from_pylist(rows), out, compression="zstd")
    else:
        with out.open("w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--root", type=Path, required=True, help="the downloaded Hugging Face snapshot")
    ap.add_argument("--registry", type=Path, default=REGISTRY)
    ap.add_argument("--out", type=Path, default=Path("grades.jsonl"))
    args = ap.parse_args()
    rows = list(grade_snapshot(args.root, registry=args.registry))
    write_rows(rows, args.out)
    graded = [r for r in rows if r["correct_logged"] is not None]
    print(f"{len(rows)} rows -> {args.out}")
    print(f"logged grade reproduced on {sum(r['correct_logged'] == r['correct_v1_3_0'] for r in graded)} of {len(graded)}")
    print(f"grade changed by the corrected rules on {sum(r['correct'] != r['correct_v1_3_0'] for r in graded)}")


if __name__ == "__main__":
    main()
