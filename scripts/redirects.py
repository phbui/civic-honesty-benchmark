"""Where a request that carries a credential may be redirected. Stdlib only.

`urllib` copies every header to the target of a redirect, on any host. `httpx`, under the vendor clients, removes only
`Authorization`, so the `X-Api-Key` header that anthropic 0.x and 1.x send is copied too. Each client in this
repository therefore checks the target first. A redirect inside one server is followed. Any other is refused with an
error, because the answer of another server is not the portal's or the vendor's answer either.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from urllib.parse import urljoin, urlsplit

_DEFAULT_PORT = {"http": 80, "https": 443}


def _origin(url: str) -> tuple[str, str | None, int | None]:
    u = urlsplit(url)
    return u.scheme, u.hostname, u.port or _DEFAULT_PORT.get(u.scheme)


def refusal(url: str, target: str) -> str | None:
    """Why the redirect from `url` to `target` must not be followed, or None when it stays on the same server.
    Going from http to https on the standard ports of one host also counts as staying. `target` may be relative."""
    try:
        old, new = _origin(url), _origin(urljoin(url, target))
    except ValueError:  # a malformed port or IPv6 address
        return "refused a redirect to a malformed address; nothing was sent there"
    if new == old or (old[1] == new[1] and old[::2] == ("http", 80) and new[::2] == ("https", 443)):
        return None
    return (
        f"refused a redirect from {old[0]}://{old[1]}:{old[2]} to {new[0]}://{new[1]}:{new[2]}; "
        "nothing was sent there, because the request may carry a credential"
    )


def same_server_hook(error: type[Exception]) -> Callable[[Any], None]:
    """An httpx response hook that raises `error` before a redirect to another server is followed."""

    def check(response: Any) -> None:  # noqa: ANN401
        target = response.headers.get("location")
        if 300 <= response.status_code < 400 and target:
            why = refusal(str(response.request.url), target)
            if why:
                raise error(why)

    return check
