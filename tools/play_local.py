"""Keyboard-only trusted local sandbox; no network listener or auth.
Run: python -m tools.play_local WORLD.db [--profile civil|natural]
Each action is previewed before confirmation. All host commands are explicit.
"""
import argparse, json, sys
from collections import OrderedDict
from src.local_play import LocalHost, deny
from src.m0 import Rejected
from src.m0_v19 import World
from src.player_intents import LIMIT
MAX_LINE=8192
HELP='''Trusted local sandbox / not a validated Earth simulation.
look | map | scope personal|village|overview | mode person|observer
preview KEY OP {JSON args} | confirm KEY | receipt KEY
Host only: host select alice|bob|observer | host grant | host revoke
host confirm KEY (for delegate only) | host advance ABSOLUTE_NS | host checkpoint
quit | help
Example: host select alice; host grant; then on separate lines:
preview p build {"project_id":"p","plot":"r3c2","kind":"farm"}
confirm p
host advance 250000000
look
Delegation example (absolute due ticks; all five budget fields required):
preview d delegate {"plan_id":"d","expires":750000000,"budget":{"material_g":2,"grain_offer_g":0,"tokens":0,"cargo_g":0,"work_slots":2},"actions":[{"due":500000000,"op":"build","args":{"project_id":"q","plot":"r3c4","kind":"farm"}}]}
host confirm d
No real-time advancement. Reopening requires explicit host selection/grant.
'''
def _strict_json(s):
    def obj(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate field')
            d[k]=v
        return d
    return json.loads(s,object_pairs_hook=obj,parse_constant=lambda x: (_ for _ in ()).throw(ValueError('constant')))
class Console:
    def __init__(self,host):self.host=host;self.tickets=OrderedDict()
    def command(self,line):
        h=self.host
        if not line.strip():return None
        if len(line)>MAX_LINE:return deny()
        try:
            p=line.strip().split(maxsplit=3);op=p[0]
            if p==['help']:return HELP
            if p==['look']:return h.look()
            if p==['map']:return h.look()['map']
            if len(p)==2 and op=='scope':return h.scope(p[1])
            if len(p)==2 and op=='mode':self.tickets.clear();return h.mode(p[1])
            if op=='preview' and len(p)==4:
                self.tickets.pop(p[1],None)
                a=_strict_json(p[3]);r,t=h.preview(p[1],p[2],a)
                if t is not None:
                    self.tickets[p[1]]=(p[2],t)
                    if len(self.tickets)>LIMIT:self.tickets.popitem(last=False)
                    return dict(r,key=p[1],op=p[2],args=a,confirmation='host confirm' if p[2]=='delegate' else 'confirm')
                return r
            if len(p)==2 and op=='confirm':
                q=self.tickets.get(p[1]);return h.confirm(q[1]) if q and q[0]!='delegate' else deny()
            if len(p)==2 and op=='receipt':return h.receipt(p[1]) or deny()
            if op=='host':
                if len(p)==3 and p[1]=='select':self.tickets.clear();return h.select(p[2])
                if p==['host','grant']:self.tickets.clear();return h.grant()
                if p==['host','revoke']:h.revoke_grant();self.tickets.clear();return {'status':'REVOKED'}
                if len(p)==3 and p[1]=='confirm':
                    q=self.tickets.get(p[2]);return h.confirm(q[1]) if q and q[0]=='delegate' else deny()
                if len(p)==3 and p[1]=='advance':return h.advance(int(p[2]))
                if p==['host','checkpoint']:h.world.checkpoint();return {'status':'SAVED'}
            return deny()
        except (Rejected,ValueError,RecursionError):return deny()

def run(world,source,out):
    c=Console(LocalHost(world));print('LOCAL TRUSTED HOST | help | quit',file=out)
    while True:
        line=source.readline(MAX_LINE+1)
        if not line or line.strip()=='quit':break
        if len(line)>MAX_LINE:print('{"status":"UNAVAILABLE"}',file=out);break
        r=c.command(line)
        if r is not None:print(r if type(r) is str else json.dumps(r,ensure_ascii=True,sort_keys=True),file=out,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('world');p.add_argument('--profile',choices=('civil','natural'),default='civil');a=p.parse_args()
    w=World(a.world,profile=a.profile)
    try:run(w,sys.stdin,sys.stdout)
    finally:w.close()
if __name__=='__main__':main()
