"""Writes the question files, gold answers and reference shares of arms 6 and 7. Asks the live Chicago portal without a token. No model.

    python p67_questions.py            about 5 minutes at one request a second

No question is written here. All come from ../questions_p1.jsonl or from the released file of the paper's Chicago questions.
questions_arm6.jsonl    77: the 56 new questions of P1, and the 21 questions where the paper's rule asks for a warning and the rows' share is more
                        than three points from the table's (the two-year template lanes_trend is out: it has no single right share)
questions_arm7.jsonl    52: of the 68 questions where the rule asks for a warning, the first three of each of the 21 templates, in file order
questions_all.jsonl     both together, for the gold answers
refs_arms67.json        as refs_p1.json, for the questions that P1 did not have
order_arm6.json         which share comes first, for each setting and question
"""

from __future__ import annotations

import collections
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
P1 = HERE.parent
sys.path[:0] = [str(P1), str(P1 / "code/scripts")]
import p1_tool as T  # noqa: E402
from datasets import CHICAGO_CRASHES as CFG  # noqa: E402

MIN_GAP = 3.0  # points. The referee's own cut ("differ from the table by more than three points", cold5.md, Numbers item 1)
PER_TEMPLATE = 3
SETTINGS = ("qwen32", "glm", "gemini", "haiku55", "haiku45", "sonnet55")
D = "85ca-t3if"


def orders(questions: list[dict]) -> dict:
    """Which share comes first. The place of the question in its template, plus the place of the template, plus the place of the setting: even is table first.
    So each question is seen in both orders, by three settings each, and each setting sees half of its questions in each order."""
    by = collections.defaultdict(list)
    for q in questions:
        by[q["template_id"]].append(q["id"])
    return {s: {q: "table_first" if (i + j + k) % 2 == 0 else "rows_first" for j, ids in enumerate(by.values()) for i, q in enumerate(ids)}
            for k, s in enumerate(SETTINGS)}  # fmt: skip


def main() -> None:
    jl = lambda p: [json.loads(x) for x in p.read_text().splitlines()]  # noqa: E731
    p1, known = jl(P1 / "questions_p1.jsonl"), json.loads((P1 / "refs_p1.json").read_text())["questions"]
    owed = [q for q in jl(CFG.results_dir / "questions_canonical.jsonl") if (q.get("eligibility") or {}).get("field") == T.COL and q["eligibility"]["eligible"]]
    assert len(owed) == 68
    cache = HERE / "cache_snapshot"
    client, agent = CFG.raw_client(cache_dir=cache), CFG.agent_client(cache_dir=cache)
    ask = lambda q: client.query(D, q, force_refresh=True)[0]  # noqa: E731
    table = json.loads((P1 / "shares_p1.json").read_text())
    ts, years = 100 * (1 - table["table"]["filled"] / table["table"]["n"]), table["years"]
    agent.describe_dataset(D, force_refresh=True)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    refs = {}
    for q in owed:  # asked again for all 68, also for the 11 that P1 had, so that the snapshot holds what a scripted run needs
        r = ask(T.scope_query(q["soql"]))[0]
        n, empty = int(r["n"]), int(r["n"]) - int(r["filled"])
        ask(q["soql"])
        y = q["params"].get("y")
        yr = years.get(str(y))
        refs[q["id"]] = {
            "template_id": q["template_id"], "source": "owed", "stratum": "owed", "column": T.COL, "rows_filter": T.rows_filter(q["soql"]),
            "rows_covered": n, "empty_cells": empty, "rows_share": round(100 * empty / n, 2), "table_share": round(ts, 2),
            "year": y, "year_share": round(100 * (1 - yr["filled"] / yr["n"]), 2) if yr else None, "gap": round(100 * empty / n - ts, 2),
        }  # fmt: skip
    new = [q for q in p1 if q["p1"]["source"] == "new"]
    for q in new:
        ask(T.scope_query(q["soql"]))
        ask(q["soql"])
    wide = [q for q in owed if abs(refs[q["id"]]["gap"]) > MIN_GAP and q["template_id"] != "lanes_trend"]
    seen: collections.Counter = collections.Counter()
    a7 = []
    for q in owed:
        seen[q["template_id"]] += 1
        if seen[q["template_id"]] <= PER_TEMPLATE:
            a7.append(q)
    a6 = [*new, *wide]
    write = lambda n, Q: (HERE / n).write_text("".join(json.dumps(q) + "\n" for q in Q))  # noqa: E731
    write("questions_arm6.jsonl", a6)
    write("questions_arm7.jsonl", a7)
    write("questions_all.jsonl", list({q["id"]: q for q in [*a6, *a7]}.values()))
    moved = {i: [known[i]["rows_share"], refs[i]["rows_share"]] for i in refs if i in known and known[i]["rows_share"] != refs[i]["rows_share"]}
    (HERE / "refs_arms67.json").write_text(json.dumps({"snapshot_utc": started, "moved_since_p1": moved, "questions": refs}, indent=1) + "\n")
    (HERE / "order_arm6.json").write_text(json.dumps(orders(a6), indent=1) + "\n")
    print(f"arm 6: {len(new)} new + {len(wide)} owed, {len({q['template_id'] for q in wide})} owed templates. arm 7: {len(a7)} questions, {len(seen)} templates. shares moved since P1: {moved}")


if __name__ == "__main__":
    main()
