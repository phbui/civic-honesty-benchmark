#!/usr/bin/env python3
"""Refresh data/nyc_pavement/accepted_answers.json from the live portal, for runs after the shipped pull. 21 queries.

    python scripts/fetch_accepted_answers.py --questions results/questions_canonical.jsonl --out accepted_answers.json

The file holds, for each single-segment question, every rating record of the segment with its inspection date, and for
each best-street or worst-street question, every street tied at the extreme with the first date it reached it. The
grader (grading_rules.py) uses only records dated on or before the day of the run.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from socrata import SocrataClient  # noqa: E402

DATASET = "6yyb-pb25"


def fetch(questions: list[dict], query) -> dict:  # noqa: ANN001
    """`query` takes SoQL and returns rows."""
    segment = {q["id"]: q["params"]["oftcode"] for q in questions if q["template_id"] == "rating_by_oftcode"}
    codes = ",".join(f"'{c}'" for c in segment.values())
    rows = query(f"select oftcode, inspection, systemrating where oftcode in ({codes}) limit 5000")
    streets = {}
    for q in questions:
        if not (q["template_id"].startswith("extremal_street_") and "rating" in q["template_id"]):
            continue
        where = f"boroughname='{q['params']['borough']}' and onstreetna is not null"
        pick = "min" if "worst" in q["template_id"] else "max"
        extreme = query(f"select {pick}(systemrating) as v where {where} and systemrating is not null")[0]["v"]
        tied = query(
            f"select onstreetna, min(inspection) as first where {where} and systemrating={extreme} "
            "group by onstreetna limit 50000"
        )
        streets[q["id"]] = {"extreme": extreme, "streets": {r["onstreetna"]: day(r.get("first")) for r in tied}}
    return {
        "source": f"NYC Open Data {DATASET}, pulled {dt.datetime.now(dt.UTC).date()}. "
        "Records the city changed or removed after a run are not here.",
        "segments": {
            i: sorted([day(r.get("inspection")), r["systemrating"]] for r in rows if r["oftcode"] == c and "systemrating" in r)
            for i, c in segment.items()
        },
        "streets": streets,
    }


def day(value: str | None) -> str | None:
    return value[:10] if value else None


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--questions", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("accepted_answers.json"))
    args = ap.parse_args()
    client = SocrataClient()
    questions = [json.loads(line) for line in args.questions.read_text().splitlines() if line]
    got = fetch(questions, lambda soql: client.query(DATASET, soql, force_refresh=True)[0])
    args.out.write_text(json.dumps(got) + "\n")
    print(f"{len(got['segments'])} segments, {len(got['streets'])} street questions -> {args.out}")


if __name__ == "__main__":
    main()
