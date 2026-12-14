import json,multiprocessing as mp,os
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from src.e018_subcycle import subcycle_bed
from src.r02_regional_workers import advance,apply,accept
from src.r02_shared_face import audit_partitions
from tools.experiment_r02_joint_checkpoint import scenarios


def science():
    rows=[];pids=set();rejects=0
    ctx=mp.get_context('spawn')
    with ProcessPoolExecutor(1,mp_context=ctx) as a,ProcessPoolExecutor(1,mp_context=ctx) as b:
        for axis,A,B,kind,c,x in scenarios():
            out,ids=advance(c,x,250000,4,workers={'A':a,'B':b});assert len(ids)==2 and os.getpid() not in ids;pids|=ids
            assert out==advance(c,x,250000,4)[0]==subcycle_bed(c.mesh,x,F(1,4000),4,c.bed,ratio=1)
            stats=audit_partitions(c.mesh,out[1],c.plan)
            rows.append(dict(axis=axis,sides=[A.side,B.side],kind=kind,**stats))
    token=('context',7,0,1);v=(F(1),F(0),F(0),F(2));z=(F(0),)*4;r=(0,1,(F(2),F(0),F(0),F(4)),(F(2),F(0),F(0),F(4)))
    for f in (lambda:accept((token,'A',(),0),('context',7,1,2),'A'),lambda:accept((token,'B',(),0),token,'A'),lambda:apply(token,'A',((0,v),),(0,),()),lambda:apply(token,'A',((0,v),),(0,),((0,r),(0,r))),lambda:apply(token,'A',((3,v),),(0,),((0,r),)),lambda:apply(token,'A',((0,v),),(0,),((0,r),)),lambda:apply(token,'A',((0,v),),(0,),((0,(0,1,z,r[3])),))):
        try:f()
        except ValueError:rejects+=1
        else:raise AssertionError('bad worker message')
    return dict(scope='local spawned worker fixed bed; no durable commit',cases=rows,worker_processes=len(pids),steps=4*len(rows),rejections=rejects,formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
