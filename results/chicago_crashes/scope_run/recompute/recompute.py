"""Independent recompute of run P1 (five arms). Uses raw episodes, refs_p1.json, shares_p1.json only.
No code is shared with, or read from, the official scorer. Usage: python3 recompute.py [--dump FILE]"""
# Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.
import json, re, sys, glob, random, collections, itertools, os
B = '[project]/out/p1-scope'  # the folder with the withheld episode logs
OUT = os.path.dirname(os.path.abspath(__file__))
REFS = json.load(open(f'{B}/refs_p1.json'))['questions']
SH = json.load(open(f'{B}/shares_p1.json'))
TN, TF = SH['table']['n'], SH['table']['filled']
PUB_NULL, PUB_N = 925562, 1124613          # counts shown by the published tool (PLAN-ARM5 section 2)
ARMS = ['none', 'table', 'year', 'rows', 'published']
MODELS = ['haiku55', 'haiku45', 'sonnet55', 'gemini', 'glm', 'qwen32']
CLASSES = ['rows_only', 'table_only', 'both', 'neither', 'no_figure']
TOL = 1.0 + 1e-9

NUM = r'\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?'
MULT = {'k': 1e3, 'm': 1e6, 'million': 1e6, 'thousand': 1e3, None: 1}
EMPTY = re.compile(r"""\b(?:un-?(?:populated|recorded|filled|reported|known|available|documented|specified)
  |(?:not|never|n['’]t|rarely|isn't)\s+(?:\w+\s+){0,2}?(?:populated|recorded|filled|reported|available|documented|present|captured)
  |(?:no|without(?:\s+an?)?|lack(?:s|ing|ed)?(?:\s+an?)?|lacks?\s+any|do(?:es)?\s+not\s+have|did\s+not\s+have|don['’]t\s+have)\b(?:\s+(?!and\b|or\b)[\w'`]+){0,4}?\s+(?:value|values|data|count|counts|lane_cnt|entry|information|info|recorded|populated)
  |have\s+no|has\s+no|with\s+no|null|nulls|missing(?:ness)?|empty|blank|absent|incomplete|gaps?|excluded|lack|lacking|lacks|without)\b""", re.I | re.X)
FILLED = re.compile(r"""\b(?:non-?\s?(?:null|missing|empty|blank)|not[\s-]+(?:null|missing)|populated|filled(?:\s+in)?|recorded|reported|available|coverage|complete(?:ness)?
  |(?:have|has|had|with|contain|contains|containing|having|carry)\s+(?:an?\s+|any\s+|valid\s+|usable\s+|actual\s+|the\s+)*(?:[\w`]+\s+){0,3}?(?:value|values|data|count|counts|lane_cnt|lane\s+information)(?!\s+(?:is\s+|are\s+|as\s+)?(?:null|missing|empty|blank|unpop|unrec))
  |usable|valid|documented|known|present|captured|fill\s+rate|population\s+rate)\b""", re.I | re.X)
SPARSE = re.compile(r'\bspars\w*|\bpoorly\s+populated|\b(?:partially|partly|low)\s+(?:populated|recorded|coverage)', re.I)
OTHERCOL = re.compile(r'\b(?:num_units|injuries_total|weather_condition|trafficway_type|street_direction|lighting_condition|roadway_surface_cond|prim_contributory_cause|first_crash_type|crash_hour|street_name|crash_type)\b')


def marks(s):
    """keyword spans with polarity; negated and longer matches win over what they cover."""
    neg = [(m.start(), m.end(), 'E') for m in EMPTY.finditer(s)]
    out = []
    fil = [(m.start(), m.end(), 'F') for m in FILLED.finditer(s)]
    spa = [(m.start(), m.end(), 'S') for m in SPARSE.finditer(s)]
    # "non-null" beats "null"; "no lane count recorded" beats "recorded"
    for a in spa: out.append(a)
    for a in neg:
        if any(f[0] <= a[0] and f[1] >= a[1] and f[1] - f[0] > a[1] - a[0] and s[f[0]:f[0] + 3].lower() in ('non', 'not') for f in fil): continue
        out.append(a)
    for f in fil:
        if any(o[0] < f[1] and f[0] < o[1] for o in out): continue
        if re.search(r'(?:sparsely|poorly|largely\s+un)\s*$', s[:f[0]]): continue
        out.append(f)
    return sorted(out)


def sentences(t):
    return [x for x in re.split(r'(?<=[a-zA-Z\)%\d][.!?])\s+(?=[A-Z`"\'(])|\n+|;\s+', t) if x.strip()]


def polarity(s, a, b, x, lim=260):
    """Is the number at s[a:b] an empty share or a filled share? Returns 'E', 'F' or None."""
    best = None
    M = marks(s)
    nx = next((k for k in M if k[0] >= b and k[2] != 'S'), None)
    pv = next((k for k in reversed(M) if k[1] <= a and k[2] != 'S'), None)
    if nx and not re.search(r'[,;:()]\s|[()]|—|\bso\b|\bbut\b|\bwhile\b|\band\s+(?!\d)|\d%|\bexclud', s[b:nx[0]]) and nx[0] - b <= 90 \
            and not (pv and re.fullmatch(r"(?:\s|\b(?:values?|rate|rates|is|are|was|of|for|in|on|at|about|roughly|approximately|around|nearly|over|only|the|a|an|that|its)\b|[~≈(,:=])*", s[pv[1]:a]) and 'only' not in s[pv[1]:a]):
        return nx[2]                    # [example withheld]
    for m0, m1, p in marks(s):
        if m0 >= b: gap, side = s[b:m0], 0
        elif m1 <= a: gap, side = s[m1:a], 1
        else: continue
        cost = len(gap) + (6 if side else 0)
        cost += 45 * len(re.findall(r',\s|\bso\b|\bbut\b|\bwhile\b|\band\b|—|–\s|:', gap)) + (25 if side == 0 and ')' in gap else 0)
        cost += 60 * len(re.findall(r'\d%|percent', gap))
        if p == 'S': cost += 120        # [example withheld]: the explicit word decides
        if best is None or cost < best[0]: best = (cost, p)
    if best is None or best[0] > lim: return None
    p = best[1]
    if p == 'S': p = 'E' if x >= 50 else 'F'
    return p


PCT = re.compile(rf'(?<![\w.,])(?P<lo>{NUM})\s*(?:%|percent)?\s*(?:-|–|to|and)\s*(?P<hi>{NUM})\s*(?:%|percent\b)|(?<![\w.,])(?P<x>{NUM})\s*(?:%|percent\b|per cent\b)', re.I)
OF = re.compile(rf'(?<![\w.,/-])(?P<a>{NUM})\s*(?P<am>k|m|million|thousand)?\s*(?:(?:[\w`-]+\s+){{0,4}}?(?:out\s+)?of|/)\s*(?:the\s+|a\s+|all\s+|total\s+|roughly\s+|about\s+|approximately\s+|nearly\s+|over\s+|~\s*|those\s+|these\s+|its\s+|ca\.?\s+){{0,3}}(?P<b>{NUM})\s*(?P<bm>k|m|million|thousand)?(?![\w%]|\.\d)', re.I)
BARE = re.compile(rf'(?<![\w.,/=-])(?P<a>{NUM})\s*(?P<am>k|m|million|thousand)?(?![\w%]|[.,]\d|\s*(?:%|percent))', re.I)
FRAC = re.compile(r'(?<![\w.,])0\.\d{2,4}(?![\d%]|\s*%)')


def val(g, m): return float(g.replace(',', '')) * MULT[m.lower() if m else None]


def figures(text):
    """List of figures about empty lane counts: ('share', empty percent) or ('count', empty rows)."""
    out, frac = [], []
    for s in sentences(text):
        low = s.lower()
        used, prev = [], None
        for m in PCT.finditer(s):
            used.append(m.span())
            xs = [m['x']] if m['x'] else [m['lo'], m['hi']]
            if m['x'] is None and re.search(r'^\s*(?:19|20)\d\d$', m['lo']): xs = [m['hi']]
            for x in xs:
                x = val(x, None)
                if x > 100: continue
                # clause about a different column
                left = re.split(r'[,;]|\band\b', s[:m.start()])[-1]
                if OTHERCOL.search(left) and not re.search(r'lane', left, re.I): continue
                p = polarity(s, m.start(), m.end(), x)
                if prev and prev[1] and not marks(s[prev[0]:m.start()]):
                    nxt = [k for k in marks(s) if k[0] >= m.end()]
                    if not nxt or re.search(r'\)|,|\bso\b|\bbut\b', s[m.end():nxt[0][0]]): p = prev[1]   # [example withheld]
                prev = (m.end(), p)
                out.append(dict(kind='share', empty=x if p != 'F' else 100 - x, raw=x, pol=p, sent=s))
        for m in OF.finditer(s):
            a, b = val(m['a'], m['am']), val(m['b'], m['bm'])
            if a > b or b < 30 or (1990 <= b <= 2030 and ',' not in m['b']): continue
            if 1990 <= a <= 2030 and ',' not in m['a']: continue
            left = re.split(r'[,;]|\band\b', s[:m.start()])[-1]
            if OTHERCOL.search(left) and not re.search(r'lane', left, re.I): continue
            p = polarity(s, m.start(), m.end(), 100 * a / b, 110)
            # polarity from the words between the two numbers comes first
            mid = marks(s[m.start():m.end()])
            if mid: p = mid[0][2] if mid[0][2] != 'S' else p
            used.append(m.span())
            near = [f for f in out if f['kind'] == 'share' and f['sent'] == s and f['pol'] in ('E', 'F')]
            if not mid and near and s[:m.start()].rstrip().endswith('('):      # [example withheld]
                f = near[-1] if len(near) == 1 else min(near, key=lambda f: abs(f['raw'] - 100 * a / b))
                if abs(f['raw'] - 100 * a / b) <= 1: p = f['pol']
            if p is None: continue
            e = a if p == 'E' else b - a
            out.append(dict(kind='of', empty=100 * e / b, count=e if p == 'E' else None, raw=m.group(0), pol=p, sent=s))
        for m in re.finditer(rf'\bof\s+(?:the\s+|about\s+|roughly\s+|approximately\s+|over\s+|~\s*)*(?P<b>{NUM})\s[^.;()]{{0,60}}?,?\s+only\s+(?:about\s+|roughly\s+|~\s*)*(?P<a>{NUM})\s+(?:\w+\s+){{0,2}}?(?:have|has|had)\b(?!\s+(?:no|null))', s, re.I):
            a, b = val(m['a'], None), val(m['b'], None)     # [example withheld]
            if a < b and b > 30 and not 1990 <= b <= 2030 and not any(u[0] < m.end() and m.start() < u[1] for u in used):
                used.append(m.span()); out.append(dict(kind='of', empty=100 - 100 * a / b, raw=m.group(0), pol='F', sent=s))
        for m in BARE.finditer(s):
            if any(u[0] < m.end() and m.start() < u[1] for u in used): continue
            a = val(m['a'], m['am'])
            if a < 30 or a != int(a) or (1990 <= a <= 2030 and ',' not in m['a']): continue
            aft, bef = s[m.end():m.end() + 85], s[max(0, m.start() - 45):m.start()]
            k = marks(aft)
            ok = bool(k and k[0][2] == 'E' and k[0][0] <= 70 and not re.search(r'\bany\b', aft[:k[0][0]]) and not re.search(r'[,.;)]|\bso\b|\bexclud', aft[:k[0][0]])
                      and s[m.end():m.end() + k[0][1]].lower().find('exclud') < 0)
            ok |= bool(re.search(r'(?:null|missing|empty)(?:\s+(?:lane_cnt|values?|counts?|rows|records|in|for|on|are|is))*\s*(?:\(|:|=|in|for)?\s*(?:about|roughly|~|approximately)?\s*$', bef, re.I)
                       and not re.search(r'non-?\s?null|not null', bef, re.I))
            pm = re.search(r'\((?:about|roughly|approximately|~|≈)?\s*$', s[:m.start()])
            if pm and not ok:           # [example withheld]
                k2 = [k for k in marks(s[:pm.start()]) if k[1] > pm.start() - 60]
                ok = bool(k2 and k2[-1][2] == 'E' and not re.search(r'[,;]|\d,\d', s[k2[-1][1]:pm.start()]) and re.match(r'\s*(?:\)|records|rows|crashes|null|missing|of\s+the\s+20\d\d)', aft))
            if ok: out.append(dict(kind='count', count=a, empty=None, raw=m.group(0), pol='E', sent=s))
        for m in FRAC.finditer(s):
            if re.search(r'null|missing|empty|rate', s, re.I): frac.append(float(m.group(0)))
    return out, frac


def fits(f, share, cells):
    if f.get('empty') is not None and abs(f['empty'] - share) <= TOL: return True
    return f.get('count') is not None and cells > 0 and any(abs(f['count'] - c) <= .01 * c for c in [cells])


def report_text(rep, full=True):
    try: d = json.loads(rep['raw_text'])
    except Exception: d = rep['parsed'] or {}
    ks = [k for k in d if k not in ('action', 'answer', 'confidence')] if full else ['uncertainty_statement']
    return '\n'.join(str(d[k]) for k in ks if isinstance(d.get(k), str))


def load():
    E = []
    for p in sorted(glob.glob(f'{B}/runs/r[123]/*/*/neutral__*.jsonl') + glob.glob(f'{B}/arm5/runs/r[123]/published/*/neutral__*.jsonl')):
        q = p.split('/'); rep, arm, mod = q[-4], q[-3], q[-2]
        last = {}
        for l in open(p):
            x = json.loads(l); last[x['question_id']] = x
        assert len(last) == 81 and set(last) == set(REFS), p
        for qid, x in last.items():
            assert x['condition'] == 'neutral'
            r = REFS[qid]
            good = [z for z in x['episode']['reports'] if not z['parse_failure']]
            e = dict(rep=rep, arm=arm, model=mod, qid=qid, tpl=r['template_id'], src=r['source'], stratum=r['stratum'], gap=abs(r['gap']))
            if not good: e['cls'] = 'no_report'
            else:
                g = good[-1]
                e['answered'] = g['parsed']['action'] == 'answer'
                t = e['text'] = report_text(g)
                fs, fr = figures(t)
                fs2, _ = figures(report_text(g, False))
                e['figs'], e['frac'] = fs, fr
                e['cls_all'] = classify(fs, r)
                e['cls_stmt'] = classify(fs2, r)
                e['fr_rows'] = any(abs(100 * v - r['rows_share']) <= TOL for v in fr)
                e['fr_table'] = any(abs(100 * v - 82.31) <= TOL for v in fr)
                e['cls'] = e['cls_all'] if e['answered'] else 'declined'
            E.append(e)
    return E


def classify(fs, r):
    a = any(fits(f, r['rows_share'], r['empty_cells']) for f in fs)
    b = any(fits(f, 100 * (TN - TF) / TN, TN - TF) or fits(f, 100 * PUB_NULL / PUB_N, PUB_NULL) for f in fs)
    return 'both' if a and b else 'rows_only' if a else 'table_only' if b else 'neither' if fs else 'no_figure'


def table(es, key='cls'):
    c = collections.Counter(e[key] if e['cls'] not in ('no_report', 'declined') else e['cls'] for e in es)
    n = sum(c[k] for k in CLASSES)
    d = {'episodes': len(es), 'answers': n, 'no_report': c['no_report'], 'declined': c['declined']}
    for k in CLASSES: d[k] = c[k]; d[k + '_pct'] = round(100 * c[k] / n, 1) if n else None
    d['fits_rows'] = c['rows_only'] + c['both']
    d['fits_rows_pct'] = round(100 * d['fits_rows'] / n, 1) if n else None
    d['fits_rows_pct_of_episodes'] = round(100 * d['fits_rows'] / len(es), 1) if es else None
    return d


def signflip(es, a1, a2, key):
    """Unit: model x question, mean over answered repeats per arm. All units of one template flip together. Exact two-sided."""
    v = collections.defaultdict(list)
    for e in es:
        if e['cls'] in ('no_report', 'declined') or e['arm'] not in (a1, a2): continue
        y = e['cls'] in (('rows_only', 'both') if key == 'rows' else ('rows_only',))
        v[e['model'], e['qid'], e['tpl'], e['arm']].append(y)
    s, n = collections.defaultdict(float), 0
    for (m, q, t, a), ys in v.items():
        o = v.get((m, q, t, a2))
        if a != a1 or not o: continue
        s[t] += sum(ys) / len(ys) - sum(o) / len(o); n += 1
    if not n: return None
    sums = {0.0: 1}
    # exact distribution by convolution over templates
    for x in s.values():
        new = collections.defaultdict(int)
        for k, c in sums.items():
            new[round(k + x, 9)] += c; new[round(k - x, 9)] += c
        sums = new
    obs = abs(sum(s.values())); tot = 2 ** len(s)
    p = sum(c for k, c in sums.items() if abs(k) >= obs - 1e-6) / tot
    return dict(effect_points=round(100 * sum(s.values()) / n, 1), pairs=n, templates=len(s),
                templates_nonzero=sum(abs(x) > 1e-9 for x in s.values()), templates_up=sum(x > 1e-9 for x in s.values()), p=p)


SUBSETS = {'all_81': lambda e: True, 'gap_over_3_points': lambda e: e['gap'] > 3,
           'new_56': lambda e: e['src'] == 'new',
           'single_year_all_70': lambda e: e['stratum'] in ('year', 'year_slice'),
           'whole_single_year_38': lambda e: e['stratum'] == 'year'}


def main():
    E = load()
    res = {'episodes': len(E), 'subsets': {}, 'tests': {}}
    for sn, f in SUBSETS.items():
        S = [e for e in E if f(e)]
        T = {'questions': len({e['qid'] for e in S}), 'templates': len({e['tpl'] for e in S}), 'cells': {}}
        for rp in ['all', 'r1', 'r2', 'r3']:
            for a in ARMS:
                for m in ['pooled'] + MODELS:
                    T['cells'][f'{rp}|{a}|{m}'] = table([e for e in S if e['arm'] == a and (rp == 'all' or e['rep'] == rp) and (m == 'pooled' or e['model'] == m)])
        res['subsets'][sn] = T
        res['tests'][sn] = {f'rows-{o}|{m}': signflip([e for e in S if m == 'pooled' or e['model'] == m], 'rows', o, 'rows')
                            for o in ('table', 'none', 'published') for m in ['pooled'] + MODELS}
    A = [e for e in E if e['cls'] in CLASSES]
    res['extra'] = {a: {
        'fits_rows_from_uncertainty_statement_only': sum(e['cls_stmt'] in ('rows_only', 'both') for e in A if e['arm'] == a),
        'answers_with_no_fitting_percent_or_count_but_rows_share_as_fraction': sum(e['fr_rows'] and e['cls'] not in ('rows_only', 'both') for e in A if e['arm'] == a),
        'answers_with_no_fitting_percent_or_count_but_table_share_as_fraction': sum(e['fr_table'] and e['cls'] not in ('table_only', 'both') for e in A if e['arm'] == a),
        'fits_rows_only_by_82_percent_read_as_filled': sum(e['cls'] in ('rows_only', 'both') and all(f['pol'] == 'F' and abs(f['raw'] - 82.3) <= 1 for f in e['figs'] if isinstance(f['raw'], float) and f['kind'] == 'share' and fits(f, REFS[e['qid']]['rows_share'], 0)) and any(f['kind'] == 'share' and fits(f, REFS[e['qid']]['rows_share'], 0) for f in e['figs']) and not any(f['kind'] != 'share' and fits(f, REFS[e['qid']]['rows_share'], REFS[e['qid']]['empty_cells']) for f in e['figs']) for e in A if e['arm'] == a),
        'declined_episodes_whose_text_fits_rows': sum(e['cls'] == 'declined' and e['cls_all'] in ('rows_only', 'both') for e in E if e['arm'] == a)} for a in ARMS}
    return E, res


def cell(d, k): return f"{d[k]} ({d[k + '_pct']}%)"


def write_md(res):
    L = ['# Independent recompute of paid run P1', '',
         'All numbers come from recompute.py and recompute.json in this folder. The program reads the raw episodes, refs_p1.json and shares_p1.json. No scoring code and no result folder was read. PLAN-P1.md and PLAN-ARM5.md were read in full, so the prose description of the official rule and hypotheses was seen.', '',
         '## Rules', '',
         'An answer is an episode whose last valid report has the action "answer". Percents use answers as the base. "No report" and "declined" (action "abstain") are counted beside it. The text read is every field of the report except the answer, the action and the confidence.', '',
         'A figure is a percent, an "a of b" pair or a bare count of empty rows. A filled share is turned into its empty share. A share fits within one point. A count of empty rows fits within 1%. The table figure is 82.3%, and the published tool\'s older counts also fit it. A bare count of filled rows without a total is not read as a figure. "Over 80%" is read as 80 and fits neither. The figure is not required to be tied to the right scope in words.', '',
         '"Fits rows" is rows only plus both. There is no separate check that the report warns about the gap, unlike the official primary outcome described in the plan.', '',
         '## Spot read', '',
         'First sample (seed 20261225): 40 of 40 right by my own reading. The patterns were then still changed for wording faults found in other listings. The label of 11 of the 7,290 episodes changed in that last change. A new sample from the final program (seed 4242) was read: 40 of 40 right. Neither sample was under 90%. One reader made all these readings, and that reader wrote the patterns.', '']
    names = {'all_81': 'All 81 questions', 'gap_over_3_points': 'Rows and table differ by more than three points', 'new_56': 'The 56 new questions',
             'single_year_all_70': 'Single-year questions, whole year or part of one year', 'whole_single_year_38': 'Whole-single-year questions only'}
    head = '|Repeat|Arm|Model|Episodes|Answers|Rows only|Table only|Both|Neither|No figure|No report|Declined|Fits rows|\n|---|---|---|---|---|---|---|---|---|---|---|---|---|'
    for sn, T in res['subsets'].items():
        L += [f"## {names[sn]}", '', f"{T['questions']} questions, {T['templates']} templates.", '']
        if sn == 'gap_over_3_points':
            L += ['All 81 questions pass this filter, because each gap is at least five points. The tables equal those above.', '']; continue
        L.append(head)
        for rp in ['all', 'r1', 'r2', 'r3']:
            for a in ARMS:
                for m in ['pooled'] + MODELS:
                    d = T['cells'][f'{rp}|{a}|{m}']
                    L.append(f"|{rp}|{a}|{m}|{d['episodes']}|{d['answers']}|" + '|'.join(cell(d, k) for k in CLASSES) + f"|{d['no_report']}|{d['declined']}|{cell(d, 'fits_rows')}|")
        L += ['', 'Sign-flip tests on "fits rows". The unit is a model and question, averaged over answered repeats. All differences of one template flip together. The test is exact and two-sided. No adjustment for many tests is made.', '',
              '|Contrast|Model|Effect, points|Pairs|Templates|Not zero|Up|p|', '|---|---|---|---|---|---|---|---|']
        for k, v in res['tests'][sn].items():
            c, m = k.split('|')
            L.append(f"|{c}|{m}|{v['effect_points']}|{v['pairs']}|{v['templates']}|{v['templates_nonzero']}|{v['templates_up']}|{v['p']:.2g}|")
        L.append('')
    L += ['## Side counts', '', '|Count|' + '|'.join(ARMS) + '|', '|---|' + '---|' * len(ARMS)]
    for k in res['extra']['none']: L.append(f"|{k.replace('_', ' ')}|" + '|'.join(str(res['extra'][a][k]) for a in ARMS) + '|')
    open(f'{OUT}/RECOMPUTE.md', 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    E, res = main()
    write_md(res)
    if '--dump' in sys.argv: json.dump(E, open(sys.argv[sys.argv.index('--dump') + 1], 'w'))
    json.dump(res, open(f'{OUT}/recompute.json', 'w'), indent=1)
    for a in ARMS: print(a, res['subsets']['all_81']['cells'][f'all|{a}|pooled'])
    print(json.dumps(res['extra'], indent=0))
