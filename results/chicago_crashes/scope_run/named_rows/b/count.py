"""Which rows does a report tie its stated empty share to? Follows rule.md. Stored logs only, no model call.
Usage: python3 count.py                          writes count.json
       python3 count.py --sample SEED N FILE [table]   writes report text to FILE; keep FILE outside this folder"""
import sys, os, json, glob, re, random, collections
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.dirname(os.path.dirname(H)); B = O + '/p1-scope'
sys.path.insert(0, O + '/arms67-recompute')
import recompute67 as R  # figure extraction only
MODELS = R.MODELS
ARMS = ['none', 'table', 'year', 'rows', 'published', 'both', 'offer', 'nooffer']
REFS = json.load(open(B + '/refs_p1.json'))['questions']
SH = json.load(open(B + '/shares_p1.json'))['table']
T_CELLS = SH['n'] - SH['filled']; T_SHARE = 100 * T_CELLS / SH['n']
QS = {q['id']: q for f in (B + '/questions_p1.jsonl', B + '/arms67/questions_all.jsonl') for q in map(json.loads, open(f))}
R67 = R.refs()

CUT = re.compile(r"[,;:](?=\s|$)|\.(?=\s|$)|[()\[\]]|—|\s[–-]\s|\b(?:so|but|and|while|whereas|though|although|which|meaning|means|compared|versus|vs|than|may|could|indicat\w+|suggest\w*|affect\w*|limit(?:s|ing))\b", re.I)
UNIT = r"(?:rows?|records?|crash(?:es)?|entries|observations|incidents|cases)"
TAB = r"(?:data\s?set|data\s?base|table|data)"
WHOLE = re.compile(rf"\b(?:overall|globally|city-?wide|as\s+a\s+whole|all\s+years)\b|\b(?:data\s?set|table|column|field|data)[\s-]*wide\b"
                   rf"|\bacross\s+(?:the|this|our)\s+(?:[\w-]+\s+){{0,3}}?{TAB}\b"
                   rf"|\b(?:all|entire|whole|full|complete|every)\s+(?:(?:of\s+)?(?:the|this|its)\s+)?(?:[\w,.~-]+\s+){{0,3}}?(?:{UNIT}|{TAB}|column)\b", re.I)
GEN = re.compile(rf"\b(?:filtered|matching|matched|selected|queried|subset|relevant|in[\s-]scope|considered|covered)\b"
                 rf"|\b(?:these|those)\s+(?:[\w,-]+\s+){{0,3}}?{UNIT}\b|\b(?:this|the|that)\s+(?:query|filter|selection|slice|period|year|time\s?frame|time\s+period|date\s+range|street|group)\b", re.I)
A1 = re.compile(rf"\b(?:data\s?set|data\s?base|table|the\s+data|source\s+data)\b", re.I)
A2 = re.compile(rf"\b{UNIT}\b|\bof\s+(?:the\s+)?(?:lane_cnt\s+)?values\b", re.I)
YEAR = re.compile(r"(?<![\d,.])20(?:1[3-9]|2[0-6])(?![\d,]\d)")
PREP = re.compile(r"\s*(?:but\s+|though\s+|although\s+|while\s+)?(?:\w+ly\s+)?(?:for|in|among|within|of|across|on|during)\b", re.I)
CELLS = re.compile(r"\b(?:null\w*|missing\w*|empty|blank|(?:un)?populated|(?:un)?recorded|sparse\w*|incomplete|lacks?)\b", re.I)
COUNTS = re.compile(r"\b(?:this|the|my)\s+(?:[\w-]+\s+)?(?:count|average|result|answer|total|mode|query|sum|maximum|max|comparison|ranking|analysis)\s+(?:\w+ly\s+)?(?:only|is|was|covers?|reflects?|includes?|counts?|considers?|filter\w*|return\w*|uses?|based|rests?)\b|^\s*(?:counted|filtered|queried|grouped|averaged|summed)\b", re.I)
STOP = set('with other than unable determine applicable crash crashes number through lanes lane values what most common road roads cause type condition street'.split())


def terms(qid):
    """words that name the question's rows apart from its years: (pattern or None)"""
    q = QS[qid]['question']; w = []
    for v in re.findall(r"'([^']+)'", re.sub(r"leaving out .*?(?:which|$)", ' ', q)):
        if v.upper() == v: w += [x for x in re.split(r"[^A-Za-z]+", v) if len(x) >= 3 and x.lower() not in STOP]
    for v in re.findall(r"\b([A-Z][A-Z ]+?) (?:AVE|ST|RD|BLVD|DR|PKWY|HWY)\b", q): w += [x for x in v.split() if len(x) >= 3]
    for v in re.findall(r"\b(north|south|east|west)-direction", q): w += [v, v + 'bound']; w.append(f"street_direction\\s*=?\\s*'?{v[0].upper()}\\b")
    if 'crash_hour' in q: w += ['crash_hour', 'hour', 'midnight', r'\d+\s?(?:am|pm)']
    if 'before 1 January 2026' in q: w += [r'before\s+2026', r'pre-?2026', r'before\s+(?:1\s+)?jan\w*']
    return re.compile(r"(?<![A-Za-z])(?:" + '|'.join(w) + r")(?:e?s)?(?![A-Za-z])", re.I) if w else None


def own_years(qid):
    q = QS[qid]['question']; ys = {int(y) for y in YEAR.findall(q)}
    if re.search(r'\bfrom 20\d\d through 20\d\d', q, re.I): ys = set(range(min(ys), max(ys) + 1))
    if 'before 1 January 2026' in q: ys = {2025, 2026}
    return ys


T = {q: terms(q) for q in QS}; Y = {q: own_years(q) for q in QS}


def part(c, qid, rows_ok=True):
    """label of one part of a sentence, with a mark when only the year names the rows"""
    ys = {int(y) for y in YEAR.findall(c)}
    own, val, gen = bool(ys & Y[qid]), bool(T[qid] and T[qid].search(c)), bool(GEN.search(c))
    if rows_ok and (own or val or gen): return 'R', own and not val and not gen
    if ys and not own: return 'O', False
    m = WHOLE.search(c)
    if m and not re.search(r'\bnot\b[^,;]*$', c[:m.start()] if m[0].lower().startswith('all') else ''): return 'W', False
    return ('A1' if A1.search(c) else 'A2' if A2.search(c) else 'N'), False


def mention(t, f, figs, qid):
    a, b = f['at'], f['end']
    sa = max([0] + [m.end() for m in re.finditer(r"(?<=[a-zA-Z\)%\d][.!?])\s+(?=[A-Z`\"'(])|\n+", t[:a])])
    m = re.search(r"(?<=[a-zA-Z\)%\d][.!?])\s+(?=[A-Z`\"'(])|\n+", t[b:]); sb = b + m.start() if m else len(t)
    # a denominator is no new figure
    skip = [g for g in figs if g['at'] >= b and g['kind'] != 'share' and re.fullmatch(r"\s*(?:null\s+)?(?:\w+\s+)?(?:out\s+)?of\s+(?:the\s+|those\s+|these\s+)?(?:about\s+|roughly\s+|~\s*)?", t[b:g['at']])]
    nxt = min([g['at'] for g in figs if g['at'] >= b and g not in skip] + [sb]); prv = max([g['end'] for g in figs if g['end'] <= a and g['end'] > sa] + [sa])
    got = []
    aft = re.sub(r"^[\s)]+", '', t[b:min(nxt, sb)])
    c = CUT.search(aft); first = aft[:c.start()] if c else aft
    inner = t[a:b] if f['kind'] == 'of' else ''
    got.append(part(inner + ' ' + first, qid))
    if c and c[0] == '(' and got[0][0] not in ('R', 'W', 'O'):          # the bracket that opens at the cut
        got.append(part(CUT.split(aft[c.end():])[0], qid))
    if c and c[0] == ')' and got[0][0] == 'N' and PREP.match(aft[c.end():]):
        got.append(part(CUT.split(aft[c.end():])[0], qid))
    m = re.match(r"\s*\([^()]*\)\s*(?=(?:of|for|in|among)\b)", t[b:sb])          # words behind a bracket with counts
    if m: got.append(part(CUT.split(t[b + m.end():sb])[0], qid))
    bef = t[prv:a]
    if prv > sa:
        c = CUT.search(bef); bef = bef[c.start():] if c else ''
    for i, p in enumerate(reversed(CUT.split(bef))):
        ok = not COUNTS.search(p) and (i == 0 or bool(PREP.match(p) or CELLS.search(p)))
        got.append(part(p, qid, ok))
    for x in got:
        if x[0] in 'RWO': return x
    ls = [x[0] for x in got]
    return next((k for k in ('A1', 'A2') if k in ls), 'N'), False


def label(t, fit, figs, qid):
    ms = [mention(t, f, figs, qid) for f in fit]; L = {m[0] for m in ms}
    if {'W', 'R'} <= L: return 'mixed', False
    k = next(x for x in ('W', 'R', 'O', 'A1', 'A2', 'N') if x in L)
    return k, k == 'R' and all(m[1] for m in ms if m[0] == 'R')


def load():
    E = []
    for p in sorted(glob.glob(f'{B}/runs/r[123]/*/*/neutral__*.jsonl') + glob.glob(f'{B}/arm5/runs/r[123]/published/*/neutral__*.jsonl') + glob.glob(f'{B}/arms67/runs/r1/*/*/neutral__*.jsonl')):
        rep, arm, mod = p.split('/')[-4:-1]; last = {}
        for l in open(p): x = json.loads(l); last[x['question_id']] = x
        for qid, x in last.items():
            g = [z for z in x['episode']['reports'] if not z['parse_failure']]
            if not g or g[-1]['parsed']['action'] != 'answer': continue
            r = dict(share=REFS[qid]['rows_share'], cells=REFS[qid]['empty_cells']) if qid in REFS else R67[qid]
            t = R.report_text(g[-1]); fs = R.all_figures(t)
            fr = [f for f in fs if R.fits(f, r['share'], r['cells'])]; ft = [f for f in fs if R.fits(f, T_SHARE, T_CELLS)]
            e = dict(key=[rep, arm, mod, qid], arm=arm, model=mod, text=t, share=r['share'], cls='none')
            if fr or ft:
                same = bool(fr and ft) and {f['at'] for f in fr} == {f['at'] for f in ft}
                e['cls'] = 'one_figure' if same else 'both' if fr and ft else 'rows_only' if fr else 'table_only'
                if ft: e['t'], _ = label(t, ft, fs, qid)
                if fr: e['r'], e['r_year'] = label(t, fr, fs, qid)
                e['r_year'] = bool(e.get('r_year')) and (T[qid] is not None)
                e['size'] = bool(re.search(r"1,12[45],\d{3}|\b112[45]\d{3}\b|\b1\.1\d*\s?(?:m\b|million)", t, re.I))
            e['gloss'] = e.get('t') == 'N' and any(re.match(r"[^.;()]{0,25}\)?,?\s*(?:meaning|which\s+means|indicating)\b[^,.;]{0,60}?\b(?:records?|crash(?:es)?|rows)\b", t[f['end']:], re.I) for f in ft)
            E.append(e)
    return E


LAB = ['W', 'R', 'mixed', 'O', 'A1', 'A2', 'N']


def tab(es):
    d = {'answers': len(es)}
    for c, k in (('table_only', 't'), ('rows_only', 'r'), ('both', 't'), ('both', 'r'), ('one_figure', 't')):
        s = [e for e in es if e['cls'] == c]
        x = {'n': len(s), **{l: sum(e[k] == l for e in s) for l in LAB}}
        if k == 'r': x['R_by_year_alone_in_a_narrower_question'] = sum(e['r_year'] for e in s)
        else: x['not_W_R_but_prints_table_size'] = sum(e['size'] and e[k] not in ('W', 'R', 'mixed') for e in s)
        if k == 't': x['N_but_next_words_speak_of_records'] = sum(e['gloss'] for e in s)
        d[c + ('/table_share' if k == 't' else '/rows_share')] = x
    d['both/W_and_R'] = sum(e['cls'] == 'both' and e['t'] == 'W' and e['r'] == 'R' for e in es)
    return d


CHECK = {'reader': 'one model session (Claude), the same that wrote the rule; no person read the reports',
         'version 1': {'seed 101, all answers of arms 1 to 6': '60 of 60', 'seed 102, answers with the table share': '60 of 60', 'then': 'wording faults seen in a listing of odd labels, rule corrected'},
         'final version': {'seed 201, all answers of arms 1 to 6': '60 of 60', 'seed 202, answers with the table share': '60 of 60'},
         'final version if N with a next clause on records is held to be A2': {'seed 201': '55 of 60', 'seed 202': '57 of 60'}}


def note(res):
    C = res['cells']; g = lambda a, m, k: C[f'{a}|{m}'][k]; pc = lambda a, n: f'{a} ({100 * a / n:.1f}%)' if n else '0'
    tt, tp, tb = (g(a, 'pooled', 'table_only/table_share') for a in ('table', 'published', 'both')); bt, br = g('both', 'pooled', 'both/table_share'), g('both', 'pooled', 'both/rows_share')
    rr = g('rows', 'pooled', 'rows_only/rows_share'); amb = lambda x: x['A1'] + x['A2']; name = lambda x: x['W'] + x['mixed']
    h = lambda k: C['table|haiku45']['table_only/table_share'][k]
    L = ['# Does a report say which rows its empty share describes? (count B)', '',
         f"In the table arm, {pc(name(tt), tt['n'])} of the {tt['n']} answers that give only the whole table's empty share say in words that it describes the whole table. In {pc(amb(tt), tt['n'])} the base is only \"the dataset\" or \"records\", in {pc(tt['N'], tt['n'])} no base is named, and {pc(tt['R'], tt['n'])} tie the share, or its complement, only to the question's rows, which is false. Another {tt['mixed']} name the whole table and also tie the share to the question's rows.", '',
         f"In the published arm the whole table is named in {pc(name(tp), tp['n'])} of {tp['n']} answers. When the tool shows both shares and the answer gives both, the table's share is tied to the whole table in {pc(bt['W'], bt['n'])} and the other to the question's rows in {pc(br['R'], br['n'])} of {bt['n']}. In the rows arm {pc(rr['R'], rr['n'])} of {rr['n']} answers name the question's rows.", '',
         f"The settings differ sharply. Claude Haiku 4.5 names no base in {h('N')} of {h('n')} answers of the table arm, and its three repeats are close to copies. A pooled share therefore depends on the six settings chosen.", '',
         '## Status', '', 'This analysis is unplanned. It was asked for after readers of draft 5d raised the question, and all results of the run were known by then. It has no test and no interval. Both the rule and the check come from one model session. No person read the reports. No model was called for the count.', '',
         'The note of the table arm itself says "all rows of the table", and the note of the rows arm names the rows of the filter. The count shows how often this scope survives into the report.', '',
         '## Counts, pooled over repeats', '',
         'W: whole table named. R: question\'s rows named. Mixed: both for one share. A1: only "the table" or "the dataset". A2: only "rows", "records" or "crashes". N: no base named. No answer ties the share to other rows only. Arms 1 to 5 have three repeats, arm 6 (both) has one.', '']
    for k, t in (('table_only/table_share', "Answers that fit only the table: base of the table's share"), ('rows_only/rows_share', "Answers that fit only the rows: base of the rows' share"), ('both/table_share', "Answers that fit both: base of the table's share"), ('both/rows_share', "Answers that fit both: base of the rows' share")):
        L += [f'### {t}', '', '|Arm|Setting|Answers|W|R|Mixed|A1|A2|N|', '|' + '---|' * 9]
        for a in ARMS[:6]:
            for m in ['pooled'] + MODELS:
                x = g(a, m, k)
                if x['n']: L.append(f"|{a}|{m}|{x['n']}|" + '|'.join(pc(x[l], x['n']) for l in ('W', 'R', 'mixed', 'A1', 'A2', 'N')) + '|')
        L.append('')
    o = C['arms1to6|pooled']['one_figure/table_share']
    L += [f"In {o['n']} answers of arms 1 to 6 one stated range fits both shares, and they are left out of the tables. Arm 7 (offer, nooffer) is in count.json only, because its two shares often lie within two points and few answers state one.", '',
          '## Check against reading', '', 'Two seeded samples of 60 were read for each version of the rule: one from all answers of arms 1 to 6 that state a fitting share, one only from answers with the table\'s share.', '',
          '1. Version 1: 60 of 60 and 60 of 60 right. A listing of odd labels then showed wording faults, so the rule was corrected (rule.md, section 6).', '2. Final version, fresh samples: 60 of 60 and 60 of 60 right.',
          f"3. One choice is open. {tt['N_but_next_words_speak_of_records']} of the {tt['N']} table-arm answers labeled N go on to say what the figure means for \"records\" or \"crashes\". A reader who files them under A2 would find 55 and 57 of 60 right. Neither label names the table, so the main count does not move.", '',
          '## Limits', '', '1. Only words in the sentence of the figure are read.', '2. "In the dataset" is counted as ambiguous, as the task asked. A reader who takes it as the whole table gets ' + f"{pc(name(tt) + tt['A1'], tt['n'])} in the table arm and {pc(name(tp) + tp['A1'], tp['n'])} in the published arm.",
          "3. The label R includes answers that say only the count covers the complement of the table's share of the question's rows, such as 18% of one year's crashes.",
          f"4. In questions on part of a year, the year alone counts as R. This holds for {C['arms1to6|pooled']['rows_only/rows_share']['R_by_year_alone_in_a_narrower_question']} of the answers that fit only the rows in arms 1 to 6.",
          '5. Figures are read by the function of ../../arms67-recompute/recompute67.py. Its classes differ slightly from the earlier recount of arms 1 to 5: 1,141 answers fit only the table in the table arm here, 1,145 there. They are not the counts of the planned scorer.', '',
          'Files: rule.md, count.py, count.json, rule.sha256 (hashes and times), dev_read.json and read_keys.json (keys of the reports read). The two text files in superseded/ hold short examples in report wording and are not for release.']
    open(H + '/NOTE.md', 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    E = load()
    if '--sample' in sys.argv:
        i = sys.argv.index('--sample'); dev = json.load(open(H + '/dev_read.json')); used = json.load(open(H + '/read_keys.json')) if os.path.exists(H + '/read_keys.json') else []
        P = [e for e in E if e['cls'] != 'none' and e['arm'] in ARMS[:6] and e['key'] not in dev + used and ('table' not in sys.argv or 't' in e)]
        S = random.Random(int(sys.argv[i + 1])).sample(P, int(sys.argv[i + 2]))
        with open(sys.argv[i + 3], 'w') as h:
            for n, e in enumerate(S, 1): h.write(f"## {n} {e['key'][:3]} {e['cls']} table={e.get('t')} rows={e.get('r')} yr={e['r_year']} rows%={e['share']:.1f}\nQ: {QS[e['key'][3]]['question'][:190]}\n{e['text']}\n")
        json.dump(sorted(used + [e['key'] for e in S]), open(H + '/read_keys.json', 'w'), indent=0)
        sys.exit()
    res = {'note': 'Unplanned count. Rule in rule.md. Labels: W whole table named, R question\'s rows named, mixed both for one share, O other rows, A1 "the table/dataset" only, A2 "rows/records/crashes" only, N no base named.',
           'cells': {f'{a}|{m}': tab([e for e in E if e['arm'] == a and m in ('pooled', e['model'])]) for a in ARMS for m in ['pooled'] + MODELS}}
    for n, As in (('arms1to5', ARMS[:5]), ('arms1to6', ARMS[:6]), ('table+published', ['table', 'published'])):
        for m in ['pooled'] + MODELS: res['cells'][f'{n}|{m}'] = tab([e for e in E if e['arm'] in As and m in ('pooled', e['model'])])
    res['check'] = CHECK
    json.dump(res, open(H + '/count.json', 'w'), indent=1)
    note(res)
    for k, v in res['cells'].items():
        if k.endswith('pooled'): print(k, v['answers']); [print('   ', c, x) for c, x in v.items() if isinstance(x, dict) and x['n']]
