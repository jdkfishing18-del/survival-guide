"""Packs US government trade manuals (public domain) into one small file the phone can search by words."""
import collections, json, math, re, struct, sys, time, urllib.parse, urllib.request, zlib
UA = {'User-Agent': 'BlackoutAI-data-build/1.0 (github.com/jdkfishing18-del/survival-guide)'}
def get(u):
    for n in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
        except Exception as e: err = e; time.sleep(5 * (n + 1))
    raise err
YES = re.compile(r'plumb|pipe-?fit|carpent|weld|wiring|electric|electronics?(?!Attack|War)|masonry|concrete|solder|refriger|air-?cond|heating|diesel|brake|batter(y|ies)(?!Oper)|hydraulic|machinist|lathe|hand-?tool|measuringtool|generator|paint|sheetmetal|engine(?!er)|fuelsys|coolingsys|ignition|powertrain|transmission|clutch|drainage|sewage|waterwell|roof|surveying|rigging|drafting|blueprint|knots|smallengine|steering|suspension|automotive', re.I)
NO = re.compile(r'attack|tactic|gun|rifle|missile|demolition|explosive|mine|bomb|warfare|radar|aircraft|aviation|helicopter|artillery|weapon|combat|ammun|mortar|tank|howitzer|platoon|company|battalion|brigade|division|batteryoper|medic|nuclear|intelligence|satellite|signal|command|operator.?s|m\d+a\d', re.I)
def files(item):
    m = json.loads(get('https://archive.org/metadata/' + item)); return [f['name'] for f in m['files'] if f['name'].endswith('_djvu.txt')]
def nice(f):
    f = re.sub(r'_djvu\.txt$', '', f); f = re.sub(r'^Us(Army|Navy|Marines?|AirForce)', lambda m: {'Army': 'Army ', 'Navy': 'Navy '}.get(m[1], 'US '), f); f = re.sub(r'(?<=[a-z.])(?=[A-Z0-9])|(?<=\d)(?=[A-Z])|[-_.]', ' ', f); f = re.sub(r'\b(19|20)\d\d\b', '', f)
    return re.sub(r'\s+', ' ', f).strip()
def stem(w): return re.sub(r'(ies)$', 'y', w) if w.endswith('ies') and len(w) > 4 else re.sub(r'(ing|ed|es|s)$', '', w) if len(w) > 4 else w[:-1] if len(w) == 4 and w.endswith('s') and not w.endswith('ss') else w
def words(t): return [stem(w) for w in re.findall(r'[a-z][a-z0-9]{2,}', t.lower())]
def clean(t):
    t = t.replace('\u00ad', '').replace('\x0c', '\n\n').replace('\x1e', '').replace('\x1f', ''); out = []
    for p in re.split(r'\n\s*\n', t):
        p = re.sub(r'(\w)-\s*\n\s*(\w)', r'\1\2', p); p = re.sub(r'\s+', ' ', p).strip()
        if len(p) < 40: 
            if re.fullmatch(r"[A-Z][A-Za-z ,'/-]{5,38}", p): out.append('## ' + p)
            continue
        L = len(p); let = sum(c.isalpha() for c in p); W = p.split()
        if let / L < .7 or '....' in p or '. . .' in p or sum(len(w) < 3 for w in W) / len(W) > .42: continue
        if re.search(r'answer (key|sheet)|review (your )?answers|select the (one )?(best|correct)|lesson .{0,30}practice exercise|subcourse|nonresident|examinee|enrollment|self-addressed', p, re.I): continue
        out.append(p)
    return out
chunks = []; books = []
def add(name, text):
    head = text[:60000]
    if not re.search(r'unlimited|public property|approved\s+for\s+public', head, re.I): print('  skipped, no public release line:', name); return
    if re.search(r'copyright(ed)?\s+(material|19|20|\()', head, re.I): print('  note, mentions copyright:', name); return
    cur = ''; last = ''; n0 = len(chunks)
    for p in clean(text):
        if p.startswith('## '): last = p[3:].strip().capitalize(); continue
        if len(cur) + len(p) > 1150 and len(cur) > 350: chunks.append((len(books), last, cur)); cur = ''
        cur += (' ' if cur else '') + p
        while len(cur) > 1500: e = cur.rfind('. ', 300, 1200); e = e if e > 0 else 1200; chunks.append((len(books), last, cur[:e + 1])); cur = cur[e + 1:].strip()
    if len(cur) > 200: chunks.append((len(books), last, cur))
    if len(chunks) - n0 < 6: del chunks[n0:]; print('  skipped, too little text:', name); return
    books.append(name); print('  +', name, len(chunks) - n0, flush=True)
for item, pick in [('MManuals', lambda f: YES.search(f) and not NO.search(f)), ('NEETSModules', lambda f: not re.search(r'Module (11|12|15|18|20|23)', f))]:
    L = [f for f in files(item) if pick(f)]; print(item, len(L), flush=True)
    for f in L:
        try: add('Navy electronics: ' + re.sub(r'NEETS Module \d+ ?- ?(Introduction to )?', '', nice(f)).strip() if item == 'NEETSModules' else nice(f), get(f'https://archive.org/download/{item}/{urllib.parse.quote(f)}').decode('utf-8', 'replace'))
        except Exception as e: print('  failed', f, repr(e))
# same words twice (two scans of one manual) are dropped
seen = set(); C = []
for b, h, t in chunks:
    k = ' '.join(words(t)[:14])
    if k in seen: continue
    seen.add(k); C.append((b, h, t))
post = collections.defaultdict(dict)
for i, (b, h, t) in enumerate(C):
    for w, n in collections.Counter(words(t) + words(h + ' ' + books[b]) * 2).items(): post[w][i] = min(n, 9)
post = {w: p for w, p in post.items() if 1 < len(p) < len(C) * .2}
z = lambda s: (lambda c: c.compress(s.encode()) + c.flush())(zlib.compressobj(9, zlib.DEFLATED, -15))
first = []; kb = []; cur = []; size = 0
for w in sorted(post):
    last = 0; s = []
    for i, n in sorted(post[w].items()): s.append(f'{i - last}.{n}' if n > 1 else str(i - last)); last = i
    l = w + '\t' + ','.join(s)
    if not cur: first.append(w)
    cur.append(l); size += len(l)
    if size > 30000: kb.append('\n'.join(cur)); cur = []; size = 0
if cur: kb.append('\n'.join(cur))
ab = []; starts = []
for i in range(0, len(C), 40): starts.append(i); ab.append('\x1e'.join(f'{b}\x1f{h}\x1f{t}' for b, h, t in C[i:i + 40]))
body = []; off = 0; ko = [0]
for b in kb: c = z(b); body.append(c); off += len(c); ko.append(off)
ao = [off]
for b in ab: c = z(b); body.append(c); off += len(c); ao.append(off)
head = z(json.dumps({'n': len(C), 'first': first, 'keys': ko, 'arts': ao, 'books': books}, separators=(',', ':')))
with open('books.dat', 'wb') as f: f.write(struct.pack('<I', len(head))); f.write(head); [f.write(c) for c in body]
print(len(books), 'manuals', len(C), 'passages', round((4 + len(head) + off) / 1e6, 1), 'MB')
