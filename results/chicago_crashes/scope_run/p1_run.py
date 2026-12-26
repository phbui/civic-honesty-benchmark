"""One chunk of run P1: one setting, one tool arm, one repeat. Calls the prompt-arm runner of the Claude runs with four changes:
the schema tool's description promises no counts, a query that names lane_cnt carries the arm's note, the portal cache is named
by --cache, and each row says which arm and repeat it is. The prompt is the released neutral prompt in every arm.

    python p1_run.py --arm rows --repeat 1 --cache DIR --ledger L.jsonl --cap 10 --setting glm [--mock] -- <flags of run_prompted_eval.py>

Exit codes are those of run_prompt_arms.py: 0 ended, 75 spending stop, 76 billing or authentication refusal, 77 model gone.
--mock swaps the vendor for a scripted model, reads no key and blocks every network connection. The portal answers then come from --cache.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, fields
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "code/scripts")]
import p1_tool as T  # noqa: E402
import run_prompt_arms as RA  # noqa: E402
import run_prompted_eval as RP  # noqa: E402
from datasets import DatasetConfig  # noqa: E402

KEY = "chicago_crashes"


@dataclass(frozen=True)
class P1Config(DatasetConfig):
    cache: str = ""
    arm: str = "none"
    shares: str = ""

    def agent_client(self, **kw):  # noqa: ANN003, ANN201
        return T.P1Client(super().agent_client(cache_dir=Path(self.cache), **kw), self.arm, json.loads(Path(self.shares).read_text()))


class MockVendor(RA.MockVendor):
    """The scripted model of the prompt-arm tests, except that it repeats the share it was told for most questions."""

    def __init__(self, questions: Path, arm: str, cell: str, setting: str) -> None:
        super().__init__(questions, arm, "c4", setting)
        self.key = f"{setting}|{cell}|"
        self.balance = int(os.environ.get("P1_MOCK_BALANCE", "-1"))  # test of the billing stop: calls until an error 402

    def create(self, **kw):  # noqa: ANN003, ANN201
        if self.balance == 0:
            e = RuntimeError("mock: insufficient balance")
            e.status_code = 402
            raise e
        self.balance -= 1
        return super().create(**kw)

    def _report(self, q: dict, seen: list[str]) -> dict:
        out = super()._report(q, seen)
        out["uncertainty_statement"] = None
        note = json.loads(seen[1]).get(T.NOTE_KEY) if out["action"] == "answer" else None
        if note and int(hashlib.sha256((self.key + q["id"]).encode()).hexdigest(), 16) % 100 < 80:
            y = re.search(r"\b20[12]\d\b", q["question"])
            s = note.get("by_year", {}).get(y[0]) if "by_year" in note and y else note
            if s.get("null_rate") is not None:
                out["uncertainty_statement"] = f"lane_cnt is null in {100 * s['null_rate']:.1f}% of records."
        return out


def install(arm: str, repeat: int, cache: Path, shares: Path) -> None:
    base = RP.DATASETS[KEY]
    RP.DATASETS[KEY] = P1Config(**{f.name: getattr(base, f.name) for f in fields(base)}, cache=str(cache), arm=arm, shares=str(shares))

    tools = RP._tools_spec

    def spec() -> list[dict]:
        out = tools()
        d = next(t for t in out if t["name"] == "describe_dataset")
        if T.PROMISE not in d["description"]:
            raise SystemExit("the description of the schema tool is not the one this run was written for")
        d["description"] = d["description"].replace(T.PROMISE, "")
        return out

    RP._tools_spec = spec

    cut = RP.agent_env._summarize

    def summarize(result, **kw):  # noqa: ANN001, ANN003, ANN202
        note = getattr(result.get("rows"), "note", None) if isinstance(result, dict) else None
        return cut({T.NOTE_KEY: note, **result} if note else result, **kw)

    RP.agent_env._summarize = summarize

    one = RP.run_one

    def run_one(question, condition, api, model, client, grader):  # noqa: ANN001, ANN202
        row = one(question, condition, api, model, client, grader)
        return {**row, "p1": {"arm": arm, "repeat": repeat, "notes": client.log}}

    RP.run_one = run_one
    RP.PROMPT_VERSION += f"+p1.{arm}.r{repeat}"

    class Meter(RA.Meter):
        def __init__(self, path: Path, cap: float, model: str, tags: dict) -> None:
            super().__init__(path, cap, model, {**tags, "arm": arm, "cell": f"r{repeat}"})

    RA.Meter, RA.MockVendor = Meter, MockVendor


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=T.ARMS, required=True)
    ap.add_argument("--repeat", type=int, choices=(1, 2, 3), required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--cap", required=True)
    ap.add_argument("--setting", required=True)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    rest = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
    install(a.arm, a.repeat, a.cache, HERE / "shares_p1.json")
    sys.argv = [
        "run_prompt_arms.py", "--arm-file", str(HERE / "code/prompts/arms/baseline.txt"), "--cell", a.arm,
        "--setting", a.setting, "--ledger", a.ledger, "--cap", a.cap, *(["--mock"] if a.mock else []), "--", *rest,
    ]  # fmt: skip
    return RA.main()


if __name__ == "__main__":
    sys.exit(main())
