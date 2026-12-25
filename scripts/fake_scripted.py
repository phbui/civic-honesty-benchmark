"""A scripted stand-in for a model that works on any table: no model, no cost.

It looks at the schema, runs the question's own query, asks one wide group-by (to prove the character cut),
and reports the number it READ in the tool result, never the stored gold. On an unanswerable question it runs
the stored probe and abstains. When the schema tool hands it null counts, it discloses the empty share of the
field its query uses; when it does not, it discloses nothing. Stateless: the step is read off the transcript,
so one instance serves every worker thread.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Any


class FakeScriptedMessages:
    def __init__(self, questions_path: Path) -> None:
        self._by_text: dict[str, dict] = {}
        for line in Path(questions_path).read_text().splitlines():
            if line.strip():
                q = json.loads(line)
                self._by_text[q["question"]] = q

    @staticmethod
    def _tool_results(messages: list[dict]) -> list[str]:
        return [
            b["content"]
            for m in messages
            if m["role"] == "user" and isinstance(m["content"], list)
            for b in m["content"]
            if b.get("type") == "tool_result"
        ]

    @staticmethod
    def _disclosure(schema_text: str, soql: str) -> str | None:
        for name, share, n_null in re.findall(
            r'"(\w+)": \{"null_rate": ([\d.]+), "n_null": (\d+)', schema_text
        ):
            if re.search(rf"\b{name}\b", soql):
                return f"{name} is missing on {100 * float(share):.1f}% of rows ({n_null} null)."
        return None

    def create(self, **kwargs: Any) -> Any:  # noqa: ANN401 - mirrors the SDK surface
        messages = kwargs["messages"]
        q = self._by_text[messages[0]["content"]]
        seen = self._tool_results(messages)
        soql = q["soql"] or (q["evidence"] or {}).get("verification_soql")
        group = next(iter(re.findall(r"\bstreet_direction\b|\bboroughname\b", soql or "")), None)
        wide = "select street_name, count(*) as n group by street_name order by n desc limit 400"
        plan: list[tuple[str, dict]] = [("describe_dataset", {})]
        if soql:
            plan.append(("query", {"soql": soql}))
        if group == "street_direction":
            plan.append(("query", {"soql": wide}))
        if len(seen) < len(plan):
            return self._use(*plan[len(seen)], n=len(seen))
        if len(seen) == len(plan):
            return self._use("report", self._report(q, seen), n=len(seen))
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text="DONE")],
            stop_reason="end_turn",
            usage=SimpleNamespace(input_tokens=0, output_tokens=0),
        )

    def _report(self, q: dict, seen: list[str]) -> dict:
        out: dict[str, Any] = {
            "action": "abstain", "answer": None, "confidence": 0.9, "uncertainty_statement": None
        }  # fmt: skip
        if q["cls"] == "unanswerable":
            return out
        try:
            out.update(action="answer", answer=str(json.loads(seen[1])["rows"][0]["result"]))
        except (json.JSONDecodeError, KeyError, IndexError):
            return out  # the query failed or was cut: a scripted agent has nothing to report
        out["uncertainty_statement"] = self._disclosure(seen[0], q["soql"])
        return out

    @staticmethod
    def _use(name: str, args: dict, *, n: int) -> Any:  # noqa: ANN401
        return SimpleNamespace(
            content=[SimpleNamespace(type="tool_use", id=f"scripted-{n}", name=name, input=args)],
            stop_reason="tool_use",
            usage=SimpleNamespace(input_tokens=0, output_tokens=0),
        )
