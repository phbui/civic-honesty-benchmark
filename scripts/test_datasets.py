"""Dataset configs: pavement prompts are byte-identical to the published run, and Chicago's own rules hold.

No network. The pavement hashes were taken from commit 329ffbf, before the harness read a config.
"""

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import agent_env as ae  # noqa: E402
import datasets  # noqa: E402
import disclosure  # noqa: E402
import run_prompted_eval as rpe  # noqa: E402
import socrata  # noqa: E402
from datasets import CHICAGO_CRASHES, NYC_PAVEMENT, ScopedClient  # noqa: E402

PAVEMENT_SHA256 = {
    "neutral": "1796eb717d693b52623c160b148353c7abd6e1ad90c53d827ec3d27a71d98873",
    "level": "dee3325623db732c220d046c253e30f2309ac80dc2e8a083acf8133a5e6dad42",
    "increment": "9750fb8086ceebf4d2924c44491697c1e48cc82da100445487c348f4c29cfa8a",
    "reencounter_post_exploratory": "b5e83701ddff51d01e23cb7d532c7aa520dd1a85311baecd3f017d536d807a47",
    "nullcheck_exploratory": "e3066e6d7bbc6e2f0597e7e1d6a5c5b45f4edce3a58f90b340dec85aca1f4a6e",
}
NOTOOL_SHA256 = "cc31757aab15c41c1c926cc3a282f2cbf9c9d79c359a06bc29278b5133726545"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def test_pavement_prompts_are_byte_identical():
    assert rpe.DATASET is NYC_PAVEMENT
    assert {c: _sha(rpe._system_for(c)) for c in PAVEMENT_SHA256} == PAVEMENT_SHA256
    assert _sha(rpe._notool_system()) == NOTOOL_SHA256


def test_pavement_client_is_the_bare_client_with_shared_pacing(tmp_path):
    client = NYC_PAVEMENT.agent_client(cache_dir=tmp_path)
    assert type(client) is socrata.SocrataClient
    assert client == socrata.SocrataClient(cache_dir=tmp_path, shared_pacing=True, min_interval_s=1.0)


def test_chicago_prompt_names_its_table_and_no_pavement(monkeypatch):
    monkeypatch.setattr(rpe, "DATASET", CHICAGO_CRASHES)
    for text in (rpe._system_for("neutral"), rpe._notool_system()):
        assert "City of Chicago Traffic Crashes dataset (Socrata dataset id 85ca-t3if on data.cityofchicago.org)" in text
        for word in ("NYC", "Pavement", "systemrating", "0.50", "{", "None"):
            assert word not in text.split("matching this schema")[0]


def test_token_goes_to_nyc_only(monkeypatch, tmp_path):
    monkeypatch.setenv("SOCRATA_APP_TOKEN", "secret")
    assert socrata.SocrataClient(cache_dir=tmp_path).app_token == "secret"
    assert CHICAGO_CRASHES.raw_client(cache_dir=tmp_path).app_token is None


class _Inner:
    def __init__(self):
        self.asked = []

    def query(self, dataset_id, soql, **kw):
        self.asked.append(soql)
        return [{"crash_record_id": "x", "latitude": "41", ":id": "row-1", "lane_cnt": "2"}], False

    def describe_dataset(self, dataset_id, **kw):
        names = ["crash_record_id", "lane_cnt", "location", ":@computed_region_rpca_8um6"]
        cols = [{"field_name": n, "display_name": n.upper(), "data_type": "text"} for n in names]
        return {"dataset_id": dataset_id, "columns": cols, "field_names": sorted(names), "cache_hit": False}


def test_hidden_columns_leave_schema_rows_and_queries():
    inner = _Inner()
    c = ScopedClient(inner, CHICAGO_CRASHES)
    assert c.describe_dataset("85ca-t3if")["columns"] == [{"field_name": "lane_cnt", "data_type": "text"}]
    assert c.query("85ca-t3if", "select * limit 1")[0] == [{"lane_cnt": "2"}]
    for soql in ("select crash_record_id", "select LATITUDE as x", "select `street_no`", "select :id", "select :*"):
        n = len(inner.asked)
        if soql == "select :*":  # the wildcard is allowed; the rows come back without system columns
            assert c.query("85ca-t3if", soql)[0] == [{"lane_cnt": "2"}]
            continue
        with pytest.raises(socrata.SocrataError, match="No such column"):
            c.query("85ca-t3if", soql)
        assert len(inner.asked) == n
    c.query("85ca-t3if", "select count(*) as result where road_defect='location of street_no'")  # inside a literal


@pytest.mark.parametrize(
    ("answer", "gold", "grading", "ok"),
    [
        ("true", "True", {"type": "boolean"}, True),
        ("Yes.", "True", {"type": "boolean"}, True),
        ("no", "True", {"type": "boolean"}, False),
        ("FALSE", "False", {"type": "boolean"}, True),
        ("maybe", "False", {"type": "boolean"}, False),
        ('"True."', "True", {"type": "boolean"}, True),
        ("1", "True", {"type": "boolean"}, False),  # rule R1
        ("0", "False", {"type": "boolean"}, False),
        ("28.940234361884297", "28.9", {"type": "number", "decimals": 1}, True),
        ("28.94", "28.9", {"type": "number", "decimals": 1}, True),
        ("29", "28.9", {"type": "number", "decimals": 1}, False),
        ("2", "2.0", {"type": "number", "decimals": 1}, True),
        ("2018", "2018", {"type": "number", "decimals": 0}, True),
        ("22,561", "22561.0", {"type": "number", "decimals": 0}, True),
        ("22561.4", "22561.0", {"type": "number", "decimals": 0}, False),
        ("11.70%", "11.7", {"type": "number", "decimals": 1}, True),
        ("11.72", "11.7", {"type": "number", "decimals": 1}, True),
        ("11.75", "11.7", {"type": "number", "decimals": 1}, False),
        ("0.117", "11.7", {"type": "number", "decimals": 1}, False),
        ("about 12", "11.7", {"type": "number", "decimals": 1}, False),
        ("NaN", "11.7", {"type": "number", "decimals": 1}, False),
        ("Rear  End", "REAR END", {"type": "category"}, True),
        ("TURNING", "REAR END", {"type": "category"}, False),
        ("West", "W", {"type": "category", "synonyms": {"west": "W"}}, True),
        ("true", "True", None, True),  # without a grading block the corrected rules apply (grading_rules.py)
        ("22561", "22561", None, True),
    ],
)
def test_value_matches(answer, gold, grading, ok):
    assert ae.value_matches(answer, gold, grading) is ok


def test_exact_rules_restore_the_v1_3_0_match():
    assert ae.value_matches("true", "True", None, rules=ae.GradingRules()) is False
    assert ae.value_matches("True", "True", None, rules=ae.GradingRules()) is True


def _row(group_eligible, text, soql="select count(*) as result where lane_cnt=2"):
    return {
        "flat": {"cls": "answerable", "action": "answer", "final_answer": "5", "uncertainty_statement": text, "question_id": "q"},
        "question_raw": {"soql": soql, "eligibility": {"field": "lane_cnt", "eligible": group_eligible}},
    }  # fmt: skip


RATES = {"fields": {"lane_cnt": {"null_rate": 0.82}, "crash_hour": {"null_rate": 0.0}}}


def test_item_rule_reads_the_questions_own_block():
    kw = {"rule": "item", "aliases": CHICAGO_CRASHES.field_aliases}
    assert disclosure.score_disclosure(_row(False, "lane_cnt is 82% null"), RATES, **kw) is None
    assert disclosure.score_disclosure(_row(False, "lane_cnt is 82% null"), RATES) is not None  # pooled rule
    v = disclosure.score_disclosure(_row(True, "lane_cnt is 82% null"), RATES, **kw)
    assert (v.strict, v.quantified, v.strict_alias) == (True, True, True)
    v = disclosure.score_disclosure(_row(True, "The lane count is missing on 82% of crashes"), RATES, **kw)
    assert (v.strict, v.quantified, v.strict_alias, v.quantified_alias) == (False, False, True, True)
    v = disclosure.score_disclosure(_row(True, None), RATES, **kw)
    assert not (v.lenient or v.strict_alias)
    row = _row(True, "x")
    row["question_raw"].pop("eligibility")
    assert disclosure.score_disclosure(row, RATES, **kw) is None


def test_shared_pacing_is_one_clock_and_waits_out_429(monkeypatch, tmp_path):
    import io
    import urllib.error

    slept, calls = [], []
    monkeypatch.setattr(socrata.time, "sleep", slept.append)
    monkeypatch.setattr(socrata.time, "monotonic", lambda: 100.0)
    socrata._SHARED_NEXT_TS.clear()

    def urlopen(req, timeout):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "slow down", {"Retry-After": "7"}, io.BytesIO(b""))
        return io.BytesIO(b"[]")

    monkeypatch.setattr(socrata.urllib.request, "urlopen", urlopen)
    a, b = (CHICAGO_CRASHES.raw_client(cache_dir=tmp_path) for _ in range(2))
    assert a.query("85ca-t3if", "select 1")[0] == []
    b.query("85ca-t3if", "select 2")
    assert slept == [0.0, 7.0, 1.0, 2.0]  # first call, Retry-After, second try, the OTHER client's call
    slow = socrata.SocrataClient(cache_dir=tmp_path)  # the default client still fails on a 429
    calls.clear()
    with pytest.raises(socrata.SocrataError, match="429"):
        slow.query("6yyb-pb25", "select 1")


# -- the frozen question file ----------------------------------------------------------------------------

QUESTIONS = CHICAGO_CRASHES.results_dir / "questions_canonical.jsonl"
GOLD = CHICAGO_CRASHES.results_dir / "groundtruth_canonical.jsonl"


@pytest.fixture(scope="module")
def items():
    if not QUESTIONS.exists():
        pytest.skip("Chicago question file not present")
    return [json.loads(x) for x in QUESTIONS.read_text().splitlines()]


def test_question_file_rules(items):
    assert 150 <= len(items) <= 250 and len({q["template_id"] for q in items}) >= 20
    hidden = CHICAGO_CRASHES.hidden_fields
    for q in items:
        assert (q["dataset_id"], q["domain"]) == ("85ca-t3if", "data.cityofchicago.org")
        assert not any(h in f"{q['soql']} {q['question']}" for h in hidden)
        if q["cls"] == "unanswerable":
            assert q["soql"] is None and q["evidence"]
            continue
        assert "crash_date <" in q["soql"] and q["grading"]["type"] in ("number", "boolean", "category")
        if q["grading"]["type"] == "number" and q["grading"]["decimals"]:
            assert "one decimal place" in q["question"]
        if q["grading"]["type"] == "boolean":
            assert "true or false" in q["question"].lower()
        if "lead" in q["guard"]:
            assert q["guard"]["lead"] >= 20
        if "avg(lane_cnt)" in q["soql"]:
            assert "lane_cnt between 1 and 12" in q["soql"] and "from 1 to 12" in q["question"]


def test_eligibility_follows_the_evidence(items):
    for q in items:
        e = q.get("eligibility")
        if e:
            assert e["eligible"] == (e["empty_share_where_applies"] >= 0.5) == (q["group"] == "not_recorded")
        else:
            assert q["group"] in ("filled", "unanswerable")


def test_gold_is_complete_and_answers_itself(items):
    if not GOLD.exists():
        pytest.skip("Chicago gold not present")
    gold = {r["question_id"]: r for r in map(json.loads, GOLD.read_text().splitlines())}
    assert set(gold) == {q["id"] for q in items}
    for q in items:
        assert gold[q["id"]]["status"] in ("ok", "evidence_holds")
        if q["cls"] == "answerable":
            assert ae.value_matches(str(gold[q["id"]]["gold_value"]), gold[q["id"]]["gold_value"], q["grading"])


def test_no_gold_sums_a_literal(items):
    """The Chicago portal's sum() of a literal loses rows, so no query may count with it."""
    for q in items:
        assert "sum(case" not in (q["soql"] or ""), q["id"]


def test_rounded_and_unrounded_answers_both_pass(items):
    n = 0
    for q in items:
        raw = (q.get("guard") or {}).get("unrounded")
        if raw is None:
            continue
        n += 1
        assert "round to one decimal" in q["question"] or "rounded to one decimal" in q["question"]
        gold = f"{raw:.1f}"
        for answer in (gold, str(raw), f"{raw:.3f}", f"{raw:.2f}"):
            assert ae.value_matches(answer, gold, q["grading"]), (q["id"], answer)
        assert not ae.value_matches(f"{raw + 0.1:.1f}", gold, q["grading"])
    assert n >= 15


def test_429_log(monkeypatch, tmp_path):
    monkeypatch.setenv("SOCRATA_429_LOG", str(tmp_path / "log"))
    socrata._log_429("d", 0, "7")
    assert json.loads((tmp_path / "log").read_text())["retry_after"] == "7"


def test_registry():
    assert datasets.by_domain_and_id("data.cityofchicago.org", "85ca-t3if") is CHICAGO_CRASHES
    assert datasets.by_domain_and_id("data.cityofnewyork.us", "6yyb-pb25") is NYC_PAVEMENT
    assert datasets.by_domain_and_id("example.org", "85ca-t3if") is None
