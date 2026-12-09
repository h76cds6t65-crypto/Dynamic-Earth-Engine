import json,random
from dataclasses import asdict
from src.land_cover_candidate import Cell,World,convert,totals
from src.land_refinement_candidate import split,merge

def run():
    w=World((Cell('p',10000,6000,2500,1500,60000000),),work_left=5000)
    n,r=split(w,'p');e,conv=convert(n,'p/0','clear',1000)
    try:merge(e,r)
    except ValueError as exc: rejected=str(exc)
    else:raise AssertionError('lossy merge accepted')
    m,receipt=merge(e,r,acknowledge_loss=True)
    assert totals(w)==totals(n) and totals(e)==totals(m)
    assert totals(w)['dry_total_g']==totals(m)['dry_total_g'] and totals(w)['area_m2']==totals(m)['area_m2']
    rng=random.Random(401); count=0
    for _ in range(200):
        a=4*rng.randint(1,10000);f=rng.randint(0,a);c=rng.randint(0,a-f)
        u=World((Cell('p',a,f,c,a-f-c,rng.randint(0,1000003) if f else 0),),7,11,100)
        v,rr=split(u,'p');z,_=merge(v,rr)
        assert totals(u)==totals(v)==totals(z) and z.cells==u.cells and split(u,'p')==(v,rr);count+=1
    return {'seed':401,'cases_passed':count,'scope':'synthetic allocation, not observed geometry or formal AMR','frames':[{'label':label,'world':asdict(x),'totals':totals(x)} for label,x in [('parent',w),('split',n),('edited',e),('merged',m)]],'conversion':conv,'rejected_merge':rejected,'merge_receipt':receipt,'area_residual_m2':0,'dry_residual_g':0}
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
