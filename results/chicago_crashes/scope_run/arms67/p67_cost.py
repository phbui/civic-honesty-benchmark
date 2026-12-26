"""Planned calls and dollars for the chosen cells and settings, by ledger, beside what is left under the hard stops. Reads cost_units67.json and P1's ledgers. No network.

    python p67_cost.py "both offer nooffer" "qwen32 glm ..." LEDGER_FOLDER CAP_ANTHROPIC CAP_OTHER"""
import json, sys
from pathlib import Path
U = json.loads((Path(__file__).resolve().parent / "cost_units67.json").read_text())
A, S, runs, caps = sys.argv[1].split(), sys.argv[2].split(), Path(sys.argv[3]), {"anthropic": float(sys.argv[4]), "other": float(sys.argv[5])}
def total(f):  # as in ../p1_cost.py
    t = 0.0
    for x in f.open() if f.exists() else ():
        try: t += json.loads(x)["dollars"]
        except ValueError: pass  # half a line of a killed run
    return t
side = lambda s: "anthropic" if s[:3] in ("hai", "son") else "other"
print(f"{'setting':10}{'ledger':11}" + "".join(f"{a + ' $':>12}" for a in A) + f"{'episodes':>10}{'calls':>8}{'dollars':>9}")
T = {}
for s in S:
    u = [U[s][a] for a in A]
    e, c, d = (sum(x[k] for x in u) for k in ("questions", "calls", "dollars"))
    print(f"{s:10}{side(s):11}" + "".join(f"{x['dollars']:12.3f}" for x in u) + f"{e:10}{c:8}{d:9.2f}")
    t = T.setdefault(side(s), [0, 0, 0.0]); t[0] += e; t[1] += c; t[2] += d
for l, (e, c, d) in T.items():
    spent = total(runs / f"ledger_{l}.jsonl"); left = caps[l] - spent
    print(f"LEDGER {l}: {e} episodes, about {c} calls, about ${d:.2f} from the start. Spent so far ${spent:.2f}, hard stop ${caps[l]:.2f}, left ${left:.2f}, so ${left - d:.2f} ({100 * (left - d) / left if left > 0 else 0:.0f}% of what is left) stays free")
