"""Bounded direction and independently derived axis-law dry-front diagnostic."""
from fractions import Fraction as F
from math import sqrt,atan2,degrees,hypot
import json
from src.manning_sheet_candidate import step
from src.dynamic_manning import RHO_NG

N=F(3,200); B=6/23; K=7/9*(float(N)*B)**2*1.2**3

def direction(a,b):
    dx=F(1,2); dt=F(1,2048); h=F(4,25); sx=F(a,1000); sy=F(b,1000)
    bed=tuple(-dx*(sx*x+sy*y) for y in range(3) for x in range(3)); m=(int(h*dx*dx*RHO_NG),)*9
    _,r=step(3,3,bed,m,dx,N,dt); faces={(i,j):q for i,j,q in r['faces_ng']}
    qx=float(F(faces[4,5],1)/(RHO_NG*dx*dt));qy=float(F(faces[4,7],1)/(RHO_NG*dx*dt));norm=hypot(float(sx),float(sy));coef=float(h)**(5/3)/float(N)/sqrt(norm)
    ref=(coef*float(sx),coef*float(sy)); mag=100*(hypot(qx,qy)/hypot(*ref)-1);angle=degrees(atan2(qy,qx)-atan2(ref[1],ref[0]));angle=(angle+180)%360-180
    return dict(gradient=[str(sx),str(sy)],candidate=[qx,qy],reference=ref,mag_error_percent=mag,angle_error_deg=angle,passed=abs(mag)<=5 and abs(angle)<=5)

def averages(dx,t,q=64):
    count=int(4/dx);d=float(dx);k=7/9*(float(N)*B)**2/t**(3*B);scale=t**(-2*B)
    coords=[[abs(-2+(i+(j+.5)/q)*d)**3 for j in range(q)] for i in range(count)]
    return tuple(scale*sum(max(0,K-k*(a+b))**(3/7) for a in ys for b in xs)/q**2 for ys in coords for xs in coords)

def run(dx,dt):
    size=int(4/dx);cap=dx*dx*RHO_NG;initial=tuple(round(h*float(cap)) for h in averages(dx,1));m=initial;steps=int(F(1,8)/dt);accepted=0;error=None
    for _ in range(steps):
        try:m,r=step(size,size,(0,)*len(m),m,dx,N,dt)
        except ArithmeticError as e:error=str(e);break
        accepted+=1
    t=1+float(dt*accepted);ref=averages(dx,t);ref2=averages(dx,t,128);depth=[float(F(v)/cap) for v in m]
    return dict(dx=str(dx),dt=str(dt),accepted=accepted,requested=steps,error=error,initial_ng=initial,final_ng=m,residual_ng=sum(m)-sum(initial),min_ng=min(m),relative_l1=sum(abs(a-b) for a,b in zip(depth,ref))/sum(ref),quadrature_relative_l1=sum(abs(a-b) for a,b in zip(ref,ref2))/sum(ref2),wet_ge_1mm=sum(v>=.001 for v in depth),reference_wet_ge_1mm=sum(v>=.001 for v in ref),reference_depth=ref)

def main():
    ds=[direction(a,b) for a,b in [(1,0),(4,3),(1,1),(3,4),(0,1),(-4,-3)]]
    cases=[(F(1),F(1,2048)),(F(1,2),F(1,2048)),(F(1,4),F(1,2048)),(F(1,2),F(1,512)),(F(1,2),F(1,1024))];runs=[run(*c) for c in cases];ref=runs[1]['final_ng'];temporal=[sum(abs(a-b) for a,b in zip(r['final_ng'],ref))/sum(ref) if r['error'] is None and runs[1]['error'] is None else None for r in runs[3:]]
    dx=F(1,2);m=tuple(round(h*float(dx*dx*RHO_NG)) for h in averages(dx,1));bracket=[]
    for power in range(11,-1,-1):
        dt=F(1,2**power)
        try:step(8,8,(0,)*64,m,dx,N,dt);status='ACCEPTED'
        except ArithmeticError:status='REJECTED'
        bracket.append([str(dt),status])
    spatial=[r['relative_l1'] for r in runs[:3]]; complete=all(r['error'] is None for r in runs)
    print(json.dumps(dict(direction=ds,runs=runs,temporal_relative_l1=temporal,bracket=bracket,screen={'direction':all(d['passed'] for d in ds),'spatial':complete and spatial[2]<=.15 and spatial[0]>spatial[1]>spatial[2],'temporal':complete and temporal[0]>temporal[1],'ledger':all(r['residual_ng']==0 and r['min_ng']>=0 for r in runs)}),indent=2))
if __name__=='__main__':main()
