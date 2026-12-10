"""T02 flat-bed isolated normal rotation. No time stepping or authority."""
from dataclasses import dataclass
from math import hypot, isfinite
from src.swe_2d_candidate import normal_face

@dataclass(frozen=True)
class Frame:
    nx: float
    ny: float
    def __post_init__(self):
        if not all(isfinite(v) for v in (self.nx,self.ny)) or abs(hypot(self.nx,self.ny)-1)>2e-15:
            raise ValueError('invalid unit normal')
    @classmethod
    def from_normal(cls,x,y):
        r=hypot(x,y)
        if not isfinite(r) or r<=0: raise ValueError('invalid normal')
        return cls(x/r,y/r)
    @classmethod
    def from_edge(cls,a,b):
        return cls.from_normal(b[1]-a[1],a[0]-b[0])

def _state(u):
    if len(u)!=3 or not all(isfinite(v) for v in u) or u[0]<0 or (u[0]==0 and (u[1]!=0 or u[2]!=0)):
        raise ValueError('invalid SWE state')
    return u

def rotated(left,right,frame,g=9.81):
    if not isinstance(frame,Frame) or not isfinite(g) or g<=0: raise ValueError('invalid frame/gravity')
    nx,ny=frame.nx,frame.ny
    def local(u):
        h,x,y=_state(u)
        return h,nx*x+ny*y,-ny*x+nx*y
    a,b=normal_face(local(left),local(right),0.,0.,g)
    if a!=b: raise ArithmeticError('flat-bed flux disagreement')
    m,n,t=a
    out=(m,nx*n-ny*t,ny*n+nx*t)
    if not all(isfinite(v) for v in out): raise ArithmeticError('nonfinite flux')
    return out

def shared(left,right,frame,g=9.81):
    f=rotated(left,right,frame,g)
    return f,tuple(-v for v in f)
