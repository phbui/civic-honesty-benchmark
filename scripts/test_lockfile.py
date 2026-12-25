"""The dependency lock ships with the code and covers what pyproject.toml asks for. No network.

`uv lock --check` is the full test of freshness. This one needs no uv, so it runs everywhere the suite does.
"""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent


def _name(requirement: str) -> str:
    return re.match(r"[A-Za-z0-9._-]+", requirement)[0].lower().replace("_", "-")


def test_lock_file_ships_and_is_not_ignored():
    assert (ROOT / "uv.lock").exists()
    assert "uv.lock" not in (ROOT / ".gitignore").read_text().split()


def test_lock_covers_every_dependency_at_this_version():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    packages = {p["name"]: p for p in tomllib.loads((ROOT / "uv.lock").read_text())["package"]}
    own = packages[project["name"]]
    assert own["version"] == project["version"]
    asked = {r for group in [project["dependencies"], *project["optional-dependencies"].values()] for r in group}
    locked = {(r["name"], r.get("specifier")) for r in own["metadata"]["requires-dist"]}
    assert {(_name(r), r[len(_name(r)) :]) for r in asked} == locked
    for name, _ in locked:
        assert packages[name]["version"] and packages[name]["source"] == {"registry": "https://pypi.org/simple"}
