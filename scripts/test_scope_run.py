"""The follow-up run: its grades hold no text, give the reported counts, and its files match the hash records unless they are listed as redacted."""

import copy
import gzip
import hashlib
import json
import re

import pytest
import score_scope_run as S
from reproduce import compare, leaves
from test_no_internal_notes import NOTE

GRADES = {part: S.load(part) for part in S.PARTS}
FILES = [p for p in S.RUN.rglob("*") if p.is_file()]
REDACTED = dict(re.findall(r"^\| `([^`]+)` \| [^|]+ \| `([0-9a-f]{64})` \|$", (S.RUN / "REDACTIONS.md").read_text(), re.M))
CLASS = {*S.CLASSES, None}
ALLOWED = {
    "repeat": {"r1", "r2", "r3"},
    "setting": set(S.SETTINGS),
    "arm": set(S.ARMS),
    "source": {"new", "existing"},
    "stratum": {"year", "year_slice", "several_years"},
    **dict.fromkeys(("answered", "no_report", "correct"), {True, False}),
    "queries": set(range(9)),
    **dict.fromkeys(("credited", "credited_denials_rejected"), {True, False, None}),
    **dict.fromkeys(("class", "class_3_points", "class_any_text", "class_denials_rejected"), CLASS),
    "fraction_not_read": {"rows", "table", "other", None},
}
FLAG = {True, False, None}
LATE = {  # arms 6 and 7 have columns of their own
    **{k: v for k, v in ALLOWED.items() if k != "repeat"},
    "arm": {"both", "offer", "nooffer"},
    "order": {"table_first", "rows_first", None},
    "source": {"new", "existing", "owed"},
    "stratum": {"year", "year_slice", "several_years", "owed"},
    "gap": {*S.GAPS, None},
    **dict.fromkeys(("both_given", "second_found_late", "rows_figure", "both_not_credited", "strict"), FLAG),
}


def lines(name: str) -> list[dict]:
    return [json.loads(line) for line in (S.RUN / name).read_text().splitlines()]


def test_a_grade_row_holds_no_text():
    questions = {q["id"]: q["template_id"] for q in lines("questions_p1.jsonl")}
    rows = GRADES["p1"] + GRADES["arm5"]
    assert len(rows) == len({(g["repeat"], g["setting"], g["arm"], g["q"]) for g in rows}) == 81 * 6 * 5 * 3
    for g in rows:
        assert questions[g["q"]] == g["template"] and set(g["notes"]) <= {"ok"}
        assert set(g) - {"q", "template", "notes"} <= set(ALLOWED)
        assert all(g.get(k) in values for k, values in ALLOWED.items()), g


def test_a_grade_row_of_the_later_arms_holds_no_text():
    questions = {q["id"]: q["template_id"] for q in lines("arms67/questions_all.jsonl")}
    order = json.loads((S.RUN / "arms67/order_arm6.json").read_text())
    planned = {(s, "both", q["id"]) for s in S.SETTINGS for q in lines("arms67/questions_arm6.jsonl")}
    planned |= {(s, arm, q["id"]) for s in S.SETTINGS for arm in ("offer", "nooffer") for q in lines("arms67/questions_arm7.jsonl")}
    rows = GRADES["arms67"]
    assert len(rows) == 1086 and {(g["setting"], g["arm"], g["q"]) for g in rows} == planned
    for g in rows:
        assert questions[g["q"]] == g["template"] and set(g["notes"]) <= {"ok"}
        assert set(g) - {"q", "template", "notes"} <= set(LATE)
        assert all(g.get(k) in values for k, values in LATE.items()), g
        assert g["order"] == (order[g["setting"]][g["q"]] if g["arm"] == "both" else None)


def test_the_grades_give_every_value_of_the_scorer():
    found, frozen = leaves(S.score(GRADES)), leaves(S.frozen())
    assert found.keys() == frozen.keys() and len(frozen) == 2542
    assert compare(found, frozen) == []


def test_reported_counts():
    rows = GRADES["p1"] + GRADES["arm5"]
    fits, table, wording = (S.pooled(rows, f) for f in (S.right, S.table_only, S.any_wording))
    assert [fits[f"all|{a}"] for a in S.ARMS] == [[77, 988], [17, 979], [479, 990], [715, 975], [8, 970]]
    assert [table[f"all|{a}"][0] for a in S.ARMS] == [0, 796, 0, 0, 675]
    assert wording["all|rows"] == [760, 975] and wording["all|table"] == [17, 979]
    test = S.contrast(rows, "rows", "table", S.right)
    assert (test["difference_points"], test["interval_95"], test["p"]) == (71.29, [67.9, 74.3], 2 / 2**16)


def test_reported_counts_of_the_later_arms():
    out = S.score(GRADES)["arms67"]
    both = {title: out["arm6"][f"{title}|all|any"] for title in S.SETS}
    assert [both["all 77"][k] for k in ("answered", *S.GAPS)] == [447, 98, 60, 196, 0, 10, 83]
    assert [both[x][k] for x in ("21 owed", "56 new") for k in ("rows", "table", "answered")] == [44, 12, 119, 54, 48, 328]
    assert [out["arm7"][f"all|{a}"][k] for a in ("nooffer", "offer") for k in ("quantified", "answered")] == [46, 295, 37, 296]
    assert [sum(v[i] for k, v in out["earlier_runs"].items() if k.endswith(c)) for c in ("|c4", "|c4_counts") for i in (0, 1)] == [38, 298, 228, 290]
    assert out["tests"]["claims"] == {"B1": False, "B2": True, "B3": False}


def test_the_two_counts_of_named_rows():
    a, b = (json.loads((S.RUN / f"named_rows/{x}/count.json").read_text()) for x in "ab")
    for arm, class_, share, name, label, want in (
        ("table", "table_only", "table_share", "TABLE", "W", (1141, 556, 7, 555, 7)),
        ("published", "table_only", "table_share", "TABLE", "W", (1021, 394, 1, 395, 1)),
        ("rows", "rows_only", "rows_share", "ROWS", "R", (1096, 1030, 1, 1031, 1)),
    ):
        x, y = a["pooled"][arm][class_], b["cells"][f"{arm}|pooled"][f"{class_}/{share}"]
        tied = x[f"{share}_tied_to"]
        assert x["n"] == y["n"] and (x["n"], tied[name], tied["MIXED"], y[label], y["mixed"]) == want
    assert a["pooled"]["table"]["table_only"]["table_share_tied_to"]["NONE"] == b["cells"]["table|pooled"]["table_only/table_share"]["N"] == 404


def test_the_counts_of_the_amendment_agree_with_the_grades():
    for part, name in (("p1", "p1_a1"), ("arm5", "arm5_a1")):
        cells = json.loads((S.RUN / f"results/results_{name}_additions.json").read_text())["56 new questions"]
        for measure, key in ((S.right, "right"), (S.any_wording, "any_wording"), (S.credited, "credited")):
            for cell, (k, n) in S.pooled(GRADES[part], measure).items():
                x = [cells[f"{cell}|r{r}"] for r in (1, 2, 3)]
                assert (sum(c[key] for c in x), sum(c["answered"] for c in x)) == (k, n), (cell, key)


def test_one_changed_grade_is_found():
    planted = copy.deepcopy(GRADES)
    g = next(g for g in planted["p1"] if S.new(g) and g["arm"] == "rows" and g["answered"] and S.right(g))
    g["class"] = "table_only"
    assert compare(leaves(S.score(planted)), leaves(S.frozen()))


def test_one_changed_grade_of_the_later_arms_is_found():
    planted = copy.deepcopy(GRADES)
    next(g for g in planted["arms67"] if g["answered"] and g["gap"] == "rows")["gap"] = "table"
    assert compare(leaves(S.score(planted)), leaves(S.frozen()))


def records():
    """(file, recorded hash) for every line of a hash record whose file is in this folder. Of a file listed again, the last line counts."""
    for record in ("PLAN-P1.sha256", "arm5/PLAN-ARM5.sha256", "amend1/HASHES.sha256", "arms67/PLAN-ARMS67.sha256", "named_rows/a/RULE.sha256", "named_rows/b/rule.sha256"):
        last = {m[2]: m[1] for m in re.finditer(r"^([0-9a-f]{64})  (.+)$", (S.RUN / record).read_text(), re.M)}
        for listed, recorded in last.items():
            if listed.endswith("arms67-recompute/recompute67.py"):  # it has another folder here
                yield "recompute/recompute67.py", recorded
            else:
                name = listed.removeprefix("[project]/out/p1-scope/")
                p = (S.RUN / name if name != listed else S.RUN / record / ".." / name).resolve()
                if p.is_file() and p.is_relative_to(S.RUN):
                    yield str(p.relative_to(S.RUN)), recorded


def test_files_match_the_hash_records_unless_listed_as_redacted():
    seen = list(records())
    assert len({name for name, _ in seen}) > 40
    for name, recorded in seen:
        released = hashlib.sha256((S.RUN / name).read_bytes()).hexdigest()
        assert (REDACTED[name] == recorded != released) if name in REDACTED else released == recorded, name


def test_each_redacted_copy_says_so():
    assert len(REDACTED) == 22
    assert all("Redacted copy." in (S.RUN / name).read_text()[:3000] for name in REDACTED)


@pytest.mark.parametrize("p", FILES, ids=lambda p: str(p.relative_to(S.RUN)))
def test_no_internal_note_or_private_path_is_left(p):
    text = (gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()).decode()
    text = re.sub(r"section \d+, item \d", "", text, flags=re.IGNORECASE)  # an item of the plan, which is in this folder
    assert not NOTE.search(text)


def test_reference_shares():
    refs = json.loads((S.RUN / "refs_p1.json").read_text())["questions"]
    assert len(refs) == 81
    assert all(abs(100 * r["empty_cells"] / r["rows_covered"] - r["rows_share"]) < 0.01 for r in refs.values())
    assert all(abs(r["rows_share"] - r["table_share"]) >= 5 for r in refs.values())


def test_reference_shares_of_the_later_arms():
    refs = json.loads((S.RUN / "arms67/refs_arms67.json").read_text())["questions"]
    assert len(refs) == 68
    assert all(abs(100 * r["empty_cells"] / r["rows_covered"] - r["rows_share"]) < 0.01 for r in refs.values())
    owed = [q["id"] for q in lines("arms67/questions_arm6.jsonl") if "p1" not in q]
    assert len(owed) == 21 and all(abs(refs[q]["gap"]) > 3 for q in owed)
