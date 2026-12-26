"""One chunk of arm 5: one setting, one repeat, the PUBLISHED schema tool. Uses P1's code by import and changes none of it.

The tool is the one of the paper's earlier Chicago runs: run_prompted_eval.NullCountSchemaClient with the same frozen counts file, and the
released description of the schema tool with its words on cached counts. No note is added to any query result.

    python p5_run.py --repeat 1 --cache DIR --ledger L.jsonl --cap 10 --setting glm [--mock] -- <flags of run_prompted_eval.py>

Exit codes are those of run_prompt_arms.py: 0 ended, 75 spending stop, 76 billing or authentication refusal, 77 model gone.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import fields
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import p1_run as P  # noqa: E402

ARM = "published"
COUNTS = P.HERE / "code/results/chicago_crashes/field_null_rates.json"
COUNTS_KEY = "null_counts_for_sparse_fields"


class MockVendor(P.MockVendor):
    """P1's scripted model, except that it finds the share in the schema and not in the query result."""

    def _report(self, q: dict, seen: list[str]) -> dict:
        out = super()._report(q, seen)
        if out["action"] == "answer" and int(hashlib.sha256((self.key + q["id"]).encode()).hexdigest(), 16) % 100 < 80:
            out["uncertainty_statement"] = f"lane_cnt is null in {100 * json.loads(seen[0])[COUNTS_KEY]['lane_cnt']['null_rate']:.1f}% of records."
        return out


def install(repeat: int, cache: Path) -> None:
    RP, RA = P.RP, P.RA
    d = next(t for t in RP._tools_spec() if t["name"] == "describe_dataset")
    if P.T.PROMISE not in d["description"]:
        raise SystemExit("the description of the schema tool is not the published one")
    base = RP.DATASETS[P.KEY]
    # P1's arm "none" passes every call through. It is used here only because it names the cache folder
    RP.DATASETS[P.KEY] = P.P1Config(**{f.name: getattr(base, f.name) for f in fields(base)}, cache=str(cache), arm="none", shares=str(P.HERE / "shares_p1.json"))

    one = RP.run_one

    def run_one(question, condition, api, model, client, grader):  # noqa: ANN001, ANN202
        return {**one(question, condition, api, model, client, grader), "p1": {"arm": ARM, "repeat": repeat, "notes": []}}

    RP.run_one = run_one
    RP.PROMPT_VERSION += f"+p1.{ARM}.r{repeat}"

    class Meter(RA.Meter):
        def __init__(self, path: Path, cap: float, model: str, tags: dict) -> None:
            super().__init__(path, cap, model, {**tags, "arm": ARM, "cell": f"r{repeat}"})

    RA.Meter, RA.MockVendor = Meter, MockVendor


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, choices=(1, 2, 3), required=True)
    ap.add_argument("--cache", type=Path, required=True)
    for a in ("--ledger", "--cap", "--setting"):
        ap.add_argument(a, required=True)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    rest = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
    install(a.repeat, a.cache)
    sys.argv = [
        "run_prompt_arms.py", "--arm-file", str(P.HERE / "code/prompts/arms/baseline.txt"), "--cell", ARM,
        "--setting", a.setting, "--ledger", a.ledger, "--cap", a.cap, *(["--mock"] if a.mock else []), "--", *rest,
        "--schema-null-counts", str(COUNTS),
    ]  # fmt: skip
    return P.RA.main()


if __name__ == "__main__":
    sys.exit(main())
