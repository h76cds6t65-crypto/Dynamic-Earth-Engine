"""Supplemental actual hydro time-step drying/rewetting control."""
import json
from math import fsum
from tools.m0r268_wetdry_open import fixture,trial,totals,need,K,EPS

def science():
    h,q,z,A,B,S,p,base,target=fixture(16,'rest');dx=.25
    s=([1e-6]*16,q,z,A,B,[[1e-8]*K for _ in h],[0.]*16,base,target)
    initial=totals(s,dx);before=repr(s)
    a,r=trial(s,dx,.005,None,[0.]*K,True)
    need(r['dry']==16 and r['dry_deposits']==16 and not any(a[0]) and not any(a[1]) and not any(map(any,a[5])),'dry all')
    v,m,c=totals(a,dx);e=[abs(v-initial[0]),abs(m-initial[1]-fsum(r['imp'])),max(abs(x-y) for x,y in zip(c,initial[2]))];need(max(e)<=EPS,'dry ledger')
    b,rr=trial(a,dx,.005,.8,[0.]*K,True);need(rr['wet']>0 and rr['water']>0,'rewet')
    v,m,c=totals(b,dx);ee=[abs(v-initial[0]-rr['water']),abs(m-initial[1]-fsum(r['imp']+rr['imp'])),max(abs(x-y) for x,y in zip(c,initial[2]))];need(max(ee)<=EPS,'rewet ledger')
    old=repr(a);hit=False
    try:trial(a,dx,.1,.8,[0.]*K,True)
    except ValueError as ex:hit=str(ex)=='CFL'
    need(hit and repr(a)==old and repr(s)==before,'CFL rollback')
    return dict(dry=r['dry'],dry_deposits=r['dry_deposits'],wet=rr['wet'],water_in=rr['water'],res=e,rewet_res=ee,uptake=r['uptake'],rewet_uptake=rr['uptake'],CFL_reject=hit)
if __name__=='__main__':print(json.dumps(science(),sort_keys=True,separators=(',',':')))
