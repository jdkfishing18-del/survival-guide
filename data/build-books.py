"""Packs US government trade manuals (public domain) into one small file the phone can search by words."""
import collections, json, math, re, struct, sys, time, urllib.parse, urllib.request, zlib
UA = {'User-Agent': 'BlackoutAI-data-build/1.0 (github.com/jdkfishing18-del/survival-guide)'}
def get(u):
    for n in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=90).read()
        except Exception as e: err = e; time.sleep(5 * (n + 1))
    raise err
# Picked by hand: only books that help regular people build and fix things.
PICK = {
 'UsArmyEngineerCarpentry1995': 'Army carpentry manual', 'UsArmyEngineerCarpentryI1995': 'Army carpentry course 1', 'UsArmyEngineerCarpentryIi1995': 'Army carpentry course 2', 'UsArmyEngineerCarpentryIii1995': 'Army carpentry course 3',
 'UsArmyEngineerBuildersHardware1992': 'Army builders hardware course', 'UsArmyEngineerDesignFormsForConcreteWall2006': 'Army concrete wall forms course',
 'UsArmyMechanicWheeledVehicleBrakeSystems': 'Army brake systems course', 'UsArmyMechanicWheelVehicleSteeringSystems': 'Army steering systems course', 'UsArmyMechanicWheelVehiclesFuelExhaustSystems': 'Army fuel and exhaust course',
 'UsArmyMechanicPrinciplesGasDieselFuelSystems': 'Army gas and diesel fuel systems course', 'UsArmyMechanicWheeledVehicleElectricalSystemsI': 'Army vehicle electrical course 1', 'UsArmyMechanicWheelVehicleElecricalSystemsIi': 'Army vehicle electrical course 2',
 'UsArmyMechanicWheelVehicleClutchesTransTransfer': 'Army clutch and transmission course', 'UsArmyMechanic-wheelVehDriveLinesAxlesSuspension': 'Army axles and suspension course',
 'UsArmyMachinistBandSawOperationsEd.8': 'Army band saw course', 'UsArmyMachinistFundamentals-machineTools1996': 'Army machine tools manual', 'UsArmyMachinistLatheOperationsEd.8': 'Army lathe course', 'UsArmyMachinistMillingMachineOperations1998': 'Army milling machine course', 'UsArmyMachinistPrecisionMeasuringGaging': 'Army precision measuring course', 'UsArmyMachinistShopSafetyEd.9': 'Army shop safety course',
 'UsArmyPlumbingIiWaterSupply': 'Army water supply plumbing course', 'UsArmyPlumbingIiiWasteSystems': 'Army waste plumbing course', 'UsArmyPlumbingIvPlumbingFixtures': 'Army plumbing fixtures course', 'UsArmyPlumbingPipe-fittingSewerage2001': 'Army plumbing manual', 'UsArmyPlumbingVRepairValveFixtureControlDevices': 'Army valve and fixture repair course', 'UsArmyPlumbingViClearWasteSys.Stoppages': 'Army clogged drain course',
 'UsArmyWeldingOperationsI': 'Army welding course 1', 'UsArmyWeldingOperationsIi': 'Army welding course 2', 'UsArmyWeldingTheory': 'Army welding theory course'}
def files(item):
    m = json.loads(get('https://archive.org/metadata/' + item)); return [f['name'] for f in m['files'] if f['name'].endswith('_djvu.txt')]
def base(f): return re.sub(r'_djvu\.txt$', '', f)
def nice(f):
    if base(f) in PICK: return PICK[base(f)]
    m = re.search(r'Module (\d+) ?- ?(?:Introduction to )?(.*)', base(f)); return f'Navy electronics book {int(m[1])}: ' + m[2].replace('%27', "'") if m else {'navblu': 'Navy blueprint reading'}.get('navblu' if 'lueprint' in f else '', 'Navy welding handbook')
def stem(w):
    if w.endswith('ies') and len(w) > 4: return w[:-3] + 'y'
    if len(w) > 4: w = re.sub(r'(ing|ed|es|s)$', '', w)
    elif len(w) == 4 and w.endswith('s') and not w.endswith('ss'): w = w[:-1]
    return w[:-1] if len(w) > 3 and w.endswith('e') else w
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
        if re.search(r'answer (key|sheet)|review (your )?answers|select the (one )?(best|correct)|lesson .{0,30}practice exercise|subcourse|nonresident|examinee|enrollment|self-addressed|which of the following|in answering questions|learning objective|distribution (restriction|statement)|supersedes|this (chapter|lesson|section) (introduces|covers|describes|will)|student should|after completing|upon completion|^Q\d|\bQ\d+\.|^\d+-\d+\. (what|which|when|how|who|where)\b|\bA\. .{3,80} B\. .{3,80} C\. |true or false|appendix|table of contents|army correspondence|fort (lee|knox|eustis)|aberdeen', p, re.I): continue
        out.append(p)
    return out
chunks = []; books = []
def add(name, text):
    head = text[:60000]
    if re.search(r'©|copyright(ed)?\s+(material|by|19|20|\()', text, re.I) and not re.search(r'unlimited|public property|approved\s+for\s+public', head, re.I): print('  note, mentions copyright:', name); return
    cur = ''; last = ''; n0 = len(chunks)
    for p in clean(text):
        if p.startswith('## '): last = p[3:].strip().capitalize(); continue
        if len(cur) + len(p) > 1150 and len(cur) > 350: chunks.append((len(books), last, cur)); cur = ''
        cur += (' ' if cur else '') + p
        while len(cur) > 1500: e = cur.rfind('. ', 300, 1200); e = e if e > 0 else 1200; chunks.append((len(books), last, cur[:e + 1])); cur = cur[e + 1:].strip()
    if len(cur) > 200: chunks.append((len(books), last, cur))
    if len(chunks) - n0 < 6: del chunks[n0:]; print('  skipped, too little text:', name); return
    books.append(name); print('  +', name, len(chunks) - n0, flush=True)
for item, pick in [('MManuals', lambda f: base(f) in PICK or re.search(r'^(Us)?Navy.*(Blueprint|WeldingMaterials)', f, re.I)), ('NEETSModules', lambda f: not re.search(r'Module (11|12|15|18|20|23|24)', f))]:
    F = files(item); L = [f for f in F if pick(f)]; print(item, len(L), flush=True)
    if item == 'MManuals': print('not found:', [k for k in PICK if k + '_djvu.txt' not in F])
    for f in L:
        try: add(nice(f), get(f'https://archive.org/download/{item}/{urllib.parse.quote(f)}').decode('utf-8', 'replace'))
        except Exception as e: print('  failed', f, repr(e))
# same words twice (two scans of one manual) are dropped
seen = set(); C = []
for b, h, t in chunks:
    k = ' '.join(words(t)[:14])
    if k in seen: continue
    if re.search(r'fahrenheit|glossary|preface|contents|list of|exercise|abbreviat|noncommission|figures|tables|self-check|solutions|references|index|^[a-z]{1,2} ', h, re.I) and not re.search(r'\b(remove|turn|install|place|push|replace|tighten)\b.*\b(remove|turn|install|place|push|replace|tighten)\b', t, re.I): continue
    if re.search(r'fill in the blanks|if your responses|answers are provided|^\d+\. (define|list|state|describe|explain)\b|\b(state|list|define|identify) the\b.*\b(state|list|define|identify) the\b', t, re.I): continue
    if len(re.findall(r'(?<=[a-z]) the \w+ (?:of|that|which|formed|used)', t)) > 5 and t.count('. ') < 4: continue   # glossary pages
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
