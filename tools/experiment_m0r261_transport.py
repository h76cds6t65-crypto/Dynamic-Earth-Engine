"""Original coupled trajectory replay and common passive source pulses, diagnostic only."""
import json
from unittest.mock import patch
from src import coastal_refinement as c, spatial as s, sediment_replay as sr
from tools.experiment_coastal_refinement import abrupt
from src.m0 import digest
KG=10**12
EXPECTED={2:107.766397529105,4:127.874548313755}

def capture(f):
    frames=[]; rec0=s.reconcile; trans0=c.transport
    def trans(bed,susp,before,after,moves,sea,**kw):
        b,u,r=trans0(bed,susp,before,after,moves,sea,**kw)
        frames.append(dict(bed=bed.copy(),susp=susp.copy(),before=before.copy(),after=after.copy(),moves=tuple(dict(m) for m in moves),sea=tuple(sorted(sea)),kw=kw.copy(),b=b.copy(),u=u.copy(),r=r))
        return b,u,r
    def rec(x,*args,**kwargs):
        result=rec0(x,*args,**kwargs)
        if frames:
            frames[-1]['postsea']=tuple(sorted(x['sea']));frames[-1]['postsusp']=x['suspended_ng'].copy();frames[-1]['postwater']=x['water_ng'].copy();frames[-1]['rec_export']=result['sediment_out_ng']
        return result
    with patch.object(c,'transport',trans),patch.object(s,'reconcile',rec): result=abrupt(f)
    result.pop('seconds');assert result['sediment_out_kg']==EXPECTED[f]
    return frames,result

def replay(frames):
    bed=frames[0]['bed'].copy();u=frames[0]['susp'].copy();export=checks=0
    for x in frames:
        assert bed==x['bed'] and u==x['susp']
        b,v,r=c.transport(bed,u,x['before'],x['after'],x['moves'],x['sea'],**x['kw'])
        assert (b,v,r)==(x['b'],x['u'],x['r'])
        rex=sum(v[k] for k in x['postsea']);assert rex==x['rec_export']
        for k in x['postsea']:v[k]=0
        assert v==x['postsusp'];export+=r['sediment_out_ng']+rex
        bed,u=b,v;checks+=len(bed)
    assert sum(bed.values())+sum(u.values())+export==sum(frames[0]['bed'].values())+sum(frames[0]['susp'].values())
    return dict(export_ng=export,cell_steps=checks,final_suspension_ng=sum(u.values()),trajectory_sha256=digest([(x['before'],x['after'],x['moves'],x['sea'],x['postsea'],x['postwater']) for x in frames]))

def groups(frames,f):
    x=frames[0];parents=dict(sr.parent_index(tuple(sorted(x['before'])),f));g={}
    for k,p in parents.items():g.setdefault(p,[]).append(k)
    return {p:tuple(ks) for p,ks in g.items() if len(ks)==f*f and all(x['before'][k]>0 and k not in x['sea'] for k in ks)},parents

def compile_frames(frames):
    plans=[]
    for x in frames:
        sea=set(x['sea']);plans.append(tuple((m['source'],m['destination'],m['amount_ng']) for m in x['moves'] if m['source'] not in sea))
    return plans

def pulses(frames,f,eligible,*,compiled=True):
    g,parents=groups(frames,f);keys=tuple(sorted(parents));plans=compile_frames(frames) if compiled else None;out={}
    for p in eligible:
        stock=dict.fromkeys(keys,0);dry=export=rexport=0;cross={};checkpoints=[]
        for k in g[p]:stock[k]=KG//(f*f)
        assert sum(stock.values())==KG
        for i,x in enumerate(frames):
            sea=set(x['sea']);postsea=set(x['postsea']);delta=dict.fromkeys(keys,0)
            edges=plans[i] if compiled else [(m['source'],m['destination'],m['amount_ng']) for m in x['moves'] if m['source'] not in sea]
            assert all(not stock[k] or x['before'][k]>0 for k in keys)
            for a,b,q in edges:
                if not stock[a]:continue
                amount=stock[a]*q//x['before'][a];delta[a]-=amount
                if b in sea:export+=amount
                else:delta[b]+=amount
                if parents[a]!=parents[b] and amount:
                    edge=parents[a]+'>'+parents[b];cross[edge]=cross.get(edge,0)+amount
            stock={k:stock[k]+delta[k] for k in keys};assert min(stock.values())>=0
            for k in keys:
                if not x['after'][k]:dry+=stock[k];stock[k]=0
                if k in postsea:rexport+=stock[k];stock[k]=0
            assert sum(stock.values())+dry+export+rexport==KG
            t=(i+1)*x['kw']['dt_ns']
            if t in (250000000,500000000,750000000,1000000000):checkpoints.append(dict(time_ns=t,export_ng=export+rexport,suspension_ng=sum(stock.values()),dry_ng=dry))
        out[p]=dict(export_ng=export+rexport,reconcile_export_ng=rexport,suspended_ng=sum(stock.values()),dry_ng=dry,cross_parent_ng=cross,final_parent_suspension=sr.aggregate(stock,parents),checkpoints=checkpoints)
    return out

def reference_pulse(frames,f,p):
    g,parents=groups(frames,f);stock=dict.fromkeys(parents,0);bed=stock.copy();export=rex=0
    for k in g[p]:stock[k]=KG//(f*f)
    for x in frames:
        bed,stock,r=sr.transport(bed,stock,x['before'],x['after'],x['moves'],x['sea'],**x['kw'],erosion=False,settling=False)
        export+=r['sediment_out_ng'];rex+=sum(stock[k] for k in x['postsea'])
        for k in x['postsea']:stock[k]=0
        assert sum(bed.values())+sum(stock.values())+export+rex==KG
    return dict(export_ng=export+rex,reconcile_export_ng=rex,suspended_ng=sum(stock.values()),dry_ng=sum(bed.values()),final_parent_suspension=sr.aggregate(stock,parents))

def main():
    f2,r2=capture(2);f4,r4=capture(4);p=sorted(set(groups(f2,2)[0])&set(groups(f4,4)[0]));assert p
    a,b=replay(f2),replay(f4);assert a['export_ng']/KG==EXPECTED[2] and b['export_ng']/KG==EXPECTED[4]
    u,v=pulses(f2,2,p),pulses(f4,4,p);assert u==pulses(f2,2,p,compiled=False) and v==pulses(f4,4,p,compiled=False)
    controls=[]
    for frames,f,out in ((f2,2,u),(f4,4,v)):
        for source in ('r1c1','r1c2','r4c4'):
            ref=reference_pulse(frames,f,source);assert all(out[source][k]==v for k,v in ref.items());controls.append([f,source])
    totals=[sum(z['export_ng'] for z in w.values()) for w in (u,v)]
    print(json.dumps(dict(original=[r2,r4],replay=[a,b],eligible=p,reference_controls=controls,pulses=[u,v],total_exports_ng=totals,delta_export_ng=totals[1]-totals[0],relative_export_difference=abs(totals[1]-totals[0])/totals[1] if totals[1] else None,source_delta_ng={k:v[k]['export_ng']-u[k]['export_ng'] for k in p},original_relative=abs(EXPECTED[4]-EXPECTED[2])/EXPECTED[4]),sort_keys=True,indent=2))
if __name__=='__main__':main()
