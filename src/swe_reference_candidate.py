"""Offline flat-bed SWE reference candidate. No authoritative state writes."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from math import sqrt, fsum, isfinite

@dataclass(frozen=True)
class Case:
    cells: int
    length_m: float = 10.0
    depth_m: float = .005
    duration_s: float = 6.0
    g: float = 9.81
    cfl: float = .4
    def validate(self):
        if type(self.cells) is not int or not 2 <= self.cells <= 2000 or self.cells % 2:
            raise ValueError('even cell count 2..2000')
        if not all(isfinite(v) and v > 0 for v in (self.length_m,self.depth_m,self.duration_s,self.g,self.cfl)) or self.cfl > .5:
            raise ValueError('invalid case')
        if 2*sqrt(self.g*self.depth_m)*self.duration_s >= self.length_m/2:
            raise ValueError('analytic front reaches boundary')
    def digest(self):
        return sha256(json.dumps(asdict(self),sort_keys=True,allow_nan=False).encode()).hexdigest()

@dataclass(frozen=True)
class Candidate:
    input_sha256: str
    h_m: tuple
    hu_m2_s: tuple
    elapsed_s: float
    steps: int
    volume_residual_m2: float
    momentum_residual_m3_s: float
    boundary_momentum_m3_s: float
    min_depth_m: float


def physical(h,q,g):
    if h < 0 or not isfinite(h) or not isfinite(q) or (h == 0 and q != 0):
        raise ValueError('invalid state')
    u=q/h if h else 0.
    return q, q*u+.5*g*h*h, abs(u)+sqrt(g*h)


def flux(left,right,g):
    hl,ql=left; hr,qr=right
    a,b,s=physical(hl,ql,g); c,d,t=physical(hr,qr,g)
    speed=max(s,t)
    return .5*(a+c-speed*(hr-hl)), .5*(b+d-speed*(qr-ql))


def run(case):
    case.validate(); n=case.cells; dx=case.length_m/n; g=case.g
    h=[case.depth_m]*(n//2)+[0.]*(n//2); q=[0.]*n
    initial=fsum(h)*dx; t=0.; steps=0; boundary=[]; low=0.
    while t < case.duration_s:
        u=list(zip(h,q)); a=max(physical(*v,g)[2] for v in u)
        dt=min(case.duration_s-t,case.cfl*dx/a) if a else case.duration_s-t
        if dt<=0 or t+dt==t or steps>=100000: raise ArithmeticError('step budget')
        f=[flux((h[0],-q[0]),u[0],g)]+[flux(u[i],u[i+1],g) for i in range(n-1)]+[flux(u[-1],(h[-1],-q[-1]),g)]
        r=dt/dx
        hn=[h[i]+r*(f[i][0]-f[i+1][0]) for i in range(n)]
        qn=[q[i]+r*(f[i][1]-f[i+1][1]) for i in range(n)]
        for v in zip(hn,qn): physical(*v,g)
        if f[0][0]!=0 or f[-1][0]!=0: raise ArithmeticError('wall mass flux')
        boundary.append(dt*(f[0][1]-f[-1][1])); h,q=hn,qn
        low=min(low,min(h)); t+=dt; steps+=1
    bm=fsum(boundary)
    return Candidate(case.digest(),tuple(h),tuple(q),t,steps,fsum(h)*dx-initial,fsum(q)*dx-bm,bm,low)


def ritter_cell_averages(case):
    """Independent exact integral of polynomial fan, not solver-generated."""
    case.validate(); dx=case.length_m/case.cells; t=case.duration_s; g=case.g; c=sqrt(g*case.depth_m); x0=case.length_m/2
    # h=(2c-xi)^2/(9g), hu=2(2c-xi)^2(c+xi)/(27g)
    # Integrate in local fan variable y=2c-xi, q=2*y²*(3c-y)/(27g).
    h=[]; q=[]
    for i in range(case.cells):
        a=(i*dx-x0)/t; b=((i+1)*dx-x0)/t
        H=case.depth_m*max(0.,min(b,-c)-a); Q=0.
        lo=max(a,-c); hi=min(b,2*c)
        if hi>lo:
            y1=2*c-lo; y2=2*c-hi
            H+=(y1**3-y2**3)/(27*g)
            Q+=2*(c*(y1**3-y2**3)-(y1**4-y2**4)/4)/(27*g)
        h.append(H*t/dx); q.append(Q*t/dx)
    return tuple(h),tuple(q)


def compare(case,result):
    if result.input_sha256!=case.digest() or result.elapsed_s!=case.duration_s: raise ValueError('mismatched candidate')
    if len(result.h_m)!=case.cells or len(result.hu_m2_s)!=case.cells: raise ValueError('candidate shape')
    for v in zip(result.h_m,result.hu_m2_s): physical(*v,case.g)
    h,q=ritter_cell_averages(case)
    return {"depth_l1":fsum(abs(a-b) for a,b in zip(result.h_m,h))/fsum(h),"discharge_l1":fsum(abs(a-b) for a,b in zip(result.hu_m2_s,q))/fsum(abs(v) for v in q)}
