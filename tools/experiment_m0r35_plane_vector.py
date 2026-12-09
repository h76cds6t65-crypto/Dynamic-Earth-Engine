from fractions import Fraction as F
from math import hypot,atan2,degrees
import json
from src.manning_plane_vector import plane_mass
from src.dynamic_manning import RHO_NG
from tools.experiment_m0r35_rotation import direction,N

def evaluate(a,b):
    ref=direction(a,b);w=F(1,2);t=F(1,2048);h=F(4,25);sx=F(a,1000);sy=F(b,1000)
    m=plane_mass(w,h,sx,sy,N,t);q=[float(F(v)/(RHO_NG*w*t)) for v in m];v=ref['reference']
    mag=100*(hypot(*q)/hypot(*v)-1);angle=(degrees(atan2(q[1],q[0])-atan2(v[1],v[0]))+180)%360-180
    return dict(gradient=ref['gradient'],old_mag_error_percent=ref['mag_error_percent'],old_angle_error_deg=ref['angle_error_deg'],new_mag_error_percent=mag,new_angle_error_deg=angle,mass_ng=m,passed=abs(mag)<=5 and abs(angle)<=5)
if __name__=='__main__':
    rows=[evaluate(a,b) for a,b in [(1,0),(4,3),(1,1),(3,4),(0,1),(-4,-3)]]
    print(json.dumps({'rows':rows,'screen':all(x['passed'] for x in rows),'scope':'plane formula only'},indent=2))
