"""Run from repository root with PYTHONPATH=. ; no runtime mutation."""
from fractions import Fraction as F
import cmath,math,json,time
from src.dynamic_manning import step,RHO_NG
from src.manning_sheet_candidate import step as sheet_step

def periodic(dx,dt,eps):
    w=F(1);slope=F(1,2000);n=F(3,200);h0=F(4,25);t=F(1,4);L=16
    N=int(L/dx);steps=int(t/dt);cap=dx*w*RHO_NG;k=2*math.pi/L
    q=float(w*h0)*(float(w*h0/(w+2*h0))**(2/3))*math.sqrt(float(slope))/float(n)
    c=q/float(w)*(1/float(h0)+(2/3)*(1/float(h0)-2/float(w+2*h0)));D=q/(2*float(w*slope))
    xs=[(i+.5)*float(dx) for i in range(N)];theta=k*float(dx);sinc=math.sin(theta/2)/(theta/2)
    g=1-c*float(dt/dx)*(1-cmath.exp(-1j*theta))+D*float(dt/dx**2)*(2*math.cos(theta)-2)
    b=tuple(-slope*(i+F(1,2))*dx for i in range(N));m=tuple(round((float(h0)+eps*sinc*math.sin(k*x))*float(cap)) for x in xs);initial=m
    start=time.perf_counter();max_bd=0;net=0
    for _ in range(steps):
        ghosts=((slope*dx/2,F(m[-1])/cap),(-slope*(L+dx/2),F(m[0])/cap))
        m,r=step(b,m,dx,w,n,dt,ghosts);diff=abs(r['face_mass_ng'][0]-r['face_mass_ng'][-1]);max_bd=max(max_bd,diff);net+=r['in_ng']-r['out_ng'];assert diff==r['residual_ng']==0 and min(m)>=0
    continuum=[float(h0)+eps*sinc*math.exp(-D*k*k*float(t))*math.sin(k*(x-c*float(t))) for x in xs]
    discrete=[float(h0)+eps*sinc*(cmath.exp(1j*k*x)*g**steps).imag for x in xs]
    computed=[float(F(v)/cap) for v in m]
    rmse=lambda a,b:math.sqrt(sum((x-y)**2 for x,y in zip(a,b))/N)/eps
    return dict(dx_m=str(dx),dt_s=str(dt),epsilon_m=eps,steps=steps,normalized_continuum_rmse=rmse(computed,continuum),normalized_discrete_rmse=rmse(computed,discrete),normalized_discrete_continuum_rmse=rmse(discrete,continuum),water_residual_ng=sum(m)-sum(initial)-net,max_boundary_difference_ng=max_bd,initial_ng=initial,final_ng=m,continuum_depth_m=continuum,discrete_depth_m=discrete,wall_s=time.perf_counter()-start)

def front(dt):
    dx=F(1,2);n=F(3,200);rows=cols=8;cap=dx*dx*RHO_NG;bed=(F(0),)*64;initial=tuple(int(F(1,50)*cap) if 3<=i//8<=4 and 3<=i%8<=4 else 0 for i in range(64));stock=initial;steps=int(F(1,8)/dt)
    wet=[sum(m>0 for m in stock)]
    for _ in range(steps):
        stock,r=sheet_step(rows,cols,bed,stock,dx,n,dt);assert r['residual_ng']==0;wet.append(sum(m>0 for m in stock))
    return dict(dt_s=str(dt),steps=steps,rows=rows,cols=cols,dx_m=str(dx),initial_ng=initial,final_ng=stock,wet_cells=wet,water_residual_ng=sum(stock)-sum(initial),min_stock_ng=min(stock),max_depth_m=float(max(stock)/cap))

if __name__=='__main__':
    fixed=[periodic(dx,F(1,8192),1e-5) for dx in (F(1),F(1,2),F(1,4))]
    epsilon=[periodic(F(1,2),F(1,4096),e) for e in (1e-6,1e-5,1e-4)]
    fronts=[front(F(1,512)),front(F(1,1024))]
    errors=[r['normalized_continuum_rmse'] for r in fixed];ee=[r['normalized_discrete_rmse'] for r in epsilon]
    print(json.dumps(dict(scope='WIP diagnostic, no activation or real-world validation',fixed_dt=fixed,epsilon=epsilon,monotone=all(a>b for a,b in zip(errors,errors[1:])),epsilon_reduces_nonlinearity=all(a<b for a,b in zip(ee,ee[1:])),fronts=fronts,front_mae_m=sum(abs(a-b) for a,b in zip(fronts[0]['final_ng'],fronts[1]['final_ng']))/(64*.25*RHO_NG)),indent=2))
