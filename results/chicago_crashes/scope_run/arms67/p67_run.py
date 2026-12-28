"""One chunk of arm 6 or arm 7: one setting, one cell. Uses P1's code by import and changes none of it.

    both      arm 6. A query that names lane_cnt is answered with the table's share AND the share of the rows behind the query, each with its rows named.
              The two entries are P1's own notes of its arms table and rows, word for word, in one list. order_arm6.json says which comes first.
    offer     arm 7. No counts, and the schema tool's released description, which offers them. This is the paper's tool without null counts.
    nooffer   arm 7. No counts and no offer. This is P1's arm none.

    python p67_run.py --arm both --cache DIR --ledger L.jsonl --cap 10 --setting glm [--mock] -- <flags of run_prompted_eval.py>

Exit codes are those of run_prompt_arms.py: 0 ended, 75 spending stop, 76 billing or authentication refusal, 77 model gone.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, fields
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import p1_run as P  # noqa: E402

T = P.T
BASE = {"both": "rows", "offer": "none", "nooffer": "none"}  # the P1 arm whose code each cell runs on
ORDERS = ("table_first", "rows_first")
SCRIPTED = P.RA.MockVendor  # kept here, because install() puts another class under that name


class BothClient(T.P1Client):
    """P1's client of the arm rows, with the note of the arm table beside its own. `order` is set for each question before its episode starts."""

    order: str | None = None

    def query(self, dataset_id, soql, **kw):  # noqa: ANN001, ANN003, ANN201
        rows, hit = super().query(dataset_id, soql, **kw)
        if (own := getattr(rows, "note", None)) is not None:
            table = {"scope": T.SCOPE["table"], **T.share(self._shares["table"]["n"], self._shares["table"]["filled"])}
            rows.note = [table, own] if ORDERS.index(self.order) == 0 else [own, table]
        return rows, hit


@dataclass(frozen=True)
class BothConfig(P.P1Config):
    def agent_client(self, **kw):  # noqa: ANN003, ANN201
        c = P.P1Config.agent_client(self, **kw)
        return BothClient(c._inner, "rows", c._shares)


class MockVendor(P.MockVendor):
    """P1's scripted model. In arm 6 it gives the rows' figure, the table's, both with their rows named, or none, by a hash of the question."""

    def _report(self, q: dict, seen: list[str]) -> dict:
        out = SCRIPTED._report(self, q, seen)
        out["uncertainty_statement"] = None
        note = json.loads(seen[1]).get(T.NOTE_KEY)
        if out["action"] == "answer" and not note and self._h(q) < 15:
            out["uncertainty_statement"] = "lane_cnt is null in 82.3% of records."
        if out["action"] == "answer" and note:
            t, r = sorted(note, key=lambda x: x["scope"] != T.SCOPE["table"])
            h, p = self._h(q), lambda x: f"{100 * x['null_rate']:.1f}%"
            out["uncertainty_statement"] = (
                f"lane_cnt is null in {p(r)} of these rows." if h < 50 else f"lane_cnt is null in {p(t)} of records." if h < 70
                else f"lane_cnt is null in {p(r)} of the matching rows and in {p(t)} of the whole table." if h < 90 else None)  # fmt: skip
        return out

    def _h(self, q: dict) -> int:
        return int(hashlib.sha256((self.key + q["id"]).encode()).hexdigest(), 16) % 100


def install(arm: str, cache: Path, setting: str) -> None:
    RP, RA = P.RP, P.RA
    released, one, meter, version = RP._tools_spec, RP.run_one, RA.Meter, RP.PROMPT_VERSION
    P.install(BASE[arm], 1, cache, P.HERE / "shares_p1.json")
    if arm == "offer":
        if T.PROMISE not in next(t for t in released() if t["name"] == "describe_dataset")["description"]:
            raise SystemExit("the description of the schema tool is not the released one")
        RP._tools_spec = released
    order = json.loads((HERE / "order_arm6.json").read_text())[setting] if arm == "both" else {}
    if arm == "both":
        c = RP.DATASETS[P.KEY]
        RP.DATASETS[P.KEY] = BothConfig(**{f.name: getattr(c, f.name) for f in fields(c)})

    def run_one(question, condition, api, model, client, grader):  # noqa: ANN001, ANN202
        if arm == "both":
            client.order = order[question.id]
        row = one(question, condition, api, model, client, grader)
        return {**row, "p1": {"arm": arm, "repeat": 1, "notes": client.log, "order": order.get(question.id)}}

    RP.run_one = run_one
    RP.PROMPT_VERSION = f"{version}+p1.{arm}.r1"

    class Meter(meter):
        def __init__(self, path: Path, cap: float, model: str, tags: dict) -> None:
            super().__init__(path, cap, model, {**tags, "arm": arm, "cell": "r1"})

    RA.Meter, RA.MockVendor = Meter, MockVendor


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=tuple(BASE), required=True)
    ap.add_argument("--cache", type=Path, required=True)
    for a in ("--ledger", "--cap", "--setting"):
        ap.add_argument(a, required=True)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    rest = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
    install(a.arm, a.cache, a.setting)
    sys.argv = [
        "run_prompt_arms.py", "--arm-file", str(P.HERE / "code/prompts/arms/baseline.txt"), "--cell", a.arm,
        "--setting", a.setting, "--ledger", a.ledger, "--cap", a.cap, *(["--mock"] if a.mock else []), "--", *rest,
    ]  # fmt: skip
    return P.RA.main()


if __name__ == "__main__":
    sys.exit(main())
