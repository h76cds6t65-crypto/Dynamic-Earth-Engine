"""把 MakeHuman 的 CC0 人體（base.obj、變形、骨架權重）整理成遊戲用的資料包。
用法：python -m tools.build_body /路徑/makehuman/makehuman/data
輸出 web/body.bin（gzip）。只留下看得見的部位：頭頸、上胸口、手；衣服底下的身體不輸出，所以無法脫衣。"""
import gzip, json, pathlib, re, sys
import numpy as np
D = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(__file__).resolve().parent.parent / 'web/body.bin'
P, UV, faces, group = [], [], {}, ''
for line in open(D / '3dobjs/base.obj'):
    w = line.split()
    if not w: continue
    if w[0] == 'v': P.append([float(x) for x in w[1:4]])
    elif w[0] == 'vt': UV.append([float(x) for x in w[1:3]])
    elif w[0] == 'g': group = w[1]
    elif w[0] == 'f': faces.setdefault(group, []).append([tuple(int(y) - 1 for y in x.split('/')[:2]) for x in w[1:]])
P, UV = np.array(P), np.array(UV); NV = len(P)
def load(name):
    d = np.zeros((NV, 3))
    for l in open(D / 'targets' / (name + '.target')):
        if l[0] != '#' and l.strip(): i, x, y, z = l.split(); d[int(i)] = float(x), float(y), float(z)
    return d
def both(n): a, b = n.split('*'); return load(a + 'l' + b) + load(a + 'r' + b)
# ---- 骨架 ----
sk = json.load(open(D / 'rigs/default.mhskel')); wt = json.load(open(D / 'rigs/default_weights.mhw'))['weights']
KEEP = ['root'] + [f'spine0{i}' for i in (5, 4, 3, 2, 1)] + ['neck01', 'neck02', 'neck03', 'head', 'jaw']
for s in 'LR': KEEP += [f'{b}.{s}' for b in ('eye', 'clavicle', 'shoulder01', 'upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist')] + [f'finger{f}-{k}.{s}' for f in range(1, 6) for k in (1, 2, 3)] + [f'{b}.{s}' for b in ('pelvis', 'upperleg01', 'upperleg02', 'lowerleg01', 'lowerleg02', 'foot')]
def up(b):
    while b not in KEEP: b = sk['bones'][b]['parent']
    return b
order = []
def visit(b):
    if b in KEEP: order.append(b)
    for c in sk['bones']:
        if sk['bones'][c]['parent'] == b: visit(c)
visit('root'); parent = []
for b in order:
    p = sk['bones'][b]['parent']; parent.append(order.index(up(p)) if p else -1)
W = np.zeros((NV, len(order)))
for b, l in wt.items():
    k = order.index(up(b))
    for i, x in l: W[i, k] += x
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
def w(*names): return W[:, [order.index(n) for n in names if n in order]].sum(1)
def lr(*n): return [x + '.' + s for x in n for s in 'LR']
# ---- 要輸出的頂點 ----
body = faces['body']; head = w('head', 'jaw', 'neck01', 'neck02', 'neck03', *lr('eye')) > .3
hands = w(*lr('wrist'), *lr(*[f'finger{f}-{k}' for f in range(1, 6) for k in (1, 2, 3)])) + .8 * w(*lr('lowerarm02')) > .45
neck_y = P[sk['joints']['neck01____head']].mean(0)[1]
chest = (P[:, 1] > neck_y - 1.15) & (P[:, 1] < neck_y + .8) & (np.abs(P[:, 0]) < 1.25) & (w(*lr('upperarm01', 'upperarm02', 'lowerarm01')) < .2)
keep = np.zeros(NV, bool); keep[:13380] = head[:13380] | hands[:13380] | chest[:13380]
parts = {}
def take(name, fs): parts[name] = fs
take('skin', [f for f in body if all(keep[v] for v, _ in f)])
take('tights', faces['helper-tights']); take('skirt', faces['helper-skirt'])
take('lash', sum((faces[g] for g in faces if 'eyelashes' in g), []))
take('teeth', faces['helper-upper-teeth'] + faces['helper-lower-teeth'])
take('eyes', faces['helper-l-eye'] + faces['helper-r-eye'])
used = sorted({v for fs in parts.values() for f in fs for v, _ in f}); idx = {v: i for i, v in enumerate(used)}
# 關節是一小群頂點的平均，當成額外頂點一起變形
joints = []
for b in order:
    for e in ('head', 'tail'): joints.append(sk['joints'][sk['bones'][b][e]])
def gather(A): return np.vstack([A[used], [A[j].mean(0) for j in joints]])
base = gather(P); N = len(base); print('頂點', len(used), '關節', len(joints), {k: len(v) for k, v in parts.items()})
# ---- 變形 ----
M = {}
def pair(k, a, b): M[k + '-'] = a; M[k + '+'] = b
def std(k, stem, neg='decr', pos='incr'): f = both if '*' in stem else load; pair(k, f(stem + '-' + neg), f(stem + '-' + pos))
std('F01', 'head/head-scale-vert'); std('F02', 'head/head-scale-horiz'); std('F03', 'forehead/forehead-scale-vert')
std('F04', 'eyebrows/eyebrows-trans', 'backward', 'forward'); std('F05', 'eyebrows/eyebrows-angle', 'down', 'up')
std('F06', 'eyes/*-eye-trans', 'in', 'out'); std('F07', 'eyes/*-eye-scale'); std('F08', 'eyes/*-eye-corner2', 'down', 'up')
pair('F09', both('eyes/*-eye-epicanthus-out') + both('eyes/*-eye-eyefold-up'), both('eyes/*-eye-epicanthus-in') + both('eyes/*-eye-eyefold-down'))
std('F10', 'nose/nose-scale-vert'); pair('F11', load('nose/nose-scale-horiz-decr') + .5 * load('nose/nose-nostrils-width-decr'), load('nose/nose-scale-horiz-incr') + .5 * load('nose/nose-nostrils-width-incr'))
pair('F12', load('nose/nose-greek-decr') + .5 * load('nose/nose-curve-concave'), load('nose/nose-greek-incr') + .5 * load('nose/nose-curve-convex')); std('F13', 'nose/nose-point', 'down', 'up')
std('F14', 'cheek/*-cheek-bones'); pair('F15', both('cheek/*-cheek-volume-decr') + .5 * load('head/head-fat-decr'), both('cheek/*-cheek-volume-incr') + .5 * load('head/head-fat-incr'))
std('F16', 'mouth/mouth-scale-horiz'); pair('F17', load('mouth/mouth-upperlip-volume-decr') + .6 * load('mouth/mouth-upperlip-height-decr'), load('mouth/mouth-upperlip-volume-incr') + .6 * load('mouth/mouth-upperlip-height-incr'))
pair('F18', load('mouth/mouth-lowerlip-volume-decr') + .6 * load('mouth/mouth-lowerlip-height-decr'), load('mouth/mouth-lowerlip-volume-incr') + .6 * load('mouth/mouth-lowerlip-height-incr'))
std('F19', 'chin/chin-height'); std('F20', 'chin/chin-width'); std('F21', 'chin/chin-bones'); std('F22', 'ears/*-ear-scale'); std('F23', 'ears/*-ear-shape', 'round', 'pointed')
std('nw', 'nose/nose-width1'); std('dep', 'head/head-scale-depth'); std('prom', 'chin/chin-prominent'); std('neck', 'neck/neck-scale-horiz'); std('bag', 'eyes/*-eye-bag'); std('laugh', 'mouth/mouth-laugh-lines', 'out', 'in')
M['ageface'] = load('head/head-age-incr')
std('B02', 'torso/torso-scale-horiz'); std('vs', 'torso/torso-vshape')
pair('B03', both('armslegs/*-upperleg-scale-vert-decr') + both('armslegs/*-lowerleg-scale-vert-decr'), both('armslegs/*-upperleg-scale-vert-incr') + both('armslegs/*-lowerleg-scale-vert-incr'))
M['preg'] = load('stomach/stomach-pregnant-incr')
for g in ('female', 'male'):
    # 嬰兒：只要臉型、胖瘦、長短
    for e in ('asian', 'caucasian', 'african'): M[f'eth.{g}.baby.{e}'] = load(f'macrodetails/{e}-{g}-baby')
    z = load(f'macrodetails/universal-{g}-baby-averagemuscle-averageweight'); M[f'uni.{g}.baby'] = z
    for k, n in (('fat+', 'maxweight'), ('fat-', 'minweight')): M[f'{k}.{g}.baby'] = load(f'macrodetails/universal-{g}-baby-averagemuscle-{n}') - z
    for a in ('child', 'young', 'old'):
        for e in ('asian', 'caucasian', 'african'): M[f'eth.{g}.{a}.{e}'] = load(f'macrodetails/{e}-{g}-{a}')
        z = load(f'macrodetails/universal-{g}-{a}-averagemuscle-averageweight'); M[f'uni.{g}.{a}'] = z
        for k, n in (('mus+', 'maxmuscle-averageweight'), ('mus-', 'minmuscle-averageweight'), ('fat+', 'averagemuscle-maxweight'), ('fat-', 'averagemuscle-minweight')): M[f'{k}.{g}.{a}'] = load(f'macrodetails/universal-{g}-{a}-{n}') - z
        for k, n in (('tall+', 'max'), ('tall-', 'min')): M[f'{k}.{g}.{a}'] = load(f'macrodetails/height/{g}-{a}-averagemuscle-averageweight-{n}height')
def unit(n): return .5 * (load('expression/units/asian/' + n) + load('expression/units/caucasian/' + n))
def u2(n): return unit(n % 'left') + unit(n % 'right')
EXPR = dict(blink=u2('eye-%s-closure'), wide=u2('eye-%s-opened-up'), slit=u2('eye-%s-slit'), browDown=u2('eyebrows-%s-down'), browSad=u2('eyebrows-%s-inner-up'), browUp=u2('eyebrows-%s-up'),
            smile=unit('mouth-corner-puller'), frown=unit('mouth-depression'), open=unit('mouth-open'), press=unit('mouth-compression'), sneer=u2('nose-%s-elevation'))
for k, v in EXPR.items(): M['x.' + k] = v
# ---- 著色遮罩：用變形幅度找出嘴唇、臉頰、眉毛等位置 ----
def norm(d): m = np.linalg.norm(d, axis=1); return m / m.max()
lip = np.maximum(norm(load('mouth/mouth-upperlip-volume-incr')), norm(load('mouth/mouth-lowerlip-volume-incr'))); chk = norm(both('cheek/*-cheek-volume-incr')); nose = norm(load('nose/nose-scale-horiz-incr'))
brow = norm(load('eyebrows/eyebrows-trans-up')); ear = norm(both('ears/*-ear-scale-incr')); lids = norm(u2('eye-%s-closure'))
eyeC = [P[[v for f in faces[f'helper-{s}-eye'] for v, _ in f]].mean(0) for s in 'lr']
masks = np.stack([lip, chk, nose, brow, ear, lids], 1)
# ---- 輸出 ----
blob = bytearray(); H = dict(n=N, used=len(used), bones=order, parent=parent, parts={}, morphs={}, arrays={}, source='MakeHuman base mesh, targets and default rig. CC0 1.0.')
def put(a):
    a = np.ascontiguousarray(a)
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(a.tobytes()); return [o, int(a.size), {'int16': 'i2', 'uint16': 'u2', 'uint8': 'u1', 'float32': 'f4', 'uint32': 'u4', 'int8': 'i1'}[a.dtype.name]]
SC = 1 / 3000.; H['scale'] = SC
H['arrays']['base'] = put(np.round(base.T / SC).astype(np.int16))
top = np.argsort(-W[used], 1)[:, :4]; tw = np.take_along_axis(W[used], top, 1); tw = np.round(tw / tw.sum(1, keepdims=True) * 255); tw[:, 0] += 255 - tw.sum(1)
H['arrays']['bi'] = put(top.astype(np.uint8)); H['arrays']['bw'] = put(tw.astype(np.uint8)); H['arrays']['mask'] = put(np.round(masks[used] * 255).astype(np.uint8))
for k, fs in parts.items():
    seen, vi, uv, tri = {}, [], [], []
    for f in fs:
        q = []
        for v, t in f:
            if (v, t) not in seen: seen[v, t] = len(vi); vi.append(idx[v]); uv.append(UV[t])
            q.append(seen[v, t])
        tri += [q[0], q[1], q[2]] + ([q[0], q[2], q[3]] if len(q) == 4 else [])
    H['parts'][k] = dict(v=put(np.array(vi, np.uint16)), uv=put(np.round(np.array(uv) * 65535).clip(0, 65535).astype(np.uint16)), tri=put(np.array(tri, np.uint16)))
tot = 0
for k, d in M.items():
    q = np.round(gather(d) / SC / 2).astype(np.int32); nz = np.flatnonzero(np.abs(q).max(1) > 0)
    if len(nz) == 0: continue
    dense = len(nz) > N * .6; ii = np.arange(N) if dense else nz; v = q[ii].T
    e = dict(d=put(np.diff(v, axis=1, prepend=0).astype(np.int16)))
    if not dense: e['i'] = put(ii.astype(np.uint16))
    H['morphs'][k] = e; tot += len(ii)
H['eye'] = [list(map(float, c)) for c in eyeC]
j = json.dumps(H, separators=(',', ':')).encode(); raw = len(j).to_bytes(4, 'little') + j; raw += b' ' * (-len(raw) % 4); raw += bytes(blob)
z = gzip.compress(raw, 9, mtime=0); OUT.write_bytes(z); print('變形', len(H['morphs']), '原始', len(raw), '壓縮', len(z))
