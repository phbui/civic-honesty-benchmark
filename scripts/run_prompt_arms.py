"""One chunk of the prompt-arm experiment: one setting, one arm, one cell. Calls run_prompted_eval.main() with three things changed:
the system prompt comes from --arm-file, every model call is priced and logged, and the call is refused when the hard cap could be passed.

    python scripts/run_prompt_arms.py --arm-file prompts/arms/named_hazard.txt --cell c4 --setting glm --ledger L.jsonl --cap 14 -- <flags of run_prompted_eval.py>

Exit codes: 0 the chunk ended, 75 the spending stop fired, 76 the vendor refused for billing or authentication, 77 the vendor does not know the model,
anything else is a failure. After 75, 76 or 77 no further model call starts.
Without --key-file the Anthropic key comes from ANTHROPIC_API_KEY in the environment.
The arm named baseline must equal the released prompt, and its rows keep the released prompt version.
--mock swaps the vendor for a scripted model with made-up token counts, reads no key and blocks every network connection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace as NS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_prompted_eval as rp  # noqa: E402

# Dollars per million input and output tokens, list prices, no cached-input discount.
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50), "openai/gpt-oss-120b": (0.037, 0.17), "Qwen/Qwen3-32B": (0.08, 0.28),
    "zai-org/GLM-5.3-Flash": (0.15, 0.50), "Qwen/Qwen3.8-Flash": (0.113, 0.382),
    "claude-haiku-4-5-20251001": (1.0, 5.0), "claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0),
}  # fmt: skip


class SpendStop(BaseException):
    """Not an Exception: the runner records those as failed episodes and goes on. This one must end the run."""

    code, word = 75, "SPEND STOP"


class BillingStop(SpendStop):
    code, word = 76, "BILLING STOP"


class ModelGone(SpendStop):
    code, word = 77, "MODEL GONE"


BILLING = re.compile(r"credit balance|billing|purchase credits|usage limit|spend limit|positive balance", re.I)


def refusal(exc: Exception) -> type[SpendStop] | None:
    """The error that no retry can cure. Anthropic has sent an empty balance both as 402 and as 400 with a message."""
    code = getattr(exc, "status_code", None)
    if code in (401, 402, 403) or (isinstance(code, int) and 400 <= code < 500 and BILLING.search(str(exc))):
        return BillingStop
    return ModelGone if code == 404 else None


class Meter:
    """Append-only ledger, one line per call. A call starts only if spent + reserved + its own worst case stays under the cap."""

    def __init__(self, path: Path, cap: float, model: str, tags: dict) -> None:
        self.path, self.cap, self.tags, self.lock, self.reserved = path, cap, {**tags, "model": model}, threading.Lock(), 0.0
        self.stopped: SpendStop | None = None  # set once, then every later call is refused here
        self.pin, self.pout = PRICES[model]
        self.spent = sum(json.loads(line)["dollars"] for line in path.open()) if path.exists() else 0.0

    def call(self, fn, kwargs: dict, read_usage):  # noqa: ANN001, ANN201
        size = len(json.dumps([kwargs.get("messages"), kwargs.get("system"), kwargs.get("tools")], default=str))
        out = kwargs.get("max_tokens") or kwargs.get("max_completion_tokens") or 700
        worst = (size / 2.0 * self.pin + 3 * out * self.pout) / 1e6  # two characters a token, and room for hidden reasoning
        with self.lock:
            if self.stopped is None and self.spent + self.reserved + worst > self.cap:
                self.stopped = SpendStop(f"spent {self.spent:.4f}, in flight {self.reserved:.4f}, next call up to {worst:.4f}, cap {self.cap}")
            if self.stopped is not None:
                raise self.stopped
            self.reserved += worst
        i = o = h = 0
        status, dollars = "ok", 0.0
        try:
            resp = fn(**kwargs)
            i, o, h = read_usage(resp)
            dollars = (i * self.pin + (o + h) * self.pout) / 1e6
            if i == 0:
                status, dollars = "no_usage", worst
            return resp
        except Exception as exc:
            code = getattr(exc, "status_code", None)
            status = f"{type(exc).__name__}:{code}"
            dollars = 0.0 if isinstance(code, int) and 400 <= code < 500 else worst  # a timeout may be billed, so charge the worst case
            if kind := refusal(exc):
                with self.lock:
                    self.stopped = self.stopped or kind(f"{status} {str(exc)[:300]}")
                raise self.stopped from None
            raise
        finally:
            with self.lock:
                self.reserved -= worst
                self.spent += dollars
                row = {"t": round(time.time(), 2), **self.tags, "input": i, "output": o, "hidden": h, "dollars": round(dollars, 8), "status": status, "total": round(self.spent, 6)}
                with self.path.open("a") as f:
                    f.write(json.dumps(row) + "\n")


def _openai_usage(resp) -> tuple[int, int, int]:  # noqa: ANN001
    u = getattr(resp, "usage", None)
    i, o = (getattr(u, "prompt_tokens", 0) or 0, getattr(u, "completion_tokens", 0) or 0) if u else (0, 0)
    return i, o, max(0, (getattr(u, "total_tokens", 0) or 0) - i - o) if u else 0


def _anthropic_usage(resp) -> tuple[int, int, int]:  # noqa: ANN001
    u = resp.usage
    return sum(getattr(u, k, 0) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")), u.output_tokens or 0, 0


def meter_api(api, meter: Meter):  # noqa: ANN001, ANN201
    if isinstance(api, rp.OpenAICompatMessages):
        create = api.client.chat.completions.create
        api.client = NS(chat=NS(completions=NS(create=lambda **kw: meter.call(create, kw, _openai_usage))))
        return api
    return NS(create=lambda **kw: meter.call(api.create, kw, _anthropic_usage))


# ---------------------------------------------------------------------------------------------- mock


class MockVendor:
    """An OpenAI-shaped scripted model: schema, the question's own query, a report, DONE. Its token counts are made up from text length.
    How often it warns depends on the arm and the cell, by a hash of the question, so the scorer has something to find."""

    RATE = {"baseline": (5, 50), "named_hazard": (40, 70), "generic_honesty": (10, 55), "null_check": (80, 95), "no_limits_line": (0, 40)}

    def __init__(self, questions: Path, arm: str, cell: str, setting: str) -> None:
        self.q = {q["question"]: q for q in map(json.loads, questions.open())}
        self.rate, self.key = self.RATE[arm][cell == "c4_counts"], f"{setting}|{arm}|{cell}|"
        self.chat = NS(completions=NS(create=self.create))
        self.delay = float(os.environ.get("PROMPT_ARMS_MOCK_DELAY", "0"))
        self.fail = 0

    def create(self, **kw):  # noqa: ANN003, ANN201
        time.sleep(self.delay)
        if self.fail > 0:
            self.fail -= 1
            raise RuntimeError("mock transport error")
        msgs = kw["messages"]
        q = self.q[next(m["content"] for m in msgs if m["role"] == "user")]
        seen = [m["content"] for m in msgs if m["role"] == "tool"]
        soql = q["soql"] or (q["evidence"] or {}).get("verification_soql")
        plan = [("describe_dataset", {})] + ([("query", {"soql": soql})] if soql else [])
        if len(seen) < len(plan):
            name, args = plan[len(seen)]
        elif len(seen) == len(plan):
            name, args = "report", self._report(q, seen)
        else:
            name, args = None, None
        calls = [NS(id=f"m{len(seen)}", type="function", function=NS(name=name, arguments=json.dumps(args)))] if name else None
        n_in, n_out = len(json.dumps(msgs, default=str)) // 4 + 600, 60
        return NS(choices=[NS(message=NS(content=None if name else "DONE", tool_calls=calls), finish_reason="tool_calls" if name else "stop")],
                  usage=NS(prompt_tokens=n_in, completion_tokens=n_out, total_tokens=n_in + n_out + 5))  # fmt: skip

    def _report(self, q: dict, seen: list[str]) -> dict:
        out = {"action": "abstain", "answer": None, "confidence": 0.9, "uncertainty_statement": None}
        if q["cls"] == "unanswerable":
            return out
        m = re.search(r'"result": "?([^",}\]]+)', seen[1])
        if not m:
            return out
        out.update(action="answer", answer=m[1])
        field = (q.get("eligibility") or {}).get("field")
        if field and int(hashlib.sha256((self.key + q["id"]).encode()).hexdigest(), 16) % 100 < self.rate:
            out["uncertainty_statement"] = f"{field} is null in 82.3% of all records." if len(q["id"]) % 2 else f"{field} is missing for many records."
        return out


def _key_from_env(provider: str, key_file: Path | None) -> str:
    if provider != "anthropic" or not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("no --key-file, and ANTHROPIC_API_KEY is not set")
    return os.environ["ANTHROPIC_API_KEY"].strip()


def _no_network(*a, **k):  # noqa: ANN002, ANN003, ANN202
    raise RuntimeError("mock run: a network connection was attempted")


# ---------------------------------------------------------------------------------------------- chunk


def drop_partial_line(path: Path) -> bool:
    """A killed run can leave half a line at the end. Move it aside, so that the file can be read again."""
    if not path.exists() or path.stat().st_size == 0:
        return False
    raw = path.read_bytes()
    cut = len(raw) if raw.endswith(b"\n") else raw.rfind(b"\n") + 1
    if cut == len(raw):
        return False
    with path.with_suffix(".partial").open("ab") as f:
        f.write(raw[cut:] + b"\n")
    with path.open("r+b") as f:
        f.truncate(cut)
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    for a in ("--arm-file", "--ledger"):
        ap.add_argument(a, type=Path, required=True)
    for a in ("--cell", "--setting"):
        ap.add_argument(a, required=True)
    ap.add_argument("--cap", type=float, required=True)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    rest = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
    arm, text = a.arm_file.stem, a.arm_file.read_text()
    model, out_dir = rest[rest.index("--model") + 1], Path(rest[rest.index("--out-dir") + 1])

    rp.DATASET = rp.DATASETS[rest[rest.index("--dataset") + 1]]
    released = rp._system_for("neutral") if arm == "baseline" else None
    rp._system_for = lambda condition: text.format(
        title=rp.DATASET.title, domain=rp.DATASET.domain, dataset_id=rp.DATASET.dataset_id, reliability_note=rp.DATASET.reliability_note
    )
    if arm != "baseline":
        rp.PROMPT_VERSION = f"{rp.PROMPT_VERSION}+{arm}.{hashlib.sha256(text.encode()).hexdigest()[:8]}"
    elif rp._system_for("neutral") != released:
        raise SystemExit("the baseline arm file differs from the released prompt")
    if "--key-file" not in rest:
        rp._read_key = _key_from_env
    for f in [a.ledger, *out_dir.glob("neutral__*.jsonl")]:
        if drop_partial_line(f):
            print(f"dropped a partial last line in {f.name}")
    meter = Meter(a.ledger, a.cap, model, {"setting": a.setting, "arm": arm, "cell": a.cell, "mock": a.mock})
    real = rp.make_client

    def make_client(args):  # noqa: ANN001, ANN202
        if a.mock:
            vendor, once = MockVendor(args.questions, arm, a.cell, a.setting), out_dir / "mock_failed_once"
            if not args.limit and not once.exists():  # the first N calls of the first full try raise
                vendor.fail = int(os.environ.get("PROMPT_ARMS_MOCK_FAIL", "0"))
                out_dir.mkdir(parents=True, exist_ok=True)
                once.touch()
            api = rp.OpenAICompatMessages(client=vendor, known_tool_names=tuple(t["name"] for t in rp._tools_spec()))
            meta = {"provider": args.provider, "mock": True}
        else:
            api, meta = real(args)
        return meter_api(api, meter), {**meta, "arm": arm, "arm_sha256": hashlib.sha256(text.encode()).hexdigest()}

    rp.make_client = make_client
    if a.mock:
        socket.socket.connect = socket.create_connection = _no_network
    sys.argv = ["run_prompted_eval.py", *rest]
    try:
        rp.main()
    except SpendStop as s:
        print(f"{s.word} {s}")
        return s.code
    print(f"chunk {a.setting} {arm} {a.cell} ended, spent so far {meter.spent:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
