"""M0R35 bounded preflight; run from extracted parent root or this isolated copy."""
from fractions import Fraction as F
import math,json,time
from src.dynamic_manning import step,RHO_NG

def run(dx):
    w=F(1); slope=F(1,2000); n=F(3,200); h0=F(4,25); dt=F(1,4096); t=F(1,4); L=16; eps=1e-5
    N=int(L/dx); steps=int(t/dt); cap=dx*w*RHO_NG;k=2*math.pi/L
    q=float(w*h0)*(float(w*h0/(w+2*h0))**(2/3))*math.sqrt(float(slope))/float(n)
    c=q/float(w)*(1/float(h0)+(2/3)*(1/float(h0)-2/float(w+2*h0)));D=q/(2*float(w*slope))
    xs=[(i+.5)*float(dx) for i in range(N)]; sinc=math.sin(k*float(dx)/2)/(k*float(dx)/2)
    b=tuple(-slope*(i+F(1,2))*dx for i in range(N)); m=tuple(round((float(h0)+eps*sinc*math.sin(k*x))*float(cap)) for x in xs); initial=m
    start=time.perf_counter();max_boundary_difference=0;boundary_total=0
    for _ in range(steps):
        g=((slope*dx/2,F(m[-1])/cap),(-slope*(L+dx/2),F(m[0])/cap))
        m,r=step(b,m,dx,w,n,dt,g)
        diff=abs(r['face_mass_ng'][0]-r['face_mass_ng'][-1]);max_boundary_difference=max(diff,max_boundary_difference);boundary_total+=r['in_ng']-r['out_ng']
        assert diff==0 and r['residual_ng']==0 and min(m)>=0
    reference=[float(h0)+eps*sinc*math.exp(-D*k*k*float(t))*math.sin(k*(x-c*float(t))) for x in xs]
    computed=[float(F(v)/cap) for v in m];rmse=math.sqrt(sum((a-b)**2 for a,b in zip(reference,computed))/N)
    return dict(dx_m=float(dx),dt_s=float(dt),duration_s=float(t),steps=steps,c_m_s=c,D_m2_s=D,reference_amplitude_m=eps*sinc*math.exp(-D*k*k*float(t)),rmse_m=rmse,normalized_by_initial_amplitude=rmse/eps,water_residual_ng=sum(m)-sum(initial)-boundary_total,max_boundary_difference_ng=max_boundary_difference,min_stock_ng=min(m),initial_ng=initial,final_ng=m,reference_depth_m=reference,wall_s=time.perf_counter()-start)

if __name__=='__main__':
    runs=[run(dx) for dx in (F(1),F(1,2),F(1,4))];errors=[x['normalized_by_initial_amplitude'] for x in runs];passed=all(a>b for a,b in zip(errors,errors[1:])) and errors[-1]<=.05 and all(r['water_residual_ng']==r['max_boundary_difference_ng']==0 for r in runs)
    out=dict(scope='linearized same-continuum-law diagnostic, not physical validation',runs=runs,normalized_rmse=errors,screen='PASS_BOUNDED' if passed else 'FAIL_BOUNDED')
    print(json.dumps(out,indent=2))
