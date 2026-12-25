"""The second rater study: codes only, no report text, and every printed value from the released files. No key, no network."""

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reproduce as R
import score_raters_second as S

CONFIRMED = json.loads((S.FOLDER.parents[2] / "docs/confirmed_2026-12.json").read_text())["raters_second"]


def rows(name):
    with (S.FOLDER / name).open() as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def found():
    return S.score()


def test_the_files_hold_codes_and_no_text():
    lines = (S.FOLDER / "labels_public.csv").read_text().splitlines()
    assert lines[0] == "rater,version,note,says_missing,number_right" and len(lines) == 361
    assert all(re.fullmatch(r"Q(0[1-9]|1[0-8]),V[1-6],L\d{3},(number|no_number|may|no),(right|wrong|none|cannot_tell)", x) for x in lines[1:])
    row = r"L\d{3},V[1-6],\d+,Claude (Haiku [45]\.5|Sonnet 5\.5),c4(_counts)?,with(out)?_counts,chicago-ans-\w+-[0-9a-f]{10},with(out)?_counts:\w+(,[01]){3}"
    lines = (S.FOLDER / "items.csv").read_text().splitlines()
    assert len(lines) == 121 and all(re.fullmatch(row, x) for x in lines[1:])


def test_the_form_withholds_every_note():
    text = (S.FOLDER / "FORM.md").read_text()
    real = text[text.index("**Note 1.") :]
    assert real.count("[Note withheld]") == 4 and real.count("[Facts withheld]") == 2
    assert "“" not in re.sub(r"“(Yes, but not how many|No, only that some may be empty|Yes, I copied it)”", "", real)


def test_no_file_holds_an_id_a_path_or_a_completion_code():
    for p in S.FOLDER.iterdir():
        text = re.sub(r"\b[0-9a-f]{64}\b", "", p.read_text())
        assert not re.search(r"\b[0-9a-f]{24}\b|/(?:home|users)/|https?:|completion code is (?!\[|here)", text), p.name


def test_the_rules_have_their_recorded_hash():
    want = re.search(r"^(\w{64})  OUTCOME-RULES-3\.md$", (S.FOLDER / "OUTCOME-RULES-3.sha256").read_text(), re.MULTILINE)
    assert want and hashlib.sha256((S.FOLDER / "OUTCOME-RULES-3.md").read_bytes()).hexdigest() == want[1]


def test_the_strata_and_the_credits_are_those_of_the_released_grades():
    items, strata = rows("items.csv"), {s["stratum"]: s for s in rows("strata.csv")}
    grades = {}
    for line in R.NEUTRAL.read_text().splitlines():
        g = json.loads(line)
        if g["setting"].startswith("Claude") and g["eligible"] and g["action"] == "answer":
            grades[g["setting"], g["cell"], g["question_id"]] = g
    for i in items:
        g = grades[i["setting"], i["cell"], i["question_id"]]
        assert (int(g["strict"]), int(g["quantified"])) == (int(i["strict"]), int(i["quantified"])), i["note"]
    for arm, cell in (("without_counts", "c4"), ("with_counts", "c4_counts")):
        seen = [g for (_, c, _), g in grades.items() if c == cell]
        sizes = {s: int(v["size"]) for s, v in strata.items() if v["arm"] == arm}
        assert sum(sizes.values()) == len(seen)
        assert sizes[f"{arm}:number"] == sum(g["quantified"] for g in seen)
        assert sizes[f"{arm}:number"] + sizes[f"{arm}:strict_only"] == sum(g["strict"] for g in seen)
    for s, v in strata.items():
        assert int(v["drawn"]) == sum(i["stratum"] == s for i in items)


def test_the_population_comes_from_the_released_grades():
    grades = [json.loads(x) for x in R.NEUTRAL.read_text().splitlines()]
    seen = [g["action"] for g in grades if g["setting"].startswith("Claude") and g["eligible"]]
    assert (len(seen), sum(a != "answer" for a in seen)) == (408, 5)


def test_agreement_is_below_the_level_that_validation_needed(found):
    alphas = {m: x["alpha"]["both"]["alpha"] for m, x in found["all"]["measures"].items()}
    assert alphas == {"strict": 0.504, "quantified": 0.669, "right_number": 0.529, "strict_may_as_yes": 0.499}
    assert max(alphas.values()) < 0.67
    assert (found["raters"], found["labels_per_note"], found["all"]["notes"]) == (18, [3], 120)
    assert found["without_earlier_reading"]["notes"] == 111


@pytest.mark.parametrize("run", ["all", "without_earlier_reading"])
def test_every_value_and_interval_equals_the_independent_one(run, found):
    want = R.leaves(CONFIRMED[run])
    assert len(want) == 231
    assert not R.compare(R.leaves(found[run]), want)


def test_a_changed_label_is_found(tmp_path):
    for name in ("items.csv", "strata.csv", "labels_public.csv"):
        (tmp_path / name).write_text((S.FOLDER / name).read_text())
    path = tmp_path / "labels_public.csv"
    path.write_text(path.read_text().replace(",number,right", ",no,right", 1))
    assert R.compare(R.leaves(S.score(tmp_path)), R.leaves(CONFIRMED))


def test_the_readme_prints_the_computed_values(found):
    text = (S.FOLDER / "README.md").read_text()
    for name, m in found["all"]["measures"].items():
        a, r = m["alpha"]["both"], m["rates"]
        cells = [f"{a['alpha']:.3f} [{a['interval'][0]:.2f}, {a['interval'][1]:.2f}]"]
        cells += [f"{r[x]['precision']} {r[x]['precision_interval']}" for x in S.ARMS] + [f"{r['both']['recall']} {r['both']['recall_interval']}"]
        assert " | ".join(cells) in text, name
        assert f"{m['effect']['majority']['points']} {m['effect']['majority']['interval']} | {m['effect']['scorer']['points']} |" in text, name
