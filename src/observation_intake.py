"""Offline observation intake and fixed-slope diagnostic; no authoritative state writes."""
import csv
from fractions import Fraction
from functools import lru_cache
from math import sqrt
from pathlib import Path
from src import road_natural as rn, spatial

DATA=Path(__file__).resolve().parents[1]/'content/observations/hess2020_a1.csv'
DT=3_906_250
REFERENCE=Fraction(1,16000) # volumetric discharge per metre width, m²/s

def read_observations(path=DATA):
    with open(path,encoding='utf-8',newline='') as f:
        r=csv.DictReader(f)
        if r.fieldnames!=['case','run','depth_m','discharge_m3_s']: raise ValueError('columns')
        values=[]
        for row in r:
            if None in row or any(v is None for v in row.values()): raise ValueError('malformed row')
            c,i=int(row['case']),int(row['run']); h,q=Fraction(row['depth_m']),Fraction(row['discharge_m3_s'])
            if c not in (1,2) or i<1 or h<=0 or q<=0: raise ValueError('observation domain')
            values.append((c,i,h,q))
    expected=[(c,i) for c,k in ((1,9),(2,10)) for i in range(1,k+1)]
    if [(c,i) for c,i,_,_ in values]!=expected: raise ValueError('missing, duplicate or unordered observations')
    return tuple(values)

def summary(rows):
    out=[]
    for c in (1,2):
        points=[(h,q) for case,_,h,q in rows if case==c]
        a,b=points[0],points[-1]
        out.append(dict(case=c,observations=len(points),depth_endpoints_m=[float(a[0]),float(b[0])],discharge_endpoints_m3_s=[float(a[1]),float(b[1])],discharge_ratio=float(b[1]/a[1]),depth_ratio=float(b[0]/a[0])))
    return dict(status='NOT_SUPPORTED_MATCHED_VALIDATION',reason='compound cross section and vegetation resistance not represented; uncertainty not imported',cases=out)

@lru_cache(maxsize=3)
def plan(side):
    if type(side) is not int or side not in (250,500,1000): raise ValueError('fixed strip side')
    cols=16000//side; cells=tuple(f'r0c{i}' for i in range(cols)); mass=side**2*10**6; cap=10**9*side**2//10**6
    q=side*mass*DT//(2000*8*cap)
    return cells,mass,q

def strip(side,depth,*,candidate=False,cached=True):
    if type(depth) is not int or depth not in (160,320): raise ValueError('fixed wet depth')
    if type(candidate) is not bool or type(cached) is not bool: raise ValueError('mode')
    cells,mass,q=(plan if cached else plan.__wrapped__)(side)
    before=dict.fromkeys(cells,depth*mass)
    e={k:1000-i*side//2000 for i,k in enumerate(cells)}
    if candidate:
        after=before.copy();moves=[]
        for a,b in zip(cells,cells[1:]):
            after[a]-=q;after[b]+=q
            moves.append(dict(source=a,destination=b,amount_ng=q,mode='internal'))
    else:
        after,ins,outs,moves,_=rn.relax(e,before,set(),DT,1,len(cells),side,cached=cached)
        if ins or outs: raise ArithmeticError('closed strip boundary')
    if min(after.values())<0 or sum(after.values())!=sum(before.values()): raise ArithmeticError('ledger')
    by_pair={(m['source'],m['destination']):m['amount_ng'] for m in moves}
    if len(by_pair)!=len(moves) or not set(by_pair)<=set(zip(cells,cells[1:])): raise ArithmeticError('face directions')
    masses=[by_pair.get((a,b),0) for a,b in zip(cells,cells[1:])]
    flux=[Fraction(v,DT*1000*side) for v in masses] # ng/ns -> kg/s /1000; /rho and /width cancel 1000
    errors=[float((v-REFERENCE)/REFERENCE) for v in flux]
    return dict(side_mm=side,depth_mm=depth,candidate=candidate,faces=len(masses),zero_faces=masses.count(0),face_masses_ng=masses,relative_rmse=sqrt(sum(x*x for x in errors)/len(errors)),max_relative_error=max(abs(x) for x in errors),water_residual_ng=sum(after.values())-sum(before.values()),min_water_ng=min(after.values()),mean_unit_width_m2_s=float(sum(flux)/len(flux)))

def render_observations(rows):
    """Measured points only. Axes are depth (m) and discharge (m³/s)."""
    p=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="440" viewBox="0 0 720 440">','<rect width="720" height="440" fill="#fff"/>','<g font-family="sans-serif" fill="#263746">','<text x="36" y="27" font-size="18" font-weight="bold">Measured laboratory stage-discharge observations</text>','<text x="36" y="49" font-size="12">HESS 2020 Table A1 | vegetated compound flume | not matched model validation</text>']
    def xy(h,q):return 85+(float(h)-.15)/.15*565,350-float(q)/.06*260
    for h in (.15,.18,.21,.24,.27,.30):
        x,_=xy(h,0);p.append(f'<path d="M{x:.3f} 90V350" stroke="#ddd"/><text x="{x:.3f}" y="369" text-anchor="middle" font-size="11">{h:.2f}</text>')
    for q in (0,.01,.02,.03,.04,.05,.06):
        _,y=xy(.15,q);p.append(f'<path d="M85 {y:.3f}H650" stroke="#ddd"/><text x="77" y="{y+4:.3f}" text-anchor="end" font-size="11">{q:.2f}</text>')
    for c,_,h,q in rows:
        x,y=xy(h,q);p.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="4.5" fill="{("#286f9b" if c==1 else "#b45e35")}"/>')
    p.extend(['<text x="367" y="391" text-anchor="middle" font-size="13">Water depth (m)</text>','<text x="21" y="220" transform="rotate(-90 21 220)" text-anchor="middle" font-size="13">Discharge (m³/s)</text>','<circle cx="90" cy="414" r="4" fill="#286f9b"/><text x="100" y="418" font-size="12">Case 1</text>','<circle cx="175" cy="414" r="4" fill="#b45e35"/><text x="185" y="418" font-size="12">Case 2</text>','<text x="270" y="418" font-size="11">CC BY 4.0 | Kiczko et al. (2020)</text>','</g></svg>'])
    return '\n'.join(p)+'\n'
