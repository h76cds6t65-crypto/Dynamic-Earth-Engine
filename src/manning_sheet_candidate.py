"""Offline axis-aligned wide-sheet Manning closure, not 2D momentum."""
from fractions import Fraction as F
from math import isqrt
from .uniform_flow_reference import positive, root_floor
from .dynamic_manning import exact, RHO_NG

def sheet_mass(width, depth, slope, n, dt):
    w,h,s,n,t=map(positive,(width,depth,slope,n,dt))
    p=(w*t*RHO_NG/n)**6*h**10*s**3
    return root_floor(isqrt(p.numerator//p.denominator),3)

def step(rows, cols, bed, stock, dx, n, dt):
    if type(rows) is not int or type(cols) is not int or not 1<=rows*cols<=4096 or min(rows,cols)<1:raise ValueError('shape')
    dx,n,dt=map(positive,(dx,n,dt));bed=tuple(map(exact,bed));stock=tuple(stock)
    if len(bed)!=rows*cols or len(stock)!=len(bed) or any(type(m) is not int or m<0 for m in stock):raise ValueError('stock/bed')
    cap=dx*dx*RHO_NG;head=tuple(z+F(m)/cap for z,m in zip(bed,stock));out=[0]*len(stock);delta=[0]*len(stock);faces=[]
    for i in range(len(stock)):
        neighbors=([i+1] if i%cols<cols-1 else [])+([i+cols] if i//cols<rows-1 else [])
        for j in neighbors:
            diff=head[i]-head[j];depth=max(head[i],head[j])-max(bed[i],bed[j]);q=0
            if diff and depth>0:
                q=sheet_mass(dx,depth,abs(diff)/dx,n,dt)
                if diff<0:q=-q
            faces.append((i,j,q))
            out[i if q>=0 else j]+=abs(q);delta[i]-=q;delta[j]+=q
    if any(a>b for a,b in zip(out,stock)):raise ArithmeticError('donor overdraw; reject step')
    after=tuple(a+b for a,b in zip(stock,delta));residual=sum(after)-sum(stock)
    if residual or min(after)<0:raise ArithmeticError('ledger')
    return after,{'faces_ng':tuple(faces),'residual_ng':residual}
