# LifeViewer file for a --match-anywhere find: the region, the spark at gen G, the copy at gen T;
# then (unless --once) the same reaction applied to the copy, so the copy turns back into the region.
#
# The second reaction is the first one moved by an isometry g that maps the region onto the copy
# (spark cells moved by g too, pasted at gen T+G), repeated until the region is back: 2 reactions for
# a 180-degree turn or a mirror, 4 for a 90-degree turn. Of the (up to 8) such g, the one that returns
# soonest is used; if none returns (a glide or a translation), 2 reactions are shown and the shift
# is reported. The whole schedule, debris included, is
# re-simulated and the result reported in the file's comments and on stdout.
#
# LifeViewer semantics (from github.com/rowett/lifeviewer source, see DEVELOPMENT.md): PASTE x y is
# relative to the top-left of the main RLE; PASTET EVERY P S pastes at gens S, S+P, ...
#
# usage: find_to_lifeviewer.py [--find N] [--copy K] [--once] [-o OUT] FILE|-
#   FILE: a regionspark --match-anywhere run file, or just one pasted find block (- = stdin)
import sys, os, re, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests', 'mock'))
import golly as g

ap = argparse.ArgumentParser()
ap.add_argument('file'); ap.add_argument('--find', type=int); ap.add_argument('--copy', type=int, default=1)
ap.add_argument('--once', action='store_true'); ap.add_argument('-o', '--out')
a = ap.parse_args()
L = (sys.stdin.read() if a.file == '-' else open(a.file).read()).split('\n')

heads = [i for i, l in enumerate(L) if re.match(r'#C find \d+:', l)]
if not heads: sys.exit('no "#C find N:" block found (needs --match-anywhere output)')
if a.find is None:
    if len(heads) > 1: sys.exit('%d finds in the file: pick one with --find N' % len(heads))
    i = heads[0]
else:
    i = next((h for h in heads if re.match(r'#C find %d:' % a.find, L[h])), None)
    if i is None: sys.exit('no find %d' % a.find)
num, G, T = map(int, re.match(r'#C find (\d+): spark at gen (\d+); at gen (\d+)', L[i]).groups())
k = i + 1
while not L[k].startswith('x = '): k += 1
notes = '\n'.join(L[i:k])
claims = re.findall(r'\((-?\d+),(-?\d+)\) (\w+)', re.search(r'copies \(offset[^:]*: (.*)', notes)[1])
if not 1 <= a.copy <= len(claims): sys.exit('find %d has %d copies' % (num, len(claims)))
dx, dy, tname = int(claims[a.copy - 1][0]), int(claims[a.copy - 1][1]), claims[a.copy - 1][2]
spark1 = {(int(x), int(y)) for x, y in re.findall(r'\((-?\d+),(-?\d+)\)', re.search(r'spark cells[^:]*:(.*)', notes)[1])}
m = re.match(r'x = (\d+), y = (\d+), rule = (\S+)', L[k]); X, rule = int(m[1]), m[3]
if rule.upper().startswith('MAP'): sys.exit('MAP rules: the mock simulator has no MAP (and the reaction is only symmetric in isotropic rules)')
g.setrule(rule)
j = k + 1; b = ''
while '!' not in b: b += L[j]; j += 1
cl = g.parse(b); allc = [(cl[q], cl[q + 1]) for q in range(0, len(cl), 2)]
W = (X - 16) // 3; P = W + 8
R = {(x, y) for x, y in allc if x < W}
four = {(x - P, y) for x, y in allc if P <= x < P + W}
five = {(x - 2 * P, y) for x, y in allc if 2 * P <= x}

def run(c, n): g.new(''); [g.setcell(x, y, 1) for x, y in c]; g.run(n); return set(g._cells)
def tl(c): return min(x for x, y in c), min(y for x, y in c)
def norm(c): x0, y0 = tl(c); return {(x - x0, y - y0) for x, y in c}
def isolated(st, c):
    x0, y0 = tl(c); x1 = max(x for x, y in c); y1 = max(y for x, y in c)
    return c <= st and all((x, y) in c for x in range(x0 - 1, x1 + 2) for y in range(y0 - 1, y1 + 2) if (x, y) in st)
TR = {'id': (1, 0, 0, 1), 'cw': (0, -1, 1, 0), '180': (-1, 0, 0, -1), 'ccw': (0, 1, -1, 0),
      'flipLR': (-1, 0, 0, 1), 'flipTB': (1, 0, 0, -1), 'diag': (0, 1, 1, 0), 'antidiag': (0, -1, -1, 0)}
def lin(Mx, c): return {(Mx[0] * x + Mx[1] * y, Mx[2] * x + Mx[3] * y) for x, y in c}

# check the find against an independent run
glider_note = 'glider' in notes
nat = run(R, G)
if not (spark1 <= four and (nat == four - spark1 or (glider_note and four - spark1 <= nat))):
    sys.exit('the middle panel is not the region run %d gens plus the spark' % G)
if run(four, T - G) != five: sys.exit('the right panel is not the middle one run %d gens' % (T - G))
rx, ry = tl(R)
copy = {(x - tl(lin(TR[tname], R))[0] + rx + dx, y - tl(lin(TR[tname], R))[1] + ry + dy) for x, y in lin(TR[tname], R)}
if not isolated(five, copy): sys.exit('claimed copy is not in the right panel')

def schedule(pastes, n):  # pastes: {gen: cells}; LifeViewer-like: paste right after gen is computed
    c = set(R); hist = [c]
    for t in range(1, n + 1):
        c = run(c, 1)
        if t in pastes: c |= pastes[t]
        hist.append(c)
    return hist

if a.once:
    pastes = {G: spark1}; end = T; stops = [G, T]; second = None
    hist = schedule(pastes, end)
    ok_copy = isolated(hist[T], copy)
    result = ['Gen %d: the copy (%s, offset %d,%d) %s.' % (T, tname, dx, dy, 'is there' if ok_copy else 'is NOT there')]
else:
    # isometries g with g(R) == copy. Repeating the reaction with g (the k-th spark moved by g^k, at gen
    # kT+G) gives g^k(R) at gen kT; a rotation or a mirror returns to R after 2 or 4 steps, a glide or a
    # translation never does.
    cands = []
    for name, Mx in TR.items():
        img = lin(Mx, R)
        if norm(img) != norm(copy): continue
        tx = tl(copy)[0] - tl(img)[0]; ty = tl(copy)[1] - tl(img)[1]
        gmap = lambda c, Mx=Mx, tx=tx, ty=ty: {(x + tx, y + ty) for x, y in lin(Mx, c)}
        st = set(R); n = None
        for kk in range(1, 5):
            st = gmap(st)
            if st == R: n = kk; break
        back2 = gmap(copy)
        orient = norm(back2) == norm(R)
        sh = (tl(back2)[0] - rx, tl(back2)[1] - ry)
        cands.append((n is None, n or 0, not orient, abs(sh[0]) + abs(sh[1]), name, gmap, n))
    cands.sort(key=lambda q: q[:4])
    gname, gmap, nrep = cands[0][4], cands[0][5], cands[0][6]
    reps = nrep or 2
    sparks_k, regions_k = [spark1], [set(R)]
    for kk in range(1, reps + 1): regions_k.append(gmap(regions_k[-1]))
    for kk in range(1, reps): sparks_k.append(gmap(sparks_k[-1]))
    end = reps * T
    pastes = {kk * T + G: sparks_k[kk] for kk in range(reps)}
    stops = sorted(set([kk * T + G for kk in range(reps)] + [kk * T for kk in range(1, reps + 1)]))
    hist = schedule(pastes, end)
    back = regions_k[reps]
    result = []
    good_k = [isolated(hist[kk * T], regions_k[kk]) for kk in range(1, reps + 1)]
    fail = next((kk + 1 for kk, ok in enumerate(good_k) if not ok), None)
    if fail:
        result.append('Reaction %d of %d is spoiled: at gen %d the expected copy is NOT there (debris interferes).' % (fail, reps, fail * T))
    elif nrep:
        result.append('Gen %d: the region is back in its original place and orientation after %d reactions.' % (end, reps))
    else:
        sh = (tl(back)[0] - rx, tl(back)[1] - ry)
        result.append('Gen %d: the region is back %s.' % (end, 'in its original orientation, shifted %d,%d' % sh if norm(back) == norm(R) else 'shifted %d,%d, in another orientation' % sh))
        result.append('No repetition of this reaction returns it to the start (a %s with this offset is a glide or a translation).' % tname)
    ok_back = not fail
    second = (gname, sparks_k)
debris = len(hist[end]) - len(back if second else copy) if (second and ok_back) or (not second and ok_copy) else None
if debris is not None: result[-1] += ' %d other cell%s.' % (debris, '' if debris == 1 else 's')

def body(c):
    x0, y0 = tl(c); x1 = max(x for x, y in c); y1 = max(y for x, y in c)
    rows = [''.join('o' if (x, y) in c else 'b' for x in range(x0, x1 + 1)).rstrip('b') for y in range(y0, y1 + 1)]
    rows = [re.sub(r'(o+|b+)', lambda m: (str(len(m[0])) if len(m[0]) > 1 else '') + m[0][0], r) for r in rows]
    return re.sub(r'\$+', lambda m: (str(len(m[0])) if len(m[0]) > 1 else '') + '$', '$'.join(rows)) + '!'
xs = [x for s in hist for x, y in s]; ys = [y for s in hist for x, y in s]
span = max(max(xs) - min(xs), max(ys) - min(ys)) + 1
zoom = max(1, min(12, int(400 / (span + 8))))
w = max(x for x, y in R) - rx + 1; h = max(y for x, y in R) - ry + 1
period = end
txt = ['#C regionspark find %d in %s.' % (num, rule),
       '#C Gen %d: spark; gen %d: a %s copy at offset %d,%d from the region.' % (G, T, tname, dx, dy)]
if second:
    more = [str(kk * T + G) for kk in range(1, len(second[1]))]
    txt.append('#C Then the same reaction on %s: spark%s at gen%s %s, moved like the region (%s).' % (
        'the copy' if len(more) == 1 else 'each copy', '' if len(more) == 1 else 's', '' if len(more) == 1 else 's',
        ', '.join(more), second[0]))
txt += ['#C ' + r for r in result]
txt.append('#C Pauses 2 s at gens %s; stops at gen %d.' % (', '.join(map(str, stops[:-1])), end))
txt.append('x = %d, y = %d, rule = %s' % (w, h, rule))
txt.append(body(R))
sparks = [('spark%d' % (kk + 1), kk * T + G, c) for kk, c in enumerate(second[1])] if second else [('spark1', G, spark1)]
for name, gen, c in sparks: txt.append('#C [[ RLE %s %s ]]' % (name, body(c)))
for name, gen, c in sparks: txt.append('#C [[ PASTET EVERY %d %d PASTE %s %d %d ]]' % (period, gen, name, tl(c)[0] - rx, tl(c)[1] - ry))
txt.append('#C [[ AUTOSTART THEME Inverse GRID GPS 10 ZOOM %d STOP %d %s T %d ]]' % (
    zoom, end, ' '.join('T %d PAUSE 2' % s for s in stops[:-1]), end))
out = '\n'.join(txt) + '\n'
if a.out: open(a.out, 'w').write(out)
sys.stdout.write(out if not a.out else '\n'.join(result) + '\n')
