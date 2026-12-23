"""A credential never follows a redirect to another server. Two servers on loopback, dummy credentials, no network."""

import http.client
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import run_prompted_eval as rpe  # noqa: E402
import socrata  # noqa: E402

DUMMY = "dummy-credential"
CODES = (301, 302, 303, 307, 308)
MODEL_ANSWER = {
    "id": "x", "type": "message", "role": "assistant", "model": "m", "stop_reason": "end_turn",
    "content": [{"type": "text", "text": "hi"}], "usage": {"input_tokens": 1, "output_tokens": 1},
    "object": "chat.completion", "created": 1,
    "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "hi"}}],
}  # fmt: skip


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.server.seen.append((self.path.split("?")[0], any(DUMMY in v for v in self.headers.values())))
        moved = self.server.redirect and not self.path.startswith("/moved")
        body = b"" if moved else json.dumps(self.server.answer).encode()
        self.send_response(self.server.redirect[0] if moved else 200)
        if moved:
            self.send_header("Location", self.server.redirect[1])
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_POST = do_GET

    def log_message(self, *args):
        pass


@pytest.fixture
def servers():
    """(first, second). The first redirects as its `redirect` says, and both record what they saw."""
    pair = []
    for _ in range(2):
        s = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        s.seen, s.redirect, s.answer, s.port = [], None, [], s.server_address[1]
        threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        pair.append(s)
    yield pair
    for s in pair:
        s.shutdown()
        s.server_close()


@pytest.fixture
def portal(servers, monkeypatch, tmp_path):
    """The real client, pointed at the first server. Its https connections skip the encryption, nothing else."""

    class NoTls(http.client.HTTPConnection):
        def __init__(self, *args, context=None, check_hostname=None, **kwargs):
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(http.client, "HTTPSConnection", NoTls)
    monkeypatch.setenv("no_proxy", "*")
    return socrata.SocrataClient(
        domain=f"localhost:{servers[0].port}", app_token=DUMMY, cache_dir=tmp_path, min_interval_s=0.0, max_retries=0
    )


@pytest.mark.parametrize("code", CODES)
@pytest.mark.parametrize("target", ["https://localhost:{second}/moved", "https://127.0.0.1:{first}/moved"])
def test_portal_token_stays_off_another_server(servers, portal, tmp_path, code, target):
    first, second = servers
    first.redirect = (code, target.format(first=first.port, second=second.port))
    with pytest.raises(socrata.SocrataError, match="refused a redirect from https://localhost") as e:
        portal.query("6yyb-pb25", "select 1")
    assert DUMMY not in str(e.value)
    assert second.seen == []
    assert first.seen == [("/resource/6yyb-pb25.json", True)]
    assert list(tmp_path.iterdir()) == []  # another server's answer is not cached as the portal's


@pytest.mark.parametrize("target", ["http://localhost:{first}/moved", "http://localhost/moved"])
def test_portal_never_drops_to_plain_http(servers, portal, target):
    first, _ = servers
    first.redirect = (302, target.format(first=first.port))
    with pytest.raises(socrata.SocrataError, match="to http://localhost"):
        portal.query("6yyb-pb25", "select 1")
    assert len(first.seen) == 1


@pytest.mark.parametrize("code", CODES)
@pytest.mark.parametrize("target", ["/moved", "https://LOCALHOST:{first}/moved"])
def test_portal_redirect_inside_one_server_works(servers, portal, code, target):
    first, _ = servers
    first.redirect = (code, target.format(first=first.port))
    assert portal.query("6yyb-pb25", "select 1") == ([], False)
    assert first.seen == [("/resource/6yyb-pb25.json", True), ("/moved", True)]


@pytest.fixture(params=["anthropic", "openai", "openai-compat"])
def model_api(request, servers, monkeypatch, tmp_path):
    """The driver's own vendor client, pointed at the first server."""
    pytest.importorskip("anthropic" if request.param == "anthropic" else "openai")
    servers[0].answer = servers[1].answer = MODEL_ANSWER
    monkeypatch.setenv("no_proxy", "*")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://localhost:{servers[0].port}")
    key = tmp_path / "key.txt"
    key.write_text(DUMMY)
    args = SimpleNamespace(
        provider=request.param, key_file=key, extra_json=None, omit_temperature=True, schema_dialect=None,
        base_url=f"http://localhost:{servers[0].port}/v1", max_completion_tokens=False, min_request_interval=0.0,
        patient_rate_limits=False, recover_reasoning_calls=False, questions=None,
    )  # fmt: skip
    api, _ = rpe.make_client(args)
    return lambda: api.create(model="m", max_tokens=5, temperature=0.0, messages=[{"role": "user", "content": "hi"}])


@pytest.mark.parametrize("code", CODES)
def test_model_key_stays_off_another_server(servers, model_api, code):
    first, second = servers
    first.redirect = (code, f"http://localhost:{second.port}/moved")
    with pytest.raises(Exception, match="refused a redirect") as e:
        model_api()
    assert DUMMY not in str(e.value)
    assert second.seen == []
    assert len(first.seen) == 1  # refused at once, not retried


def test_model_redirect_inside_one_server_works(servers, model_api):
    first, _ = servers
    first.redirect = (307, "/moved")
    assert model_api().content[0].text == "hi"
    assert first.seen[-1] == ("/moved", True)


@pytest.mark.parametrize(
    ("url", "target", "followed"),
    [
        ("https://a.org/x", "https://a.org:443/y", True),
        ("https://a.org/x", "y", True),
        ("http://a.org/x", "https://a.org/x", True),
        ("https://a.org/x", "//b.org/x", False),
        ("https://a.org/x", "https://a.org.b.org/x", False),
        ("https://a.org/x", "https://a.org@localhost/x", False),
        ("https://a.org/x", "https://www.a.org/x", False),
        ("https://a.org/x", "https://a.org:8443/x", False),
        ("https://a.org/x", "http://a.org/x", False),
        ("https://a.org/x", "http://a.org:443/x", False),
        ("http://a.org:8000/x", "https://a.org/x", False),
        ("https://a.org/x", "https://a.org:port/x", False),
    ],
)
def test_which_redirects_are_followed(url, target, followed):
    from redirects import refusal

    assert (refusal(url, target) is None) is followed
