"""Offline 1-D inertia-free Manning continuity candidate; no runtime activation."""
from fractions import Fraction as F
from .uniform_flow_reference import mass_ng, positive
RHO_NG=10**15

def exact(x):
    if isinstance(x,bool) or not isinstance(x,(int,F)):raise ValueError('exact rational required')
    return F(x)

def step(bed, stock, dx, width, n, dt, ghosts=None):
    """Ghosts: ((left bed m, depth m),(right bed m, depth m)) or closed.
    Positive flux left to right. Reject simultaneous donor overdraw; no clipping.
    """
    dx,width,n,dt=map(positive,(dx,width,n,dt));bed=tuple(map(exact,bed));stock=tuple(stock)
    if not bed or len(bed)!=len(stock) or any(type(v) is not int or v<0 for v in stock):raise ValueError('stock')
    cap=dx*width*RHO_NG;heads=tuple(z+F(m)/cap for z,m in zip(bed,stock));size=len(stock)
    if ghosts is not None:
        if len(ghosts)!=2:raise ValueError('ghost count')
        g=tuple((exact(z),exact(h)) for z,h in ghosts)
        if any(h<0 for z,h in g):raise ValueError('ghost depth')
        beds=(g[0][0],)+bed+(g[1][0],);hs=(sum(g[0]),)+heads+(sum(g[1]),);ids=tuple(range(-1,size+1))
    else:beds,hs,ids=bed,heads,tuple(range(size))
    delta=[0]*size;outgoing=[0]*size;flux=[];inflow=outflow=0
    for j in range(len(ids)-1):
        left,right=ids[j:j+2];diff=hs[j]-hs[j+1];depth=max(hs[j],hs[j+1])-max(beds[j],beds[j+1]);q=0
        if diff and depth>0:
            q=mass_ng(width,depth,abs(diff)/dx,n,dt)
            if diff<0:q=-q
        flux.append(q)
        if not q:continue
        donor,recv=(left,right) if q>0 else (right,left);amount=abs(q)
        if 0<=donor<size:outgoing[donor]+=amount;delta[donor]-=amount
        else:inflow+=amount
        if 0<=recv<size:delta[recv]+=amount
        else:outflow+=amount
    if any(o>m for o,m in zip(outgoing,stock)):raise ArithmeticError('donor overdraw; reduce dt explicitly')
    after=tuple(m+d for m,d in zip(stock,delta));residual=sum(after)-sum(stock)-inflow+outflow
    if residual or min(after)<0:raise ArithmeticError('ledger')
    return after,dict(face_mass_ng=tuple(flux),in_ng=inflow,out_ng=outflow,residual_ng=residual)

def run(dx,dt,duration,perturb=True):
    dx,dt,duration=map(positive,(dx,dt,duration));count=F(16)/dx;steps=duration/dt
    if count.denominator!=1 or steps.denominator!=1 or count>128 or steps>4096:raise ValueError('bounded run')
    count,steps=int(count),int(steps);slope=F(1,2000);n=F(3,200);depth=F(4,25)
    bed=tuple(-slope*(i+F(1,2))*dx for i in range(count));cap=dx*RHO_NG
    depths=tuple(depth+(F(1,1000)*(1-abs((i+F(1,2))*dx-8)/8) if perturb else 0) for i in range(count))
    initial=tuple(int(h*cap) for h in depths);m=initial
    ghosts=((slope*dx/2,depth),(-slope*(16+dx/2),depth));qin=qout=reverse=0
    for _ in range(steps):
        m,r=step(bed,m,dx,1,n,dt,ghosts);qin+=r['in_ng'];qout+=r['out_ng'];reverse+=sum(v<0 for v in r['face_mass_ng'])
    return dict(dx_m=str(dx),dt_s=str(dt),duration_s=str(duration),steps=steps,initial_ng=initial,final_ng=m,bed_m=tuple(str(z) for z in bed),in_ng=qin,out_ng=qout,residual_ng=sum(m)-sum(initial)-qin+qout,reverse_faces=reverse,min_depth_m=float(min(m)/cap),max_depth_m=float(max(m)/cap))

def common_depth(r,dx=F(1)):
    native=F(r['dx_m']);group=dx/native
    if group.denominator!=1 or group<1 or len(r['final_ng'])%int(group):raise ValueError('common support')
    k=int(group);m=r['final_ng'];return tuple(F(sum(m[i:i+k]),1)/(dx*RHO_NG) for i in range(0,len(m),k))

def mean_abs(a,b):
    if len(a)!=len(b) or not a:raise ValueError('support')
    return sum(abs(x-y) for x,y in zip(a,b))/len(a)
