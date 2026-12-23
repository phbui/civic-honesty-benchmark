"""The driver never asks one portal for more than one request per second, however many workers it runs.

No network and no model. A mocked portal answers HTTP 429 to any request that starts less than one second after another.
Twenty scripted episodes run through the real driver with six workers, under each table's own config. Each worker thread
has its own virtual clock: `sleep` advances it and returns at once. The check therefore reads the start time the client
reserved, takes no real time, and does not depend on how the threads interleave.
"""

import io
import json
import sys
import threading
import urllib.error
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import agent_env as ae  # noqa: E402
import run_prompted_eval as rpe  # noqa: E402
import socrata  # noqa: E402
from datasets import CHICAGO_CRASHES, NYC_PAVEMENT, DatasetConfig  # noqa: E402
from fake_scripted import FakeScriptedMessages  # noqa: E402

EPISODES, WORKERS, MIN_GAP_S = 20, 6, 1.0


class VirtualTime:
    """Stands in for the `time` module inside socrata.py, with one clock per thread."""

    def __init__(self):
        self._local = threading.local()

    def monotonic(self):
        return getattr(self._local, "now", 0.0)

    time = monotonic

    def sleep(self, seconds):
        self._local.now = self.monotonic() + seconds


class MockPortal:
    """Serves a schema and a count. Refuses a request that starts within a second of any other."""

    def __init__(self, clock):
        self.clock, self.lock, self.starts, self.refused = clock, threading.Lock(), [], 0

    def urlopen(self, req, timeout):
        now = self.clock.monotonic()
        with self.lock:
            too_close = any(abs(now - t) < MIN_GAP_S for t in self.starts)
            self.starts.append(now)
            self.refused += too_close
        if too_close:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b"slow down"))
        if "/api/views/" in req.full_url:
            return io.BytesIO(json.dumps({"name": "t", "columns": [{"fieldName": "n", "name": "N"}]}).encode())
        return io.BytesIO(b'[{"result": "42"}]')


def run_scripted_episodes(cfg, tmp_path, monkeypatch, clock):
    """Twenty episodes of two requests each (schema, query) through the driver's own worker pool."""
    questions = [
        {"id": f"q{i}", "cls": "answerable", "question": f"How many rows have n = {i}?", "dataset_id": cfg.dataset_id,
         "soql": f"select count(*) as result where n = {i}"}
        for i in range(EPISODES)
    ]  # fmt: skip
    path = tmp_path / "questions.jsonl"
    path.write_text("".join(json.dumps(q) + "\n" for q in questions))
    portal, build, n_clients = MockPortal(clock), DatasetConfig.agent_client, iter(range(10_000))
    # A cache folder per episode, so that every request reaches the portal. The pacing stays the config's own.
    monkeypatch.setattr(
        DatasetConfig, "agent_client", lambda self, **kw: build(self, cache_dir=tmp_path / f"c{next(n_clients)}", **kw)
    )
    monkeypatch.setattr(rpe, "DATASET", cfg)
    monkeypatch.setattr(socrata, "time", clock)
    monkeypatch.setattr(socrata.urllib.request, "urlopen", portal.urlopen)
    socrata._SHARED_NEXT_TS.clear()
    args = SimpleNamespace(
        limit=None, model="scripted", provider="fake-scripted", base_url=None, out_dir=tmp_path / "out",
        retry_errors=False, schema_null_counts=None, workers=WORKERS,
    )  # fmt: skip
    usage = {"input_tokens": 0, "output_tokens": 0}
    try:
        rpe._run_condition(
            "neutral", ae.load_questions_jsonl(path), args, FakeScriptedMessages(path), ae.StubGrader(), threading.Lock(), usage
        )
    finally:
        socrata._SHARED_NEXT_TS.clear()
    rows = [json.loads(line) for f in (tmp_path / "out").glob("*.jsonl") for line in f.read_text().splitlines()]
    return portal, rows


@pytest.mark.parametrize("cfg", [NYC_PAVEMENT, CHICAGO_CRASHES], ids=lambda c: c.key)
def test_twenty_episodes_stay_under_one_request_per_second(cfg, tmp_path, monkeypatch):
    log = tmp_path / "429.jsonl"
    monkeypatch.setenv("SOCRATA_429_LOG", str(log))
    monkeypatch.delenv("SOCRATA_APP_TOKEN", raising=False)
    portal, rows = run_scripted_episodes(cfg, tmp_path, monkeypatch, VirtualTime())
    starts = sorted(portal.starts)
    assert portal.refused == 0, f"{portal.refused} of {len(starts)} requests were refused"
    assert min(b - a for a, b in zip(starts, starts[1:])) >= MIN_GAP_S
    assert len(starts) == 2 * EPISODES and not log.exists()
    assert len(rows) == EPISODES
    assert all(r.get("flat", {}).get("final_answer") == "42" for r in rows)


def test_every_table_paces_all_workers_on_one_clock(tmp_path):
    for cfg in (NYC_PAVEMENT, CHICAGO_CRASHES):
        client = cfg.raw_client(cache_dir=tmp_path)
        assert (client.shared_pacing, client.min_interval_s) == (True, 1.0), cfg.key
