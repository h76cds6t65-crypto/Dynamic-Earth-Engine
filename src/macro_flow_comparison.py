"""Exploratory observation comparison; no solver activation or gate promotion."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import isfinite, sqrt
from statistics import median, pstdev, fmean
import csv
from src.uniform_flow_reference import mass_ng

FT=F('0.3048')
@dataclass(frozen=True)
class Run:
    run: int
    table: int
    q: F
    depth: F
    slope: F
    froude: F
    def __post_init__(self):
        if type(self.run) is not int or self.run<=0 or type(self.table) is not int or self.table not in (1,2): raise ValueError('identity')
        if any(not isinstance(v,F) or v<=0 for v in (self.q,self.depth,self.slope,self.froude)): raise ValueError('positive rational observations')
        if not ((self.table==1 and self.froude<1) or (self.table==2 and self.froude>1)): raise ValueError('regime mismatch')

def load(path):
    rows=[]
    with open(path,newline='',encoding='utf-8') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=['run','table','q_cfs','depth_ft','slope_x10000','froude']: raise ValueError('columns')
        for r in reader:
            rows.append(Run(int(r['run']),int(r['table']),F(r['q_cfs'])*FT**3,F(r['depth_ft'])*FT,F(r['slope_x10000'])/10000,F(r['froude'])))
    if len({r.run for r in rows})!=len(rows) or not rows: raise ValueError('duplicate or empty')
    return tuple(rows)

def split(rows):
    if len({r.run for r in rows})!=len(rows): raise ValueError('duplicate')
    train=tuple(r for r in rows if r.table==1 and 1<=r.run<=12)
    test=tuple(r for r in rows if r.table==1 and r.run>12)
    unsupported=tuple(r for r in rows if r.table==2)
    if not train or not test: raise ValueError('empty split')
    return train,test,unsupported

def fit(train,width):
    if not train or any(r.table!=1 or not 1<=r.run<=12 for r in train): raise ValueError('calibration block only')
    if len({r.run for r in train})!=len(train): raise ValueError('duplicate')
    if not isinstance(width,F) or width<=0: raise ValueError('width')
    vals=[]
    for r in train:
        a=width*r.depth; radius=a/(width+2*r.depth)
        vals.append(float(a)*float(radius)**(2/3)*sqrt(float(r.slope))/float(r.q))
    return F(str(median(vals)))

def quantile(values,p):
    v=sorted(values)
    if not v or not 0<=p<=1 or not all(isfinite(x) for x in v): raise ValueError('quantile input')
    i=(len(v)-1)*p; j=int(i)
    return v[j]+(v[min(j+1,len(v)-1)]-v[j])*(i-j)

def metrics(obs,pred):
    if len(obs)!=len(pred) or not obs or any(not isfinite(x) or x<=0 for x in obs) or any(not isfinite(x) or x<0 for x in pred): raise ValueError('paired metrics domain')
    def stats(v): return dict(mean=fmean(v),median=quantile(v,.5),p90=quantile(v,.9),sd=pstdev(v))
    o,p=stats(obs),stats(pred); d=[y-x for x,y in zip(obs,pred)]; rel=[abs(a/x)*100 for a,x in zip(d,obs)]
    return dict(n=len(obs),observed=o,predicted=p,bias_percent=100*fmean(d)/o['mean'],nrmse_percent=100*sqrt(fmean(x*x for x in d))/o['mean'],median_abs_relative_percent=quantile(rel,.5),p90_abs_relative_percent=quantile(rel,.9),median_difference_percent=100*(p['median']/o['median']-1),p90_difference_percent=100*(p['p90']/o['p90']-1))

def evaluate(rows,width,n):
    if not rows or any(r.table!=1 for r in rows): raise ValueError('subcritical only')
    pairs=[dict(run=r.run,observed_m3_s=float(r.q),predicted_m3_s=mass_ng(width,r.depth,r.slope,n,1)/1e15) for r in rows]
    m=metrics([r['observed_m3_s'] for r in pairs],[r['predicted_m3_s'] for r in pairs])
    m['screen_pass']=abs(m['bias_percent'])<=10 and m['nrmse_percent']<=15 and m['p90_abs_relative_percent']<=20 and abs(m['median_difference_percent'])<=15 and abs(m['p90_difference_percent'])<=15
    return dict(roughness_n=str(n),pairs=pairs,metrics=m)
