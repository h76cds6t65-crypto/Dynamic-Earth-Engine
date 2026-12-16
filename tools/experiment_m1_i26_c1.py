"""I26 predeclared same-genesis C0/C1 20-window and factor2 worker screen."""
from fractions import Fraction as F
from pathlib import Path
from time import perf_counter
from contextlib import ExitStack
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
import json,sys,tempfile
from src.r02_epoch_ledger import pin,token,canonical
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_native_fixed_exchange import prepared,inventory,advance
from src.r02_epoch_physics import fraction
from src.m1_bounded_precision import LIMIT,FIELDS,Q
from src.m1_local_feedback import validate,SUB,retire
from src.m1_quantized_payments import face
from tools.experiment_m1_i25_precision import opts
from tools.experiment_m1_i24_long import bits,emit
from tools.experiment_m1_native_packet_morph import fixture,DT,reject

ERROR=F(1,10**7)
def execute(path,factor,windows,c1,workers=None,exact=False):
    plan=manifest(factor,fixture(),DT,windows*DT,bounded_precision=not exact,precision_c1=c1,**opts())
    l=open_world(path,plan,reuse_prefix=True);g=l.genesis();cur=cursor(plan,token(g));prev=g['state'];count=remaps=0
    t=perf_counter();paidfaces=sourcecuts=0;maxbits=0
    while True:
        r=run(l,plan,cur,workers,max_events=1);cur=r['cursor'];body=l.verify(tuple(cur['head']));s=body['state']
        if s['tick']!=prev['tick']:
            count+=1;rec=body['receipt'];rain=fraction(rec['native_forcing']['rain'])
            if not exact:
                a,b=inventory(prev),inventory(s)
                for k in FIELDS:assert fraction(b['accounted'][k])-fraction(a['accounted'][k])==(rain if k=='water_m3' else F(0))
                n=max(bits(s[k]) for k in ('stocks','static','carbon','regional_open'));maxbits=max(n,maxbits);assert n<=128
            if c1:
                for step,cor in zip(rec['physical'],rec['quantized_water_faces'],strict=True):
                    for row,corr in zip(step[2],cor,strict=True):
                        i,j,lft,rgt=row;u,v,dw,ds=corr
                        assert (i,j)==(u,v) and abs(fraction(dw))<Q and fraction(lft[0])==fraction(rgt[0]) and fraction(lft[0])%Q==0
                        paidfaces+=bool(fraction(dw))
                source=rec['packet_morph']['bedload']['stats']['quantization']
                for q in [*source['erosion'],*source['deposition'],*(q for _,_,_,q in source['faces'])]:
                    assert 0<=fraction(q)<Q;sourcecuts+=bool(fraction(q))
                fb=rec['local_feedback'];a=tuple(map(fraction,fb['reserve_before']));b=tuple(map(fraction,fb['reserve_after']))
                assert tuple(x-y for x,y in zip(a,b))==tuple(map(fraction,fb['paid']))
                for k,prior,earned,pay,rem in fb['rows']:
                    assert all(a+b-n*int(Q/SUB)==r>=0 for a,b,n,r in zip(prior,earned,pay,rem,strict=True))
                    if k in fb['excluded']:assert not any(pay)
            if count in (1,3,10,20) or count==windows:emit(phase='advance',factor=factor,c1=c1,exact=exact,window=count,wall_s=perf_counter()-t,head=cur['head'],reserve=[float(fraction(v)) for v in s.get('bounded_precision',{}).get('reserve',[])],maxbits=maxbits)
        elif s['epoch']!=prev['epoch']:
            remaps+=1;assert inventory(s)==inventory(prev)
        prev=s
        if r['status']=='COMPLETE':break
    wall=perf_counter()-t;assert count==windows and remaps>0
    if c1:assert paidfaces and sourcecuts and any(s['precision_c1']['returned'])
    rows=l.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall()
    l.close();t=perf_counter();l=open_world(path,plan);assert l.verify(tuple(cur['head']))==body;l.close()
    emit(phase='complete',factor=factor,c1=c1,exact=exact,windows=windows,remaps=remaps,head=cur['head'],wall_s=wall,reopen_s=perf_counter()-t,maxbits=maxbits,face_cuts=paidfaces,source_cuts=sourcecuts,returned=s.get('precision_c1',{}).get('returned'),reserve=[float(fraction(v)) for v in s.get('bounded_precision',{}).get('reserve',[])],db_bytes=path.stat().st_size)
    return g['state'],s,rows,wall

def compare(a,b):
    ma,x,bed,p,t=prepared(a);mb,y,bn,pn,tn=prepared(b)
    assert ma.mesh.keys==mb.mesh.keys and a['support']==b['support']
    errors={}
    for name,u,v in [('water',[(r[0],) for r in x],[(r[0],) for r in y]),('momentum',[r[1:3] for r in x],[r[1:3] for r in y]),('suspension',[(r[3],) for r in x],[(r[3],) for r in y]),('bed',[(z,) for z in bed],[(z,) for z in bn]),('pore',[(z,) for z in p],[(z,) for z in pn]),('carbon',t,tn),('height',[(z,) for z in ma.bed],[(z,) for z in mb.bed])]:
        e=max(abs(q-z) for r,s in zip(u,v,strict=True) for q,z in zip(r,s,strict=True));assert e<=ERROR,(name,float(e));errors[name]=float(e)
    for k in ('water','sediment','dissolved','suspended'):
        e=abs(fraction(a['regional_open']['pool'][k])-fraction(b['regional_open']['pool'][k]));assert e<=ERROR;errors['pool_'+k]=float(e)
    return errors

def main():
    reject(lambda:manifest(1,fixture(),DT,DT,precision_c1=True,**opts()))
    # Direct zero-wall, reverse flow, shared mismatch, and orphan-credit rejects.
    z=F(0);a=(F(3,2)*Q,F(1),F(2),F(3)*Q);l,r,q=face(0,1,a,a);assert l==r and l[0]==Q and l[3]==2*Q
    a=tuple(-v for v in a);l,r,q=face(0,1,a,a);assert l[0]==-Q and l[3]==-2*Q
    reject(lambda:face(0,1,a,(z,*a[1:])))
    reject(lambda:validate(dict(mode='local-credit-1e18-v1',credits={'ghost':[1,0,0,0,0,0]},returned=[0,0,0]),('valid',),(Q,Q,Q)))
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        if sys.argv[1]=='compare':
            g0,a,_,ta=execute(p/'c0.db',1,20,False);g1,b,_,tb=execute(p/'c1.db',1,20,True)
            assert g0=={k:v for k,v in g1.items() if k!='precision_c1'}
            err=compare(a,b);r0=tuple(map(fraction,a['bounded_precision']['reserve']));r1=tuple(map(fraction,b['bounded_precision']['reserve']))
            # The independently conserved local returns must reduce at least
            # the surface-water and carbon numerical reserve in this fixture.
            assert r1[0]<r0[0] and r1[2]<r0[2]
            emit(phase='matched_20',errors=err,c0_s=ta,c1_s=tb,reserve_c0=list(map(float,r0)),reserve_c1=list(map(float,r1)))
        else:
            g,a,rows,ta=execute(p/'serial.db',2,4,True)
            with ExitStack() as stack:
                workers={k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for k in ('A','B','native')}
                g,b,rows2,tb=execute(p/'worker.db',2,4,True,workers)
            assert a==b and rows==rows2
            emit(phase='worker_equality',rows=len(rows),serial_s=ta,workers_s=tb)
if __name__=='__main__':main()
