"""A cache entry is replaced whole or not at all. No network."""

import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import socrata  # noqa: E402

SOQL = "select count(*) as result"


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A client with one cached entry, and a portal that now serves a newer answer."""
    answers = iter([b'[{"result": "1"}]', b'[{"result": "2"}]'])
    monkeypatch.setattr(socrata.urllib.request, "urlopen", lambda req, timeout: io.BytesIO(next(answers)))
    c = socrata.SocrataClient(cache_dir=tmp_path, min_interval_s=0.0)
    assert c.query("6yyb-pb25", SOQL) == ([{"result": "1"}], False)
    return c


def _break_writes(monkeypatch):
    """Every text write stops half way, as on a full disk or a killed process."""

    def half(self, data, *args, **kwargs):
        with open(self, "w") as f:
            f.write(data[: len(data) // 2])
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(Path, "write_text", half)


def _break_replace(monkeypatch):
    def refuse(src, dst):
        raise OSError(5, "Input/output error")

    monkeypatch.setattr(socrata.os, "replace", refuse)


@pytest.mark.parametrize("fault", [_break_writes, _break_replace])
def test_failed_write_leaves_the_old_entry(client, tmp_path, fault):
    (entry,) = tmp_path.iterdir()
    before = entry.read_bytes()
    with pytest.MonkeyPatch.context() as mp:
        fault(mp)
        with pytest.raises(OSError):
            client.query("6yyb-pb25", SOQL, force_refresh=True)
    assert entry.read_bytes() == before
    assert list(tmp_path.iterdir()) == [entry]  # no temporary file is left behind
    assert client.query("6yyb-pb25", SOQL) == ([{"result": "1"}], True)


def test_good_write_replaces_the_entry(client, tmp_path):
    assert client.query("6yyb-pb25", SOQL, force_refresh=True) == ([{"result": "2"}], False)
    (entry,) = tmp_path.iterdir()
    assert json.loads(entry.read_text())["body"] == [{"result": "2"}]
    assert client.query("6yyb-pb25", SOQL) == ([{"result": "2"}], True)
