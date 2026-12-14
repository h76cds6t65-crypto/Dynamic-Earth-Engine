"""Research-only counterfactual sediment correction on one matched E018 window."""
from fractions import Fraction as F
from src.m1_acscs import Face, correct_exact, require
from src.r01_matched_flux import compare
from src.r01_e018_bridge import stock, NG


def build_faces(support, low, rows, *, indexed=True):
    """Already validated logs. Each interior face has two gross channels."""
    m = support.mesh
    # Map physical support to the face and orientation, never a parent-face sum.
    lookup = {(group,e,fine):(k,sign) for group,e,fine,k,sign in support.strips}
    targets = []
    for key, l, r, *_ in rows:
        k, sign = lookup[key[4:]]
        pair = tuple(F(v)*NG for v in r[2:])
        targets.append((k, pair if sign==1 else pair[::-1]))
    require(len({k for k,_ in targets})==len(targets), 'duplicate target')
    target_map = dict(targets) if indexed else None
    faces = []
    for k,(i,j,_,_) in enumerate(m.faces):
        if j is None:
            continue
        masses = [row[2][k][2][3] for row in low.log]
        pair = (sum(max(v,F(0)) for v in masses)*NG,
                sum(max(-v,F(0)) for v in masses)*NG)
        ref = target_map.get(k,pair) if indexed else next((p for q,p in targets if q==k),pair)
        for direction,(a,b) in enumerate(((i,j),(j,i))):
            faces.append(Face(f'{k:08d}/{direction}',m.keys[a],m.keys[b],pair[direction],ref[direction]))
    return tuple(faces)


def candidate(support, low, ref, window_ns, *, indexed=True):
    """Replace the baseline once, starting from the exact original stock.

    A counterfactual only: never submit to E018 or feed corrected stocks back.
    """
    require(len(low.log)*low.dt_ns==len(ref.log)*ref.dt_ns==window_ns,'one complete window')
    rows = compare(support,low,ref,window_ns)
    faces = build_faces(support,low,rows,indexed=indexed)
    keys = support.mesh.keys
    initial = {k:x[3]*NG for k,x in zip(keys,low.initial,strict=True)}
    baseline = {k:x[3]*NG for k,x in zip(keys,low.log[-1][1],strict=True)}
    final, records = correct_exact(initial,faces)
    # Independent reconstruction of baseline and net corrections.
    reconstructed = dict(initial)
    patched = dict(baseline)
    for r in records:
        a,b = r['left'],r['right']
        reconstructed[a]-=r['low']; reconstructed[b]+=r['low']
        patched[a]-=r['applied']; patched[b]+=r['applied']
        require(min(r['low'],r['reference'])<=r['flux']<=max(r['low'],r['reference']), 'directed interval')
    require(reconstructed==baseline and patched==final,'baseline/correction identity')
    for r in records:
        r['unresolved']=r['reference']-r['flux']
    return {k:stock(v) for k,v in final.items()},tuple(records)
