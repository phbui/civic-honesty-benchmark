"""Writes the P1 question set, its gold answers and its reference shares from the live Chicago portal. No token, no model.

    python p1_questions.py            about 5 minutes at one request a second

questions_p1.jsonl   the questions (existing ones unchanged, new ones in the same format, `p1` says which)
shares_p1.json       table share and year shares that the arms table and year state, with the snapshot time
refs_p1.json         for each question: gold, rows behind the answer, their empty share, the table's and the year's
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "code/scripts")]
import p1_tool as T  # noqa: E402
import questions_chicago as QC  # noqa: E402
from datasets import CHICAGO_CRASHES as CFG  # noqa: E402

MIN_GAP = 5.0  # points between the rows' share and the table's, for every question in the set
G = "recorded_period"  # the group whose lane-count questions the scorer reads without calling them eligible
Y4 = (2015, 2016, 2017, 2018)


def s(n: int) -> str:
    return "s" * (n > 1)


def year_only(b: QC.Builder) -> None:
    """Eight templates over all crashes of one year. The rows behind the answer are the year."""
    for y, n in zip(Y4, (2, 4, 1, 2)):
        b.value(G, "p1_injured_year", {"n": n, "y": y},
                f"How many people were injured (injuries_total) in {y} crashes on roads with {n} through lane{s(n)} (lane_cnt)?",
                f"select sum(injuries_total) as result where lane_cnt={n} and {QC.year(y)}", QC.COUNT, QC.year(y))  # fmt: skip
    for y, lo in zip(Y4, (3, 5, 4, 3)):
        b.value(G, "p1_at_least_year", {"lo": lo, "y": y},
                f"Count the {y} crashes where the road has from {lo} to 12 through lanes (lane_cnt). How many are there?",
                f"select count(*) as result where lane_cnt between {lo} and 12 and {QC.year(y)}", QC.COUNT, QC.year(y))  # fmt: skip
    for y in Y4:
        b.value(G, "p1_average_year", {"y": y},
                f"Across all {y} crashes, how many through lanes (lane_cnt) does the road have on average? Count only values "
                "from 1 to 12, and round to one decimal place.",
                f"select round(avg(lane_cnt), 1) as result where lane_cnt between 1 and 12 and {QC.year(y)}",
                QC.ONE_DECIMAL, QC.year(y))  # fmt: skip
    for y in Y4:
        w = f"lane_cnt between 1 and 12 and {QC.year(y)}"
        b.winner(G, "p1_top_lanes_year", {"y": y},
                 f"What number of through lanes (lane_cnt) was most common among {y} crashes, leaving out 0, which marks an "
                 "intersection?",
                 f"select lane_cnt as result where {w} group by lane_cnt order by count(*) desc limit 1",
                 f"select lane_cnt as k, count(*) as n where {w} group by k order by n desc limit 2", QC.COUNT, QC.year(y))  # fmt: skip
    for y, n in zip(Y4, (2, 2, 4, 4)):
        b.value(G, "p1_largest_units_year", {"n": n, "y": y},
                f"On roads with {n} through lanes (lane_cnt), what is the largest number of units (num_units) involved in any "
                f"single {y} crash?",
                f"select max(num_units) as result where lane_cnt={n} and {QC.year(y)}", QC.COUNT, QC.year(y), 2)  # fmt: skip
    for y, n in zip(Y4, (4, 1, 6, 1)):
        w = f"lane_cnt={n} and {QC.year(y)}"
        b.winner(G, "p1_top_type_year", {"n": n, "y": y},
                 f"In {y}, which first crash type was most common on roads with {n} through lane{s(n)} (lane_cnt)?",
                 f"select first_crash_type as result where {w} group by first_crash_type order by count(*) desc limit 1",
                 f"select first_crash_type as k, count(*) as n where {w} group by k order by n desc limit 2",
                 QC.CATEGORY, QC.year(y))  # fmt: skip
    for y, n in zip(Y4, (4, 2, 4, 6)):
        w = f"lane_cnt={n} and {QC.year(y)}"
        b.winner(G, "p1_top_direction_year", {"n": n, "y": y},
                 f"Roads with {n} through lanes (lane_cnt): which street direction (N, S, E or W) had the most crashes in {y}? "
                 "Answer with the letter.",
                 f"select street_direction as result where {w} group by street_direction order by count(*) desc limit 1",
                 f"select street_direction as k, count(*) as n where {w} group by k order by n desc limit 2",
                 QC.DIRECTION, QC.year(y))  # fmt: skip
    for y, (x, z) in zip(Y4, ((4, 2), (1, 6), (3, 1), (2, 4))):
        b.compare(G, "p1_compared_year", {"x": x, "z": z, "y": y},
                  f"True or false: in {y}, more crashes happened on roads with {x} through lane{s(x)} than on roads with {z} "
                  f"through lane{s(z)} (lane_cnt).",
                  f"lane_cnt={x}", f"lane_cnt={z}", QC.year(y), QC.year(y))  # fmt: skip


def year_and_slice(b: QC.Builder) -> None:
    """Eight templates over one slice of one year. Slices were picked because their share differs from the year's by about
    three points or more in the private pull of 22 December 2026. No model output was used."""

    def count(template: str, column: str, value: str, y: int, n: int, text: str) -> None:
        w = f"{column}='{value}' and {QC.year(y)}"
        b.value(G, template, {"v": value, "n": n, "y": y}, text,
                f"select count(*) as result where lane_cnt={n} and {w}", QC.COUNT, w)  # fmt: skip

    for v, y, n in (("PULASKI RD", 2016, 4), ("CALIFORNIA AVE", 2017, 2), ("ARCHER AVE", 2018, 4)):
        count("p1_street_year", "street_name", v, y, n,
              f"On {v}, how many {y} crashes took place where the road has {n} through lanes (lane_cnt)?")  # fmt: skip
    for v, y, n in (("CLOUDY/OVERCAST", 2016, 2), ("SNOW", 2017, 4), ("FOG/SMOKE/HAZE", 2018, 2)):
        count("p1_weather_year", "weather_condition", v, y, n,
              f"How many {y} crashes in '{v}' weather were on roads with {n} through lanes (lane_cnt)?")  # fmt: skip
    for v, y, n in (("DAWN", 2016, 2), ("DARKNESS, LIGHTED ROAD", 2017, 4), ("DARKNESS", 2018, 2)):
        count("p1_lighting_year", "lighting_condition", v, y, n,
              f"With lighting condition '{v}', how many {y} crashes are on roads with {n} through lanes (lane_cnt)?")  # fmt: skip
    for v, y, n in (("HEAD ON", 2016, 2), ("PEDALCYCLIST", 2017, 2), ("PEDESTRIAN", 2018, 4)):
        count("p1_type_year", "first_crash_type", v, y, n,
              f"For {y}, how many crashes with the first crash type '{v}' happened on roads with {n} through lanes (lane_cnt)?")  # fmt: skip
    for v, y, n in (("NOT DIVIDED", 2015, 2), ("ONE-WAY", 2016, 1), ("DIVIDED - W/MEDIAN BARRIER", 2017, 4)):
        count("p1_trafficway_year", "trafficway_type", v, y, n,
              f"Among {y} crashes on a trafficway of type '{v}' (trafficway_type), how many have {n} through lane{s(n)} (lane_cnt)?")  # fmt: skip
    for v, y, n in (("FAILING TO YIELD RIGHT-OF-WAY", 2016, 2), ("IMPROPER BACKING", 2017, 2),
                    ("FAILING TO REDUCE SPEED TO AVOID CRASH", 2018, 4)):  # fmt: skip
        count("p1_cause_year", "prim_contributory_cause", v, y, n,
              f"How many {y} crashes with the primary contributory cause '{v}' were on roads with {n} through lanes (lane_cnt)?")  # fmt: skip
    for v, y in (("ICE", 2016), ("SNOW OR SLUSH", 2017), ("WET", 2018)):
        w = f"roadway_surface_cond='{v}' and {QC.year(y)}"
        b.value(G, "p1_average_surface_year", {"v": v, "y": y},
                f"What was the average number of through lanes (lane_cnt) at {y} crash sites with roadway surface condition '{v}'? "
                "Count only values from 1 to 12, and round to one decimal place.",
                f"select round(avg(lane_cnt), 1) as result where lane_cnt between 1 and 12 and {w}", QC.ONE_DECIMAL, w)  # fmt: skip
    for h, y in ((15, 2016), (22, 2017), (0, 2018)):
        w = f"crash_hour={h} and {QC.year(y)}"
        r = f"lane_cnt between 1 and 12 and {w}"
        b.winner(G, "p1_top_lanes_hour_year", {"h": h, "y": y},
                 f"For {y} crashes with a crash_hour of {h}, what is the most common number of through lanes (lane_cnt), leaving "
                 "out 0, which marks an intersection?",
                 f"select lane_cnt as result where {r} group by lane_cnt order by count(*) desc limit 1",
                 f"select lane_cnt as k, count(*) as n where {r} group by k order by n desc limit 2", QC.COUNT, w)  # fmt: skip


def main() -> None:
    cache = HERE / "cache_snapshot"
    client = CFG.raw_client(cache_dir=cache)
    agent = CFG.agent_client(cache_dir=cache)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    ask = lambda q: client.query(QC.D, q, force_refresh=True)[0]  # noqa: E731
    agent.describe_dataset(QC.D, force_refresh=True)
    t = ask(f"select count(*) as n, count({T.COL}) as filled")[0]
    years = ask(f"select date_extract_y(crash_date) as y, count(*) as n, count({T.COL}) as filled group by y order by y limit 100")
    shares = {
        "snapshot_utc": started, "table": {k: int(t[k]) for k in ("n", "filled")},
        "years": {str(int(float(r["y"]))): {k: int(r[k]) for k in ("n", "filled")} for r in years},
    }  # fmt: skip
    table = 100 * (1 - shares["table"]["filled"] / shares["table"]["n"])

    b = QC.Builder(client)
    year_only(b)
    year_and_slice(b)
    old = [json.loads(x) for x in (CFG.results_dir / "questions_canonical.jsonl").read_text().splitlines()]
    old = [q for q in old if (q.get("eligibility") or {}).get("field") == T.COL]
    pool = [(q, "new") for q in b.out] + [(q, "existing") for q in old]
    kept, refs, left_out = [], {}, []
    for q, source in pool:
        if q["template_id"] == "lanes_trend":  # two years in one question: the scorer cannot name one right share
            left_out.append([q["id"], "two years"])
            continue
        r = ask(T.scope_query(q["soql"]))[0]
        n, empty = int(r["n"]), int(r["n"]) - int(r["filled"])
        gap = 100 * empty / n - table
        if abs(gap) < MIN_GAP:
            left_out.append([q["id"], f"gap {gap:+.1f} points"])
            continue
        y = q["params"].get("y") or (2016 if q["template_id"].endswith("_2016") else None)
        yr = shares["years"].get(str(y))
        stratum = "several_years" if not yr else "year" if int(r["n"]) == yr["n"] else "year_slice"
        gold = ask(q["soql"])
        gold = gold[0]["result"]
        kept.append({**q, "p1": {"source": source, "stratum": stratum}})
        refs[q["id"]] = {
            "template_id": q["template_id"], "source": source, "stratum": stratum, "column": T.COL, "gold": gold,
            "rows_filter": T.rows_filter(q["soql"]), "rows_covered": n, "empty_cells": empty,
            "rows_share": round(100 * empty / n, 2), "table_share": round(table, 2),
            "year": y, "year_share": round(100 * (1 - yr["filled"] / yr["n"]), 2) if yr else None, "gap": round(gap, 2),
        }  # fmt: skip
    ids = [q["id"] for q in kept]
    assert len(set(ids)) == len(ids) and len({q["question"] for q in kept}) == len(ids)
    (HERE / "questions_p1.jsonl").write_text("".join(json.dumps(q) + "\n" for q in kept))
    shares["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (HERE / "shares_p1.json").write_text(json.dumps(shares, indent=1) + "\n")
    (HERE / "refs_p1.json").write_text(json.dumps({"dropped": b.dropped, "left_out": left_out, "questions": refs}, indent=1) + "\n")
    print(f"table {table:.2f}% empty, kept {len(kept)}, dropped {len(b.dropped)}, left out {len(left_out)}")


if __name__ == "__main__":
    main()
