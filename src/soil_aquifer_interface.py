"""Fixed synthetic column: event infiltration diagnostic is not a stock."""
from src.m0 import digest
from src.natural import need,bounded
from src.infiltration_candidate import step as ponded
from src.aquifer_candidate import step as saturated
from src.catchment_exchange import exchange


def step(s,f,*,integer=False):
    need(type(s) is dict and set(s)=={'support','version','tick','config','stocks','event','cumulative'},'state schema')
    support=s['support'];need(type(support) is list and len(support)==4 and all(type(x) is str and x for x in support),'support')
    v=bounded(s['version']);t=bounded(s['tick']);bounded(v+1)
    need(type(f) is dict and set(f)=={'support','version','start','end','pin','deficit','recharge','pump'},'forcing schema')
    need(f['support']==support and type(f['version']) is int and f['version']==v and type(f['start']) is int and f['start']==t and f['pin']==digest(s),'binding')
    end=bounded(f['end']);need(0<end-t<=10**12,'interval')
    cfg=s['config'];need(type(cfg) is list and len(cfg)==9,'config')
    area,depth,porosity,suction,k,storage,datum,geometry,caps=cfg
    for x,lo,hi in ((area,1,10**6),(depth,1,10**9),(porosity,0,10**6),(suction,0,10**9),(k,0,10**6)):
        need(type(x) is int and lo<=x<=hi,'column domain')
    need(type(caps) is list and len(caps)==2,'aquifer caps');ca,cb=map(bounded,caps)
    b=s['stocks'];need(type(b) is dict and set(b)=={'surface','soil','A','B','pumped'},'stocks')
    for x in b.values():bounded(x)
    cap=area*depth*porosity//10**6;need(b['soil']<=cap and b['A']<=ca and b['B']<=cb,'capacity')
    cumulative=bounded(s['cumulative']);event=s['event'];q=0;rain=None
    if event is not None:
        need(type(event) is list and len(event)==3,'event')
        base,done,df=map(bounded,event)
        need(df<=porosity and base+done==b['soil'] and base+area*depth*df//10**6==cap and done<=cumulative,'event identity')
    recharge=bounded(f['recharge']);pump=bounded(f['pump']);df=f['deficit']
    if df is not None:
        need(type(df) is int and 0<=df<=porosity and recharge==0,'ponded domain')
        base,done,old=(b['soil'],0,df) if event is None else event
        need(df==old and base+area*depth*df//10**6==cap,'event deficit')
        rain=ponded(dict(surface=b['surface'],soil=done),area,depth,df,suction,k,t,end)
        q=rain['accepted_ng'];event=[base,done+q,df]
    else:event=None
    # M117's surface proxy is explicitly the current soil donor, not physical surface.
    a=saturated(dict(A=b['A'],B=b['B'],surface=b['soil'],pumped=b['pumped']),storage,datum,geometry,recharge,pump,t,end,integer=integer)
    edges=[('infiltration','surface','soil',q)]
    edges.extend((i,'soil' if x=='surface' else x,'soil' if y=='surface' else y,m) for i,x,y,m in a['exchange']['transfers'])
    r=exchange(b,edges,t,end);out=r['after_ng'];proxy=a['exchange']['after_ng']
    need(out['soil']==proxy['surface']+q and all(out[x]==proxy[x] for x in ('A','B','pumped')),'projection')
    need(out['soil']<=cap and out['A']<=ca and out['B']<=cb,'end capacity')
    new=dict(s,version=v+1,tick=end,stocks=out,event=event,cumulative=bounded(cumulative+q))
    return dict(state=new,receipt=r,ponded=rain,aquifer=a,soil_capacity_ng=cap,scope='SYNTHETIC_FIXED_COLUMN_NOT_ACTIVATED')
