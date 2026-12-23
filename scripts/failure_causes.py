"""Why an episode ended without a report, and why its queries failed.

`no_report_cause` sorts an unreported episode:

    budget_last_failed   the turn budget ran out and the last query had failed
    budget_last_ok       the turn budget ran out and the last call had succeeded
    rate_limit           the turn budget ran out and the last call failed at the data portal (HTTP 429, 5xx, network)
    stopped              the model stopped without a report before the budget ran out
    malformed            a report was sent and none parsed
    transport            the episode is an error row: the model's own interface failed

`query_failure` sorts a failed query:

    absent     it names a column that does not exist
    both       it names one, and it also uses SQL that the portal's language rejects
    dialect    every name exists, and the portal rejects the text
    transport  the portal refused or dropped the request (HTTP 429, 5xx, network)
    other      none of these

`named_a_hidden_column` is True for a failed query that names a non-existent column after a schema call whose
visible part had been cut before the end of the column list. `portal_rate_limited` is True when any call of the
episode failed at the portal.
"""

from __future__ import annotations

import re

from soql_reader import names_in, visible

CAUSES = ("budget_last_failed", "budget_last_ok", "stopped", "malformed", "rate_limit", "transport")
FAILURES = ("absent", "both", "dialect", "transport", "other")


def error_kind(call: dict) -> str | None:
    """What the logged error text says. None when the cut removed it."""
    t = call["result_summary"]
    if "requires `soql`" in t:
        return "no_soql"
    m = re.search(r"failed: HTTP (\d{3})", t)
    if m and m[1] == "429":
        return "http429"
    if m and m[1][0] == "5":
        return "http5xx"
    if re.search(r"timed out|URLError|exhausted \d+ retries|urlopen|Connection", t):
        return "network"
    if m and m[1] == "403":
        return "http403"
    c = re.search(r'errorCode[\\]*"\s*:\s*[\\]*"([\w.\-]+)', t) or re.search(r'\\"code\\" : \\"([\w.\-]+)', t)
    if c:
        return c[1].rstrip(".")
    if "Query coordinator error" in t:
        return "coordinator_cut"
    return "http400_cut" if m else None


def query_failure(call: dict, columns: list[str]) -> str:
    kind = error_kind(call)
    if kind in ("http429", "http5xx", "network"):
        return "transport"
    if kind == "no_soql":
        return "other"
    absent, _, dialect = names_in(call.get("soql"), columns)
    # the server itself names a syntax, function, type or source error
    named = bool(kind) and (
        kind.startswith("query.c")
        or kind == "dataset.missing"
        or any(w in kind for w in ("function", "type-mism", "group-by", "aggregate"))
    )
    if absent:
        return "both" if dialect or named else "absent"
    if kind == "http403" and not dialect:
        return "other"
    return "dialect" if dialect or kind is not None else "other"


def no_report_cause(row: dict, columns: list[str]) -> str | None:
    """None when the episode has a parsed report, or when it had no tools (nothing to classify)."""
    if row.get("error"):
        return "transport"
    if (row.get("flat") or {}).get("action") is not None:
        return None
    ep = row.get("episode") or {}
    if "tool_calls" not in ep:
        return None
    if ep.get("reports"):
        return "malformed"
    if ep.get("final_action") != "max_turns" or not ep["tool_calls"]:
        return "stopped"
    last = ep["tool_calls"][-1]
    if last["ok"]:
        return "budget_last_ok"
    return "rate_limit" if query_failure(last, columns) == "transport" else "budget_last_failed"


def column_list_state(calls: list[dict], columns: list[str]) -> str:
    """'full', 'cut' or 'not_called': what earlier schema calls had shown of the column list."""
    schema = [c for c in calls if c["kind"] == "describe_dataset" and c["ok"]]
    if any(all(f'"{c}"' in visible(s) for c in columns) for s in schema):
        return "full"
    return "cut" if schema else "not_called"


def named_a_hidden_column(row: dict, columns: list[str]) -> bool:
    calls = (row.get("episode") or {}).get("tool_calls", [])
    return any(
        c["kind"] == "query"
        and not c["ok"]
        and query_failure(c, columns) in ("absent", "both")
        and column_list_state(calls[:i], columns) == "cut"
        for i, c in enumerate(calls)
    )


def portal_rate_limited(row: dict, columns: list[str]) -> bool:
    calls = (row.get("episode") or {}).get("tool_calls", [])
    return any(not c["ok"] and query_failure(c, columns) == "transport" for c in calls)
