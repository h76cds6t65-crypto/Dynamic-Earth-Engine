# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Keep 1 ms selection boundaries. Bisect only CFL-rejected hydraulic windows."""
from coastal_amr import CoastalAMR
from front import Front, NS
from run_common import need

CLOCK = 'i73-coast-front-dyadic-v1'


class ClockCoast(CoastalAMR):
    def __call__(self,s,kind,q):
        if kind!='advance' or not s['mask']:
            return super().__call__(s,kind,q)
        from src.r02_epoch_ledger import pin
        need(type(q) is dict and set(q)=={'opening','dt_ns'} and q['opening']==pin(s)
             and type(q['dt_ns']) is int and q['dt_ns']==NS,'clock opening')
        windows = []
        rejected = []
        solve = super().__call__

        def subtree(state,dt):
            # Failure of either microstep also discards its tentative sibling.
            opening = pin(state)
            try:
                closed,entry = solve(state,'advance',dict(opening=opening,dt_ns=dt))
            except ValueError as exc:
                if str(exc) not in ('macro CFL','CFL') or dt%4:
                    raise
                reason = str(exc)
            else:
                need(closed['tick']==state['tick']+dt and pin(state)==opening,
                     'window closure or mutation')
                windows.append(entry)
                return closed
            need(pin(state)==opening,'rejected trial mutated opening')
            rejected.append([state['tick'],dt,reason])
            mid = subtree(state,dt//2)
            return subtree(mid,dt//2)

        result = subtree(s,NS)
        need(result['tick']==s['tick']+NS and len(windows)==1+len(rejected),'clock tree')
        return result,dict(windows=windows,rejected=rejected)


class ClockFront(Front):
    coast_type = ClockCoast
    controller = CLOCK


def check_tree(start,r):
    """Rebuild dyadic time coverage independently from the paid windows."""
    need(set(r)=={'windows','rejected','selection'},'clock receipt')
    nodes = [(start,NS)]
    leaves = []
    failures = iter(r['rejected'])
    current = next(failures,None)
    while nodes:
        t,d = nodes.pop()
        if current is not None and current[:2]==[t,d]:
            need(d%4==0 and len(current)==3 and current[2] in ('CFL','macro CFL'),
                 'invalid split')
            current = next(failures,None)
            nodes.extend(((t+d//2,d//2),(t,d//2)))
        else:
            leaves.append([t,t+d//2,t+d])
    need(current is None and len(leaves)==len(r['windows']),'missing or orphan split')
    for expected,paid in zip(leaves,r['windows'],strict=True):
        need(paid['register']['interval_ns']==expected and len(paid['micro'])==2
             and all(0<=m['cfl']<=.2 for m in paid['micro']),'bad paid interval or CFL')
    return leaves
