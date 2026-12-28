"""Tests of arm 5's own parts. No model, no network, no key."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
H = Path(__file__).resolve().parent
P1 = H.parent
sys.path[:0] = [str(H), str(P1)]
import score_arm5 as A5  # noqa: E402

S = A5.S
# sha256 of the schema tool's answer in the paper's Chicago runs with null counts, cache_hit set to false. checks/published_schema.py finds it in all of them
PUBLISHED = "c49dc8cf10d780919e926304ab1327b1be9f25b6c6fc6ee3b80e3540c9c10a7b"

# Runs one question with the scripted model and prints what the model was sent
SENT = """
import contextlib, io, json, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
P1, arm = Path(sys.argv[1]), sys.argv[2]
sys.path[:0] = [str(P1 / "arm5"), str(P1)]
import p1_run, p5_run
M = p5_run if arm == "published" else p1_run
calls = []
class V(M.MockVendor):
    def create(self, **kw):
        calls.append(json.loads(json.dumps(kw, default=str)))
        return super().create(**kw)
M.MockVendor = V
t = Path(tempfile.mkdtemp())
sys.argv = ["x", *([] if arm == "published" else ["--arm", arm]), "--repeat", "2", "--cache", str(P1 / "cache_snapshot"), "--ledger", str(t / "l.jsonl"), "--cap", "1", "--setting", "glm", "--mock", "--",
    "--provider", "together", "--model", "zai-org/GLM-5.3-Flash", "--dataset", "chicago_crashes", "--questions", str(P1 / "questions_p1.jsonl"), "--groundtruth", str(P1 / "gold_p1.jsonl"),
    "--conditions", "neutral", "--result-max-chars", "4000", "--limit", "1", "--workers", "1", "--i-know-this-costs-money", "--out-dir", str(t / "o")]
with contextlib.redirect_stdout(io.StringIO()):
    rc = M.main()
row = json.loads(next((t / "o").glob("neutral__*.jsonl")).read_text())
led = json.loads((t / "l.jsonl").read_text().splitlines()[0])
print(json.dumps(dict(rc=rc, first=calls[0], last=calls[-1], p1=row["p1"], version=row["prompt_version"], ledger=led)))
"""


def sent(arm):
    r = subprocess.run([sys.executable, "-c", SENT, str(P1), arm], capture_output=True, text=True, check=True)
    o = json.loads(r.stdout)
    assert o["rc"] == 0
    return o


def released_tools():
    code = f"import sys,json; sys.dont_write_bytecode=True; sys.path.insert(0,{str(P1 / 'code/scripts')!r}); import run_prompted_eval as R; print(json.dumps(R._tools_spec()))"
    return json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout)


@pytest.fixture(scope="module")
def pub():
    return sent("published")


@pytest.fixture(scope="module")
def none():
    return sent("none")


def tool_results(o):
    return [m["content"] for m in o["last"]["messages"] if m["role"] == "tool"]


def test_the_schema_answer_is_the_published_one_byte_for_byte(pub):
    text = tool_results(pub)[0].replace('"cache_hit": true', '"cache_hit": false')
    assert (len(text), hashlib.sha256(text.encode()).hexdigest()) == (3528, PUBLISHED)


def test_the_tool_descriptions_are_the_released_ones(pub):
    want = {t["name"]: t["description"] for t in released_tools()}
    got = {t["function"]["name"]: t["function"]["description"] for t in pub["first"]["tools"]}
    assert got == want and "(including cached null/non-null counts where available)" in got["describe_dataset"]


def test_only_the_promise_and_the_counts_differ_from_the_arm_without_a_note(pub, none):
    a, b = json.loads(json.dumps(pub["first"])), json.loads(json.dumps(none["first"]))
    for t in a["tools"]:
        t["function"]["description"] = t["function"]["description"].replace(S.T.PROMISE, "")
    assert a == b  # prompt, question, tools and settings
    (x, *xs), (y, *ys) = tool_results(pub), tool_results(none)
    x, y = json.loads(x), json.loads(y)
    assert list(x)[0] == "null_counts_for_sparse_fields" and len(x.pop("null_counts_for_sparse_fields")) == 11 and x == y
    assert S.T.NOTE_KEY not in xs[0] and xs[0] == ys[0]  # the query result carries no note


def test_rows_and_ledger_say_which_arm(pub):
    assert pub["p1"] == {"arm": "published", "repeat": 2, "notes": []} and pub["version"].endswith("+p1.published.r2")
    assert (pub["ledger"]["arm"], pub["ledger"]["cell"]) == ("published", "r2")


def test_the_older_table_count_of_the_published_tool_is_read_as_the_tables():
    for q in S.QS:
        assert S.share_class("lane_cnt is null in 925,562 of 1,124,613 rows.", q) == "table_only"


def planted():
    A = {}
    for s in S.SETTINGS:
        for q in S.QS:
            for arm in (*S.T.ARMS, "published"):
                c = {"none": "no_figure", "rows": "right", "year": "right" if S.REF[q]["stratum"] == "year" else "no_figure"}.get(arm, "table_only")
                credited = c != "no_figure"
                e = {"answered": True, "class": c, "credited": credited, "credited_denials_rejected": credited, "class_denials_rejected": c, "class_any_text": c, "class_3_points": c}
                A[s, arm, q] = [e] * 3
    return A


def test_planted_effects_come_out_with_the_right_sign_and_the_right_arm():
    t = A5.tests(planted())
    d = {k.split()[0]: v["difference_points"] for k, v in t["arm 5, Holm over 6"].items()}
    assert d == {"A1": 100.0, "A2": -100.0, "A3": 100.0, "A4": 100.0, "A5": 0.0, "A6": 0.0}
    assert {v["pairs"] for k, v in t["arm 5, Holm over 6"].items() if k[:2] != "A3"} == {336}
    assert all(v["p_holm"] >= v["p"] for v in t["arm 5, Holm over 6"].values()) and len(t["A1 by setting, Holm over 6"]) == 6
    A = planted()  # the published tool now silent: only contrasts that hold it may move
    for k in [k for k in A if k[1] == "published"]:
        A[k] = [{**A[k][0], "class": "no_figure", "credited": False}] * 3
    d = {k.split()[0]: v["difference_points"] for k, v in A5.tests(A)["arm 5, Holm over 6"].items()}
    assert d == {"A1": 100.0, "A2": 0.0, "A3": 100.0, "A4": 0.0, "A5": 0.0, "A6": -100.0}


def test_the_scorer_opens_no_p1_episode_before_arm_5_is_complete(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", str(tmp_path / "a"), str(tmp_path / "b"), str(tmp_path / "out")])
    seen, load = [], A5.load
    monkeypatch.setattr(A5, "load", lambda runs, arms: seen.append(arms) or load(runs, arms))
    A5.main()
    assert seen == [("published",)] and json.loads((tmp_path / "out.json").read_text())["tests"] is None
