"""I30 exact donor cap over binary64 uncapped demands; no stock tolerance."""
from math import isfinite
from fractions import Fraction
from src.m1_donor_projection_candidate import project_donor

KG = 10**12
BUDGET = Fraction(1,4)  # ng: worker compatibility, NOT stock allowance

def capped_donor(packets, rows):
    """packets integer ng; rows (stable ID, uncapped kg, worker-paid kg)."""
    packets=tuple(packets);rows=tuple(rows)
    if any(type(m) is not int or m<0 for m in packets):raise ValueError('invalid packet')
    if any(not isinstance(k,str) or type(v) not in (int,float) or type(p) not in (int,float) or not isfinite(v) or not isfinite(p) or v<0 or p<0 for k,v,p in rows) or len({k for k,_,_ in rows})!=len(rows):raise ValueError('invalid demand')
    stock=sum(packets)
    sf=0.0
    for m in packets:sf+=m/KG
    df=0.0
    for _,v,_ in rows:df+=float(v)
    if not isfinite(sf) or not isfinite(df):raise ValueError('nonfinite sum')
    scale=sf/df if df>sf else 1.0
    rem=sf
    exact=[]
    for k,v,p in rows:
        proposed=min(rem,float(v)*scale);rem-=proposed
        if proposed!=p:raise ValueError('worker paid recurrence mismatch')
        exact.append((k,Fraction(v)*KG,Fraction(p)*KG))
    total=sum((v for _,v,_ in exact),Fraction(0))
    cap=min(Fraction(1),Fraction(stock)/total) if total else Fraction(1)
    ideal=[(k,v*cap) for k,v,_ in exact]
    err=max((abs(v*cap-p) for _,v,p in exact),default=Fraction(0))
    if err>BUDGET:raise ValueError('worker compatibility budget exceeded')
    paid=project_donor(stock,ideal)
    return paid,err,cap!=1
