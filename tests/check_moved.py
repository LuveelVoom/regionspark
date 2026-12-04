# Independent check of every --match-anywhere find in a run file. Each find is one RLE of three
# panels (region at gen 0 | gen G with the spark | gen T). Checks: region -G-> middle panel minus the
# spark cells (a superset if gliders were deleted), middle -N-> right panel, and in the right panel
# exactly the claimed copies of the region qualify (dead 1-cell border, not in the unsparked run, not
# the region in place, light cone undisturbed for the header's survive K, nothing but copies within the
# header's clearance D), with none at gens 1..N-1.
# Orientations come from grid rotations/mirrors here, not from the C++ transform matrices.
# usage: python3 tests/check_moved.py RULE run.txt
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mock'))
import golly as g
g.setrule(sys.argv[1]); L = open(sys.argv[2]).read().split('\n')
m = re.search(r'# match-anywhere, survive (\d+)(?:, clearance (\d+))?', '\n'.join(L[:5]))
if not m: sys.exit('no "# match-anywhere" header line')
K = int(m[1]); D = int(m[2] or 1); GAP = 8

def run(c, n): g.new(''); [g.setcell(x, y, 1) for x, y in c]; g.run(n); return set(g._cells)
def grid(c):  # list of row strings, top-left at the bounding box corner
    x0 = min(x for x, y in c); y0 = min(y for x, y in c)
    w = max(x for x, y in c) - x0 + 1; h = max(y for x, y in c) - y0 + 1
    return [''.join('o' if (x0 + i, y0 + j) in c else '.' for i in range(w)) for j in range(h)]
def cells(gr): return {(i, j) for j, r in enumerate(gr) for i, ch in enumerate(r) if ch == 'o'}
def rot_cw(gr): return [''.join(gr[len(gr) - 1 - j][i] for j in range(len(gr))) for i in range(len(gr[0]))]
def mirror(gr): return [r[::-1] for r in gr]
def images(c):
    g0 = grid(c); r1 = rot_cw(g0); r2 = rot_cw(r1); r3 = rot_cw(r2)
    return {'id': g0, 'cw': r1, '180': r2, 'ccw': r3, 'flipLR': mirror(g0), 'flipTB': mirror(r2),
            'diag': mirror(r1), 'antidiag': mirror(r3)}
def isolated(state, x, y, gr):
    c = cells(gr)
    return all((a + x, b + y) in state for a, b in c) and \
        sum(1 for (a, b) in state if x - 1 <= a <= x + len(gr[0]) and y - 1 <= b <= y + len(gr)) == len(c)
def survives(state, x, y, gr):
    if K == 0: return True
    c = {(i + x, j + y) for i, j in cells(gr)}; w, h = len(gr[0]), len(gr)
    inW = lambda s: {(a, b) for a, b in s if x - K <= a < x + w + K and y - K <= b < y + h + K}
    return inW(run(state, K)) == inW(run(c, K))

good = bad = 0
for i, l in enumerate(L):
    m = re.match(r'#C find \d+: spark at gen (\d+); at gen (\d+) \((\d+) gens later\)', l)
    if not m: continue
    G, T, N = map(int, m.groups())
    k = i + 1
    while not L[k].startswith('x = '): k += 1
    notes = '\n'.join(L[i:k])
    claim = re.search(r'copies \(offset from the region, transform\): (.*)', notes)[1]
    claim = {(int(a), int(b), t) for a, b, t in re.findall(r'\((-?\d+),(-?\d+)\) (\w+)', claim)}
    spark = {(int(a), int(b)) for a, b in re.findall(r'\((-?\d+),(-?\d+)\)', re.search(r'spark cells[^:]*:(.*)', notes)[1])}
    W = (int(re.match(r'x = (\d+)', L[k])[1]) - 2 * GAP) // 3; P = W + GAP
    j = k + 1; b = ''
    while '!' not in b: b += L[j]; j += 1
    cl = g.parse(b); allc = [(cl[q], cl[q + 1]) for q in range(0, len(cl), 2)]
    one = {(x, y) for x, y in allc if x < W}
    four = {(x - P, y) for x, y in allc if P <= x < P + W}
    five = {(x - 2 * P, y) for x, y in allc if 2 * P <= x}
    two = four - spark
    imgs = images(one)
    home = (min(x for x, y in one), min(y for x, y in one))
    byshape = {}
    for key, gr in imgs.items(): byshape.setdefault(tuple(gr), key)  # first name, as in the C++ order
    def qualifying(state, n):
        nat = run(two, n); out = set()
        iso = []  # every isolated copy, the region in place included: not junk for the clearance test
        for gr in byshape:
            ax, ay = min(cells(gr), key=lambda p: (p[1], p[0]))
            for qx, qy in state:
                if isolated(state, qx - ax, qy - ay, gr): iso.append((qx - ax, qy - ay, gr))
        copycells = {(a + x, b + y) for x, y, gr in iso for a, b in cells(gr)}
        def clear(x, y, gr):
            return all(p in copycells for p in state
                       if x - D <= p[0] < x + len(gr[0]) + D and y - D <= p[1] < y + len(gr) + D)
        for gr in byshape:
            ax, ay = min(cells(gr), key=lambda p: (p[1], p[0]))
            for qx, qy in state:
                x, y = qx - ax, qy - ay
                if byshape[gr] == 'id' and (x, y) == home: continue
                if isolated(state, x, y, gr) and not isolated(nat, x, y, gr) and survives(state, x, y, gr) and clear(x, y, gr):
                    out.add((x - home[0], y - home[1], byshape[gr]))
        return out
    nat = run(one, G)
    earlier = [n for n in range(1, N) if qualifying(run(four, n), n)]
    ok = [T == G + N,
          spark <= four and not (spark & two),
          nat == two or ('glider' in notes and two <= nat),
          run(four, N) == five,
          qualifying(five, N) == claim,
          not earlier]
    good += all(ok); bad += not all(ok)
    if not all(ok): print('FAIL', ok, l[:70], 'earlier' if earlier else '')
print('moved finds ok', good, 'failed', bad)
