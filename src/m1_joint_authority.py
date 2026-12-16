"""M1 synchronized two-domain authority candidate, not a spatial migration.

Schema21 and closed AMR/carbon retain their own physical supports and stocks.
No inter-domain flux, no coastal carbon, no production authority activation.
"""
from fractions import Fraction as F
from src import m1_coast_durable as coast
from src.r02_epoch_ledger import canonical, pin
from src.r02_epoch_morph import unpack
from src.r02_carbon_carriers import CarbonModel, physical, decode
from src.r02_joint_checkpoint import wire
from src.r02_epoch_morph_workers import Proposal, commit_proposal as commit_checked
from src.m1_candidate_runtime import advance_worker
from src import m1_coast_carbon as carbon
from src import m1_open_region as opened
from src.r02_epoch_physics import fraction
from src import m1_finite_ocean as finite
from src import m1_native_interface as interface
from src import m1_native_fixed_exchange as fixed

MODEL='m1-joint-authority-v1'
BOUNDARY='disjoint-support-no-exchange'


def inventory(s):
    """Separate native-unit balances, plus explicit exact SI mass views."""
    if s['model']==fixed.MODEL:return fixed.inventory(s)
    c=s['coast']['coast'];p=physical(s['closed']['base'],s['closed']['mode'])
    _,_,x,b,w,_=unpack(p)
    cw,cs=coast.b.totals(c['cells'])
    result=dict(coast_water_ng=cw,coast_solid_ng=cs,
        coast_rain_ng=c['rain'],coast_in_ng=c['sea_in'],
        coast_out_ng=c['sea_out'],coast_solid_out_ng=c['solid_out'],
        closed_water_m3=wire(sum(v[0] for v in x)+sum(w)),
        closed_solid_kg=wire(sum(v[3] for v in x)+sum(b)),
        closed_carbon_kg=wire(sum(map(sum,decode(s['closed']['carbon'])))),
        coast_water_kg=wire(F(cw,coast.b.KG)),coast_solid_kg=wire(F(cs,coast.b.KG)))
    if 'coast_carbon' in s:
        tags,exported,total=carbon.validate(c,s['coast_carbon'])
        result.update(coast_carbon_ng=wire(sum(map(sum,tags))),coast_carbon_export_ng=wire(exported),coast_carbon_initial_ng=wire(total))
    if 'regional_open' in s and 'pool' in s['regional_open']:
        pool,c,d=finite.unpack(s['regional_open'])
        result.update(ocean_water_m3=wire(pool.water),ocean_solid_kg=wire(pool.sediment),ocean_carbon_kg=wire(c+d),ocean_stage_m=wire(pool.datum+pool.water/pool.area))
    return result


def context(c,s):
    p=physical(s['base'],s['mode'])
    return pin(dict(boundary=BOUNDARY,coast_config=c['config_hash'],closed_context=p['context']))


def initial(factor,closed,coast_ratios=None,regional_ratio=1,regional_open=None,native_interface=None,fixed_native_exchange=False,packet_morph=False,packet_amr=False,packet_bedload=False,native_forcing=False,bounded_precision=False,precision_c1=False):
    if type(regional_ratio) is not int or regional_ratio not in (1,2):raise ValueError('regional ratio')
    coast.check_sources()
    c=coast.genesis(factor);setup=[]
    for level in (5000,0):
        cmd=coast.command(factor,'joint-setup-'+str(c['version']),c['version'],'sea_level',level_mm=level)
        c,r=coast.apply('coordinator',cmd,c,factor);setup.append(r)
    p=physical(closed['base'],closed['mode'])
    if (p['epoch'],p['tick'])!=(0,0):raise ValueError('joint genesis clock')
    CarbonModel().prepare(closed,dict(opening=pin(closed)))
    result=dict(model=MODEL,boundary=BOUNDARY,factor=factor,coast=c,closed=closed,
        setup=setup,context=context(c,closed))
    if coast_ratios is not None:result['coast_carbon']=carbon.initial(c['coast'],coast_ratios)
    if regional_ratio==2:result['regional_ratio']=2
    if regional_open is not None:
        if regional_ratio!=1:raise ValueError('open region synchronous only')
        pair,m,*_=unpack(p);opened.boundary(pair,m,regional_open)
        result['regional_open']=regional_open
    if native_interface is not None:
        result['native_interface']=native_interface
        interface.inspect(result,native_interface,regional_open=regional_open)
    if type(precision_c1) is not bool or (precision_c1 and not (bounded_precision and packet_bedload)):raise ValueError('C1 flag')
    if type(bounded_precision) is not bool or (bounded_precision and not packet_amr):raise ValueError('bounded precision flag')
    if type(native_forcing) is not bool or (native_forcing and (not packet_bedload or not packet_amr or regional_open is None)):raise ValueError('native forcing flag')
    if type(packet_bedload) is not bool or (packet_bedload and not packet_morph):raise ValueError('packet bedload flag')
    if type(packet_amr) is not bool or (packet_amr and not packet_morph):raise ValueError('packet AMR flag')
    if type(packet_morph) is not bool or (packet_morph and not fixed_native_exchange):raise ValueError('packet mode flag')
    if type(fixed_native_exchange) is not bool:raise ValueError('fixed mode flag')
    if fixed_native_exchange:
        if native_interface is None or (regional_open is not None and (not packet_amr or 'pool' not in regional_open)) or regional_ratio!=1 or closed['mode']!='amr':raise ValueError('fixed mode configuration')
        return fixed.initial(result,packet_morph=packet_morph,packet_amr=packet_amr,packet_bedload=packet_bedload,native_forcing=native_forcing,bounded_precision=bounded_precision,precision_c1=precision_c1)
    return result


class JointModel:
    def __init__(self,*,cached=False):
        coast.check_sources();self.closed=CarbonModel(cached=cached);self.multirate=CarbonModel(cached=cached,ratio=2)

    def regional(self,s):
        return self.multirate if s.get('regional_ratio',1)==2 else self.closed

    def prepare(self,s,kind,req):
        if set(s)-{'coast_carbon','regional_ratio','regional_open','native_interface'}!={'model','boundary','factor','coast','closed','setup','context'} or s['model']!=MODEL or s['boundary']!=BOUNDARY:
            raise ValueError('joint state identity')
        if 'regional_ratio' in s and (type(s['regional_ratio']) is not int or s['regional_ratio']!=2):raise ValueError('regional ratio')
        if 'regional_open' in s and s.get('regional_ratio',1)!=1:raise ValueError('open region synchronous only')
        if req.get('opening')!=pin(s):raise ValueError('stale joint opening')
        c,closed=s['coast'],s['closed'];coast.verify(c,s['factor'])
        if 'coast_carbon' in s:carbon.validate(c['coast'],s['coast_carbon'])
        p=physical(closed['base'],closed['mode'])
        if p['tick']!=c['tick'] or s['context']!=context(c,closed):
            raise ValueError('joint clock/context')
        if kind=='advance':
            dt=req.get('dt_ns')
            if set(req)!={'opening','dt_ns'} or type(dt) is not int or not 0<dt<=coast.MAX_COMMAND or dt%2:
                raise ValueError('joint window')
            if 'coast_carbon' in s and dt>coast.CAP:raise ValueError('coastal carbon microstep cap')
        elif kind!='remap' or set(req)!={'opening'} or closed['mode']!='amr':
            raise ValueError('joint remap request')
        return c,closed,p

    def coastal_step(self,s,c,dt):
        cmd=coast.command(s['factor'],'joint-step-'+str(c['version']),c['version'],'step',to=c['tick']+dt)
        return coast.apply('coordinator',cmd,c,s['factor'])

    def finish(self,s,kind,c,closed,cr,rr):
        out=dict(s,coast=c,closed=closed,context=context(c,closed))
        p=physical(closed['base'],closed['mode'])
        coast.verify(c,s['factor'])
        if p['tick']!=c['tick']:raise ValueError('joint closing clock')
        carbon_receipt=None
        if 'coast_carbon' in s and kind=='advance':
            out['coast_carbon'],carbon_receipt=carbon.advance(s['coast']['coast'],c['coast'],cr,s['coast_carbon'])
        if kind=='advance' and 'regional_open' in s and 'pool' in s['regional_open']:
            out['regional_open']=rr['finite_ocean']['closing']
        before,after=inventory(s),inventory(out)
        regional_net=(F(0),)*5
        if 'regional_open' in s and kind=='advance':
            regional_net=tuple(map(fraction,rr['open_net']))
        for k,v in zip(('closed_water_m3','closed_solid_kg','closed_carbon_kg'),(regional_net[0],regional_net[3],regional_net[4])):
            if fraction(after[k])-fraction(before[k])!=v:raise ArithmeticError('joint regional balance')
        if 'ocean_water_m3' in before:
            for land,sea in (('closed_water_m3','ocean_water_m3'),('closed_solid_kg','ocean_solid_kg'),('closed_carbon_kg','ocean_carbon_kg')):
                if fraction(before[land])+fraction(before[sea])!=fraction(after[land])+fraction(after[sea]):raise ArithmeticError('joint finite ocean balance')
        if after['coast_water_ng']-before['coast_water_ng']!=after['coast_rain_ng']-before['coast_rain_ng']+after['coast_in_ng']-before['coast_in_ng']-after['coast_out_ng']+before['coast_out_ng']:
            raise ArithmeticError('joint coastal water balance')
        if after['coast_solid_ng']+after['coast_solid_out_ng']!=before['coast_solid_ng']+before['coast_solid_out_ng']:
            raise ArithmeticError('joint coastal solid balance')
        receipt=dict(coast=cr,closed=rr,opening=before,closing=after,boundary=BOUNDARY)
        if 'native_interface' in s:
            receipt['native_interface']=dict(opening=interface.inspect(s,s['native_interface'],regional_open=s.get('regional_open')),closing=interface.inspect(out,s['native_interface'],regional_open=out.get('regional_open')))
        if 'coast_carbon' in s:receipt['coast_carbon']=carbon_receipt
        return out,receipt

    def __call__(self,s,kind,req):
        if s['model']==fixed.MODEL:
            if kind=='remap':
                from src.m1_native_packet_amr import remap
                return remap(s,req)
            return fixed.advance(s,kind,req)[:2]
        c,closed,p=self.prepare(s,kind,req)
        if kind=='advance':
            c,cr=self.coastal_step(s,c,req['dt_ns'])
        else:cr=None
        if 'regional_open' in s and kind=='advance':
            closed,rr=opened.advance(closed,req['dt_ns'],s['regional_open'])
        else:closed,rr=self.regional(s)(closed,kind,dict(req,opening=pin(closed)))
        return self.finish(s,kind,c,closed,cr,rr)


def propose(ledger,expected,dt_ns,workers):
    if type(ledger.model) is not JointModel:raise ValueError('joint model')
    old=ledger.verify(expected);s=old['state'];req=dict(opening=pin(s),dt_ns=dt_ns)
    if s['model']==fixed.MODEL:
        if workers is None or (s['epoch'],s['tick'])!=(old['epoch'],old['tick']):raise ValueError('fixed worker context')
        state,receipt,pids=fixed.advance(s,'advance',req,workers=workers,opening=(s['context'],s['epoch'],old['seq'],old['tick'],expected[-1]))
        return Proposal(expected,pin(s),s['context'],dt_ns,canonical(state),canonical(receipt)),pids
    c,closed,p=ledger.model.prepare(s,'advance',req)
    if (p['epoch'],p['tick'])!=(old['epoch'],old['tick']):raise ValueError('outer clock')
    if 'regional_open' in s:
        if workers is None:raise ValueError('open region worker coverage')
        pids=set();opening=(p['context'],p['epoch'],old['seq'],old['tick'],expected[-1])
        closed,rr=opened.advance(closed,dt_ns,s['regional_open'],workers=workers,opening=opening,worker_pids=pids)
    else:
        closed,rr,_,pids=advance_worker(ledger.model.regional(s),closed,old['seq'],old['epoch'],old['tick'],expected[-1],dt_ns,workers)
    c,cr=ledger.model.coastal_step(s,c,dt_ns)
    state,receipt=ledger.model.finish(s,'advance',c,closed,cr,rr)
    return Proposal(expected,pin(s),s['context'],dt_ns,canonical(state),canonical(receipt)),pids


def commit_proposal(ledger,expected,proposal,*,crash=None):
    if type(ledger.model) is not JointModel:raise ValueError('joint model')
    return commit_checked(ledger,expected,proposal,crash=crash)


def remap(ledger,expected):
    if type(ledger.model) is not JointModel:raise ValueError('joint model')
    old=ledger.verify(expected)
    return ledger.commit(expected,'remap',dict(opening=pin(old['state'])))
