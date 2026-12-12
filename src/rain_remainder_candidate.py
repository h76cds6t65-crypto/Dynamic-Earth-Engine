"""M171 bounded M151 rain-only carry candidate; no native/runtime authority."""
from copy import deepcopy
from fractions import Fraction
from src.m0 import digest, canonical
from src.natural import need, bounded, NS
from src.moisture_water_interface import step as native_step
from src.mixed_quantum_feedback_candidate import integer_proposals
import json

OWNER='M171:cloud->surface:ng'

def _native_domain(s):
    need(type(s) is dict and set(s)=={'support','version','tick','parcel','surface','tracer','cap'},'native schema')
    p=s['parcel']; l=s['surface']; u=s['support']
    need(type(u) is list and len(u)==5 and all(type(x) is str and x for x in u[:4]) and type(u[4]) is int and u[4]>0,'support')
    need(type(p) is list and len(p)==7 and type(l) is list and len(l)==2,'native rows')
    for x in (s['version'],s['tick'],p[0],p[1],p[2],p[6],l[0],s['cap']):bounded(x)
    need(p[0]==0 and p[3]==273.15 and l[1]==0 and s['cap']==0 and s['tracer']==[0,0] and all(type(x) is int for x in s['tracer']),'rain-only zero heat/vapor/solute')
    need(p[6]>=NS,'fixed settling time domain')

def validate(s):
    need(type(s) is dict and set(s)=={'native','owner','tau_ns','carry_num'},'carry schema')
    a=s['native'];_native_domain(a);tau=bounded(s['tau_ns']);r=bounded(s['carry_num'])
    need(s['owner']==OWNER and tau==a['parcel'][6] and r<tau and (a['parcel'][1]>0 or r==0),'carry identity/bound')

def genesis(native):
    _native_domain(native);need(native['version']==native['tick']==0,'genesis only')
    return dict(native=deepcopy(native),owner=OWNER,tau_ns=native['parcel'][6],carry_num=0)

def command(s,dt):
    validate(s);a=s['native'];return dict(owner=OWNER,support=deepcopy(a['support']),tau_ns=s['tau_ns'],version=a['version'],start=a['tick'],end=a['tick']+dt,pin=digest(s))

def proposal(cloud,dt,tau,carry,*,integer=True):
    for v in (cloud,dt,tau,carry):bounded(v)
    need(0<dt<=tau and carry<tau and (cloud>0 or carry==0),'proposal domain')
    if integer:
        q,r=integer_proposals(cloud,{OWNER:cloud*dt},{OWNER:carry},tau);q,r=q[OWNER],r[OWNER]
    else:
        x=Fraction(cloud*dt+carry,tau);q=x.numerator//x.denominator;r=int((x-q)*tau)
    need(0<=q<=cloud,'finite donor')
    cancelled=r if q==cloud else 0
    return q,r-cancelled,cancelled

def step(s,f,*,integer=True):
    validate(s);a=s['native'];tau=s['tau_ns'];old=s['carry_num'];cloud=a['parcel'][1];surface=a['surface'][0]
    need(type(f) is dict and set(f)=={'owner','support','tau_ns','version','start','end','pin'},'command schema')
    need(f['owner']==OWNER and type(f['support']) is list and f['support']==a['support'] and type(f['support'][-1]) is int and type(f['tau_ns']) is int and f['tau_ns']==tau and type(f['version']) is int and f['version']==a['version'] and type(f['start']) is int and f['start']==a['tick'] and f['pin']==digest(s),'carry binding')
    end=bounded(f['end']);dt=end-a['tick'];need(0<dt<=NS and NS%dt==0,'native time domain')
    nf=dict(support=deepcopy(a['support']),version=a['version'],start=a['tick'],end=end,state_pin=digest(a),evap_rate=0,energy_nj=0,donor_k=273.15)
    nr=native_step(a,nf);floor=cloud*dt//tau
    exp=deepcopy(a);exp.update(version=a['version']+1,tick=end);exp['parcel'][1]-=floor;exp['surface'][0]+=floor
    need(nr['state']==exp and nr['rain_ng']==floor and nr['evap_ng']==0 and nr['regional']['adjustment']['air']['condensed_ng']==0 and nr['water_residual_ng']==0 and nr['energy_residual_j']==0,'native restricted domain')
    q,r,cancel=proposal(cloud,dt,tau,old,integer=integer);need(q-floor in (0,1),'carry transfer bound')
    out=deepcopy(exp);out['parcel'][1]=cloud-q;out['surface'][0]=bounded(surface+q)
    state=dict(native=out,owner=OWNER,tau_ns=tau,carry_num=r);validate(state)
    need(cloud*dt+old==q*tau+r+cancel and out['parcel'][1]+out['surface'][0]==cloud+surface,'mass/carry closure')
    return dict(state=state,start_pin=digest(s),end_pin=digest(state),native_floor_receipt=nr,owner=OWNER,denominator=tau,demand_num=cloud*dt,old_carry_num=old,carry_num=r,cancelled_num=cancel,baseline_rain_ng=floor,rain_ng=q,extra_ng=q-floor,water_residual_ng=0,scope='RAIN_ONLY_HYPOTHETICAL_NOT_ACTIVATED')

def checkpoint(s):
    validate(s);return canonical({'state':s,'pin':digest(s)})

def restore(blob,expected_pin):
    need(type(blob) is str and type(expected_pin) is str,'checkpoint types')
    try:d=json.loads(blob)
    except (ValueError,TypeError) as e:raise ValueError('checkpoint JSON') from e
    need(type(d) is dict and set(d)=={'state','pin'} and canonical(d)==blob and d['pin']==expected_pin==digest(d['state']),'checkpoint integrity')
    validate(d['state']);return d['state']
