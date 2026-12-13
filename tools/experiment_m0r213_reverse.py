"""Variable reciprocal swaps, independent rational recurrence and finite gross oracle."""
from fractions import Fraction as F
from dataclasses import astuple
from random import Random
from itertools import product
from src.ocean_reverse_candidate import State,step
from src.ocean_remainder_candidate import Pair,Salt,advance
from tools.experiment_m0r203_remainder import seeds,examples
from tools.experiment_m0r199_affine import main,paired,signature

def cases():
    for st,_,_ in seeds():
        p=st.pair;yield State(p.owner,p.upper_ng,p.lower_ng,st.upper,st.lower),[p.swap_ng]*12,'M192'
    for st,n in examples():
        p=st.pair;yield State(p.owner,p.upper_ng,p.lower_ng,st.upper,st.lower),[p.swap_ng]*n,'M203'
    rng=Random(213)
    for i in range(100):
        a,b=rng.randint(1,120),rng.randint(1,120);m=min(a,b)
        seq=[0,m,1,m//2]+[rng.randrange(m+1) for _ in range(60)]
        yield State('variable-'+str(i),a,b,rng.randrange(a+1),rng.randrange(b+1)),seq,'variable'

def check(s,ms,kind):
    a,b=s.a,s.b; d=a*b; total=s.u+s.l; e=F(a*total,a+b); exact=F(s.u); base=trial=s; mirror=State(s.owner,b,a,s.l,s.u)
    stats=dict(steps=len(ms),worse=0,better=0,base_moves=0,trial_moves=0,base_reversals=0,trial_reversals=0,base_idle=0,trial_idle=0,exhausted=0,cancellations=0,overshoot_steps=0,zero_steps=0)
    req=delivered=cancelled=0; errors=[F(0),F(0)]; worst=[F(0),F(0)]; previous=[0,0]; frames=[]
    for i,m in enumerate(ms):
        pre=trial; request=m*(F(pre.u,a)-F(pre.l,b)); req+=int(request*d)
        new,up,down,cancel=step(pre,s.owner,i,m,integer=True)
        assert (new,up,down,cancel)==step(pre,s.owner,i,m)
        flipped,x,y,c=step(mirror,s.owner,i,m,integer=True)
        assert (flipped.u,flipped.l,flipped.r,flipped.direction,c,x-y)==(new.l,new.u,-new.r,-new.direction,-cancel,down-up)
        mirror=flipped; k=up-down; delivered+=k*d;cancelled+=cancel
        assert req-delivered==new.r+cancelled and new.u+new.l==total and a+b-new.u-new.l==a+b-total
        assert (new.u,new.l)==(pre.u-up+down,pre.l-down+up)
        assert 0<=up<=pre.u and 0<=down<=pre.l and 0<=m-up<=a-pre.u and 0<=m-down<=b-pre.l
        if m*(a+b)<=d: assert abs(new.u-e)<=abs(pre.u-e)
        if not m: assert new.r==pre.r and k==cancel==0
        stats['overshoot_steps']+=m*(a+b)>d;stats['zero_steps']+=m==0
        stats['cancellations']+=cancel!=0;stats['exhausted']+=(up>0 and up==pre.u) or (down>0 and down==pre.l)
        old=base;base,bu,bd,bc=step(base,s.owner,i,m,integer=True,guard=False)
        # Generalized baseline retains M203 behavior for nonzero fixed or variable exchange; zero preserves carry.
        if m or old.r*2!=d:
            ref,ru,rd=advance(Pair(s.owner,a,b,m),i,Salt(Pair(s.owner,a,b,m),i,old.u,old.l,old.r),integer=True)
            assert (base.u,base.l,base.r,bu,bd)==(ref.upper,ref.lower,ref.remainder,ru,rd)
        exact+=m*(F(total-exact,b)-F(exact,a))
        ee=[abs(base.u-exact),abs(new.u-exact)]; stats['worse']+=ee[1]>ee[0];stats['better']+=ee[1]<ee[0]
        for j,(p,v,z) in enumerate(((old,base,bu-bd),(pre,new,k))):
            key=('base','trial')[j];stats[key+'_moves']+=abs(z);stats[key+'_idle']+=int(m>0 and p.u*b!=p.l*a and z==0)
            sg=(z>0)-(z<0);stats[key+'_reversals']+=bool(sg and previous[j] and sg!=previous[j]);previous[j]=sg or previous[j]
            errors[j]+=ee[j];worst[j]=max(worst[j],ee[j])
        frames.append((m,base.u,new.u,up,down,new.r,cancel,str(exact)));trial=new
    return dict(kind=kind,initial=astuple(s),**stats,base_sum=str(errors[0]),trial_sum=str(errors[1]),base_max=str(worst[0]),trial_max=str(worst[1]),cancelled_num=cancelled,frames=frames)

def exhaustive():
    n=0
    for a,b in product(range(1,6),repeat=2):
        for u,l,m in product(range(a+1),range(b+1),range(min(a,b)+1)):
            d=a*b; options={(x,y) for x,y in product(range(m+1),repeat=2) if x<=u and y<=l and m-x<=a-u and m-y<=b-l}
            for r in range(-d//2+(d%2),d//2+1):
                for last in (-1,1):
                    s=State('grid',a,b,u,l,1,r,last);t,x,y,c=step(s,'grid',1,m,integer=True)
                    assert (x,y) in options and (t,x,y,c)==step(s,'grid',1,m)
                    assert F(r,d)+m*(F(u,a)-F(l,b))==x-y+F(t.r+c,d)
                    n+=1
    return n

def science():
    rows=[check(*args) for args in cases()]; keys=['steps','worse','better','base_moves','trial_moves','base_reversals','trial_reversals','base_idle','trial_idle','exhausted','cancellations','overshoot_steps','zero_steps']
    groups={}
    for name in ('M192','M203','variable'):
        group=[r for r in rows if r['kind']==name]; out={k:sum(r[k] for r in group) for k in keys};out['cases']=len(group)
        for p in ('base','trial'):
            out[p+'_mean']=float(sum(F(r[p+'_sum']) for r in group)/out['steps']);out[p+'_max']=float(max(F(r[p+'_max']) for r in group))
        groups[name]=out
    witness=rows[68];assert witness['initial'][1:5]==(100,100,1,0) and witness['base_moves']==463 and witness['trial_moves']==0
    return dict(groups=groups,exhaustive=exhaustive(),witness={k:v for k,v in witness.items() if k!='frames'},hash=signature(rows),outputs=rows)

def cost():
    fixtures=list(cases())
    def run(mode):
        out=[]
        for s,ms,_ in fixtures:
            frames=[]
            for i,m in enumerate(ms):
                s,x,y,c=step(s,s.owner,i,m,integer=mode=='integer');frames.append((s,x,y,c))
            out.append(frames)
        return out
    return paired(run,'fraction','integer')

if __name__=='__main__':main(science,cost)
