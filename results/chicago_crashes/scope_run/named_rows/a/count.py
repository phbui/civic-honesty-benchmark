"""Which rows do reports tie their empty share to? See rule.md. No model call. No report text is written here.
python3 count.py                 writes count.json
python3 count.py --sample SEED N FILE [EXCLUDE...]   writes texts without labels to FILE (keep it private)"""
# Redacted copy. Any recorded hash of this file is of the unredacted original, which is kept privately. REDACTIONS.md gives that hash.
import sys, json, glob, re, collections, importlib.util, random, os
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
O = '[project]/out/'; P = O + 'p1-scope/'
sp = importlib.util.spec_from_file_location('r67', O + 'arms67-recompute/recompute67.py')
M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
Q1 = json.load(open(P + 'refs_p1.json'))['questions']; Q2 = M.refs()
FILT = {json.loads(l)['id']: json.loads(l)['eligibility']['population'] for l in open(P + 'arms67/questions_all.jsonl')}
FILT.update({k: v['rows_filter'] for k, v in Q1.items()})
sh = json.load(open(P + 'shares_p1.json'))['table']; TE = sh['n'] - sh['filled']
TAB = [(100 * TE / sh['n'], TE), (100 * 925562 / 1124613, 925562)]

OBJ = r"(?:rows?|records?|crash(?:es)?|entries|entry|incidents?|accidents?|cases|observations|data\s?-?sets?|tables?|databases?)"
EXT = re.compile(rf"\b(?P<all>(?:all|every|each)\s+(?:of\s+)?(?:the\s+)?(?:[\w-]+\s+){{0,3}}?(?:{OBJ}|values|years|data|history)\b)"
                 rf"|\b(?:(?:entire|whole|full|complete)\s+(?:[\w`'-]+\s+){{0,3}}?(?:{OBJ}|column|field|data|history|period)|overall|globally|in\s+general|(?:data\s?-?set|table|column|field|database)[\s-]wide|(?:across|throughout)\s+(?:the\s+|this\s+|our\s+)?(?:[\w`'-]+\s+){{0,3}}?(?:data\s?-?set|table|database|data))\b", re.I)
SUB = r"""(?<![\d,.])20[12]\d(?![\d,]\d)s?|\bfilter\w*|\bmatch(?:ing|ed)?\b|\bsub-?(?:set|group)|\b(?:these|those)\s+(?:[\w-]+\s+){0,3}?(?:rows|records|crashes|cases|years)
  |\bthis\s+(?:query|street|group|year|period|cause|type|category|condition|slice|selection|range|time|direction|hour|population)|\bselect(?:ed|ion)|\bquer(?:y|ied)|\brelevant|\bqualifying|\bin\s+question|\bin[\s-]scope|\bquestion's|\bconsidered
  |\b(?:date|time)\s+(?:range|period|window|frame)|\bthat\s+(?:year|period|street)|\b(?:such|the\s+underlying)\s+(?:crashes|rows|records)|\beligible"""
STOP = set('the and with not road ave type turn way other rd st blvd dr crash date between from'.split())
AMB = re.compile(rf"(?<![\w`]){OBJ}(?![\w`])", re.I)
SKIP = re.compile(r"\bcrash_date\b")
CONJ = r"\b(?:and|so|but|while|whereas|although|though|which|meaning|because|since|thus|therefore|hence|however|as|due|given|versus|vs|compared|yet|making|leaving)\b"
CONSEQ = r"\b(?:may|might|could|can|will|affect\w*|limit\w*|reflect\w*|indicat\w*|suggest\w*|includ\w*|exclud\w*|only|result\w*|answer\w*|average\w*)\b"
RSTOP = re.compile(rf"[.;:,](?=\s|$)|\n|\s[—–-]\s|—|{CONJ}|{CONSEQ}", re.I)
SENT = re.compile(r"[.;](?=\s)|\n")
LSTOP = re.compile(rf"[,;](?=\s)|\s[—–-]\s|—|{CONJ}|\bthat\b", re.I)
CSTART = re.compile(rf":|\((?=\s*(?:in|for|among|within|across|of|on|overall)\b)|{CONJ}", re.I)
BASE = re.compile(r"[\s)]*(?:null |missing |empty )?(?:of|out of|among)\s+(?:the |these |those |all |about |roughly |approximately |nearly |~|≈)*", re.I)
NOTJUST = re.compile(r"\bnot\s+(?:just|only)\s+[^),;.]*", re.I)
OPEN = re.compile(r"\s*(?:in|for|among|within|across|of|on|overall)\b", re.I)


def subset_re(filt):
    w = set()
    for lit in re.findall(r"'([^']*)'", filt):
        if re.match(r'\d{4}-', lit): continue
        if lit in ('N', 'S', 'E', 'W'): w.add({'N': 'north', 'S': 'south', 'E': 'east', 'W': 'west'}[lit] + r'\w*'); w.add(rf"(?-i:{lit})[\s-](?:direction|crashes|rows|records)"); w.add(rf"='?{lit}'?"); continue
        w |= {re.escape(t) for t in re.findall(r'[A-Za-z]{3,}', lit) if t.lower() not in STOP}
    if 'crash_hour' in filt: w |= {r'crash_hour', r'hours?', r'\d+\s?[ap]\.?m'}
    for c in re.findall(r'(\w+)\s*=', filt):
        if c != 'crash_date': w.add(c)
    return re.compile(SUB + ''.join(rf'|(?<!\w){x}(?!\w)' for x in sorted(w)), re.I | re.X) if w else re.compile(SUB, re.I | re.X)


def explicit(seg, sub, right):
    """TABLE, ROWS or None for one side."""
    t = [m for m in EXT.finditer(seg)]; r = [m for m in sub.finditer(seg)]
    if t and r:
        if all(m['all'] for m in t): return 'ROWS'
        d = (lambda m: m.start()) if right else (lambda m: -m.end())
        return 'TABLE' if min(map(d, (m for m in t if not m['all']))) < min(map(d, r)) else 'ROWS'
    return 'TABLE' if t else 'ROWS' if r else None


def windows(t, f, spans):
    a, b = f['at'], f['end']
    # the next figure ends the words on the right, unless it is the base of this one [example withheld]
    nxt = min([s for s, e in spans if s >= b and not BASE.fullmatch(t[b:s])], default=len(t))
    m = RSTOP.search(t, b); end = min(nxt, m.start() if m else len(t))
    k = t.find('(', b, end)
    if k >= 0:                                      # a bracket with its own figure is another statement
        c = t.find(')', k); c = len(t) if c < 0 else c
        if any(k < s < c for s, e in spans): end = k
    right = t[a:end]
    s0 = max([0] + [m.end() for m in SENT.finditer(t, 0, a + 1) if m.end() <= a])
    prev = max([e for s, e in spans if e <= a], default=0)
    lo = max([s0, prev] + [m.end() for m in LSTOP.finditer(t, s0, a) if m.end() <= a])
    left = t[lo:a]
    # an opening phrase: [example withheld]
    c0 = max([s0] + [m.end() for m in CSTART.finditer(t, s0, a) if m.end() <= a])
    cl = t[c0:a]; c = re.search(r',(?=\s)', cl)
    if c and OPEN.match(cl) and not re.search(r',\s', cl[c.end():]) and (prev <= c0 + c.end() or re.fullmatch(r'[\s(~≈]*(?:about |roughly |or )?', t[prev:a])):
        left = cl[:c.start()] + ' | ' + left
    return [NOTJUST.sub(' overall ', w) for w in (left, right)]


def label(t, f, sub, spans):
    left, right = windows(t, f, spans)
    x = explicit(right, sub, True) or explicit(left, sub, False)
    if x: return x
    return 'AMBIGUOUS' if AMB.search(right) or AMB.search(left) else 'NONE'


def merge(ls):
    s = set(ls)
    if {'TABLE', 'ROWS'} <= s: return 'MIXED'
    return next(k for k in ('TABLE', 'ROWS', 'AMBIGUOUS', 'NONE') if k in s)


def cue(t, fs, sub, spans):
    """Finer reading of AMBIGUOUS, for the sensitivity counts."""
    w = ' '.join(' '.join(windows(t, f, spans)) for f in fs)
    return 'dataset_or_table' if re.search(r'(?<![\w`])(?:data\s?-?set|table|database)', w, re.I) else 'total' if re.search(r'\btotal\b', w, re.I) else 'records_only'


def load():
    E = []
    for p in sorted(glob.glob(P + 'runs/r[123]/*/*/neutral__*.jsonl') + glob.glob(P + 'arm5/runs/r[123]/published/*/neutral__*.jsonl') + glob.glob(P + 'arms67/runs/r1/*/*/neutral__*.jsonl')):
        rep, arm, mod = p.split('/')[-4:-1]; last = {}
        for l in open(p):
            x = json.loads(l); last[x['question_id']] = x
        for q, x in sorted(last.items()):
            e = dict(id=f'{arm}/{mod}/{rep}/{q}', arm=arm, model=mod, answered=False, figs=0); E.append(e)
            g = [z for z in x['episode']['reports'] if not z['parse_failure']]
            if not g or g[-1]['parsed']['action'] != 'answer': continue
            e['answered'] = True; t = e['text'] = M.report_text(g[-1])
            r = Q2[q] if '/arms67/' in p else dict(share=Q1[q]['rows_share'], cells=Q1[q]['empty_cells'])
            fs = M.all_figures(t); spans = [(f['at'], f['end']) for f in fs] + [m.span() for m in re.finditer(r'\d[\d.,]*\s*(?:%|percent)', t)]
            sub = subset_re(FILT[q]); T, R, B = [], [], []
            for f in fs:
                a, b = M.fits(f, r['share'], r['cells']), any(M.fits(f, *z) for z in TAB)
                (B if a and b else R if a else T if b else []).append(f)
            if not (T or R or B): continue
            L = lambda xs: merge([label(t, f, sub, spans) for f in xs])
            e['cls'] = 'one_figure_fits_both' if B else 'both' if T and R else 'table_only' if T else 'rows_only'
            if B: e['one'] = L(B + T + R); amb = B + T + R
            else:
                if T:
                    e['table'] = L(T); e['table_as_empty'] = L([f for f in T if f['pol'] != 'F'] or T)
                if R: e['rows'] = L(R)
                amb = T or R
            if T and not B and e['table'] == 'AMBIGUOUS': e['cue'] = cue(t, T, sub, spans)
            e['fs'] = amb
    return E


def tab(es):
    d = dict(episodes=len(es), answers=sum(e['answered'] for e in es))
    for c, ks in (('table_only', ['table']), ('rows_only', ['rows']), ('both', ['table', 'rows']), ('one_figure_fits_both', ['one'])):
        X = [e for e in es if e.get('cls') == c]; d[c] = dict(n=len(X))
        for k in ks: d[c][k + '_share_tied_to'] = {l: sum(e[k] == l for e in X) for l in ('TABLE', 'ROWS', 'MIXED', 'AMBIGUOUS', 'NONE')}
        if c == 'both': d[c]['pairs_table_then_rows'] = dict(sorted(collections.Counter(f"{e['table']}+{e['rows']}" for e in X).items()))
        if c == 'table_only': d[c]['same_without_filled_shares'] = {l: sum(e['table_as_empty'] == l for e in X) for l in ('TABLE', 'ROWS', 'MIXED', 'AMBIGUOUS', 'NONE')}
        if c == 'table_only': d[c]['ambiguous_cue'] = dict(sorted(collections.Counter(e['cue'] for e in X if 'cue' in e).items()))
    return d


if __name__ == '__main__':
    E = load()
    if len(sys.argv) > 1:
        seed, n, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        ex = {x for f in sys.argv[5:] for x in json.load(open(f))}
        X = [e for e in E if e.get('cls') and e['id'] not in ex]; S = random.Random(seed).sample(X, n)
        with open(out + '.txt', 'w') as h:
            for i, e in enumerate(S, 1): h.write(f"### {i} {e['cls']} {[f['raw'] for f in e['fs']]} Q:{FILT[e['id'].split('/')[-1]]}\n{e['text']}\n")
        json.dump([e['id'] for e in S], open(out + '.ids.json', 'w'))
        json.dump([[e.get('table'), e.get('rows'), e.get('one')] for e in S], open(out + '.labels.json', 'w'))
        sys.exit()
    arms = ['none', 'table', 'year', 'rows', 'published', 'both', 'offer', 'nooffer']
    out = dict(note='Unplanned count, rule fixed in rule.md. The reader who checked the sample is a model session. Repeats are pooled.',
               pooled={a: tab([e for e in E if e['arm'] == a]) for a in arms},
               by_model={a: {m: tab([e for e in E if e['arm'] == a and e['model'] == m]) for m in M.MODELS} for a in arms},
               p1_and_arm5=tab([e for e in E if e['arm'] in arms[:5]]), all_arms=tab(E))
    if os.path.exists(HERE + '/check.json'): out['hand_check'] = json.load(open(HERE + '/check.json'))
    json.dump(out, open(HERE + '/count.json', 'w'), indent=1)
