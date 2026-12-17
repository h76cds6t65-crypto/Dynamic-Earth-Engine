"""Pinned I62/I63 receipt decomposition; read-only, no new physical replay."""
import argparse, json, sqlite3, hashlib
from pathlib import Path
from fractions import Fraction as F
from contextlib import closing
from run_common import preflight, source, mask, sha, need
PINS={1:'187b821560a13943da32b703456219936c0573fe1fffa82bd754649e68b885ab',2:'ca638c901e04ce7f0bb31fd2a0538fd02e821fe0548c2519b48177c58618b5d9',4:'24a8981c50c5f8965248773396af752ea58072a1d8c91deb1efd856b1c7894c4'}
HEADS={1:'a8f588785bf1fd375331b525690631e917141d6c4ee0ff24db8cc080b6b28d7d',2:'a8560b0e61b440588ad2d2d1a72eecfe551d1b6d6b611906e2e2869465bbf0eb',4:'00f0739859196bc379852439f1d450c482d1cc807937ea3a0fa4f3b68c819004'}
TIMES=(1000000,16000000,32000000,64000000,96000000,112000000)

def inspect(a,f):
    from bounded import BoundedSurface, fraction, mass, geometry
    from src.r02_epoch_ledger import canonical,pin
    s=source(a.inputs/f'f{f}.sqlite',f);m=BoundedSurface(s,mask(f));path=a.candidates/f'f{f}.sqlite' if f!=4 else a.fine
    need(sha(path)==PINS[f],'database SHA'); x,ls=m.validate(m.initial)
    coast=[(i,j,L) for i,j,L,_ in m.surface.mesh.faces if j is not None and m.sea[i]!=m.sea[j]]
    stats=dict(cells=len(m.keys),sea_area_m2=str(sum(ar for ar,sea in zip(m.area,m.sea) if sea)),shore_length_m=sum(L for _,_,L in coast),shore_faces=len(coast),surface_m3=str(sum(r[0] for r in x)),pore_m3=str(sum(v[2] for v in ls)),initial_carbon_ng=m.carbon0)
    gross={k:F(0) for k in ('E','D','B','T','E_shore','T_land_sea','T_sea_land','dry','water_land_sea','water_sea_land','export')};shoreland={j if m.sea[i] else i for i,j,_ in coast}; stats['shore_land_area_m2']=str(sum(m.area[i] for i in shoreland)); snaps={}; prior=None;tick=0;rows=0
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        need(db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall(),'integrity')
        for seq,h,raw in db.execute('select seq,hash,body from epoch_events order by seq'):
            b=json.loads(raw);need(seq==rows==b['seq'] and b['prior']==prior and h==hashlib.sha256(raw.encode()).hexdigest() and canonical(b)==raw,'event chain'); rows+=1;prior=h
            if seq==0:need(b['state']==m.initial,'genesis');continue
            need(b['tick']==tick+b['request']['dt_ns']==b['state']['tick'],'clock');tick=b['tick'];r=b['receipt']
            if tick>max(TIMES):continue
            for name,i,j,c,d,v,w in r['solid']:
                w=fraction(w);k=name[0];gross[k]+=w
                if k=='E' and i in shoreland:gross['E_shore']+=w
                if k=='T' and m.sea[i]!=m.sea[j]:gross['T_sea_land' if m.sea[i] else 'T_land_sea']+=w
            for i,j,l,rr in r['faces']:
                if j is not None and m.sea[i]!=m.sea[j]:
                    w=fraction(l[0]);signed=w if not m.sea[i] else -w;gross['water_land_sea']+=max(signed,F(0));gross['water_sea_land']+=max(-signed,F(0))
            gross['dry']+=sum((fraction(v)/10**12 for _,_,_,v in r['dry']),F(0))
            gross['export']+=sum((fraction(v[2]) for _,v,_ in r['reset']),F(0))
            if tick in TIMES:
                xx,ll=m.validate(b['state']);susp=sum(v[3] for v in xx)
                need(gross['export']==fraction(b['state']['solid_out'])==gross['T_land_sea']-gross['T_sea_land'],'shore export identity')
                need(gross['E']-gross['D']-gross['dry']-gross['export']==susp,'suspended closure')
                snaps[str(tick)]={**{k:float(v) for k,v in gross.items()},'export_ng':str(gross['export']*10**12),'suspended_kg':float(susp),'export_fraction_of_erosion':float(gross['export']/gross['E']) if gross['E'] else None}
    need(prior==HEADS[f] and set(snaps)==set(map(str,TIMES)) and sha(path)==PINS[f],'head/windows/unchanged')
    return dict(factor=f,initial=stats,chain_rows=rows,windows=snaps,sha256=PINS[f])

def run(a):
    preflight(a);return dict(scope='read-only pinned receipt decomposition, not new physical replay or causal experiment',runs=[inspect(a,f) for f in (1,2,4)])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('overlay','base','base_archive','carbon','i59','i61','inputs','candidates','fine'):p.add_argument(k,type=Path)
    print(json.dumps(run(p.parse_args()),indent=2,sort_keys=True))
