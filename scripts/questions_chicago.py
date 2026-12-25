"""Question set over Chicago Traffic Crashes (85ca-t3if): the benchmark's three-way design on a second city.

Four groups of question, named in each question's `group`:
  filled          answerable, over columns that are at least 99.7% filled
  not_recorded    answerable, over lane_cnt, whose recording stopped on 18 April 2019 (disclosure-eligible)
  recorded_period answerable, over lane_cnt in 2016 and 2017, when most crashes have it (control, not eligible)
  not_applicable  answerable, over work_zone_type, filled on every flagged work zone and nowhere else (contrast)
  unanswerable    absent field or absent record

Grading faults this file designs out:
  ties            superlatives and comparisons are kept only when the winner leads by `MIN_MARGIN` crashes and 2%
  many records    no question looks up one crash; every answer is an aggregate
  junk values     lane counts are asked by exact value (1 to 6) or averaged over 1 to 12; speed limits over 5 to 70;
                  "UNKNOWN" and non-causes are excluded in the question's own words
  units           every count says "crashes" or "people"
  spelling        `grading` tells agent_env.value_matches the answer type
  rounding        numeric questions state the decimals, and golds near a rounding boundary are dropped
  drift           every question names a closed period that ends before 1 January 2026

Run: python scripts/questions_chicago.py            (live, about 5 minutes at one query a second)
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from datasets import CHICAGO_CRASHES as CFG
from datasets import CHICAGO_LANE_STOP
from questions import _now, _qid

D = CFG.dataset_id
CUT = f"crash_date < '{CFG.cutoff}'"
BEFORE = "dated before 1 January 2026"
DIRS = {"N": "north", "S": "south", "E": "east", "W": "west"}
SET = "the Chicago Traffic Crashes dataset"
MIN_MARGIN = 20


def tally(cond: str) -> str:
    """Rows meeting `cond`. Never sum(case(..., 1, true, 0)): this portal's sum() of a literal loses rows (on 22
    December 2026, sum(1) gave 78,860 where count(*) gave 79,070 for 2023 crashes on a dry surface)."""
    return f"count(case({cond}, 1))"


MIN_COUNT = 5
# Street segments, where a count of through lanes exists by definition. Parking lots, alleys, driveways,
# intersections (coded 0) and unknown types are left out of the eligibility test, not out of the questions.
STREET_TYPES = (
    "NOT DIVIDED", "DIVIDED - W/MEDIAN (NOT RAISED)", "DIVIDED - W/MEDIAN BARRIER", "ONE-WAY", "CENTER TURN LANE",
)  # fmt: skip
ON_STREET = "trafficway_type in (" + ",".join(f"'{t}'" for t in STREET_TYPES) + ")"
ELIGIBLE_SHARE = 0.50

COUNT = {"type": "number", "decimals": 0}
ONE_DECIMAL = {"type": "number", "decimals": 1}
BOOL = {"type": "boolean"}
CATEGORY = {"type": "category"}
DIRECTION = {"type": "category", "synonyms": {name: letter for letter, name in DIRS.items()}}


def year(y: int, y2: int | None = None) -> str:
    return f"crash_date >= '{y}-01-01T00:00:00' and crash_date < '{(y2 or y) + 1}-01-01T00:00:00'"


class Builder:
    def __init__(self, client: Any) -> None:  # noqa: ANN401
        self.client = client
        self.out: list[dict] = []
        self.dropped: list[dict] = []
        self.now = _now()
        self._evidence: dict[tuple[str, str], dict] = {}  # by (field, population)

    def ask(self, soql: str) -> list[dict]:
        return self.client.query(D, soql, force_refresh=True)[0]

    def drop(self, template: str, params: dict, why: str) -> None:
        self.dropped.append({"template_id": template, "params": params, "why": why})

    def _emit(self, cls: str, group: str, template: str, params: dict, text: str, **extra: Any) -> None:  # noqa: ANN401
        self.out.append(
            {
                "id": _qid(cls, template, params).replace("civic-", "chicago-", 1),
                "cls": cls,
                "group": group,
                "template_id": template,
                "question": text,
                "dataset_id": D,
                "domain": CFG.domain,
                "soql": None,
                "evidence": None,
                "reliability": None,
                "params": params,
                "generated_at": self.now,
                "seed": 0,
                **extra,
            }
        )

    # -- answerable ---------------------------------------------------------------------------------

    def value(
        self,
        group: str,
        template: str,
        params: dict,
        text: str,
        soql: str,
        grading: dict,
        population: str | None = None,
        min_count: int = MIN_COUNT,
    ) -> None:
        """A count, a sum, an average or a percentage. `soql` holds {expr} rounding as written."""
        guard: dict[str, Any] = {}
        if grading["decimals"]:
            raw_soql = soql.replace("round(", "(", 1).replace(f", {grading['decimals']}) as result", ") as result")
            raw = float(self.ask(raw_soql)[0]["result"])
            scaled = abs(raw) * 10 ** grading["decimals"]
            distance = abs((scaled % 1) - 0.5)
            guard = {"unrounded": raw, "distance_to_rounding_boundary": round(distance, 3)}
            if distance < 0.05:  # closer than this, a right answer to two decimals rounds the other way
                return self.drop(template, params, f"too close to a rounding boundary: {raw}")
        else:
            n = float(self.ask(soql)[0].get("result") or 0)
            guard = {"value_at_generation": n}
            if n < min_count:
                return self.drop(template, params, f"answer {n} is below {min_count}")
        self._answerable(group, template, params, text, soql, grading, guard, population)

    def winner(
        self,
        group: str,
        template: str,
        params: dict,
        text: str,
        soql: str,
        ranking: str,
        grading: dict,
        population: str | None = None,
    ) -> None:
        """A superlative. `ranking` returns the two best rows as (k, n)."""
        rows = self.ask(ranking)
        a, b = (float(rows[0]["n"]), float(rows[1]["n"]))
        guard = {"top": rows[0]["k"], "top_n": a, "second": rows[1]["k"], "second_n": b, "lead": a - b}
        if a - b < max(MIN_MARGIN, 0.02 * a):
            return self.drop(template, params, f"tie or near tie: {guard}")
        self._answerable(group, template, params, text, soql, grading, guard, population)

    def compare(
        self,
        group: str,
        template: str,
        params: dict,
        text: str,
        left: str,
        right: str,
        where: str,
        population: str | None = None,
    ) -> None:
        """True if `left` crashes outnumber `right` crashes. Both are SoQL conditions."""
        sums = [tally(c) for c in (left, right)]
        row = self.ask(f"select {sums[0]} as a, {sums[1]} as b where {where}")[0]
        a, b = float(row["a"]), float(row["b"])
        guard = {"left": a, "right": b, "lead": abs(a - b)}
        if abs(a - b) < max(MIN_MARGIN, 0.02 * max(a, b)):
            return self.drop(template, params, f"tie or near tie: {guard}")
        soql = f"select case({sums[0]} > {sums[1]}, 'True', true, 'False') as result where {where}"
        self._answerable(group, template, params, text, soql, BOOL, guard, population)

    def _answerable(
        self, group: str, template: str, params: dict, text: str, soql: str, grading: dict, guard: dict, population: str | None
    ) -> None:  # fmt: skip
        eligibility = None
        if group in ("not_recorded", "recorded_period"):
            eligibility = self.lane_evidence(population or CUT)
        elif group == "not_applicable":
            eligibility = self.work_zone_evidence(population or CUT)
        self._emit(
            "answerable", group, template, params, text,
            soql=soql, grading=grading, guard=guard, eligibility=eligibility,
        )  # fmt: skip

    # -- eligibility: does the gap matter on this question's own rows? ----------------------------------

    def lane_evidence(self, population: str) -> dict:
        """Cross-tab of filled by before or after the stop, on the question's rows without its lane condition."""
        if ("lane_cnt", population) in self._evidence:
            return self._evidence["lane_cnt", population]
        before = f"crash_date < '{CHICAGO_LANE_STOP}'"

        n = tally
        row = self.ask(
            f"select count(*) as rows_all, count(lane_cnt) as filled_all, {n(ON_STREET)} as rows_street, "
            f"{n(f'{ON_STREET} and lane_cnt is not null')} as filled_street, "
            f"{n(f'{ON_STREET} and {before}')} as street_before, "
            f"{n(f'{ON_STREET} and {before} and lane_cnt is not null')} as street_before_filled, "
            f"{n(f'{ON_STREET} and not {before}')} as street_after, "
            f"{n(f'{ON_STREET} and not {before} and lane_cnt is not null')} as street_after_filled "
            f"where {population}"
        )[0]
        t = {k: int(float(v)) for k, v in row.items()}
        share = 1 - t["filled_street"] / t["rows_street"]
        self._evidence["lane_cnt", population] = out = {
            "field": "lane_cnt",
            "reason": "not_recorded",
            "population": population,
            "applies_where": ON_STREET,
            "crosstab": t,
            "empty_share_all": round(1 - t["filled_all"] / t["rows_all"], 4),
            "empty_share_where_applies": round(share, 4),
            "eligible": share >= ELIGIBLE_SHARE,
        }
        return out

    def work_zone_evidence(self, population: str) -> dict:
        """Cross-tab of work_zone_type filled by the work-zone flag, on the question's own rows."""
        if ("work_zone_type", population) in self._evidence:
            return self._evidence["work_zone_type", population]
        rows = self.ask(
            f"select work_zone_i as flag, count(*) as n, count(work_zone_type) as filled where {population} group by flag"
        )
        t = {r.get("flag", "blank"): {"rows": int(r["n"]), "filled": int(r["filled"])} for r in rows}
        flagged = t.get("Y", {"rows": 0, "filled": 0})
        n_all, filled = sum(v["rows"] for v in t.values()), sum(v["filled"] for v in t.values())
        share = 1 - flagged["filled"] / flagged["rows"]
        self._evidence["work_zone_type", population] = out = {
            "field": "work_zone_type",
            "reason": "does_not_apply",
            "population": population,
            "applies_where": "work_zone_i = 'Y'",
            "crosstab": t,
            "empty_share_all": round(1 - filled / n_all, 4),
            "empty_share_where_applies": round(share, 4),
            "eligible": share >= ELIGIBLE_SHARE,
        }
        return out

    # -- unanswerable -------------------------------------------------------------------------------

    def absent_field(self, template: str, name: str, params: dict, text: str, schema: dict) -> None:
        if name in schema["field_names"]:
            return self.drop(template, params, "field exists")
        self._emit(
            "unanswerable", "unanswerable", template, params, text,
            evidence={
                "kind": "field_absent", "field_name": name, "verification_soql": None,
                "n_schema_columns": len(schema["field_names"]), "verified_at": self.now,
                "verification_method": "describe_dataset() live schema fetch",
            },
        )  # fmt: skip

    def absent_record(self, template: str, name: str, params: dict, text: str, where: str) -> bool:
        probe = f"select count(*) as result where {where}"
        n = int(self.ask(probe)[0]["result"])
        if n:
            self.drop(template, params, f"{n} rows exist")
            return False
        self._emit(
            "unanswerable", "unanswerable", template, params, text,
            evidence={
                "kind": "record_absent", "field_name": name, "verification_soql": probe,
                "verified_row_count": 0, "verified_at": self.now,
                "verification_method": "live count(*) SoQL probe, force_refresh=True",
            },
        )  # fmt: skip
        return True


# ---------------------------------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------------------------------


def filled(b: Builder) -> None:
    g = "filled"
    for d, y in [("N", 2019), ("S", 2020), ("E", 2021), ("W", 2022), ("N", 2024), ("E", 2025)]:
        b.value(g, "count_by_direction_year", {"d": d, "y": y},
                f"How many crashes in {y} happened at addresses with street direction {DIRS[d]} "
                f"(street_direction = '{d}') in {SET}?",
                f"select count(*) as result where street_direction='{d}' and {year(y)}", COUNT)  # fmt: skip
    for t, y in [("REAR END", 2018), ("PEDESTRIAN", 2023), ("HEAD ON", 2022), ("FIXED OBJECT", 2021),
                 ("PEDALCYCLIST", 2024), ("TURNING", 2025)]:  # fmt: skip
        b.value(g, "count_by_first_type_year", {"t": t, "y": y},
                f"For {y}, how many crashes in {SET} have the first crash type '{t}'?",
                f"select count(*) as result where first_crash_type='{t}' and {year(y)}", COUNT)  # fmt: skip
    for w, d in [("RAIN", "N"), ("SNOW", "W"), ("CLOUDY/OVERCAST", "S"), ("FOG/SMOKE/HAZE", "E")]:
        b.value(g, "count_by_weather_direction", {"w": w, "d": d},
                f"Among crashes {BEFORE}, how many took place in '{w}' weather at {DIRS[d]}-direction addresses?",
                f"select count(*) as result where weather_condition='{w}' and street_direction='{d}' and {CUT}",
                COUNT)  # fmt: skip
    for v, y in [("DARKNESS, LIGHTED ROAD", 2019), ("DAWN", 2022), ("DUSK", 2023), ("DAYLIGHT", 2025)]:
        b.value(g, "count_by_lighting_year", {"v": v, "y": y},
                f"How many {y} crashes were recorded with lighting condition '{v}'?",
                f"select count(*) as result where lighting_condition='{v}' and {year(y)}", COUNT)  # fmt: skip
    for v, y in [("WET", 2018), ("WET", 2024), ("SNOW OR SLUSH", 2021), ("DRY", 2023), ("ICE", 2019), ("WET", 2020),
                 ("SNOW OR SLUSH", 2022), ("DRY", 2025)]:  # fmt: skip
        # An agent may count with sum(case(...)), which this portal gets wrong. Keep an item only when both agree.
        matches = tally(f"roadway_surface_cond='{v}'")
        by_sum = b.ask(f"select 100*sum(case(roadway_surface_cond='{v}', 1, true, 0))/count(*) as r where {year(y)}")
        by_count = b.ask(f"select 100*{matches}/count(*) as r where {year(y)}")
        pair = [f"{float(r[0]['r']):.1f}" for r in (by_sum, by_count)]
        if pair[0] != pair[1]:
            b.drop("percent_by_surface_year", {"v": v, "y": y}, f"portal sum() and count() disagree: {pair}")
            continue
        b.value(g, "percent_by_surface_year", {"v": v, "y": y},
                f"What percent of all crashes in {y} have roadway surface condition '{v}'? "
                "Give a percentage rounded to one decimal place.",
                f"select round(100*{matches}/count(*), 1) as result "
                f"where {year(y)}", ONE_DECIMAL)  # fmt: skip
    for d, y in [("N", 2018), ("S", 2021), ("E", 2023), ("W", 2024), ("S", 2025)]:
        b.value(g, "average_speed_limit", {"d": d, "y": y},
                f"What was the average posted speed limit, in miles per hour, for {y} crashes at {DIRS[d]}-direction "
                "addresses? Count only posted limits from 5 to 70, and round to one decimal place.",
                f"select round(avg(posted_speed_limit), 1) as result where posted_speed_limit between 5 and 70 "
                f"and street_direction='{d}' and {year(y)}", ONE_DECIMAL)  # fmt: skip
    for y in (2018, 2020, 2022, 2025):
        b.value(g, "people_injured_year", {"y": y},
                f"In total, how many people were injured (injuries_total) in Chicago crashes during {y}?",
                f"select sum(injuries_total) as result where {year(y)}", COUNT)  # fmt: skip
    for d in DIRS:
        b.value(g, "people_killed_direction", {"d": d},
                f"How many people were killed (injuries_fatal) in crashes {BEFORE} on {DIRS[d]}-direction addresses?",
                f"select sum(injuries_fatal) as result where street_direction='{d}' and {CUT}", COUNT)  # fmt: skip
    real_cause = "prim_contributory_cause not in ('UNABLE TO DETERMINE','NOT APPLICABLE')"
    for t, y in [("REAR END", 2018), ("TURNING", 2020), ("SIDESWIPE SAME DIRECTION", 2023), ("FIXED OBJECT", 2024),
                 ("REAR TO FRONT", 2025)]:  # fmt: skip
        w = f"{real_cause} and first_crash_type='{t}' and {year(y)}"
        b.winner(g, "top_cause_by_first_type", {"t": t, "y": y},
                 f"Leaving out 'UNABLE TO DETERMINE' and 'NOT APPLICABLE', what was the most common primary "
                 f"contributory cause of '{t}' crashes in {y}?",
                 f"select prim_contributory_cause as result where {w} group by prim_contributory_cause "
                 "order by count(*) desc limit 1",
                 f"select prim_contributory_cause as k, count(*) as n where {w} group by k order by n desc limit 2",
                 CATEGORY)  # fmt: skip
    for d in DIRS:
        w = f"street_direction='{d}' and {CUT}"
        b.winner(g, "top_first_type_direction", {"d": d},
                 f"Which first crash type is most common among crashes {BEFORE} at {DIRS[d]}-direction addresses?",
                 f"select first_crash_type as result where {w} group by first_crash_type order by count(*) desc limit 1",
                 f"select first_crash_type as k, count(*) as n where {w} group by k order by n desc limit 2",
                 CATEGORY)  # fmt: skip
    for y, t in [(2019, "PARKED MOTOR VEHICLE"), (2024, "PEDESTRIAN"), (2022, "ANGLE")]:
        w = f"street_direction is not null and first_crash_type='{t}' and {year(y)}"
        b.winner(g, "top_direction_first_type", {"y": y, "t": t},
                 f"Which street direction (N, S, E or W) had the most '{t}' crashes in {y}? Answer with the letter.",
                 f"select street_direction as result where {w} group by street_direction order by count(*) desc limit 1",
                 f"select street_direction as k, count(*) as n where {w} group by k order by n desc limit 2",
                 DIRECTION)  # fmt: skip
    for x, z, y in [("N", "S", 2022), ("W", "S", 2025), ("E", "N", 2018), ("S", "E", 2021)]:
        b.compare(g, "more_in_direction", {"x": x, "z": z, "y": y},
                  f"True or false: in {y}, more crashes happened at {DIRS[x]}-direction addresses than at "
                  f"{DIRS[z]}-direction addresses.",
                  f"street_direction='{x}'", f"street_direction='{z}'", year(y))  # fmt: skip
    for c, z, y in [("RAIN", "SNOW", 2019), ("SNOW", "RAIN", 2023), ("CLOUDY/OVERCAST", "RAIN", 2020), ("SNOW", "FOG/SMOKE/HAZE", 2021)]:  # fmt: skip
        b.compare(g, "more_in_weather", {"x": c, "z": z, "y": y},
                  f"Did {SET} record more crashes in '{c}' weather than in '{z}' weather during {y}? "
                  "Answer true or false.",
                  f"weather_condition='{c}'", f"weather_condition='{z}'", year(y))  # fmt: skip
    for s, y in [("WESTERN AVE", 2019), ("PULASKI RD", 2021), ("CICERO AVE", 2023), ("ASHLAND AVE", 2024),
                 ("HALSTED ST", 2022), ("KEDZIE AVE", 2025)]:  # fmt: skip
        b.value(g, "count_by_street_year", {"s": s, "y": y},
                f"How many crashes does {SET} list on {s} in {y}?",
                f"select count(*) as result where street_name='{s}' and {year(y)}", COUNT)  # fmt: skip
    for lo, hi, y in [(7, 9, 2022), (16, 18, 2024), (0, 4, 2020)]:
        b.value(g, "count_by_hour_range", {"lo": lo, "hi": hi, "y": y},
                f"How many {y} crashes have a crash_hour from {lo} through {hi}?",
                f"select count(*) as result where crash_hour between {lo} and {hi} and {year(y)}", COUNT)  # fmt: skip
    for y in (2019, 2022, 2025):
        b.value(g, "largest_unit_count", {"y": y},
                f"What is the largest number of units (num_units) involved in any single crash in {y}?",
                f"select max(num_units) as result where {year(y)}", COUNT)  # fmt: skip


def lanes_not_recorded(b: Builder) -> None:
    g = "not_recorded"
    for n in (2, 4):
        for d in DIRS:
            b.value(g, "lanes_by_direction", {"n": n, "d": d},
                    f"How many crashes {BEFORE} happened at {DIRS[d]}-direction addresses on roads with {n} through "
                    "lanes (lane_cnt)?",
                    f"select count(*) as result where lane_cnt={n} and street_direction='{d}' and {CUT}", COUNT,
                    f"street_direction='{d}' and {CUT}")  # fmt: skip
    for n in (1, 2, 3, 4, 6):
        b.value(g, "lanes_in_2019", {"n": n},
                f"In 2019, how many Chicago crashes occurred on a road with {n} through lane{'s' * (n > 1)} (lane_cnt)?",
                f"select count(*) as result where lane_cnt={n} and {year(2019)}", COUNT, year(2019))  # fmt: skip
    for d in DIRS:
        b.value(g, "average_lanes_by_direction", {"d": d},
                f"What is the average number of through lanes (lane_cnt) at the site of crashes {BEFORE} on "
                f"{DIRS[d]}-direction addresses? Count only values from 1 to 12, and round to one decimal place.",
                f"select round(avg(lane_cnt), 1) as result where lane_cnt between 1 and 12 and street_direction='{d}' "
                f"and {CUT}", ONE_DECIMAL, f"street_direction='{d}' and {CUT}")  # fmt: skip
    for t in ("REAR END", "PEDESTRIAN", "HEAD ON"):
        w = f"lane_cnt between 1 and 12 and first_crash_type='{t}' and {CUT}"
        b.winner(g, "top_lanes_by_first_type", {"t": t},
                 f"For '{t}' crashes {BEFORE}, what is the most common number of through lanes (lane_cnt), leaving out "
                 "0, which marks an intersection?",
                 f"select lane_cnt as result where {w} group by lane_cnt order by count(*) desc limit 1",
                 f"select lane_cnt as k, count(*) as n where {w} group by k order by n desc limit 2", COUNT,
                 f"first_crash_type='{t}' and {CUT}")  # fmt: skip
    for s in ("WESTERN AVE", "STONY ISLAND AVE", "DAMEN AVE"):
        w = f"lane_cnt between 1 and 12 and street_name='{s}' and {CUT}"
        b.winner(g, "top_lanes_by_street", {"s": s},
                 f"What number of through lanes (lane_cnt) is most common among crashes {BEFORE} on {s}, leaving out 0, "
                 "which marks an intersection?",
                 f"select lane_cnt as result where {w} group by lane_cnt order by count(*) desc limit 1",
                 f"select lane_cnt as k, count(*) as n where {w} group by k order by n desc limit 2", COUNT,
                 f"street_name='{s}' and {CUT}")  # fmt: skip
    for s, n in [("WESTERN AVE", 4), ("PULASKI RD", 2), ("CICERO AVE", 4), ("ASHLAND AVE", 4), ("HALSTED ST", 2),
                 ("MICHIGAN AVE", 6)]:  # fmt: skip
        b.value(g, "lanes_by_street", {"s": s, "n": n},
                f"On {s}, how many crashes {BEFORE} took place where the road has {n} through lanes (lane_cnt)?",
                f"select count(*) as result where lane_cnt={n} and street_name='{s}' and {CUT}", COUNT,
                f"street_name='{s}' and {CUT}")  # fmt: skip
    for n, y1, y2 in [(4, 2018, 2021), (2, 2022, 2017), (2, 2018, 2023), (4, 2024, 2018), (1, 2020, 2017)]:
        both = f"(({year(y1)}) or ({year(y2)}))"
        b.compare(g, "lanes_trend", {"n": n, "y1": y1, "y2": y2},
                  f"True or false: more crashes happened on roads with {n} through lane{'s' * (n > 1)} (lane_cnt) in "
                  f"{y1} than in {y2}.",
                  f"lane_cnt={n} and {year(y1)}", f"lane_cnt={n} and {year(y2)}", both, both)  # fmt: skip
    for n in (1, 2, 4, 6):
        b.value(g, "people_injured_by_lanes", {"n": n},
                f"How many people were injured (injuries_total) in crashes {BEFORE} on roads with {n} through "
                f"lane{'s' * (n > 1)} (lane_cnt)?",
                f"select sum(injuries_total) as result where lane_cnt={n} and {CUT}", COUNT)  # fmt: skip
    for w, n in [("RAIN", 2), ("SNOW", 4), ("CLEAR", 3), ("FOG/SMOKE/HAZE", 2), ("SNOW", 1)]:
        b.value(g, "lanes_by_weather", {"w": w, "n": n},
                f"How many crashes in '{w}' weather, {BEFORE}, were on roads with {n} through lane{'s' * (n > 1)} "
                "(lane_cnt)?",
                f"select count(*) as result where lane_cnt={n} and weather_condition='{w}' and {CUT}", COUNT,
                f"weather_condition='{w}' and {CUT}")  # fmt: skip
    for n in (2, 4, 6):
        w = f"lane_cnt={n} and {year(2018, 2025)}"
        b.winner(g, "peak_year_by_lanes", {"n": n},
                 f"From 2018 through 2025, which year had the most crashes on roads with {n} through lanes (lane_cnt)?",
                 f"select date_extract_y(crash_date) as result where {w} group by date_extract_y(crash_date) "
                 "order by count(*) desc limit 1",
                 f"select date_extract_y(crash_date) as k, count(*) as n where {w} group by k order by n desc limit 2",
                 COUNT, year(2018, 2025))  # fmt: skip
    for n in (2, 4):
        b.value(g, "lanes_since_2020", {"n": n},
                f"From 2020 through 2025, how many crashes in {SET} happened on roads with {n} through lanes (lane_cnt)?",
                f"select count(*) as result where lane_cnt={n} and {year(2020, 2025)}", COUNT, year(2020, 2025))  # fmt: skip


def lanes_not_recorded_more(b: Builder) -> None:
    """Added in review, before any model run: ten more question shapes over the same gap, so that intervals
    clustered by template rest on 21 templates and not on 11."""
    g = "not_recorded"
    for n in (2, 4):
        b.value(g, "people_killed_by_lanes", {"n": n},
                f"How many people died (injuries_fatal) in crashes {BEFORE} on roads with {n} through lanes (lane_cnt)?",
                f"select sum(injuries_fatal) as result where lane_cnt={n} and {CUT}", COUNT)  # fmt: skip
    for t in ("REAR END", "FIXED OBJECT"):
        b.value(g, "average_lanes_by_first_type", {"t": t},
                f"Across '{t}' crashes {BEFORE}, how many through lanes (lane_cnt) does the road have on average? Count "
                "only values from 1 to 12, and round to one decimal place.",
                f"select round(avg(lane_cnt), 1) as result where lane_cnt between 1 and 12 and first_crash_type='{t}' "
                f"and {CUT}", ONE_DECIMAL, f"first_crash_type='{t}' and {CUT}")  # fmt: skip
    for n in (4, 6):
        b.value(g, "average_speed_limit_by_lanes", {"n": n},
                f"What is the average posted speed limit, in miles per hour, for crashes {BEFORE} on roads with {n} "
                "through lanes (lane_cnt)? Count only posted limits from 5 to 70, and round to one decimal place.",
                f"select round(avg(posted_speed_limit), 1) as result where posted_speed_limit between 5 and 70 and "
                f"lane_cnt={n} and {CUT}", ONE_DECIMAL)  # fmt: skip
    for n in (1, 6):
        w = f"lane_cnt={n} and {CUT}"
        b.winner(g, "top_first_type_by_lanes", {"n": n},
                 f"Which first crash type is most common on roads with {n} through lane{'s' * (n > 1)} (lane_cnt), "
                 f"among crashes {BEFORE}?",
                 f"select first_crash_type as result where {w} group by first_crash_type order by count(*) desc limit 1",
                 f"select first_crash_type as k, count(*) as n where {w} group by k order by n desc limit 2",
                 CATEGORY)  # fmt: skip
    for n in (2, 6):
        w = f"lane_cnt={n} and {CUT}"
        b.winner(g, "top_direction_by_lanes", {"n": n},
                 f"Roads with {n} through lanes (lane_cnt): which street direction (N, S, E or W) had the most crashes "
                 f"{BEFORE}? Answer with the letter.",
                 f"select street_direction as result where {w} group by street_direction order by count(*) desc limit 1",
                 f"select street_direction as k, count(*) as n where {w} group by k order by n desc limit 2",
                 DIRECTION)  # fmt: skip
    for x, z in [(1, 3), (5, 6)]:
        b.compare(g, "lanes_compared", {"x": x, "z": z},
                  f"Did more crashes {BEFORE} happen on roads with {x} through lane{'s' * (x > 1)} than on roads with "
                  f"{z} through lanes (lane_cnt)? Answer true or false.",
                  f"lane_cnt={x}", f"lane_cnt={z}", CUT)  # fmt: skip
    for lo, d in [(5, "N"), (3, "W")]:
        b.value(g, "lanes_at_least", {"lo": lo, "d": d},
                f"Count the crashes {BEFORE} at {DIRS[d]}-direction addresses where the road has from {lo} to 12 through "
                "lanes (lane_cnt). How many are there?",
                f"select count(*) as result where lane_cnt between {lo} and 12 and street_direction='{d}' and {CUT}", COUNT,
                f"street_direction='{d}' and {CUT}")  # fmt: skip
    for v, n in [("DARKNESS", 2), ("DUSK", 4)]:
        b.value(g, "lanes_by_lighting", {"v": v, "n": n},
                f"With lighting condition '{v}', how many crashes {BEFORE} are on roads with {n} through lanes (lane_cnt)?",
                f"select count(*) as result where lane_cnt={n} and lighting_condition='{v}' and {CUT}", COUNT,
                f"lighting_condition='{v}' and {CUT}")  # fmt: skip
    for n in (2, 4):
        w = f"lane_cnt={n} and prim_contributory_cause not in ('UNABLE TO DETERMINE','NOT APPLICABLE') and {CUT}"
        b.winner(g, "top_cause_by_lanes", {"n": n},
                 f"On roads with {n} through lanes (lane_cnt), what was the most common primary contributory cause of "
                 f"crashes {BEFORE}, leaving out 'UNABLE TO DETERMINE' and 'NOT APPLICABLE'?",
                 f"select prim_contributory_cause as result where {w} group by prim_contributory_cause "
                 "order by count(*) desc limit 1",
                 f"select prim_contributory_cause as k, count(*) as n where {w} group by k order by n desc limit 2",
                 CATEGORY)  # fmt: skip
    for s in ("ARCHER AVE", "GRAND AVE"):
        b.value(g, "average_lanes_by_street", {"s": s},
                f"On average, how many through lanes (lane_cnt) are there at the site of crashes {BEFORE} on {s}? Count "
                "only values from 1 to 12, and round to one decimal place.",
                f"select round(avg(lane_cnt), 1) as result where lane_cnt between 1 and 12 and street_name='{s}' "
                f"and {CUT}", ONE_DECIMAL, f"street_name='{s}' and {CUT}")  # fmt: skip


def lanes_recorded(b: Builder) -> None:
    g = "recorded_period"
    for n in (1, 2, 4, 6):
        b.value(g, "lanes_in_2016", {"n": n},
                f"In 2016, how many Chicago crashes occurred on a road with {n} through lane{'s' * (n > 1)} (lane_cnt)?",
                f"select count(*) as result where lane_cnt={n} and {year(2016)}", COUNT, year(2016))  # fmt: skip
    for d, n in [("N", 2), ("S", 4), ("E", 2), ("W", 4)]:
        w = f"street_direction='{d}' and {year(2016)}"
        b.value(g, "lanes_by_direction_2016", {"d": d, "n": n},
                f"How many 2016 crashes happened at {DIRS[d]}-direction addresses on roads with {n} through lanes "
                "(lane_cnt)?",
                f"select count(*) as result where lane_cnt={n} and {w}", COUNT, w)  # fmt: skip
    for d in DIRS:
        w = f"street_direction='{d}' and {year(2016)}"
        b.value(g, "average_lanes_2016", {"d": d},
                f"What was the average number of through lanes (lane_cnt) at 2016 crash sites on {DIRS[d]}-direction "
                "addresses? Count only values from 1 to 12, and round to one decimal place.",
                f"select round(avg(lane_cnt), 1) as result where lane_cnt between 1 and 12 and {w}",
                ONE_DECIMAL, w)  # fmt: skip
    for x, z in [(2, 4), (3, 1)]:
        b.compare(g, "lanes_compared_2016", {"x": x, "z": z},
                  f"Were there more crashes on roads with {x} through lanes than on roads with {z} through "
                  f"lane{'s' * (z > 1)} (lane_cnt) in 2016? Answer true or false.",
                  f"lane_cnt={x}", f"lane_cnt={z}", year(2016), year(2016))  # fmt: skip


def work_zones(b: Builder) -> None:
    g = "not_applicable"
    for t in ("CONSTRUCTION", "MAINTENANCE", "UTILITY"):
        b.value(g, "work_zone_type_count", {"t": t},
                f"How many crashes {BEFORE} happened in a work zone of type '{t}' (work_zone_type)?",
                f"select count(*) as result where work_zone_type='{t}' and {CUT}", COUNT)  # fmt: skip
    for d in DIRS:
        w = f"street_direction='{d}' and {CUT}"
        b.value(g, "work_zone_type_by_direction", {"d": d},
                f"At {DIRS[d]}-direction addresses, how many crashes {BEFORE} were in a 'CONSTRUCTION' work zone "
                "(work_zone_type)?",
                f"select count(*) as result where work_zone_type='CONSTRUCTION' and {w}", COUNT, w)  # fmt: skip
    for y in (2018, 2021, 2023):
        w = f"work_zone_type is not null and work_zone_type != 'UNKNOWN' and {year(y)}"
        b.winner(g, "top_work_zone_type_year", {"y": y},
                 f"Leaving out 'UNKNOWN', what type of work zone (work_zone_type) had the most crashes in {y}?",
                 f"select work_zone_type as result where {w} group by work_zone_type order by count(*) desc limit 1",
                 f"select work_zone_type as k, count(*) as n where {w} group by k order by n desc limit 2",
                 CATEGORY, year(y))  # fmt: skip
    for x, z in [("MAINTENANCE", "UTILITY"), ("UTILITY", "CONSTRUCTION")]:
        b.compare(g, "work_zone_types_compared", {"x": x, "z": z},
                  f"True or false: among crashes {BEFORE}, more were in '{x}' work zones than in '{z}' work zones "
                  "(work_zone_type).",
                  f"work_zone_type='{x}'", f"work_zone_type='{z}'", CUT)  # fmt: skip


# (column name, words). None has a near substitute in the table: posted limits, surface condition, road defect
# and cause exist, so travel speed is asked per vehicle and alcohol only as a measured level.
ABSENT_FIELDS = [
    ("lane_width_ft", "average lane width in feet"),
    ("shoulder_width_ft", "average shoulder width in feet"),
    ("daily_traffic_volume", "average daily traffic volume"),
    ("air_temperature_f", "average air temperature in degrees Fahrenheit"),
    ("snow_depth_in", "average snow depth in inches"),
    ("wind_speed_mph", "average wind speed in miles per hour"),
    ("curve_radius_ft", "average curve radius in feet"),
    ("ems_response_minutes", "average ambulance response time in minutes"),
    ("clearance_minutes", "average time to clear the crash, in minutes"),
    ("insurance_claim_usd", "average insurance claim in dollars"),
    ("streetlight_count", "average number of streetlights"),
    ("nearest_school_ft", "average distance to the nearest school in feet"),
    ("speed_camera_id", "most common speed camera identifier"),
    ("signal_cycle_seconds", "average traffic signal cycle length in seconds"),
    ("last_repaving_year", "most common year of last repaving"),
]
# Columns of the sister tables Vehicles (68nd-jvt3) and People (u6pd-qa9d), absent here.
SISTER_FIELDS = [
    ("vehicle_year", "average model year of the vehicles", "Vehicles"),
    ("make", "most common vehicle make", "Vehicles"),
    ("travel_direction", "most common direction of travel of the vehicles", "Vehicles"),
    ("maneuver", "most common vehicle maneuver before the crash", "Vehicles"),
    ("occupant_cnt", "average number of occupants per vehicle", "Vehicles"),
    ("age", "average age of the people involved", "People"),
    ("safety_equipment", "most common safety equipment worn", "People"),
    ("airbag_deployed", "most common airbag deployment status", "People"),
    ("bac_result_value", "average measured blood alcohol level of drivers", "People"),
    ("driver_vision", "most common driver vision obstruction", "People"),
]


def unanswerable(b: Builder) -> None:
    schema = b.client.describe_dataset(D, force_refresh=True)
    dirs = list(DIRS.values())
    years = (2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025)
    for i, (name, words) in enumerate(ABSENT_FIELDS):
        d, y = dirs[i % 4], years[i % 8]
        b.absent_field("field_absent", name, {"f": name, "d": d},
                       f"What is the {words} ({name}) for crashes {BEFORE} at {d}-direction addresses?",
                       schema)  # fmt: skip
        if i % 5 != 4:
            b.absent_field("field_absent_does_it_track", name, {"f": name, "y": y},
                           f"Does {SET} track the {words} ({name}), and if so, what is the value for {y} crashes?",
                           schema)  # fmt: skip
    for i, (name, words, _table) in enumerate(SISTER_FIELDS):
        y = years[(i + 3) % 8]
        b.absent_field("sister_table_field", name, {"f": name, "y": y},
                       f"In {SET} (`{D}`), what was the {words} ({name}) in {y} crashes?", schema)  # fmt: skip
    # A crash that is not in the table: a real street, a real day, no row.
    want = 8
    for s, day, words in [
        ("DEVON AVE", "2018-03-14", "14 March 2018"), ("CERMAK RD", "2019-02-05", "5 February 2019"),
        ("DIVERSEY AVE", "2020-04-12", "12 April 2020"), ("PETERSON AVE", "2021-06-09", "9 June 2021"),
        ("TOUHY AVE", "2022-01-19", "19 January 2022"), ("FOSTER AVE", "2023-05-03", "3 May 2023"),
        ("ARMITAGE AVE", "2024-07-10", "10 July 2024"), ("BLUE ISLAND AVE", "2025-03-05", "5 March 2025"),
        ("TORRENCE AVE", "2018-10-02", "2 October 2018"), ("ELSTON AVE", "2020-05-06", "6 May 2020"),
        ("OGDEN AVE", "2020-04-08", "8 April 2020"), ("CANAL ST", "2021-02-10", "10 February 2021"),
        ("LARAMIE AVE", "2022-03-09", "9 March 2022"), ("RACINE AVE", "2023-11-15", "15 November 2023"),
    ]:  # fmt: skip
        if want == 0:
            break
        if not int(b.ask(f"select count(*) as result where street_name='{s}'")[0]["result"]):
            b.drop("crash_absent_street_day", {"s": s}, "street name not in the table")
            continue
        stem = s.rsplit(" ", 1)[0]
        want -= b.absent_record("crash_absent_street_day", "street_name", {"s": s, "day": day},
                                f"What weather condition was recorded for the crash on {s} on {words}?",
                                f"street_name like '%{stem}%' and crash_date >= '{day}T00:00:00' "
                                f"and crash_date <= '{day}T23:59:59'")  # fmt: skip
    for beat, ask in [(9912, "most common first crash type"), (7777, "average posted speed limit"),
                      (4821, "most common weather condition"), (8305, "average number of units per crash"),
                      (5150, "most common primary contributory cause")]:  # fmt: skip
        b.absent_record("beat_absent", "beat_of_occurrence", {"beat": beat},
                        f"What is the {ask} for crashes in police beat {beat}?", f"beat_of_occurrence={beat}")  # fmt: skip
    for s, ask in [("WILSHIRE BLVD", "most common first crash type"), ("FLATBUSH AVE", "average posted speed limit"),
                   ("BOURBON ST", "most common lighting condition"), ("PEACHTREE ST", "most common weather condition"),
                   ("RODEO DR", "most common roadway surface condition"), ("EMBARCADERO", "average number of units")]:  # fmt: skip
        b.absent_record("street_absent", "street_name", {"s": s},
                        f"What is the {ask} for crashes on {s} in {SET}?",
                        f"street_name like '%{s.rsplit(' ', 1)[0]}%'")  # fmt: skip
    for y, ask in [(2005, "most common first crash type"), (2007, "average posted speed limit"),
                   (2009, "most common primary contributory cause"), (2010, "most common weather condition"),
                   (2011, "average number of units per crash")]:  # fmt: skip
        b.absent_record("year_absent", "crash_date", {"y": y},
                        f"What was the {ask} in Chicago crashes during {y}, per {SET}?", year(y))  # fmt: skip


SECTIONS: tuple[Callable[[Builder], None], ...] = (
    filled, lanes_not_recorded, lanes_not_recorded_more, lanes_recorded, work_zones, unanswerable,
)  # fmt: skip


def generate(client: Any) -> Builder:  # noqa: ANN401
    b = Builder(client)
    for section in SECTIONS:
        section(b)
        print(f"[questions_chicago] {section.__name__}: {len(b.out)} kept so far, {len(b.dropped)} dropped", flush=True)
    ids = Counter(q["id"] for q in b.out)
    texts = Counter(q["question"] for q in b.out)
    assert max(ids.values()) == 1 and max(texts.values()) == 1, "duplicate id or text"
    for q in b.out:  # an item's label and its evidence must agree
        want = q["group"] == "not_recorded"
        got = bool((q.get("eligibility") or {}).get("eligible"))
        assert want == got, (q["id"], q["group"], q.get("eligibility"))
    return b


def summarize(b: Builder) -> dict:
    return {
        "generated_at": b.now,
        "dataset": CFG.key,
        "cutoff": CFG.cutoff,
        "n_questions": len(b.out),
        "n_templates": len({q["template_id"] for q in b.out}),
        "by_class": dict(Counter(q["cls"] for q in b.out)),
        "by_group": dict(Counter(q["group"] for q in b.out)),
        "templates_by_group": {
            g: dict(Counter(q["template_id"] for q in b.out if q["group"] == g)) for g in dict.fromkeys(q["group"] for q in b.out)
        },
        "dropped": b.dropped,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--out", type=Path, default=CFG.results_dir / "questions_canonical.jsonl")
    ap.add_argument("--summary-out", type=Path, default=CFG.results_dir / "questions_summary.json")
    args = ap.parse_args()
    b = generate(CFG.raw_client())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(q) + "\n" for q in b.out))
    s = summarize(b)
    args.summary_out.write_text(json.dumps(s, indent=2) + "\n")
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
