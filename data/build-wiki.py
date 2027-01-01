"""Packs the most-read English Wikipedia articles (text only) into one file the phone can search.
Text: FineWiki (Hugging Face), from Wikipedia, CC BY-SA 4.0. Popularity: Wikimedia page views."""
import gzip, heapq, io, json, re, struct, sys, unicodedata, urllib.request, zlib
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem
BIG, ALL, SMALL = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])   # full text for BIG, short for ALL, web demo SMALL
fs = HfFileSystem()
def key(s):
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if not '\u0300' <= c <= '\u036f').lower().replace('&', ' and ')
    return re.sub(r'[^a-z0-9+#]+', ' ', re.sub(r"['\u2019.]", '', s)).strip()
# Left out on purpose: sexual content, self-harm methods, weapon making, and lists.
BAD = re.compile(r'\b(porn\w*|sex(ual)? (position|act|toy|practice)s?|pornstar|erotic\w*|fetish\w*|hentai|masturbat\w*|orgasm\w*|blowjob|fellatio|cunnilingus|anal sex|oral sex|bdsm|prostitut\w*|escort agency|strip club|playboy|penthouse|onlyfans|suicide (method|by)\w*|methods of suicide|lethal dose|improvised explosive|nerve agent|^list of|^lists of|^index of|^outline of|\d{4} in \w+|episodes\))\b', re.I)
def clean(t, title, room):
    out = []; n = 0
    for p in t.split('\n'):
        p = p.strip()
        if not p or p.startswith('|') or p.startswith('!') or p.startswith('```'): continue
        if p.startswith('#'):
            h = p.lstrip('# ').strip()
            if h == title or n > room * .9: continue
            p = '## ' + h
        p = re.sub(r'\[(?:\d+|note \d+|citation needed)\]', '', p); p = re.sub(r'\*\*|__', '', p); p = re.sub(r'(?:\b(?:UK|US|IPA|pronounced|also)\b:? ?)*[/\[][^/\[\]()]*[ˈˌəɪʊɛæɑɔʃʒθðŋ][^/\[\]()]*[/\]](?: ?ⓘ)?[;,]? ?', '', p).replace('ⓘ', ''); p = re.sub(r'\s*\(\s*[;,]?\s*\)', '', p); p = re.sub(r'\(\s*[;,]\s*', '(', p); p = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', p).replace('\x1e', '').replace('\x1f', '')
        if n + len(p) > room:
            if n > room * .55 or p.startswith('##'): break
            cut = p[:room - n]; e = max(cut.rfind('. '), cut.rfind('? '), cut.rfind('! '))
            if e > 60: out.append(cut[:e + 1])
            break
        out.append(p); n += len(p)
    while out and out[-1].startswith('##'): out.pop()
    return '\n'.join(out)
# 1. how often each article is read
import glob
views = {}
for f in fs.glob('datasets/Cyro1/enwiki_pageviews_m/**/*.parquet'):
    with fs.open(f) as h:
        for b in pq.ParquetFile(h).iter_batches(columns=['wikipedia_id', 'popularity_avg']):
            for i, p in zip(b.column(0).to_pylist(), b.column(1).to_pylist()):
                m = re.search(r'\d+$', str(i).removesuffix('.0'))      # the two lists write article numbers differently
                if m: views[int(m[0])] = max(views.get(int(m[0]), 0), p or 0)
print('view counts', len(views), flush=True)
print('a few of them', list(views.items())[:3], flush=True)
# 2. the text
files = sorted(fs.glob('datasets/HuggingFaceFW/finewiki/data/enwiki/*.parquet')); print(len(files), 'files', flush=True)
order = heapq.nlargest(ALL * 4, views.items(), key=lambda z: z[1]); rank = {i: n for n, (i, _) in enumerate(order)}
art = {}
for n, f in enumerate(files):
    with fs.open(f, block_size=16 << 20) as h:
        P = pq.ParquetFile(h)
        for b in P.iter_batches(batch_size=2000, columns=['page_id', 'title', 'text', 'bytes_html']):
            for i, t, x, sz in zip(*[c.to_pylist() for c in b.columns]):
                i = int(i); seen = globals().get('seen', 0) + 1; hit = globals().get('hit', 0) + (i in views)
                r = rank.get(i)
                if r is None:
                    if i in views or sz < 220000: continue       # newer big articles the counts don't know
                    r = BIG * 2
                if r >= ALL * 3.4 or BAD.search(t): continue
                x = clean(x or '', t, 5200 if r < BIG * 3.2 else 900)
                if len(x) < 80 or BAD.search(x[:300]): continue
                art[i] = (r, t, x)
    print(n + 1, len(art), flush=True)
    if n == 0: print('matched', hit, 'of', seen, flush=True); assert hit > seen * .5, 'the lists do not match'
keep = sorted(art.items(), key=lambda z: z[1][0])[:ALL]; art = {i: (n, t, x if n < BIG else clean(x, t, 900)) for n, (i, (r, t, x)) in enumerate(keep)}; print('kept', len(art), flush=True)
# 3. other names people use ("JFK", "WW2")
other = {}
def rows(url):
    r = gzip.GzipFile(fileobj=urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'BlackoutAI-data-build/1.0 (github.com/jdkfishing18-del/survival-guide)'})))
    for line in io.TextIOWrapper(r, 'utf-8', errors='replace'):
        if line.startswith(('INSERT INTO', '(')): yield line
try:
    main = {t.replace(' ', '_'): i for i, (r, t, x) in art.items() if r < BIG * 5}; red = {}
    for l in rows('https://dumps.wikimedia.org/enwiki/latest/enwiki-latest-redirect.sql.gz'):
        for a, t in re.findall(r"\((\d+),0,'((?:[^'\\]|\\.)*)'", l):
            i = main.get(re.sub(r'\\(.)', r'\1', t))
            if i: red[int(a)] = i
    print('redirects', len(red), flush=True)
    for l in rows('https://dumps.wikimedia.org/enwiki/latest/enwiki-latest-page.sql.gz'):
        for a, t in re.findall(r"\((\d+),0,'((?:[^'\\]|\\.)*)',1,", l):
            i = red.get(int(a))
            if i and len(t) < 45 and not BAD.search(t): other.setdefault(i, []).append(re.sub(r'\\(.)', r'\1', t).replace('_', ' '))
    print('other names for', len(other), flush=True)
except Exception as e: print('NO OTHER NAMES', repr(e), flush=True)
def pack(ids, path):
    K = {}; A = []; blocks = []; cur = []; size = 0; where = {}
    for i in sorted(ids, key=lambda i: key(art[i][1])):
        s = art[i][1] + '\x1f' + art[i][2]; where[i] = (len(blocks), len(cur)); cur.append(s); size += len(s)
        if size > 60000: blocks.append('\x1e'.join(cur)); cur = []; size = 0
    if cur: blocks.append('\x1e'.join(cur))
    def put(k, i, weight):
        if k and (k not in K or K[k][0] > weight): K[k] = (weight, i)
    for i in ids:
        r, t, _ = art[i]; put(key(t), i, r)
        if '(' in t: put(key(t.split('(')[0]), i, 1e8 + r)
        elif ',' in t: put(key(t.split(',')[0]), i, 2e8 + r)
        for o in other.get(i, []): put(key(o), i, 1e7 + r)
    # the real title always beats another article's nickname
    lines = [f'{k}\t{where[i][0]}\t{where[i][1]}' for k, (_, i) in sorted(K.items())]
    first = []; kb = []; cur = []; size = 0
    for l in lines:
        if not cur: first.append(l.split('\t')[0])
        cur.append(l); size += len(l) + 1
        if size > 24000: kb.append('\n'.join(cur)); cur = []; size = 0
    if cur: kb.append('\n'.join(cur))
    z = lambda s: (lambda c: c.compress(s.encode()) + c.flush())(zlib.compressobj(9, zlib.DEFLATED, -15))
    body = []; off = 0; ko = [0]; ao = []
    for b in kb: c = z(b); body.append(c); off += len(c); ko.append(off)
    ao.append(off)
    for b in blocks: c = z(b); body.append(c); off += len(c); ao.append(off)
    head = z(json.dumps({'n': len(ids), 'first': first, 'keys': ko, 'arts': ao}, separators=(',', ':')))
    with open(path, 'wb') as f:
        f.write(struct.pack('<I', len(head))); f.write(head)
        for c in body: f.write(c)
    print(path, len(ids), 'articles', len(K), 'names', round((4 + len(head) + off) / 1e6, 1), 'MB', flush=True)
ids = [i for i, _ in keep]; pack(ids, 'wiki.dat')
for i in ids[:SMALL]: art[i] = (art[i][0], art[i][1], clean(art[i][2], art[i][1], 900))
pack(ids[:SMALL], 'wiki-small.dat')
