import argparse, json, random, statistics, time, tracemalloc, platform
from pathlib import Path
from src.geoid96_candidate import Geoid96, PIN, EGM, ELL
GRID=Path('/usr/share/proj/egm96_15.gtx')

def science(g):
    import pyproj
    pyproj.network.set_network_enabled(False)
    ref=pyproj.Transformer.from_pipeline('+proj=vgridshift +grids='+str(GRID))
    rnd=random.Random(244)
    pts=[(lat,lon) for lat in (-90,-89.999,-45.25,0,23.5,89.999,90) for lon in (-180,-179.999,-90.25,0,90.25,179.999,180)]
    pts += [(rnd.randint(-360,360)/4,rnd.randint(-720,720)/4) for _ in range(256)]
    pts += [(rnd.uniform(-90,90),rnd.uniform(-180,180)) for _ in range(512)]
    diffs=[]; roundtrips=[]; und=[]
    for lat,lon in pts:
        und.append(g.undulation(lat,lon))
        for h in (-10000.,0.,1234.567):
            x=g.convert(lat,lon,h,EGM,ELL)
            y=g.convert(lat,lon,h,ELL,EGM)
            rx=ref.transform(lon,lat,h,direction='INVERSE',errcheck=True)[2]
            ry=ref.transform(lon,lat,h,errcheck=True)[2]
            diffs.extend((abs(x-rx),abs(y-ry)))
            roundtrips.append(abs(g.convert(lat,lon,x,ELL,EGM)-h))
    seam=[abs(g.undulation(lat,-180)-g.undulation(lat,180)) for lat in range(-90,91)]
    poles=[abs(g.undulation(lat,lon)-g.undulation(lat,0)) for lat in (-90,90) for lon in range(-180,181)]
    assert max(diffs)<=1e-8 and max(roundtrips)<=1e-10 and max(seam)==max(poles)==0
    assert g.convert(0,0,None,EGM,ELL) is None
    return dict(grid_sha256=PIN,points=len(pts),reference_comparisons=len(diffs),roundtrips=len(roundtrips),max_reference_difference_m=max(diffs),max_roundtrip_m=max(roundtrips),seam_checks=len(seam),pole_checks=len(poles),sample_undulation_range_m=[min(und),max(und)],origin_undulation_m=g.undulation(0,0),proj=pyproj.proj_version_str,pyproj=pyproj.__version__)

def cost(g):
    rnd=random.Random(244); pts=[(rnd.uniform(-90,90),rnd.uniform(-180,180)) for _ in range(64)]
    obs=[(*pts[i%64],float(i%2000-1000)) for i in range(8192)]
    f=lambda reuse:g.batch(obs,EGM,ELL,reuse=reuse)
    assert f(False)==f(True)
    pairs=[]
    for i in range(5):
        times={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns(); result=f(mode); times[mode]=time.perf_counter_ns()-start
        pairs.append([times[False],times[True]])
    peaks=[]
    for mode in (False,True):
        tracemalloc.start(); result=f(mode); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    ratios=[b/a for a,b in pairs]; median=statistics.median(ratios); wins=sum(r<1 for r in ratios)
    return dict(pairs_ns=pairs,ratios=ratios,median_ratio=median,wins=wins,peaks=peaks,equal=True,decision='OPT_IN_REPEATED_SITE_ONLY' if median<=.9 and wins>=4 and peaks[1]<=1.2*peaks[0] else 'NOT_ADOPTED',python=platform.python_version())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cost',action='store_true');a=p.parse_args();g=Geoid96(GRID.read_bytes(),PIN);print(json.dumps(cost(g) if a.cost else science(g),sort_keys=True,indent=2))
