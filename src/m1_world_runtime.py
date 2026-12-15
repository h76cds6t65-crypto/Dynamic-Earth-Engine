"""Bounded world-loop entry for the existing M1 joint authority candidate.

No second ledger or solver; disjoint domains retain their native conservation.
The externally retained cursor pins the manifest and last acknowledged event.
"""
from src.m1_joint_authority import JointModel, initial, propose, commit_proposal, remap, inventory
from src.r02_epoch_ledger import Ledger, canonical, pin, token
from src.r02_amr_policy import choose
from src.m1_coast_durable import MAX_COMMAND
import json


def manifest(factor,closed,step_ns,target_ns,*,coast_ratios=None,regional_ratio=1):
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
    return result


def validate_manifest(plan):
    if type(plan) is not dict or set(plan)-{'coast_ratios','regional_ratio'}!={'schema','factor','closed','step_ns','target_ns','amr'}:
        raise ValueError('manifest fields')
    want=manifest(plan['factor'],plan['closed'],plan['step_ns'],plan['target_ns'],coast_ratios=plan.get('coast_ratios'),regional_ratio=plan.get('regional_ratio',1))
    if canonical(want)!=canonical(plan):raise ValueError('manifest identity')
    return want


def open_world(path,plan):
    plan=validate_manifest(plan)
    return Ledger(path,initial(plan['factor'],plan['closed'],plan.get('coast_ratios'),plan.get('regional_ratio',1)),JointModel())


def cursor(plan,head):
    return dict(manifest_pin=pin(plan),head=list(head))


def recover_head(ledger,plan,saved,*,recover=False):
    if (type(saved) is not dict or set(saved)!={'manifest_pin','head'}
            or saved['manifest_pin']!=pin(plan) or type(saved['head']) is not list):
        raise ValueError('resume manifest')
    expected=tuple(saved['head'])
    if (len(expected)!=4 or any(type(v) is not int or v<0 for v in expected[:3])
            or type(expected[3]) is not str or type(recover) is not bool):
        raise ValueError('resume head')
    if not recover:
        return token(ledger.verify(expected))
    # Explicitly adopt a committed suffix only after complete native replay
    # and confirmation that the last acknowledged event is an exact prefix.
    ledger.db.execute('BEGIN')
    try:
        latest=ledger._replay()
        row=ledger.db.execute('SELECT body FROM epoch_events WHERE seq=?',(expected[0],)).fetchone()
        if row is None:raise ValueError('resume prefix missing')
        ledger._check(expected,json.loads(row[0]))
        # The plan is external; check the entire suffix used the same step grid.
        for (raw,) in ledger.db.execute('SELECT body FROM epoch_events WHERE seq>? ORDER BY seq',(expected[0],)):
            body=json.loads(raw)
            if body['tick']>plan['target_ns'] or body['tick']%plan['step_ns']:
                raise ValueError('resume schedule mismatch')
            if body['kind']=='advance' and body['request']['dt_ns']!=plan['step_ns']:
                raise ValueError('resume step mismatch')
        return token(latest)
    finally:ledger.db.rollback()


def run(ledger,plan,saved,workers,*,max_events=32,recover=False):
    validate_manifest(plan)
    if type(ledger.model) is not JointModel or ledger.initial!=initial(plan['factor'],plan['closed'],plan.get('coast_ratios'),plan.get('regional_ratio',1)):
        raise ValueError('world identity')
    if type(max_events) is not int or not 1<=max_events<=1000:
        raise ValueError('event budget')
    head=recover_head(ledger,plan,saved,recover=recover)
    counts=dict(advance=0,remap=0);last=None
    for _ in range(max_events+1):
        old=ledger.verify(head);s=old['state'];tick=old['tick']
        if tick>plan['target_ns'] or tick%plan['step_ns']:
            raise ValueError('world schedule clock')
        # Deterministic ordering: an eligible remap is due after an advance,
        # including the final time. A committed remap is never repeated.
        selected=None
        if old['kind']=='advance':
            selected,_=choose(s['closed']['base'])
        if selected is not None:kind='remap'
        elif tick==plan['target_ns']:kind=None
        else:kind='advance'
        if kind is None or sum(counts.values())==max_events:
            return dict(status='COMPLETE' if kind is None else 'EVENT_BUDGET',
                        cursor=cursor(plan,head),tick_ns=tick,epoch=old['epoch'],
                        events=counts,inventory=inventory(s))
        if kind=='remap':
            head=remap(ledger,head)
        else:
            q,pids=propose(ledger,head,plan['step_ns'],workers)
            if len(pids)!=2:raise ValueError('world worker coverage')
            head=commit_proposal(ledger,head,q)
        counts[kind]+=1
    raise AssertionError('unreachable world budget')
