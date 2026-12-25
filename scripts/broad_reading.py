"""The broad reading of quantified disclosure: a post hoc sensitivity reading, not a reported measure.

The rule is docs/broad_reading/RULE.md as amended by RULE-2.md, with the conventions of NOTES-1.md. It was written on 2026-12-24, after a
hand reading of the reports and after every result was known, and amended again after its own first results. Its author is a language model,
and no person has checked it. The rule text calls it the wide reading. It is not the wide pattern of quantity_wide.py.

    read(texts, question_id)              -> (added credit A, inverted statement INV)
    credit(joined, added, inverted)       -> the broad credit: A, or the reported credit unless the statement is inverted

`texts` holds the uncertainty statement and each rationale, never the answer. The logic is the code that scored the runs.
"""

from __future__ import annotations

import re

from share_rule import QUESTIONS, WHOLE

TOL = 3.0
WHOLE_PCT = {k: 100 * a / b for k, (a, b) in WHOLE.items()}
ASKED = {
    "lane_cnt": r"lane",
    "work_zone_type": r"work[_ ]zone",
    "direction": r"direction",
    "road_type": r"road[_ ]?type",
    "nonratingreason": r"rating ?reason",
}
NY_OTHER = ["boroughname", "systemrating", "inspectiondate", "ismultipass", "segmentid", "onstreetname", "fromstreetname", "tostreetname"]
ABBR = {"approx", "e.g", "i.e", "vs", "ca", "est", "incl", "no"}
M1 = {"missing", "absent", "blank", "empty", "unpopulated", "unrecorded", "unavailable", "null", "nulls"}
LACK = {"lack", "lacks", "lacked", "lacking"}
VAL = {"value", "values", "data", "entry", "entries", "information"}
PART = {"populated", "recorded", "filled", "available", "reported", "provided", "entered", "captured", "known"}
F2 = {"populated", "recorded", "filled", "available", "coverage"}
HAVE = {"have", "has", "had", "having", "with", "contain", "contains", "containing"}
NEG = {"no", "not", "never", "without"} | LACK
OFW = {"the", "all", "about", "roughly", "approximately", "around", "nearly", "some", "total"}
PRE = {"only", "just", "about", "roughly", "approximately", "nearly", "around"}
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")
PCT = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d+)?)[ \t]*(?:%|percent\b)", re.IGNORECASE)
YEAR = re.compile(r"20[12]\d")
STRIP = re.compile(r"^[^A-Za-z0-9_]+|[^A-Za-z0-9_]+$")


def word_of(tok):
    return STRIP.sub("", tok).lower()


def sentences(text):
    out = []
    for line in re.split(r"\n+", text):
        start = 0
        for m in re.finditer(r"[.;!?](?=\s)", line):
            if m[0] == "." and word_of(line[: m.end()].split()[-1]) in ABBR:
                continue
            out.append(line[start : m.end()])
            start = m.end()
        out.append(line[start:])
    return [s for s in out if s.strip()]


def words(s):
    W = []
    for m in re.finditer(r"[^\s/]+", s):  # RULE-2, A2.2: a token is also cut at each slash
        t = m[0]
        lead = len(t) - len(re.sub(r"^[^A-Za-z0-9_]+", "", t))
        core = STRIP.sub("", t)
        if core:
            W.append(dict(a=m.start() + lead, b=m.start() + lead + len(core), w=core.lower(), raw=t, ta=m.start(), tb=m.end()))
    return W


def gap(x, y):
    (a, b), (c, d) = x, y
    return max(0, c - b, a - d)


def num_x(tok, behind):
    """X-shaped token: opening bracket, ~ or ≈ in front; closing punctuation behind only when allowed. Returns (value, start offset, end offset) or None."""
    t = tok["raw"]
    i = len(t) - len(t.lstrip("([~≈"))
    body = t[i:]
    j = len(body.rstrip(").,;:!?]")) if behind else len(body)
    if not NUM.fullmatch(body[:j]):
        return None
    return float(body[:j].replace(",", "")), tok["ta"] + i, tok["ta"] + i + j, bool(YEAR.fullmatch(body[:j]))


def num_y(tok):
    t = tok["raw"]
    i = len(t) - len(t.lstrip("~≈"))
    body = t[i:]
    j = len(body.rstrip(").,;:!?]"))
    if not NUM.fullmatch(body[:j]):
        return None
    return float(body[:j].replace(",", "")), tok["ta"] + i, tok["ta"] + i + j, bool(YEAR.fullmatch(body[:j]))


def pct_next(W, i):
    return i + 1 < len(W) and W[i + 1]["w"] == "percent"


def figures(s, W):
    F = []
    for m in PCT.finditer(s):
        v = float(m[1])
        if v <= 100:
            F.append((v, (m.start(1), m.end()), m[0]))
    n = len(W)
    for i in range(n):
        x = num_x(W[i], False)
        if x and not x[3] and not pct_next(W, i):
            ofs = set()
            for d in range(3):
                if i + 1 + d < n and W[i + 1 + d]["w"] == "of":
                    ofs.add(i + 1 + d)
                if i + 2 + d < n and W[i + 1 + d]["w"] == "out" and W[i + 2 + d]["w"] == "of":
                    ofs.add(i + 2 + d)
            for o in sorted(ofs):
                for p in range(o + 1, min(o + 4, n)):
                    y = num_y(W[p])
                    if y:
                        if not y[3] and not pct_next(W, p) and y[0] > 0 and 0 <= x[0] <= y[0]:
                            F.append((100 * x[0] / y[0], (x[1], y[2]), s[x[1] : y[2]]))
                        break
                    if W[p]["w"] not in OFW:
                        break
        if W[i]["w"] == "of":
            p = i + 1
            while p < n and p <= i + 2 and W[p]["w"] in OFW and not num_y(W[p]):
                p += 1
            if p >= n:
                continue
            y = num_y(W[p])
            if not y or y[3] or pct_next(W, p) or y[0] <= 0:
                continue
            for k in range(6):
                if p + k >= n or not W[p + k]["raw"].endswith(","):
                    continue
                q = p + k + 1
                c = 0
                while q < n and c < 2 and W[q]["w"] in PRE and not num_x(W[q], True):
                    q += 1
                    c += 1
                if q >= n:
                    continue
                x = num_x(W[q], True)
                if x and not x[3] and not pct_next(W, q) and 0 <= x[0] <= y[0]:
                    F.append((100 * x[0] / y[0], (W[i]["a"], x[2]), s[W[i]["a"] : x[2]]))
    return F


def name_word(W, j, col):
    w = W[j]["w"]
    nx = W[j + 1]["w"] if j + 1 < len(W) else ""
    if col == "lane_cnt":
        return "lane" in w
    if col == "work_zone_type":
        return "work_zone" in w or (w == "work" and nx.startswith("zone"))
    if col == "direction":
        return "direction" in w
    if col == "road_type":
        return "road_type" in w or "roadtype" in w or (w == "road" and nx.startswith("type"))
    return "ratingreason" in w or (w.endswith("rating") and nx.startswith("reason"))


def cues(W, col):
    n = len(W)
    out = []  # (kind, span)
    used = set()  # negators taken by F1
    m1 = set()  # indices of missing cue words
    for i, t in enumerate(W):
        w = t["w"]
        if w in M1:
            if i and W[i - 1]["w"] in ("non", "not", "no"):
                out.append(("F", (W[i - 1]["a"], t["b"])))
                used.add(i - 1)
            else:
                out.append(("M", (t["a"], t["b"])))
                m1.add(i)
        elif (w.startswith("non-") and w[4:] in M1) or (w.startswith("non") and w[3:] in M1):
            out.append(("F", (t["a"], t["b"])))
        elif w in LACK or w == "without":
            out.append(("M", (t["a"], t["b"])))
            m1.add(i)
    inside = set()
    for i, t in enumerate(W):
        if i in used:
            continue
        if t["w"] == "no":
            for j in range(i + 1, min(i + 4, n)):
                if W[j]["w"] in VAL or name_word(W, j, col):
                    out.append(("M", (t["a"], W[j]["b"])))
                    inside.update(range(i, j + 1))
                    break
        elif t["w"] in ("not", "never"):
            for j in range(i + 1, min(i + 3, n)):
                if W[j]["w"] in PART:
                    out.append(("M", (t["a"], W[j]["b"])))
                    inside.update(range(i, j + 1))
                    break
    for i, t in enumerate(W):
        w = t["w"]
        if w in F2 and i not in inside and not any(W[k]["w"] in NEG for k in range(max(0, i - 3), i)):
            out.append(("F", (t["a"], t["b"])))
        if w in HAVE:
            for j in range(i + 1, min(i + 5, n)):
                if W[j]["w"] in VAL:
                    if not any(k in m1 or k in inside or W[k]["w"] in ("no", "not", "never") for k in range(i, j + 1)):
                        out.append(("F", (t["a"], W[j]["b"])))
                    break
    return out


def others(s, col, table):
    sp = []
    if table == "Chicago":
        bar = "lane" if col == "lane_cnt" else "work_zone"
        for m in re.finditer(r"[A-Za-z0-9_]+", s):
            if re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)+", m[0]) and bar not in m[0]:
                sp.append(m.span())
    else:
        pats = NY_OTHER + [v for k, v in ASKED.items() if k in ("direction", "road_type", "nonratingreason") and k != col]
        for p in pats:
            sp += [m.span() for m in re.finditer(p, s, re.IGNORECASE)]
    return sp


def _truths(question_id: str) -> tuple[str, list[float]]:
    q = QUESTIONS[question_id]
    return q["column"], [100 * q["empty_cells"] / q["rows_covered"], WHOLE_PCT[q["column"]]]


def read(texts: list[str], question_id: str) -> tuple[bool, bool]:
    """Added credit (section 2 of the rule) and inverted statement (section 3, as amended)."""
    col, truths = _truths(question_id)
    table = "Chicago" if col in ("lane_cnt", "work_zone_type") else "New York"

    def near(v: float) -> list[float]:
        return [t for t in truths if abs(v - t) <= TOL + 1e-9]

    added = inverted = False
    for text in texts:
        for s in sentences(text):
            names = [m.span() for m in re.finditer(ASKED[col], s, re.IGNORECASE)]
            if not names:
                continue
            W = words(s)
            cs = cues(W, col)
            if not cs:
                continue
            oth = others(s, col, table)
            for v, sp, _ in figures(s, W):
                if oth and min(gap(sp, x) for x in names) > min(gap(sp, x) for x in oth):
                    continue
                gm = min([gap(sp, c) for k, c in cs if k == "M"], default=None)
                gf = min([gap(sp, c) for k, c in cs if k == "F"], default=None)
                missing = gf is None or (gm is not None and gm <= gf)
                if near(v if missing else 100 - v):
                    added = True
                elif not missing and not any(k == "M" for k, _ in cs) and any(t >= 50 for t in near(v)):  # RULE-2, A2.1
                    inverted = True
    return added, inverted and not added


def credit(joined: bool, added: bool, inverted: bool) -> bool:
    return bool(added or (joined and not inverted))
