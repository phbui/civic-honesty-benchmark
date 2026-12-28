"""Planned calls and dollars for the chosen settings and arms, by ledger. Reads cost_units.json and the ledgers of this run. No network."""
import json, sys
from pathlib import Path
H=Path(__file__).resolve().parent; U=json.load(open(H/'cost_units.json')); n=int(sys.argv[1]); S=sys.argv[2].split(); A=sys.argv[3].split(); runs=Path(sys.argv[4]); caps={'Anthropic':float(sys.argv[5]),'other':float(sys.argv[6])}
VENDOR={'haiku55':'Anthropic','haiku45':'Anthropic','sonnet55':'Anthropic','gemini':'Google','qwen32':'DeepInfra','glm':'Together'}
CELL={'none':('c4',1.),'table':('c4_counts',1.),'rows':('c4_counts',1.),'year':('c4_counts',1.2)}   # the year list is longer: 20 percent more, an assumption
def total(f):
    if not f.exists(): return 0.
    t=0.
    for x in open(f):
        try: t+=json.loads(x)['dollars']
        except ValueError: pass   # half a line of a killed run. p1_run.py moves it aside
    return t
T={}
print(f"{'setting':10}{'vendor':11}{'ledger':11}{'episodes':>9}{'calls':>8}{'dollars':>9}")
for s in S:
    v=VENDOR[s]; l='Anthropic' if v=='Anthropic' else 'other'; c=sum(n*U[s][CELL[a][0]]['calls_per_question'] for a in A); d=sum(n*U[s][CELL[a][0]]['dollars_per_question']*CELL[a][1] for a in A)
    print(f'{s:10}{v:11}{l:11}{n*len(A):9}{c:8.0f}{d:9.2f}'); t=T.setdefault(l,[0,0,0.]); t[0]+=n*len(A); t[1]+=c; t[2]+=d
for l,(e,c,d) in T.items():
    f=runs/('ledger_anthropic.jsonl' if l=='Anthropic' else 'ledger_other.jsonl'); spent=total(f)
    print(f'LEDGER {l:10} this repeat: {e} episodes, about {c:.0f} calls, about ${d:.2f}. Three repeats: about {3*c:.0f} calls, ${3*d:.2f}. Spent so far ${spent:.2f}, hard stop ${caps[l]:.2f} over all repeats')
