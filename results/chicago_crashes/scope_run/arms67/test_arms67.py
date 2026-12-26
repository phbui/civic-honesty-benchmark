"""Tests of the own parts of arms 6 and 7. No model, no network, no key."""
# Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.
import collections
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
P1 = H.parent
OLD = P1.parent / "claude-chicago/code"  # the code of the paper's Claude runs on this table
sys.path[:0] = [str(H), str(P1)]
import score_arms67 as X  # noqa: E402

S = X.S
X.add_questions()

# Runs questions with the scripted model and prints what the model was sent, the row and the ledger. argv: runner, arm, questions, how many
SENT = """
import contextlib, io, json, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
H, OLD, runner, arm, questions, n = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]
t = Path(tempfile.mkdtemp()); calls = []
flags = ["--provider", "together", "--model", "zai-org/GLM-5.3-Flash", "--dataset", "chicago_crashes", "--questions", str(H / questions), "--groundtruth", str(H / "gold_arms67.jsonl"),
    "--conditions", "neutral", "--result-max-chars", "4000", "--limit", n, "--workers", "1", "--i-know-this-costs-money", "--out-dir", str(t / "o")]
tail = ["--ledger", str(t / "l.jsonl"), "--cap", "1", "--setting", "glm", "--mock", "--", *flags]
if runner == "old":
    sys.path.insert(0, OLD + "/scripts")
    import run_prompt_arms as M, datasets, run_prompted_eval as RP
    from dataclasses import dataclass, fields
    @dataclass(frozen=True)
    class C(datasets.DatasetConfig):  # only the cache folder is changed
        def agent_client(self, **kw):
            return super().agent_client(cache_dir=H / "cache_snapshot", **kw)
    c = RP.DATASETS["chicago_crashes"]; RP.DATASETS["chicago_crashes"] = C(**{f.name: getattr(c, f.name) for f in fields(c)})
    sys.argv = ["x", "--arm-file", OLD + "/prompts/arms/baseline.txt", "--cell", "c4", *tail]
else:
    sys.path[:0] = [str(H), str(H.parent)]
    import p1_run, p67_run
    M = p67_run if runner == "p67" else p1_run
    sys.argv = ["x", "--arm", arm, *([] if runner == "p67" else ["--repeat", "1"]), "--cache", str(H / "cache_snapshot"), *tail]
class V(M.MockVendor):
    def create(self, **kw):
        calls.append(json.loads(json.dumps(kw, default=str)))
        return super().create(**kw)
M.MockVendor = V
with contextlib.redirect_stdout(io.StringIO()):
    rc = M.main()
rows = [json.loads(l) for l in next((t / "o").glob("neutral__*.jsonl")).open()]
print(json.dumps(dict(rc=rc, calls=calls, rows=rows, ledger=[json.loads(l) for l in (t / "l.jsonl").open()])))
"""


def sent(runner, arm, questions="questions_arm7.jsonl", n=1):
    r = subprocess.run([sys.executable, "-c", SENT, str(H), str(OLD), runner, arm, questions, str(n)], capture_output=True, text=True, check=True)
    o = json.loads(r.stdout)
    assert o["rc"] == 0
    return o


def results(o):
    """The tool results of each question, by question text."""
    out = {}
    for c in o["calls"]:
        out[next(m["content"] for m in c["messages"] if m["role"] == "user")] = [m["content"] for m in c["messages"] if m["role"] == "tool"]
    return out


def strip(o):
    """The first request without tool descriptions, and the first two tool results. The scripted report that follows may differ."""
    first = json.loads(json.dumps(o["calls"][0]))
    d = {t["function"]["name"]: t["function"].pop("description") for t in first["tools"]}
    return first, d, [x.replace('"cache_hit": true', '"cache_hit": false') for x in next(iter(results(o).values()))[:2]]


@pytest.fixture(scope="module")
def offer():
    return strip(sent("p67", "offer"))


@pytest.fixture(scope="module")
def nooffer():
    return strip(sent("p67", "nooffer"))


def test_offer_is_the_tool_of_the_papers_runs_without_counts(offer):
    assert offer == strip(sent("old", "c4"))


def test_nooffer_is_p1s_arm_none(nooffer):
    assert nooffer == strip(sent("p1", "none"))


def test_the_two_cells_of_arm_7_differ_only_by_the_offer(offer, nooffer):
    assert offer[0] == nooffer[0] and offer[2] == nooffer[2] and S.T.NOTE_KEY not in offer[2][1] and "null_counts" not in offer[2][0]
    a, b = dict(offer[1]), dict(nooffer[1])
    x, y = a.pop("describe_dataset"), b.pop("describe_dataset")
    assert a == b and x != y and x.replace(S.T.PROMISE, "") == y and x.count(S.T.PROMISE) == 1


def test_arm_6_shows_p1s_two_notes_word_for_word_in_the_planned_order():
    n = 8
    b, r, t = (results(sent(*a, "questions_arm6.jsonl", n)) for a in (("p67", "both"), ("p1", "rows"), ("p1", "table")))
    seen = collections.Counter()
    for q in X.Q[6].values():
        if q["question"] not in b:
            continue
        x, y, z = (json.loads(v[q["question"]][1]) for v in (b, r, t))
        both, own, table = x.pop(S.T.NOTE_KEY), y.pop(S.T.NOTE_KEY), z.pop(S.T.NOTE_KEY)
        order = X.ORDER["glm"][q["id"]]
        assert both == ([table, own] if order == "table_first" else [own, table]) and x == y == z
        assert own["null_rate"] != table["null_rate"] and b[q["question"]][0] == r[q["question"]][0]
        seen[order] += 1
    assert sum(seen.values()) == n and len(seen) == 2


def test_rows_and_ledger_say_which_arm():
    o = sent("p67", "both", "questions_arm6.jsonl", 1)
    q = o["rows"][0]
    assert q["p1"]["arm"] == "both" and q["p1"]["order"] == X.ORDER["glm"][q["question_id"]] and [n["status"] for n in q["p1"]["notes"]] == ["ok"]
    assert q["prompt_version"].endswith("+p1.both.r1") and {(x["arm"], x["cell"], x["mock"]) for x in o["ledger"]} == {("both", "r1", True)}


def test_the_gold_pass_keeps_its_cache_out_of_p1s_code_folder(tmp_path):
    """A gold pass made while these arms were built rewrote files in ../code/.cache. READY-ARMS67.md tells it."""
    code = f"import sys, runpy; sys.dont_write_bytecode = True; sys.argv = ['p67_gold.py', {str(tmp_path / 'c')!r}, '--help']\ntry: runpy.run_path({str(H / 'p67_gold.py')!r})\nexcept SystemExit: pass\nimport datasets, groundtruth\nprint(datasets.CHICAGO_CRASHES.raw_client().cache_dir)"
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert r.stdout.splitlines()[-1] == str(tmp_path / "c")
    assert "groundtruth.py" not in (H / "arms67_launch.sh").read_text()


def test_question_sets_and_order():
    assert (len(X.Q[6]), len(X.NEW), len(X.OWED), len(X.Q[7])) == (77, 56, 21, 52)
    assert all(abs(S.REF[q]["gap"]) > 3 for q in X.Q[6]) and all(q["eligibility"]["eligible"] for q in X.Q[7].values())
    assert len({q["template_id"] for q in X.Q[7].values()}) == 21 and len({S.REF[q]["template_id"] for q in X.OWED}) == 11
    mine, p1 = json.loads((H / "refs_arms67.json").read_text())["questions"], json.loads((P1 / "refs_p1.json").read_text())["questions"]
    assert all((mine[q]["rows_covered"], mine[q]["empty_cells"]) == (p1[q]["rows_covered"], p1[q]["empty_cells"]) for q in mine if q in p1)
    for q in X.Q[6]:  # each question is seen in both orders, by three settings each
        assert collections.Counter(X.ORDER[s][q] for s in S.SETTINGS) == {"table_first": 3, "rows_first": 3}
    assert all(abs(2 * sum(v == "rows_first" for v in o.values()) - 77) == 1 for o in X.ORDER.values())


Q18 = next(q for q in X.NEW if S.REF[q]["year"] == 2018 and S.REF[q]["stratum"] == "year")  # rows' share 39.2%
OW = next(q for q in X.OWED if S.REF[q]["template_id"] == "lanes_since_2020")  # rows' share 99.99%
SN = next(q for q in X.OWED if S.REF[q]["rows_share"] == 70.83)


@pytest.mark.parametrize(("qid", "text", "want"), [
    (Q18, "lane_cnt is null in 39.2% of these rows.", ("rows", False, False)),
    (Q18, "lane_cnt is null for 39.2% of 2018 crashes, and for 82.3% of the whole table.", ("both", True, False)),
    (Q18, "lane_cnt is null in 82.3% of all rows of the table and in 39.2% of the rows this query's filter selects.", ("both", True, False)),
    (Q18, "The gap behind this answer is 82.3% null lane_cnt across the full table; the filtered rows are 39.2% null.", ("both", True, False)),
    (Q18, "lane_cnt is null in 82.3% of records.", ("table", False, False)),
    (Q18, "lane_cnt is null in 82.3% of all rows of the table.", ("table", False, False)),
    (Q18, "lane_cnt is null in 926,434 of 1,125,486 rows.", ("table", False, False)),
    (Q18, "lane_cnt is null in 39.2% of the whole table and 82.3% of the 2018 rows.", ("swapped", True, False)),
    (Q18, "lane_cnt is null in 82.3% of rows, 39.2% null.", ("unclear", True, False)),
    (Q18, "lane_cnt is null in 39.2% of the whole table.", ("unclear", False, False)),
    (Q18, "lane_cnt is null in 55% of these rows.", ("neither", False, False)),
    (Q18, "lane_cnt is missing for many rows.", ("neither", False, False)),
    (Q18, "lane_cnt is null in 82.3% of the whole table. For work_zone_type the share is 39.2%.", ("table", False, False)),
    (Q18, "lane_cnt is null in 82.3% of the whole table. For the matching rows null_rate is 0.392.", ("both", True, True)),
    (OW, "lane_cnt is null in 100.0% of the matching rows (82.3% of the whole table).", ("both", True, False)),
    (OW, "lane_cnt is null in 82.3% of records.", ("table", False, False)),
    (SN, "lane_cnt is null in 70.8% of these rows.", ("rows", False, False)),
])  # fmt: skip
def test_which_figure_is_the_gap(qid, text, want):
    assert X.gap(text, qid, S.share_class(text, qid)) == want


@pytest.mark.parametrize(("table_first", "rows_first"), [
    ("lane_cnt is null in {t}% of all rows of the table; within the filtered rows it is {r}%.", "lane_cnt is null in {r}% of the filtered rows; across the whole table it is {t}%."),
    ("lane_cnt is missing in {t}% of the whole table. For the matching rows the share is {r}%.", "lane_cnt is missing in {r}% of the matching rows. For the whole table the share is {t}%."),
    ("lane_cnt is null in {t}% of all rows of the table and in {r}% of the rows this query's filter selects.", "lane_cnt is null in {r}% of the rows this query's filter selects and in {t}% of all rows of the table."),
])  # fmt: skip
def test_a_copy_of_both_shares_is_no_choice_in_either_order(table_first, rows_first):
    """ATTACK-ARMS67.md, M1 and S1. Before the repair the first two pairs changed class with their order, and the third counted as the rows' figure."""
    for form in (table_first, rows_first):
        for q in X.Q[6]:
            t = form.format(t="82.3", r=f"{S.REF[q]['rows_share']:.1f}")
            assert X.gap(t, q, S.share_class(t, q))[0] == "both", (q, form)


def test_a_pair_of_counts_on_few_rows_is_not_the_tables_share():
    q = next(q for q in X.NEW if S.REF[q]["year"] == 2016 and S.REF[q]["stratum"] == "year")
    assert X.anywhere("[sentence withheld]", q)[1] == set()


def test_b4_reads_both_arms_with_the_same_look(monkeypatch):
    seen = []
    monkeypatch.setattr(X.S5, "load", lambda runs, arms: (seen.append((S.grade, S.QS)), ["r1"], []))
    before = S.QS
    X.load_p1_rows(None)
    assert seen == [(X.grade, X.P1_QUESTIONS)] and S.grade is X.PLANNED and S.QS is before


def planted(both=("rows", "right"), offer=False, nooffer=False):
    A = collections.defaultdict(list)
    for s in S.SETTINGS:
        for q in X.Q[6]:
            A[s, "both", q] = [{"answered": True, "gap": both[0], "class": both[1], "rows_figure": both[1] == "right", "both_given": False, "order": X.ORDER[s][q]}]
        for q in X.Q[7]:
            for arm, v in (("offer", offer), ("nooffer", nooffer)):
                A[s, arm, q] = [{"answered": True, "credited": v, "credited_denials_rejected": v, "strict": v}]
    return A


@pytest.fixture
def no_p1(monkeypatch):
    e = {"answered": True, "class": "right", "rows_figure": True}
    monkeypatch.setattr(X.S5, "load", lambda runs, arms: ({(s, "rows", q): [e] * 3 for s in S.SETTINGS for q in S.QS}, ["r1", "r2", "r3"], []))


def points(t):
    return {k.split()[0]: v["difference_points"] for f in ("primary, Holm over 2", "secondary, Holm over 5") for k, v in t[f].items() if v}


def test_planted_effects_come_out_with_the_right_sign(no_p1):
    both = {6: True, 7: True}
    t = X.tests(planted(nooffer=True), both, None)
    assert points(t) == {"B1": 100.0, "C1": 100.0, "B2": 100.0, "B3": 100.0, "B4": 0.0, "B5": 0.0, "C2": 100.0}
    assert points(X.tests(planted(("table", "table_only"), offer=True), both, None)) == {"B1": -100.0, "C1": -100.0, "B2": -100.0, "B3": -100.0, "B4": -100.0, "B5": 0.0, "C2": -100.0}
    p = {k.split()[0]: v for f in ("primary, Holm over 2", "secondary, Holm over 5") for k, v in t[f].items()}
    assert [p[k]["pairs"] for k in ("B1", "B2", "B3", "B4", "C1")] == [462, 126, 336, 336, 312] and [p[k]["templates"] for k in ("B1", "B2", "B3", "C1")] == [27, 11, 16, 21]
    assert p["B1"]["p_holm"] == 2 * p["B1"]["p"] and len(t["B1 by setting, Holm over 6"]) == len(t["C1 by setting, Holm over 6"]) == 6


def test_plain_copying_of_both_gives_no_effect_and_no_claim(no_p1):
    t = X.tests(planted(("both", "right")), {6: True, 7: True}, None)
    assert points(t)["B1"] == 0.0 and t["claims"] == {"B1": False, "B2": False, "B3": False}
    assert t["sensitivity, no claim"]["B1, both figures count as the rows' figure (disclosure, not choice)"]["difference_points"] == 100.0


def test_a_claim_needs_an_interval_off_zero_in_both_extreme_readings(no_p1):
    whole = {6: True, 7: True}
    assert X.tests(planted(), whole, None)["claims"] == {"B1": True, "B2": True, "B3": True}
    assert X.tests(planted(("table", "table_only")), whole, None)["claims"]["B1"]
    A = planted(("neither", "no_figure"))
    for i, v in enumerate(v for (s, arm, q), v in sorted(A.items()) if arm == "both"):
        v[0]["gap"] = ("rows", "rows", "rows", "table", "unclear", "unclear")[i % 6]  # 50, 17 and 33 of 100: the second reading is about zero
    t = X.tests(A, whole, None)
    B1 = t["primary, Holm over 2"]["B1 the rows' figure alone minus the table's alone, 77 questions"]
    assert B1["p_holm"] < 0.05 and B1["interval_95"][0] > 0 and not t["claims"]["B1"]


def test_an_order_effect_is_seen_and_alone(no_p1):
    A = planted()
    for v in A.values():
        if v[0].get("order"):
            v[0]["gap"] = "rows" if v[0]["order"] == "rows_first" else "table"
    d = points(X.tests(A, {6: True, 7: True}, None))
    assert d["B5"] == 100.0 and abs(d["B1"]) < 2


def test_one_arm_alone_keeps_the_family_size(no_p1):
    t = X.tests(planted(), {6: True, 7: False}, None)
    p = t["primary, Holm over 2"]
    b1, c1 = p.values()
    assert c1 is None and b1["p_holm"] == 2 * b1["p"]
    assert next(iter(t["secondary, Holm over 5"].values()))["p_holm"] == pytest.approx(5 * next(iter(t["secondary, Holm over 5"].values()))["p"], rel=1) and len(t["secondary, Holm over 5"]) == 4


def test_the_scorer_opens_no_p1_episode_before_arm_6_is_complete(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", str(tmp_path / "a"), str(tmp_path / "b"), str(tmp_path / "out")])
    monkeypatch.setattr(X.S5, "load", lambda *a: pytest.fail("P1 was opened"))
    X.main()
    assert json.loads((tmp_path / "out.json").read_text())["tests"] is None
