"""Bounded world-loop entry for the existing M1 joint authority candidate.

No second ledger or solver; disjoint domains retain their native conservation.
The externally retained cursor pins the manifest and last acknowledged event.
"""
from src.m1_joint_authority import JointModel, initial, propose, commit_proposal, remap, inventory
from src.r02_epoch_ledger import Ledger, canonical, pin, token
from src.r02_amr_policy import choose
from src.m1_coast_durable import MAX_COMMAND
import json


def manifest(factor,closed,step_ns,target_ns,*,coast_ratios=None,regional_ratio=1,regional_open=None,native_interface=None,fixed_native_exchange=False,packet_morph=False,packet_amr=False,packet_bedload=False,native_forcing=False,bounded_precision=False,precision_c1=False):
    if (type(factor) is not int or factor not in (1,2,4)
            or type(step_ns) is not int or not 0<step_ns<=MAX_COMMAND or step_ns%2
            or type(target_ns) is not int or not 0<target_ns<2**63 or target_ns%step_ns):
        raise ValueError('world schedule')
    if type(regional_ratio) is not int or regional_ratio not in (1,2):raise ValueError('regional ratio')
    if closed.get('mode')!='amr':raise ValueError('world AMR mode')
    result=dict(schema='m1-world-loop-v1',factor=factor,closed=closed,
                step_ns=step_ns,target_ns=target_ns,amr='after-each-advance')
    if coast_ratios is not None:
        from src.m1_coast_durable import CAP
        if step_ns>CAP:raise ValueError('coastal carbon microstep cap')
        result['coast_ratios']=coast_ratios
    if regional_ratio==2:result['regional_ratio']=2
    if regional_open is not None:
        if regional_ratio!=1:raise ValueError('open region synchronous only')
        from src.m1_open_region import boundary
        from src.r02_epoch_morph import unpack
        pair,m,*_=unpack(closed['base']['physical']);boundary(pair,m,regional_open)
        result['regional_open']=regional_open
    if native_interface is not None:
        from src.m1_native_interface import geometry
        from src.r02_epoch_morph import unpack
        from src.m1_open_region import boundary
        pair,m,*_=unpack(closed['base']['physical']);g=geometry(factor,pair,native_interface)
        if regional_open is not None and set(g['regional_faces'])&set(boundary(pair,m,regional_open)[0]):raise ValueError('native seam also exterior boundary')
        result['native_interface']=native_interface
    if type(precision_c1) is not bool or (precision_c1 and not (bounded_precision and packet_bedload)):raise ValueError('C1 flag')
    if precision_c1:result['precision_c1']=True
    if type(bounded_precision) is not bool or (bounded_precision and not packet_amr):raise ValueError('bounded precision flag')
    if bounded_precision:result['bounded_precision']=True
    if type(native_forcing) is not bool or (native_forcing and (not packet_bedload or not packet_amr or regional_open is None)):raise ValueError('native forcing flag')
    if type(packet_bedload) is not bool or (packet_bedload and not packet_morph):raise ValueError('packet bedload flag')
    if packet_bedload:result['packet_bedload']=True
    if native_forcing:result['native_forcing']=True
    if type(packet_amr) is not bool or (packet_amr and not packet_morph):raise ValueError('packet AMR flag')
    if type(packet_morph) is not bool or (packet_morph and not fixed_native_exchange):raise ValueError('packet mode flag')
    if packet_morph:result['packet_morph']=True
    if type(fixed_native_exchange) is not bool:raise ValueError('fixed mode flag')
    if fixed_native_exchange:
        if native_interface is None or (regional_open is not None and (not packet_amr or 'pool' not in regional_open)) or regional_ratio!=1 or step_ns>1000000:raise ValueError('fixed mode configuration')
        result['fixed_native_exchange']=True;result['amr']='frozen-mask'
    if packet_amr:result.update(packet_amr=True,amr='after-each-advance')
    return result


def validate_manifest(plan):
    if type(plan) is not dict or set(plan)-{'coast_ratios','regional_ratio','regional_open','native_interface','fixed_native_exchange','packet_morph','packet_amr','packet_bedload','native_forcing','bounded_precision','precision_c1'}!={'schema','factor','closed','step_ns','target_ns','amr'}:
        raise ValueError('manifest fields')
    want=manifest(plan['factor'],plan['closed'],plan['step_ns'],plan['target_ns'],coast_ratios=plan.get('coast_ratios'),regional_ratio=plan.get('regional_ratio',1),regional_open=plan.get('regional_open'),native_interface=plan.get('native_interface'),fixed_native_exchange=plan.get('fixed_native_exchange',False),packet_morph=plan.get('packet_morph',False),packet_amr=plan.get('packet_amr',False),packet_bedload=plan.get('packet_bedload',False),native_forcing=plan.get('native_forcing',False),bounded_precision=plan.get('bounded_precision',False),precision_c1=plan.get('precision_c1',False))
    if canonical(want)!=canonical(plan):raise ValueError('manifest identity')
    return want


def open_world(path,plan,*,reuse_prefix=False):
    plan=validate_manifest(plan)
    return Ledger(path,initial(plan['factor'],plan['closed'],plan.get('coast_ratios'),plan.get('regional_ratio',1),plan.get('regional_open'),plan.get('native_interface'),plan.get('fixed_native_exchange',False),plan.get('packet_morph',False),plan.get('packet_amr',False),plan.get('packet_bedload',False),plan.get('native_forcing',False),plan.get('bounded_precision',False),plan.get('precision_c1',False)),JointModel(),reuse_prefix=reuse_prefix)


def cursor(plan,head):
    return dict(manifest_pin=pin(plan),head=list(head))


def next_kind(plan,old):
    """Single deterministic scheduler used for live execution and recovery."""
    tick=old['tick']
    if tick>plan['target_ns'] or tick%plan['step_ns']:
        raise ValueError('world schedule clock')
    if plan.get('packet_amr') and old['kind']=='advance':
        from src.m1_native_packet_amr import choose as packet_choose
        if packet_choose(old['state'])[0] is not None:return 'remap'
    if not plan.get('fixed_native_exchange') and old['kind']=='advance' and choose(old['state']['closed']['base'])[0] is not None:
        return 'remap'
    return None if tick==plan['target_ns'] else 'advance'


def verify_schedule(ledger,plan):
    """Check the manifest schedule for the entire natively replayed history.

    Call inside the same read transaction as native replay. No writes or new
    physics steps. A valid prefix may stop before its pending AMR event.
    """
    old=None
    for (raw,) in ledger.db.execute('SELECT body FROM epoch_events ORDER BY seq'):
        body=json.loads(raw)
        if old is not None:
            if body['kind']!=next_kind(plan,old):
                raise ValueError('resume event order mismatch')
            if body['kind']=='advance' and body['request']['dt_ns']!=plan['step_ns']:
                raise ValueError('resume step mismatch')
            if body['tick']>plan['target_ns'] or body['tick']%plan['step_ns']:
                raise ValueError('resume schedule mismatch')
        old=body


def recover_head(ledger,plan,saved,*,recover=False):
    if (type(saved) is not dict or set(saved)!={'manifest_pin','head'}
            or saved['manifest_pin']!=pin(plan) or type(saved['head']) is not list):
        raise ValueError('resume manifest')
    expected=tuple(saved['head'])
    if (len(expected)!=4 or any(type(v) is not int or v<0 for v in expected[:3])
            or type(expected[3]) is not str or type(recover) is not bool):
        raise ValueError('resume head')
    # Both normal resume and explicit recovery must obey the same schedule.
    # Keep native replay and manifest checks in a single read transaction.
    ledger.db.execute('BEGIN')
    try:
        latest=ledger._replay()
        if recover:
            row=ledger.db.execute('SELECT body FROM epoch_events WHERE seq=?',(expected[0],)).fetchone()
            if row is None:raise ValueError('resume prefix missing')
            ledger._check(expected,json.loads(row[0]))
        else:
            ledger._check(expected,latest)
        verify_schedule(ledger,plan)
        return token(latest)
    finally:ledger.db.rollback()


def run(ledger,plan,saved,workers,*,max_events=32,recover=False):
    validate_manifest(plan)
    if type(ledger.model) is not JointModel or ledger.initial!=initial(plan['factor'],plan['closed'],plan.get('coast_ratios'),plan.get('regional_ratio',1),plan.get('regional_open'),plan.get('native_interface'),plan.get('fixed_native_exchange',False),plan.get('packet_morph',False),plan.get('packet_amr',False),plan.get('packet_bedload',False),plan.get('native_forcing',False),plan.get('bounded_precision',False),plan.get('precision_c1',False)):
        raise ValueError('world identity')
    if type(max_events) is not int or not 1<=max_events<=1000:
        raise ValueError('event budget')
    head=recover_head(ledger,plan,saved,recover=recover)
    counts=dict(advance=0,remap=0)
    for _ in range(max_events+1):
        old=ledger.verify(head);s=old['state'];tick=old['tick']
        kind=next_kind(plan,old)
        if kind is None or sum(counts.values())==max_events:
            return dict(status='COMPLETE' if kind is None else 'EVENT_BUDGET',
                        cursor=cursor(plan,head),tick_ns=tick,epoch=old['epoch'],
                        events=counts,inventory=inventory(s))
        if kind=='remap':
            head=remap(ledger,head)
        elif ('regional_open' in s or plan.get('fixed_native_exchange')) and workers is None:
            head=ledger.commit(head,'advance',dict(opening=pin(s),dt_ns=plan['step_ns']))
        else:
            q,pids=propose(ledger,head,plan['step_ns'],workers)
            if len(pids)!=(3 if plan.get('fixed_native_exchange') else 2):raise ValueError('world worker coverage')
            head=commit_proposal(ledger,head,q)
        counts[kind]+=1
    raise AssertionError('unreachable world budget')
