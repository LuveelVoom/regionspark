#!/usr/bin/env python3
# Compile the --match-anywhere finds of one or more run files into one RLE: one find per cell of a grid,
# in file order then find order, with a #C line per find giving its grid place and headline.
# usage: python3 tools/compile_finds.py [options] RUN.txt [RUN2.txt ...] [-o OUT.rle]   ('-' reads stdin)
#   --panels LIST    panels to keep, from 1 (region) 2 (gen G with the spark) 3 (gen T); default 123
#   --cols N         finds per grid row (default: about a square grid)
#   --gap G          empty cells between finds (default 20)
#   --max-other N    only finds with at most N cells besides the copies
#   --min-gens N / --max-gens N   only finds whose copy appears at least / at most N gens after the spark
#   --unique         drop a find whose middle panel (the region with the spark) is a rotation, reflection or
#                    translation of an earlier one's; for rules with all 8 symmetries these react the same way
import sys, re, argparse

GAP_IN = 8  # sparkler's gap between the panels of one find

def parse_rle(body, w, h):
    cells, x, y, n = [], 0, 0, ''
    for ch in body:
        if ch.isdigit(): n += ch; continue
        k = int(n) if n else 1; n = ''
        if ch in 'b.': x += k
        elif ch == '$': y += k; x = 0
        elif ch == '!': break
        elif ch.isalpha():
            cells += [(x + i, y) for i in range(k)]; x += k
    return cells

def read_finds(name):
    text = sys.stdin.read() if name == '-' else open(name).read()
    L = text.split('\n'); out = []
    for i, l in enumerate(L):
        m = re.match(r'#C find (\d+): spark at gen (\d+); at gen (\d+) \((\d+) gens later\): .*?(nothing else|(\d+) other cells?)', l)
        if not m: continue
        k = i + 1
        while not L[k].startswith('x = '): k += 1
        hm = re.match(r'x = (\d+), y = (\d+)(?:, rule = (\S+))?', L[k])
        W, H, rule = int(hm[1]), int(hm[2]), hm[3]
        j, body = k + 1, ''
        while '!' not in body: body += L[j].strip(); j += 1
        out.append(dict(file=name, n=int(m[1]), after=int(m[4]), other=int(m[6] or 0), head=l[3:], notes=L[i + 1:k],
                        W=W, H=H, rule=rule, cells=parse_rle(body, W, H)))
    return out

def canon(cells):
    best = None
    for k in range(8):
        c = [(x, y) if k & 4 == 0 else (y, x) for x, y in cells]
        c = [(-x if k & 1 else x, -y if k & 2 else y) for x, y in c]
        x0 = min(x for x, y in c); y0 = min(y for x, y in c)
        t = tuple(sorted((x - x0, y - y0) for x, y in c))
        if best is None or t < best: best = t
    return best

ap = argparse.ArgumentParser(description='compile --match-anywhere finds into one RLE')
ap.add_argument('runs', nargs='+'); ap.add_argument('-o', '--out')
ap.add_argument('--panels', default='123'); ap.add_argument('--cols', type=int); ap.add_argument('--gap', type=int, default=20)
ap.add_argument('--max-other', type=int); ap.add_argument('--min-gens', type=int); ap.add_argument('--max-gens', type=int)
ap.add_argument('--unique', action='store_true')
a = ap.parse_args()
panels = sorted({int(c) for c in a.panels})
if not panels or any(p not in (1, 2, 3) for p in panels): sys.exit('--panels takes digits 1, 2, 3')

finds = [f for r in a.runs for f in read_finds(r)]
total = len(finds)
rules = {f['rule'] for f in finds}
if len(rules) > 1: sys.exit('the finds have different rules: ' + ', '.join(sorted(map(str, rules))))
if a.max_other is not None: finds = [f for f in finds if f['other'] <= a.max_other]
if a.min_gens is not None: finds = [f for f in finds if f['after'] >= a.min_gens]
if a.max_gens is not None: finds = [f for f in finds if f['after'] <= a.max_gens]
for f in finds:  # cut the kept panels out of each find's frame, packed side by side GAP_IN apart
    pw = (f['W'] - 2 * GAP_IN) // 3
    f['panel'] = {p: [(x - (p - 1) * (pw + GAP_IN), y) for x, y in f['cells'] if (p - 1) * (pw + GAP_IN) <= x < (p - 1) * (pw + GAP_IN) + pw]
                  for p in (1, 2, 3)}
    f['cells'] = [(x + q * (pw + GAP_IN), y) for q, p in enumerate(panels) for x, y in f['panel'][p]]
    f['W'] = len(panels) * pw + (len(panels) - 1) * GAP_IN
dropped = 0
if a.unique:
    seen, kept = set(), []
    for f in finds:
        key = canon(f['panel'][2]) if f['panel'][2] else None
        if key is not None and key in seen: dropped += 1; continue
        seen.add(key); kept.append(f)
    finds = kept
if not finds: sys.exit('no finds left (%d read)' % total)

cols = a.cols or max(1, round(len(finds) ** 0.5))
rows = [finds[i:i + cols] for i in range(0, len(finds), cols)]
colw = [max(r[c]['W'] for r in rows if c < len(r)) for c in range(cols)]
allc, notes, y = [], [], 0
for ri, r in enumerate(rows):
    x = 0
    for ci, f in enumerate(r):
        allc += [(cx + x, cy + y) for cx, cy in f['cells']]
        src = '' if len(a.runs) == 1 else f['file'] + ' '
        notes.append('#C row %d col %d (at %d,%d): %s%s' % (ri + 1, ci + 1, x, y, src, f['head']))
        notes += ['#C ' + n[2:].strip() for n in f['notes'] if 'copies' in n]
        x += colw[ci] + a.gap
    y += max(f['H'] for f in r) + a.gap
Wt = sum(colw) + a.gap * (cols - 1); Ht = y - a.gap

allc.sort(key=lambda p: (p[1], p[0]))
out, line = [], ''
def emit(k, ch):
    global line
    tok = (str(k) if k > 1 else '') + ch
    if len(line) + len(tok) > 70: out.append(line); line = ''
    line += tok
cy, i = 0, 0
while i < len(allc):
    if allc[i][1] > cy: emit(allc[i][1] - cy, '$'); cy = allc[i][1]
    cx = 0
    while i < len(allc) and allc[i][1] == cy:
        if allc[i][0] > cx: emit(allc[i][0] - cx, 'b'); cx = allc[i][0]
        run = 0
        while i < len(allc) and allc[i][1] == cy and allc[i][0] == cx + run: run += 1; i += 1
        emit(run, 'o'); cx += run
emit(1, '!'); out.append(line)

head = ['#C %d of %d finds (%s), panels %s, %d per row' % (len(finds), total, ', '.join(a.runs), a.panels, cols)]
if dropped: head.append('#C --unique dropped %d' % dropped)
rule = rules.pop()
res = '\n'.join(head + notes + ['x = %d, y = %d%s' % (Wt, Ht, ', rule = ' + rule if rule else '')] + out) + '\n'
if a.out: open(a.out, 'w').write(res)
else: sys.stdout.write(res)
print('%d of %d finds written%s' % (len(finds), total, ', %d duplicates dropped' % dropped if dropped else ''), file=sys.stderr)
