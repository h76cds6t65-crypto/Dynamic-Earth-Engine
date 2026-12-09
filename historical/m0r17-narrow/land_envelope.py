"""Trusted-host MAP direct construction action; no general capability security."""
from copy import deepcopy
from src import road_land as land
from src.m0 import canonical


def publish(s, actor, op, args, *, copy_all=False):
    # Kernel only receives the data it needs, never the live world or grid.
    land.verify(s['land'], s['natural'], s['tick'])
    before = {'land': s['land'], 'natural': {'sea': s['natural']['sea']}, 'tick': s['tick']}
    staged = deepcopy(before)
    receipt = land.action(staged, actor, op, deepcopy(args))
    # Reference constructs the allowed mutation, not a second authority solver.
    expected = deepcopy(before) if copy_all else dict(before, land=dict(before['land']))
    projects = dict(expected['land']['projects'])
    expected['land']['projects'] = projects
    key = args['project_id']; now = s['tick']
    if op == 'build':
        row = dict(village=args['village'], plot=args['plot'], kind=args['kind'], status='ACTIVE', work=0, created=now, finished=None, expiry=now+4*land.CYCLE)
    else:
        land.need(op == 'cancel_build', 'MAP action')
        row = dict(projects[key], status='CANCELLED', finished=now)
    projects[key] = row
    ref = dict(module='C04/C06:construction-v1', tick=now, project_id=key, status=row['status'], project=row)
    land.need(canonical(staged) == canonical(expected) and canonical(receipt) == canonical(ref), 'MAP action publication mismatch')
    land.verify(staged['land'], s['natural'], now)
    s['land']['projects'] = staged['land']['projects']
    return receipt
