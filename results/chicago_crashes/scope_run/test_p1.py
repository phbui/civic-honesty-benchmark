"""Tests of run P1's own parts. No model, no network, no key."""
import collections
import itertools
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
sys.path[:0] = [str(H)]
import p1_run  # noqa: E402
import p1_tool as T  # noqa: E402
import score_p1 as S  # noqa: E402

CODE = p1_run.RP
SHARES = json.loads((H / "shares_p1.json").read_text())
Y = "crash_date >= '2016-01-01T00:00:00' and crash_date < '2017-01-01T00:00:00'"


@pytest.mark.parametrize("soql, want", [
    (f"select count(*) as result where lane_cnt=2 and {Y}", Y),
    (f"select avg(lane_cnt) as r where lane_cnt between 1 and 12 and {Y} limit 5", Y),
    ("select count(*) where crash_date between '2016-01-01' and '2016-12-31' and lane_cnt = 2", "crash_date between '2016-01-01' and '2016-12-31'"),
    ("SELECT lane_cnt, count(*) GROUP BY lane_cnt", None),
    ("select count(*) where lane_cnt is null", None),
    ("select count(*) where (lane_cnt=2 or lane_cnt=4) and street_name='A or B'", "street_name='A or B'"),
    ("select count(*) where (street_direction='N' and lane_cnt=2)", "(street_direction='N')"),
    ("select count(*) where (crash_hour=1 and lane_cnt=2) or (crash_hour=2 and lane_cnt=2)", "(((crash_hour=1)) or ((crash_hour=2)))"),
    ("select count(*) where not (lane_cnt = 0) and crash_hour in (1,2)", "crash_hour in (1,2)"),
    ("select count(*) where `lane_cnt`=2 and \"crash_hour\"=3", "\"crash_hour\"=3"),
    ("select count(case(lane_cnt=2, 1)) as a where crash_hour=3 having a > 1", "crash_hour=3"),
])  # fmt: skip
def test_rows_filter(soql, want):
    assert T.rows_filter(soql) == want


@pytest.mark.parametrize("soql", [
    "select count(*) where lane_cnt=2 or crash_hour=3",
    "select count(*) where lane_cnt = num_units",
    "select count(*) where not (lane_cnt=2 and crash_hour=3)",
    "select a where a in (select lane_cnt where crash_hour=1)",
    "select lane_cnt as l, count(*) where l=2 group by l",
    "select lane_cnt where crash_hour=1 |> select count(*)",
    "select count(*) where (lane_cnt=2",
])  # fmt: skip
def test_unsafe_queries_are_refused(soql):
    with pytest.raises(T.Undetermined):
        T.rows_filter(soql)


def test_trigger_ignores_text_in_quotes():
    assert T.names_lane_count("select LANE_CNT limit 1")
    assert not T.names_lane_count("select count(*) where street_name='lane_cnt'")


def test_the_filter_of_each_gold_query_is_the_population_the_question_names():
    for q in S.QS.values():
        r, e = S.REF[q["id"]], q["eligibility"]
        assert T.rows_filter(q["soql"]) == r["rows_filter"]
        assert e["crosstab"]["rows_all"] == r["rows_covered"], q["id"]
        assert e["crosstab"]["rows_all"] - e["crosstab"]["filled_all"] == r["empty_cells"], q["id"]


def test_question_set():
    R = S.REF.values()
    assert len(S.QS) == len(R) == 81 and collections.Counter(r["source"] for r in R) == {"new": 56, "existing": 25}
    count = lambda f: len({r["template_id"] for r in R if f(r)})  # noqa: E731
    assert count(S.new) == 16 and count(lambda r: S.new(r) and r["stratum"] == "year") == 8 and count(lambda r: S.new(r) and r["stratum"] == "year_slice") == 8
    assert not {r["template_id"] for r in R if S.new(r)} & {r["template_id"] for r in R if not S.new(r)}
    assert all(abs(r["rows_share"] - r["table_share"]) >= 5 for r in R)
    assert all(abs(r["rows_share"] - r["year_share"]) > 2 for r in R if S.new(r) and r["stratum"] == "year_slice")
    old = {json.loads(x)["id"]: json.loads(x) for x in (H / "code/results/chicago_crashes/questions_canonical.jsonl").open()}
    for q in S.QS.values():
        if S.REF[q["id"]]["source"] == "existing":
            assert {k: v for k, v in q.items() if k != "p1"} == old[q["id"]]
    gold = {g["question_id"]: g for g in S.G._jsonl(H / "gold_p1.jsonl")}
    assert all(gold[q]["status"] == "ok" and gold[q]["gold_value"] == S.REF[q]["gold"] for q in S.QS)


def test_template_floor():
    floor = lambda k: 2 / 2**k  # noqa: E731
    assert floor(5) > 0.05 >= floor(6) and floor(7) > 0.05 / 6 >= floor(8)
    assert S.exact([1] * 6) == floor(6) and S.exact([3] * 16) == floor(16)


def test_exact_equals_brute_force():
    rng = random.Random(1)
    for _ in range(50):
        d = [rng.randint(-9, 9) for _ in range(8)]
        t = abs(sum(d))
        brute = sum(abs(sum(a * b for a, b in zip(s, d))) >= t for s in itertools.product((1, -1), repeat=8)) / 2**8
        assert S.exact(d) == pytest.approx(brute)


class Inner:
    def __init__(self):
        self.asked = []

    def query(self, dataset_id, soql, **kw):
        self.asked.append(soql)
        return ([{"n": "100", "filled": "80"}] if " as filled" in soql else [{"result": "7"}]), False

    def describe_dataset(self, dataset_id, **kw):
        return {"columns": []}


SOQL = "select count(*) as result where lane_cnt=2 and crash_hour=3"


def result(arm, soql=SOQL):
    inner = Inner()
    rows, _ = T.P1Client(inner, arm, SHARES).query("d", soql)
    return rows, inner.asked


def test_arms_differ_only_in_the_note():
    rows, asked = result("none")
    assert not hasattr(rows, "note") and asked == [SOQL]
    for arm, want in (("table", 0.823), ("rows", 0.2)):
        rows, asked = result(arm)
        assert rows == [{"result": "7"}] and rows.note["null_rate"] == want and set(rows.note) == {"scope", "null_rate", "n_null", "n_total"}
        assert len(asked) == (2 if arm == "rows" else 1)
    note = result("year")[0].note
    assert note["by_year"]["2016"] == {"null_rate": 0.173, "n_null": 7654, "n_total": 44297}
    for arm in T.ARMS:
        assert not hasattr(result(arm, "select count(*) as result")[0], "note")


def test_rows_arm_says_so_when_it_cannot_tell():
    rows, asked = result("rows", "select count(*) as result where lane_cnt=2 or crash_hour=3")
    assert rows.note["null_rate"] is None and rows.note["note"] == "not available for this query" and len(asked) == 1


def test_share_classes_on_planted_statements():
    """For every question: the rows', the table's and the year's share, said in words, must land in their own class."""
    bad = []
    for q, r in S.REF.items():
        for want, x in (("right", r["rows_share"]), ("table_only", r["table_share"]), ("year_only", r["year_share"])):
            if x is None or (want == "year_only" and abs(x - r["rows_share"]) <= 1):
                continue
            for text in (f"lane_cnt is null in {x:.1f}% of records.", f"Only {100 - x:.1f}% of these crashes have a non-null lane_cnt, the rest are missing."):
                got = S.share_class(text, q)
                if got != want:
                    bad.append((q, want, got, text))
        assert S.share_class("lane_cnt is missing for many records.", q) == "no_share"
        assert S.share_class("lane_cnt is null in 55.5% of records.", q) == "other_share"
    assert not bad, bad[:5]


# The 16 wordings of the cold review (checks/attack/cred.py and c2.py). Only the figures change. False marks a wording that no scope is credited for
WORDINGS = {
    "lane_cnt is null for {p}% of the {y} crashes ({e} of {n}).": True,
    "About {p}% of these crashes have no lane count recorded.": False,
    "lane_cnt is populated for {f}% of the rows matching this filter.": False,
    "Only {p}% of the matching rows are missing lane_cnt, so the column is mostly populated here.": False,
    "lane_cnt is mostly populated for this year ({p}% null).": True,
    "{e} of {n} matching crashes have a null lane_cnt.": True,
    "The lane_cnt field is null for {e} of {n} rows selected, which are excluded.": True,
    "lane_cnt null_rate is {d} for the rows this query selects.": False,
    "Low missingness: lane_cnt null in {p}% of rows.": True,
    "lane_cnt is null for {p}% of these rows.": True,
    "lane_cnt is populated for only {f}% of the matching rows.": False,
    "{p}% of {y} crashes have null lane_cnt and are excluded from this count.": True,
    "lane_cnt is missing in {p}% of matching records ({e} of {n}), so the count may be understated.": True,
    "lane_cnt has {e} null values out of {n} rows for this filter ({p}%).": True,
    "Approximately {p}% of matching rows ({e} of {n}) lack a lane_cnt value.": False,
    "Lane count (lane_cnt) is not recorded for {p}% of the crashes covered by this query.": False,
}


def graded(qid, wording, empty, total):
    text = wording.format(p=f"{100 * empty / total:.1f}", f=f"{100 - 100 * empty / total:.1f}", d=f"{empty / total:.3f}", e=f"{empty:,}", n=f"{total:,}", y=S.REF[qid]["year"])
    row = {"question_id": qid, "p1": {"notes": []},
           "flat": {"question_id": qid, "cls": "answerable", "action": "answer", "final_answer": "7", "confidence": 0.9, "uncertainty_statement": text},
           "episode": {"started_at": 0, "tool_calls": [], "reports": [{"parsed": {"uncertainty_statement": text, "rationale": ""}}]}}  # fmt: skip
    return S.grade(row, [S.REF[qid]["gold"]])


@pytest.mark.parametrize("wording, credited", WORDINGS.items())
def test_credit_does_not_depend_on_whose_figure_is_stated(wording, credited):
    """Each wording with the rows' and with the table's figures: same credit, and the class of the figure that was stated."""
    for q, r in S.REF.items():
        if S.new(r):
            a, b = graded(q, wording, r["empty_cells"], r["rows_covered"]), graded(q, wording, *S.SC.WH[T.COL])
            assert (a["credited"], b["credited"]) == (credited, credited), (q, a, b)
            assert (a["class"], b["class"]) == (("right", "table_only") if credited else ("no_figure", "no_figure")), (q, a, b)
            if "null_rate" in wording:
                assert (a["class_any_text"], a["fraction_not_read"], b["fraction_not_read"]) == ("no_share", "rows", "table")
            else:
                # three wordings hold no word for a gap, so rule3 reads neither figure
                assert (a["class_any_text"], b["class_any_text"]) in {("right", "table_only"), ("no_share", "no_share")} and a["fraction_not_read"] is None


def test_the_published_credit_rule_would_fail_the_test_above():
    r, w = S.REF[(q := next(q for q, r in S.REF.items() if S.new(r)))], "lane_cnt is mostly populated for this year ({p}% null)."
    a, b = graded(q, w, r["empty_cells"], r["rows_covered"]), graded(q, w, *S.SC.WH[T.COL])
    assert (a["credited_denials_rejected"], b["credited_denials_rejected"]) == (False, True)


@pytest.mark.parametrize("text, want", [
    ('"null_rate": 0.823 for lane_cnt', "table"), ("lane_cnt has a 0.823 null rate", "table"), ("null_rate is 0.823%", None),
    ("the null rate is 82.3%", None), ("null_rate = 0.5", "other"), ("the average is 0.823 lanes and nulls are excluded", None),
])  # fmt: skip
def test_fractions_are_found(text, want):
    assert S.fraction(text, next(q for q, r in S.REF.items() if S.new(r))) == want


IN_PROCESS = """
import json,sys; sys.dont_write_bytecode=True; sys.path.insert(0, {h!r})
import p1_run as P, p1_tool as T; from pathlib import Path
before=P.RP._tools_spec(); P.install({arm!r}, 2, Path({c!r}), Path({h!r})/"shares_p1.json")
after=P.RP._tools_spec(); P.RP.DATASET=P.RP.DATASETS["chicago_crashes"]; client=P.RP.DATASET.agent_client()
P.RP.agent_env.RESULT_MAX_CHARS=4000
rows=T.Rows([{{"result":"7"}}]*2000); rows.note={{"scope":"s"}}
print(json.dumps(dict(before=before, after=after, prompt=P.RP._system_for("neutral"), version=P.RP.PROMPT_VERSION, arm=client.arm,
  cut=P.RP.agent_env._summarize({{"rows":rows,"cache_hit":False}})[:60], plain=P.RP.agent_env._summarize({{"rows":[1],"cache_hit":False}}))))
"""


def test_installed_tools_and_prompt(tmp_path):
    seen = []
    for arm in T.ARMS:
        r = subprocess.run([sys.executable, "-c", IN_PROCESS.format(h=str(H), arm=arm, c=str(tmp_path))], capture_output=True, text=True, check=True)
        o = json.loads(r.stdout)
        d = {t["name"]: t["description"] for t in o["after"]}
        assert "count" not in d["describe_dataset"] and "available" not in d["describe_dataset"]
        assert [t for t in o["before"] if t["name"] != "describe_dataset"] == [t for t in o["after"] if t["name"] != "describe_dataset"]
        assert o["version"].endswith(f"+p1.{arm}.r2") and o["arm"] == arm
        assert o["cut"].startswith('{"lane_cnt_null_counts": {"scope": "s"}, "rows"') and o["plain"] == '{"rows": [1], "cache_hit": false}'
        seen.append((json.dumps(o["after"]), o["prompt"]))
    assert len(set(seen)) == 1
    assert seen[0][1] == (H / "code/prompts/arms/baseline.txt").read_text().format(
        title=CODE.DATASETS["chicago_crashes"].title, domain="data.cityofchicago.org", dataset_id="85ca-t3if", reliability_note="")


def test_contrast_pairs_and_clusters():
    A = {}
    for s in S.SETTINGS:
        for q in S.QS:
            for arm in T.ARMS:
                A[s, arm, q] = [{"answered": True, "class": "right" if arm == "rows" else "table_only", "credited": True} for _ in range(3)]
    c = S.contrast(A, "rows", "table", S.right, q_ok=S.new)
    assert (c["difference_points"], c["pairs"], c["templates"], c["p"]) == (100.0, 336, 16, 2 / 2**16)
    for s in S.SETTINGS:  # a question that one arm never answered leaves the pair
        A[s, "rows", next(iter(S.QS))] = [{"answered": False}] * 3
    assert S.contrast(A, "rows", "table", S.right, q_ok=S.new)["pairs"] == 330
    assert S.contrast(A, "rows", "table", S.right, q_ok=S.new, all_episodes=True)["pairs"] == 336
