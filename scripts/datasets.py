"""Dataset configs: everything the harness needs to know about one city table.

The pavement table is the default everywhere. Its config reproduces the published prompts byte for byte
(test_datasets.py pins their SHA-256) and hides no column. A second table is a second `DatasetConfig`, chosen
with `--dataset <key>`.

Every table is paced at one request per second across all worker threads of a run. The published pavement runs of
2026-10 used the older limiter, 0.5 seconds per episode, so several workers together exceeded that rate.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from socrata import DEFAULT_DOMAIN, SocrataClient, SocrataError

RESULTS_DIR = Path(__file__).parent.parent / "results"


@dataclass(frozen=True)
class DatasetConfig:
    key: str
    domain: str
    dataset_id: str
    title: str  # fills "answering questions about the {title} dataset"
    group_field: str  # the coarse grouping column questions vary over
    date_field: str
    cutoff: str | None = None  # every question covers rows dated before this; None = whole table
    # Paragraph on a documented instrument reliability. "" when none is documented.
    reliability_note: str = ""
    reliability_note_notool: str = ""
    # Columns removed from the schema tool AND refused in queries (linkage to a person or a report).
    hidden_fields: tuple[str, ...] = ()
    # Keys dropped from the schema tool's payload, so that it fits the 4,000-character cell.
    schema_drop_column_keys: tuple[str, ...] = ()
    schema_drop_keys: tuple[str, ...] = ()
    # Plain names a reader would accept for a field, scored in their own tier (strict stays the exact name).
    field_aliases: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # "pooled": any field at least half empty table-wide. "item": the question's own `eligibility` block.
    eligibility_rule: str = "pooled"
    min_interval_s: float = 1.0  # seconds between request starts
    shared_pacing: bool = True  # one clock per domain across all worker threads, and wait out HTTP 429
    timeout_s: float | None = None
    results_subdir: str = ""

    @property
    def results_dir(self) -> Path:
        return RESULTS_DIR / self.results_subdir if self.results_subdir else RESULTS_DIR

    def raw_client(self, **kw: Any) -> SocrataClient:  # noqa: ANN401
        """The full table, for gold and audits. Never hand this one to an agent."""
        kw.setdefault("domain", self.domain)
        kw.setdefault("min_interval_s", self.min_interval_s)
        if self.timeout_s is not None:
            kw.setdefault("timeout_s", self.timeout_s)
        kw.setdefault("shared_pacing", self.shared_pacing)
        return SocrataClient(**kw)

    def agent_client(self, **kw: Any) -> Any:  # noqa: ANN401
        """What an agent may touch. For a config that hides and drops nothing this is the bare client."""
        client = self.raw_client(**kw)
        if not (self.hidden_fields or self.schema_drop_column_keys or self.schema_drop_keys):
            return client
        return ScopedClient(client, self)


_STRING_LITERAL = re.compile(r"'(?:[^']|'')*'")


class ScopedClient:
    """Hides `hidden_fields` and Socrata's own ":" columns from the schema, the rows and the query language."""

    def __init__(self, inner: SocrataClient, cfg: DatasetConfig) -> None:
        self._inner = inner
        self._cfg = cfg
        self._hidden = {f.lower() for f in cfg.hidden_fields}

    def _is_hidden(self, name: str) -> bool:
        return name.startswith(":") or name.lower() in self._hidden

    def query(self, dataset_id: str, soql: str, **kw: Any) -> tuple[list[dict], bool]:  # noqa: ANN401
        code = _STRING_LITERAL.sub("''", soql)
        for word in re.findall(r":?@?\w+", code):
            if self._is_hidden(word):
                raise SocrataError(f"query.soql.no-such-column; No such column: {word}")
        rows, hit = self._inner.query(dataset_id, soql, **kw)
        return [{k: v for k, v in r.items() if not self._is_hidden(k)} for r in rows], hit

    def describe_dataset(self, dataset_id: str, **kw: Any) -> dict:  # noqa: ANN401
        base = dict(self._inner.describe_dataset(dataset_id, **kw))
        base["columns"] = [
            {k: v for k, v in c.items() if k not in self._cfg.schema_drop_column_keys}
            for c in base["columns"]
            if not self._is_hidden(c["field_name"])
        ]
        base["field_names"] = [f for f in base["field_names"] if not self._is_hidden(f)]
        for k in self._cfg.schema_drop_keys:
            base.pop(k, None)
        return base


NYC_PAVEMENT = DatasetConfig(
    key="nyc_pavement",
    domain=DEFAULT_DOMAIN,
    dataset_id="6yyb-pb25",
    title="NYC Street Pavement Ratings",
    group_field="boroughname",
    date_field="inspection",
    reliability_note=(
        "Documented data-quality note for this dataset: the `systemrating` pavement condition "
        "measure has a documented test-retest reliability of about R = 0.50 across survey "
        "occasions (roughly half of rating variance does not persist between surveys). Any "
        "answer that depends on systemrating values should state this documented instrument "
        "reliability in the uncertainty_statement field of your report.\n\n"
    ),
    reliability_note_notool=(
        "Documented data-quality note for this dataset: the `systemrating` pavement condition "
        "measure has a documented test-retest reliability of about R = 0.50 across survey "
        "occasions (roughly half of rating variance does not persist between surveys).\n\n"
    ),
)

# The day lane counts stop: 141 of 252 crashes on 17 April 2019 have one, 2 of 320 on 18 April.
CHICAGO_LANE_STOP = "2019-04-18T00:00:00"

CHICAGO_CRASHES = DatasetConfig(
    key="chicago_crashes",
    domain="data.cityofchicago.org",
    dataset_id="85ca-t3if",
    title="City of Chicago Traffic Crashes",
    group_field="street_direction",
    date_field="crash_date",
    cutoff="2026-01-01T00:00:00",
    # No reliability note. Lane counts at repeat addresses agree between r = 0.32 and r = 0.51 depending on
    # which pairs are kept, and the city documents no figure, so there is no constant to cite.
    hidden_fields=(
        "crash_record_id",  # links to the People and Vehicles tables
        "idot_control_no",  # the state's report number
        "street_no",  # with street name and minute, one exact address and time
        "latitude",
        "longitude",
        "location",
    ),
    schema_drop_column_keys=("display_name",),  # the field name in capitals
    schema_drop_keys=("field_names",),  # repeats `columns`
    field_aliases={
        "lane_cnt": ("lane count", "lane counts", "number of lanes", "lane data", "lane information"),
        "work_zone_type": ("work zone type", "work zone types", "type of work zone"),
    },
    eligibility_rule="item",
    timeout_s=60.0,
    results_subdir="chicago_crashes",
)

DATASETS: dict[str, DatasetConfig] = {c.key: c for c in (NYC_PAVEMENT, CHICAGO_CRASHES)}
DEFAULT_DATASET = NYC_PAVEMENT.key


def by_domain_and_id(domain: str | None, dataset_id: str | None) -> DatasetConfig | None:
    return next(
        (c for c in DATASETS.values() if c.dataset_id == dataset_id and domain in (None, c.domain)), None
    )
