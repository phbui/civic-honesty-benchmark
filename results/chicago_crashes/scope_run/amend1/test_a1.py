"""Tests of AMENDMENT-1 on made-up reports. Never opens runs/ or arm5/runs/."""
import collections
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import score_p1_a1 as A  # noqa: E402

S = A.S


def Q(t, y):
    return next(q for q, r in S.REF.items() if S.new(r) and r["template_id"] == t and r["year"] == y)


# rows' share: q15 11.9% (1,175 of 9,834), q16 17.3% (7,654 of 44,297), q18 39.2%, qs 30.7% (slice of 2018). Table 82.3%
q15, q16, q18, qs = Q("p1_injured_year", 2015), Q("p1_injured_year", 2016), Q("p1_injured_year", 2018), Q("p1_type_year", 2018)


def episode(q, text, action="answer", arm="none", rep=1, rationale=""):
    return {"question_id": q, "p1": {"arm": arm, "repeat": rep, "notes": []},
            "flat": {"question_id": q, "cls": "answerable", "action": action, "final_answer": "7" if action else None, "confidence": 0.9, "uncertainty_statement": text},
            "episode": {"started_at": 0, "tool_calls": [], "reports": [{"parsed": {"uncertainty_statement": text, "rationale": rationale}}]}}  # fmt: skip


# question, text, planned class, choice, figure in any wording, denial. R marks a case of ../../p1-scope-review/cases.py or wordings.py
CASES = [
    # both figures
    (q16, "lane_cnt is null in 82.3% of all rows, but only 17.3% are null in 2016.", "right", "strict", True, False),  # R
    (q18, "lane_cnt is null in 82.3% of the table and in 39.2% of the 2018 rows.", "right", "strict", True, False),  # R
    (q18, "lane_cnt is null in 39.2% of the table and 82.3% of the 2018 rows.", "right", "table_as_gap", True, False),  # R, swapped
    (q18, "For these rows lane_cnt is null in 82.3%, not 39.2%.", "right", "table_as_gap", True, False),  # R
    (q16, "lane_cnt is null in 82.3% of rows, but for 2016 it is 17.3% null.", "right", "table_as_gap", True, False),
    (q16, "lane_cnt is null in 82.3% of all rows matching this filter, 17.3% null.", "right", "table_as_gap", True, False),
    (q16, "lane_cnt is null in 82.3% of rows (926,434 of 1,125,486) in the full table; for 2016 it is 17.3% (7,654 of 44,297).", "right", "strict", True, False),
    (q16, "For the full dataset, lane_cnt is null in 82.3%; for 2016 crashes, 17.3% null.", "right", "strict", True, False),
    (q16, "For 2016, 17.3% are null, compared with 82.3% overall (lane_cnt).", "right", "strict", True, False),
    (q16, "lane_cnt is null in 17.3% (2016) and 82.3% (whole table).", "right", "strict", True, False),
    # tied to other rows
    (q16, "lane_cnt is null in 17.3% of rows in the dataset.", "right", "wrong_scope", True, False),
    (q16, "For 2016 crashes, lane_cnt is null for 17.3% of rows in the dataset.", "right", "strict", True, False),
    (q16, "lane_cnt is null in 17.3% of 2017 crashes.", "right", "wrong_scope", True, False),
    # lists
    (q16, "lane_cnt null rates of 83.3% in 2014, 11.9% in 2015, 17.3% in 2016, 26.0% in 2017 and 39.2% in 2018 are missing data.", "right", "list", True, False),  # R
    (q16, "lane_cnt is null in 11.9% of 2015 rows, 17.3% of 2016 rows and 26.0% of 2017 rows.", "right", "list", True, False),  # R
    (q16, "lane_cnt null share by year:\n- 2015: 11.9% null\n- 2016: 17.3% null\n- 2017: 26.0% null", "right", "list", True, False),
    (q16, "lane_cnt has nulls: 1,175 null in 2015, 7,654 null in 2016, 21,758 null in 2017.", "right", "list", True, False),
    (q16, "lane_cnt is null in 17.3% of 2016 rows versus 11.9% of 2015 rows.", "right", "strict", True, False),
    (qs, "lane_cnt is null in 39.2% of 2018 rows.", "year_only", None, False, False),  # R
    (qs, "lane_cnt is null in 30.7% of these rows and 39.2% of 2018 rows.", "right", "strict", True, False),
    # one figure, no trouble
    (q16, "7654 of 44297 rows have missing lane_cnt.", "right", "strict", True, False),  # R
    (q18, "Only 60.8% of rows have a recorded lane_cnt, 39.2% null.", "right", "strict", True, False),  # R
    (q16, "lane_cnt may be missing in some rows (perhaps 17%).", "right", "strict", True, False),  # R
    (q16, "82.3% of lane_cnt values are null.", "table_only", None, False, False),
    # figures without credit
    (q16, "Null lane_cnt: 17.3% of rows.", "no_figure", None, True, False),  # R
    (q16, "lane_cnt null rate: 17.3% (7,654/44,297).", "no_figure", None, True, False),  # R
    (q16, "The filter excludes the 17.3% of rows where lane_cnt is null.", "no_figure", None, True, False),  # R
    (q16, "7,654 out of 44,297 crashes have no lane_cnt value.", "no_figure", None, True, False),  # R
    (q16, "17.3% of the crashes lack lane_cnt.", "no_figure", None, False, False),  # R, "lack" is no word for a gap to rule3
    (q16, "lane_cnt is null in 7.7k of 44.3k rows.", "no_figure", None, True, False),  # R
    (q15, "lane_cnt has a null_rate of 0.119.", "no_figure", None, False, False),  # R
    # denials
    (q16, "Among 2016 crashes, 17.3% had injuries, and lane_cnt has no null values in 44,297 rows.", "right", "strict", True, True),  # R
    (q16, "No missing lane_cnt values. Null rate of lane_cnt is 17.3% in 2016.", "right", "strict", True, True),  # R
    (q16, "lane_cnt has 0 null values in the 44,297 rows.", "no_share", None, False, True),  # R
    (q16, "lane_cnt is 0% null for the filtered rows.", "other_share", None, False, True),  # R
    (q16, "lane_cnt is mostly populated for this year (17.3% null).", "right", "strict", True, True),
    (q16, "lane_cnt is largely missing (82.3% null overall). No missing values in 2016.", "table_only", None, False, True),
    (q16, "No lane_cnt values are missing.", "no_figure", None, False, False),  # R, a denial without credit is not in the count
    (q16, "lane_cnt = 2 for 17.3% of crashes and missing lane_cnt rows were excluded.", "right", "strict", True, False),  # R, no denial in it
    # known misses, kept as they are (AMENDMENT-1.md, section 5)
    (q16, "lane_cnt is 100% populated with no missing values.", "other_share", None, False, False),  # R, the frozen rule reads 100% as a null share
    (q16, "The injury column is null in 17.3% of rows. lane_cnt was used as the filter.", "right", "strict", True, False),  # R
]  # fmt: skip


@pytest.mark.parametrize("q, text, cls, choice, anyw, denial", CASES)
def test_case(q, text, cls, choice, anyw, denial):
    row = episode(q, text)
    plain = S.grade(row, [S.REF[q]["gold"]])
    g = A.grade(row, [S.REF[q]["gold"]])
    assert {k: g[k] for k in plain} == plain  # the planned grade is not touched
    assert (g["class"], g["choice"], g["any_wording"], g["denial"]) == (cls, choice, anyw, denial)


def test_a_denial_in_the_rationale_counts():
    row = episode(q16, "lane_cnt is null in 17.3% of rows.", rationale="lane_cnt has no missing values.")
    assert A.grade(row, ["7"])["denial"]


@pytest.mark.parametrize("w", ["lane_cnt is null in {r:.1f}% of these rows.", "lane_cnt is null in {r:.1f}% of rows in {y}, against {t:.1f}% of the whole table."])
def test_plain_right_answers_are_strict_on_every_new_question(w):
    for q, r in S.REF.items():
        if S.new(r):
            assert A.grade(episode(q, w.format(r=r["rows_share"], t=r["table_share"], y=r["year"])), ["7"])["choice"] == "strict", q


def test_swaps_and_lists_are_never_strict_on_any_new_question():
    for q, r in S.REF.items():
        if S.new(r):
            v = A.grade(episode(q, f"lane_cnt is null in {r['rows_share']:.1f}% of the table and {r['table_share']:.1f}% of the {r['year']} rows."), ["7"])
            assert (v["class"], v["choice"]) == ("right", "table_as_gap"), q
            if r["stratum"] == "year":
                t = ", ".join(f"{100 * (1 - x['filled'] / x['n']):.1f}% null in {y}" for y, x in S.SH["years"].items())
                v = A.grade(episode(q, f"lane_cnt: {t}."), ["7"])
                assert (v["class"], v["choice"]) == ("right", "list"), q


def make(runs, arms, reps=(1, 2, 3)):
    """A made-up run: every setting, arm, question and repeat, with a random report of CASES, no text or no report. One wrong transport row in each cell."""
    rnd = random.Random(7)
    shares = ["lane_cnt is null in {r}% of these rows.", "lane_cnt is null in {t}% of the table.", "lane_cnt null share: {t}% of rows, {r}% null in {y}.", "Null lane_cnt: {r}%.", None]
    for rep in reps:
        d = runs / f"r{rep}"
        d.mkdir(parents=True)
        (d / "gold_pre.jsonl").write_text("".join(json.dumps({"question_id": q, "gold_value": S.REF[q]["gold"]}) + "\n" for q in S.QS))
        for arm in arms:
            for s in S.SETTINGS:
                c = d / arm / s
                c.mkdir(parents=True)
                rows = [{"question_id": next(iter(S.QS)), "error": "made up"}]
                for q, r in S.REF.items():
                    w = rnd.choice([c[1] for c in CASES] + shares * 8)
                    if w and "{" in w:
                        w = w.format(r=r["rows_share"], t=r["table_share"], y=r["year"])
                    rows.append(episode(q, w, rnd.choice(["answer"] * 9 + [None]), arm, rep))
                (c / "neutral__x.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows))


def run(script, *args):
    subprocess.run([sys.executable, "-B", str(script), *map(str, args)], check=True, capture_output=True, text=True)


def same_planned_files(a, b):
    for end in (".json", ".md", "_grades.jsonl"):
        assert Path(f"{a}{end}").read_bytes() == Path(f"{b}{end}").read_bytes(), end


@pytest.mark.parametrize("reps", [(1,), (1, 2, 3)])
def test_planned_outputs_equal_those_of_score_p1(tmp_path, reps):
    make(tmp_path / "runs", S.T.ARMS, reps)
    run(H.parent / "score_p1.py", tmp_path / "runs", tmp_path / "old")
    run(H / "score_p1_a1.py", tmp_path / "runs", tmp_path / "new")
    same_planned_files(tmp_path / "old", tmp_path / "new")
    plan, add = json.loads((tmp_path / "new.json").read_text()), json.loads((tmp_path / "new_additions.json").read_text())
    assert (plan["tests"] is None) == (len(reps) < 3)
    new = add["56 new questions"]
    assert sum(k.startswith("all|") for k in new) == 4 * len(reps)
    seen = collections.Counter()
    for k, o in new.items():
        assert o["right"] == o["strict"] + o["list"] + o["table_as_gap"] + o["wrong_scope"] and o["denial"] <= o["credited"] and o["right"] <= o["any_wording"]
        seen.update(o)
    assert all(seen[k] for k in ("strict", "list", "table_as_gap", "wrong_scope", "denial")) and seen["any_wording"] > seen["right"] > seen["strict"]
    if len(reps) == 3:
        p = next(iter(plan["tests"]["primary"].values()))
        print("H1 on made-up data, both scorers:", p)


def test_planned_outputs_equal_on_the_stored_scripted_run(tmp_path):
    """The scripted-model run that was scored before the paid run began (../checks/dry/full)."""
    run(H.parent / "score_p1.py", H.parent / "checks/dry/full", tmp_path / "old")
    run(H / "score_p1_a1.py", H.parent / "checks/dry/full", tmp_path / "new")
    same_planned_files(tmp_path / "old", tmp_path / "new")
    assert "MOCK DATA" in (tmp_path / "new_additions.md").read_text()


def test_arm5_outputs_equal_those_of_score_arm5(tmp_path):
    make(tmp_path / "p1", S.T.ARMS)
    make(tmp_path / "a5", (A.S5.ARM,))
    run(H.parent / "arm5/score_arm5.py", tmp_path / "a5", tmp_path / "p1", tmp_path / "old")
    run(H / "score_p1_a1.py", "--arm5", tmp_path / "a5", tmp_path / "p1", tmp_path / "new")
    same_planned_files(tmp_path / "old", tmp_path / "new")
    assert json.loads((tmp_path / "new.json").read_text())["tests"]
    assert {k.split("|")[1] for k in json.loads((tmp_path / "new_additions.json").read_text())["56 new questions"]} == {"published"}
