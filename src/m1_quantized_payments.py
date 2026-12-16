"""C1 conservative quantum payments, no alteration of original rate laws.
Water is quantized once per oriented face, paired with its exact donor
concentration; pressure/momentum remain the original sided values.
Erosion/deposition/bedload payments quantized after aggregate donor limit.
"""
from fractions import Fraction as F
Q=F(1,10**12)
def floor(q):
    if type(q) is not F or q<0:raise ValueError('nonnegative payment')
    return (q//Q)*Q

def face(i,j,l,r):
    if l[0]!=r[0] or l[3]!=r[3] or (not l[0] and l[3]):raise ValueError('shared raw receipt')
    w=floor(abs(l[0]))*(1 if l[0]>=0 else -1)
    s=l[3]*w/l[0] if l[0] else F(0)
    if abs(l[0]-w)>=Q or abs(s)>abs(l[3]):raise ArithmeticError('quantized face')
    return (w,l[1],l[2],s),(w,r[1],r[2],s),(i,j,l[0]-w,l[3]-s)
