"""Privileged, bounded schema19 natural step receipt projection; not a player API."""
from collections import defaultdict
from html import escape
from src import micro_world_map as m
from src.m0 import digest


def project(before, after, receipt, identity, *, before_hash, after_hash, receipt_hash):
    n=m.checked(before,identity,before_hash); q=m.checked(after,identity,after_hash)
    need=m.require
    need(before['profile']=='natural' and after['profile']=='natural','natural profile only')
    need(n['config_hash']==q['config_hash'] and before['version']+1==after['version'] and before['tick']<after['tick'],'adjacent positive interval')
    need(digest(receipt)==receipt_hash,'receipt hash')
    need(all(receipt.get(k)==v and type(receipt.get(k)) is type(v) for k,v in identity.items()),'receipt identity')
    need(receipt['actor']=='coordinator' and receipt['version']==after['version'] and receipt['tick']==after['tick'] and receipt['state_hash']==after_hash,'receipt binding')
    effects=receipt['effects']; need(len(effects)==1,'bounded single effect')
    e=effects[0]; start,end=before['tick'],after['tick']; dt=end-start
    need(e['module']=='M1e-rate-adaptive-v1' and e['status']=='APPLIED' and e['start']==start and e['end']==end and e['state_hash']==digest(q),'step effect')
    cells=set(n['water_ng']); sea=set(n['sea']); faces=defaultdict(lambda:[0,0]); sums=dict.fromkeys(('rain','face_in','face_out','coast_in','coast_out','sediment_face_out','sediment_coast_out'),0); count=0; cursor=start
    def mass(x):
        need(type(x) is int and x>=0,'mass');return x
    def pair(a,b):
        need(a in cells and b in cells,'unknown cell'); ar,ac=map(int,a[1:].split('c'));br,bc=map(int,b[1:].split('c'))
        need(abs(ar-br)+abs(ac-bc)==1,'nonadjacent face');return tuple(sorted((a,b)))
    for block in e['accepted']:
        need(block['start']==cursor and block['end']>cursor and len(block['substeps'])==2,'accepted coverage')
        for step in block['substeps']:
            need(step['start']==cursor and cursor<step['end']<=block['end'] and step['module']=='GEO:dimensioned-rate-v1' and step['status']=='APPLIED','substep coverage')
            cursor=step['end'];count+=1;sums['rain']+=mass(step['rain_ng']);seen=set();water={}
            for move in step['transfers']:
                a,b=move['source'],move['destination']; f=pair(a,b);v=mass(move['amount_ng']);mode=move['mode']
                need(v>0 and f not in seen and not (a in sea and b in sea),'invalid water face');seen.add(f);water[a,b]=v
                need(mode==('sea-in' if a in sea else 'sea-out' if b in sea else 'internal'),'transfer mode')
                faces[f][int(a!=f[0])]+=v
                if mode=='sea-in':sums['face_in']+=v
                if mode=='sea-out':sums['face_out']+=v
            sed=0;seen_sed=set()
            for move in step['sediment_transfers']:
                a,b=move['source'],move['destination'];v=mass(move['amount_ng']);pair(a,b)
                need(v>0 and (a,b) in water and (a,b) not in seen_sed and a not in sea,'invalid sediment face');seen_sed.add((a,b))
                if b in sea:sed+=v
            need(sed==mass(step['sediment_out_ng']),'sediment face ledger');sums['sediment_face_out']+=sed
            c=step['coast_reconciliation']; ins=set(c['inundated']); outs=set(c['disconnected'])
            need(len(ins)==len(c['inundated']) and len(outs)==len(c['disconnected']) and ins<=cells-sea and outs<=sea,'coast membership')
            sea=(sea-outs)|ins
            for k,source in [('coast_in','sea_in_ng'),('coast_out','sea_out_ng'),('sediment_coast_out','sediment_out_ng')]:sums[k]+=mass(c[source])
        need(cursor==block['end'],'block end')
    need(count>0 and cursor==end and sea==set(q['sea']),'complete coverage')
    for field,amount in [('rain_in_ng',sums['rain']),('sea_in_ng',sums['face_in']+sums['coast_in']),('sea_out_ng',sums['face_out']+sums['coast_out']),('sediment_out_ng',sums['sediment_face_out']+sums['sediment_coast_out'])]:need(q[field]-n[field]==amount,'interval ledger '+field)
    rows=[dict(a=a,b=b,ab_ng=str(ab),ba_ng=str(ba),net_ng=str(ab-ba),mean_net_kg_s=[str(ab-ba),str(1000*dt)]) for (a,b),(ab,ba) in sorted(faces.items())]
    return dict(format='natural-interval-face-flux-v1',synthetic=True,identity=dict(identity),before_hash=before_hash,after_hash=after_hash,receipt_hash=receipt_hash,start_ns=str(start),end_ns=str(end),version=after['version'],accepted_substeps=count,faces=rows,ledger={k:str(v) for k,v in sums.items()},scope='accepted face transfers only; coast resets separately; interval mean mass flow, not velocity or instantaneous discharge')


def render(view):
    """One fixed diagnostic grid; arrows show signed net direction, not velocity."""
    p=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="650" viewBox="0 0 720 650">','<rect width="720" height="650" fill="#f7f9fa"/>','<defs><marker id="arrow" markerUnits="userSpaceOnUse" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7z" fill="#17678a"/></marker></defs>','<g font-family="sans-serif" fill="#243447">','<text x="24" y="30" font-size="19" font-weight="bold">Synthetic interval water mass transfers</text>',f'<text x="24" y="52" font-size="13">{escape(view["start_ns"])} to {escape(view["end_ns"])} ns | 5 x 5 m | 0.5 m cells</text>',f'<text x="24" y="72" font-size="10">Receipt hash: {escape(view["receipt_hash"])}</text>',f'<text x="24" y="88" font-size="10">End snapshot: {escape(view["after_hash"])}</text>']
    for r in range(11):p.append(f'<path d="M24 {110+r*44}h440 M{24+r*44} 110v440" stroke="#c4d0d5" fill="none"/>')
    def xy(k):r,c=map(int,k[1:].split('c'));return 46+c*44,132+r*44
    for f in view['faces']:
        v=int(f['net_ng']);a,b=(f['a'],f['b']) if v>=0 else (f['b'],f['a']);x,y=xy(a);X,Y=xy(b)
        if v==0:continue
        dx,dy=(X-x)//4,(Y-y)//4; den=int(f['mean_net_kg_s'][1]);width=1+sum(abs(v)*k>den for k in (1000,100,10,1))
        p.append(f'<path d="M{x+dx} {y+dy} L{X-dx} {Y-dy}" stroke="#17678a" stroke-width="{width}" fill="none" marker-end="url(#arrow)"/>')
    p.extend(['<text x="484" y="130" font-size="13" font-weight="bold">Mean net kg/s</text>'])
    for i,label in enumerate(['0 to 0.001','0.001 to 0.01','0.01 to 0.1','0.1 to 1','greater than 1']):p.append(f'<path d="M486 {155+i*27}h30" stroke="#17678a" stroke-width="{i+1}"/><text x="525" y="{159+i*27}" font-size="12">{label}</text>')
    p.extend(['<text x="24" y="580" font-size="13">Net arrows only; opposing gross transfers retained in JSON.</text>','<text x="24" y="602" font-size="13">Coast resets are separate ledger entries, not directional faces.</text>','<text x="24" y="624" font-size="13">No instantaneous velocity; synthetic diagnostic; M1 convergence FAIL.</text>','</g></svg>'])
    return '\n'.join(p)+'\n'
