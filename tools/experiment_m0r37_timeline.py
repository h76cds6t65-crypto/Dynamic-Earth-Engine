import tempfile,json,time,statistics
from pathlib import Path
from src import m0_v19 as rt, history_timeline as ht, micro_world_map as m, core_recovery_audit as audit
from src.m0 import digest

def fixture(path,reopen=False):
    w=rt.World(path,profile='natural'); observed=[w.verify()]; receipts=[None]
    ops=[('sea_level',{'level_mm':2500})]+[('step',{'to':i*250000000}) for i in range(1,5)]+[('sea_level',{'level_mm':0})]+[('step',{'to':i*250000000}) for i in range(5,13)]
    for i,(op,args) in enumerate(ops):
        p=rt.command(f'flux-{i}',observed[-1]['version'],op,profile='natural',**args); r=w.execute('coordinator',p,observed[-1]['generation']); receipts.append(r); observed.append(w.snapshot())
        if i in (7,13):
            w.checkpoint()
            if reopen and i==7:w.close();w=rt.World(path,profile='natural')
    before=audit.fingerprints(w); t=ht.Timeline(w); assert t.count==15
    assert all(t.snapshot(i)==s and t.receipt(i)==receipts[i] for i,s in enumerate(observed));assert t.snapshot(14)==w.verify()
    views=[t.view(i) for i in range(t.count)]
    assert all(v['ledger']['water_residual_ng']==v['ledger']['solid_residual_ng']=='0' for v in views)
    assert before==audit.fingerprints(w);w.close();return t,views,before

def render(views):
    p=['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="355" viewBox="0 0 920 355">','<rect width="920" height="355" fill="#f7f9fa"/>','<g font-family="sans-serif" fill="#243447">','<text x="20" y="25" font-size="18">Synthetic committed history | 5 x 5 m | depth mm</text>']
    layer=m.LAYERS[2]
    for j,v in enumerate(views):
        x=20+j*225;y=70
        p.append(f'<text x="{x}" y="49" font-size="12">v{v["version"]} | {int(v["tick_ns"])/1e9:g} s | sea {v["sea_level_mm"]} mm</text>')
        p.append(f'<text x="{x}" y="63" font-size="10">SHA256 {v["source_hash"][:16]}...</text>')
        for c in v['cells']:
            r,k=map(int,c['id'][1:].split('c'));p.append(f'<rect x="{x+k*20}" y="{y+r*20}" width="20" height="20" fill="{m.color(c,layer)}"/>')
        p.append(f'<rect x="{x}" y="{y}" width="200" height="200" stroke="#536775" fill="none"/>')
    for i,(color,lab) in enumerate(zip(layer[3],['0','0–1','1–10','10–100','100–1000','>1000'])):
        x=20+i*140;p.append(f'<rect x="{x}" y="290" width="15" height="15" fill="{color}"/><text x="{x+20}" y="302" font-size="12">{lab.replace(">","&gt;")}</text>')
    p.append('<text x="20" y="332" font-size="12">Exact committed states only; no interpolation, no physical validation. Full hashes in JSON.</text></g></svg>');return '\n'.join(p)+'\n'

def main():
    with tempfile.TemporaryDirectory() as d:
        a,av,af=fixture(Path(d)/'a.db');b,bv,bf=fixture(Path(d)/'b.db',True)
    assert a.index()==b.index() and av==bv and af==bf
    assert a.version_at(0)==1 and a.version_at(1000000000)==6 and a.version_at(999999999)==4
    qs=[i*3000000 for i in range(1001)]; ticks=tuple(int(x['tick_ns']) for x in a.index())
    linear=lambda:[max(i for i,t in enumerate(ticks) if t<=q) for q in qs]
    indexed=lambda:[a.version_at(q) for q in qs]
    assert linear()==indexed();pairs=[]
    for j in range(5):
        pair={}
        for name,fn in ([('linear',linear),('indexed',indexed)] if j%2==0 else [('indexed',indexed),('linear',linear)]):
            start=time.perf_counter_ns();res=fn();pair[name]=(time.perf_counter_ns()-start)/1e6;assert res==indexed()
        pairs.append(pair)
    svg=render([av[i] for i in (0,1,5,6)]);Path('evidence/M0R37-history.svg').write_text(svg)
    out=dict(index=a.index(),same_tick_versions=[[0,1],[5,6]],selection={'0':1,'999999999':4,'1000000000':6},head_chain=a.head_chain,reopen_exact=True,read_only=True,water_residual_ng=0,solid_residual_ng=0,map_hash=digest(svg),benchmark_pairs_ms=pairs,medians_ms={k:statistics.median(p[k] for p in pairs) for k in pairs[0]},query_count=len(qs),scope='bounded privileged synthetic diagnostic only')
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
