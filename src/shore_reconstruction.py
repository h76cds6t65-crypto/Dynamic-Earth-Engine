"""Isolated bounded reconstruction and shoreline-distance sensitivity, not a production solver."""
from fractions import Fraction
from src import coastal_refinement as c, natural as n

def minmod(a,b):
    return min(a,b) if a>0 and b>0 else max(a,b) if a<0 and b<0 else 0

def reconstruct(parent,factor,*,linear=False):
    n.need(type(factor) is int and factor in (1,2,4,8),'refinement factor')
    rows=len(parent);cols=len(parent[0]) if rows else 0
    n.need(rows>0 and cols>0 and all(len(row)==cols and all(type(v) is int for v in row) for row in parent),'parent terrain')
    out={}
    for r,row in enumerate(parent):
        for j,z in enumerate(row):
            sx=minmod(z-row[j-1],row[j+1]-z) if linear and 0<j<cols-1 else 0
            sy=minmod(z-parent[r-1][j],parent[r+1][j]-z) if linear and 0<r<rows-1 else 0
            # Prevent combined directional increments from exceeding neighbor extrema.
            neighbors=[parent[rr][cc] for rr,cc in ((r,j),(r-1,j),(r+1,j),(r,j-1),(r,j+1)) if 0<=rr<rows and 0<=cc<cols]
            lim=min(max(neighbors)-z,z-min(neighbors));total=abs(sx)+abs(sy)
            for a in range(factor):
                for b in range(factor):
                    num=sx*(2*b+1-factor)+sy*(2*a+1-factor);den=2*factor
                    if total>2*lim:num*=2*lim;den*=total
                    offset=(abs(num)//den)*(1 if num>=0 else -1)
                    out[f'r{r*factor+a}c{j*factor+b}']=z+offset
    return out

def weight(land,sea,level):
    # inverse centre-to-crossing distance, capped for the original stability bound
    if land<=level or sea>level:return (2,1)
    den=land-level;num=land-sea
    return (2,1) if num>=2*den else (num,den)

def relax(e,w,sea,dt,rows,cols,side,*,level=0,reference=False):
    cells,_,_,_,mass,cap=c.cached_geometry(rows,cols,side);sea=frozenset(sea)
    n.need(type(dt) is int and 0<dt<=cap and type(level) is int,'coastal step cap')
    n.need(set(e)==set(w)==set(cells) and sea<=set(cells),'coastal fields')
    n.need(all(type(z) is int for z in e.values()),'bed units')
    for v in w.values():n.bounded(v)
    n.need(all(e[k]*mass+w[k]==level*mass for k in sea),'reservoir head')
    head={k:e[k]*mass+w[k] for k in cells};delta=dict.fromkeys(cells,0);outgoing=dict.fromkeys(cells,0);ins=outs=rounded=0;moves=[]
    for a,b,legacy in c._cached_plan(rows,cols,side,sea):
        if head[a]==head[b]:continue
        d,r=(a,b) if head[a]>head[b] else (b,a)
        avail=max(0,head[d]-max(e[d],e[r])*mass)
        p,q=weight(e[b],e[a],level) if a in sea else weight(e[a],e[b],level) if b in sea else (1,1)
        v=min(head[d]-head[r],avail)*dt
        if reference:
            exact=Fraction(v*p,8*cap*q);amount=int(exact);rem=exact-amount
        else:amount,rem=divmod(v*p,8*cap*q)
        rounded+=bool(rem)
        if not amount:continue
        if d in sea:ins+=amount
        else:delta[d]-=amount;outgoing[d]+=amount
        if r in sea:outs+=amount
        else:delta[r]+=amount
        moves.append(dict(source=d,destination=r,amount_ng=amount,mode='sea-in' if d in sea else 'sea-out' if r in sea else 'internal'))
    n.need(all(outgoing[k]<=w[k] for k in cells),'coastal donor overdraw')
    result={k:n.bounded(w[k]+delta[k]) for k in cells}
    n.need(sum(result.values())==sum(w.values())+ins-outs,'coastal water balance')
    return result,ins,outs,moves,rounded
