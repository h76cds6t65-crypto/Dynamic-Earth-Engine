"""Bounded trusted host two-owner feedback scheduling; not general iteration/runtime."""
import json
from src import m0_v19 as native, module_ingress_candidate as ingress, owner_contract as contract, coupling as c
from src.m0 import canonical, digest, Rejected
STEP=250_000_000
KINDS=('grain','water')
def require(ok,msg):
    if not ok: raise Rejected(msg)
def plan(opening, strategies):
    require(type(strategies) is dict and set(strategies)==set(KINDS),'missing dependency strategy')
    require(all(type(x) is str and x in ('previous-step','same-step') for x in strategies.values()),'unsupported strategy')
    require('previous-step' in strategies.values(),'unresolved same-step cycle')
    stock=opening['stock']; after={k:dict(stock[k]) for k in KINDS}; rows=[]
    for k in sorted(KINDS,key=lambda k:(strategies[k]!='previous-step',k)):
        other=next(x for x in KINDS if x!=k); owner=native.base.REGISTRY[k]['owner']; current=strategies[k]=='same-step'
        observed=(after if current else stock)[other]['B']; amount=1+(observed//2)%7
        reads=[c.read(k,a,stock[k][a]) for a in ('A','B')]
        if current: reads.append(c.read(other,'B',observed))
        q=c.proposal(k,owner,reads,[c.write(k,a) for a in ('A','B')],c.flow(k,owner,'g',native.FRAME,'A','B',4*amount),[other] if current else [])
        rows.append((contract.MODULES[owner],contract.packet(contract.MODULES[owner],q,start=opening['tick'],end=opening['tick']+STEP,version=opening['version'])))
        after[k]['A']-=amount;after[k]['B']+=amount
    return rows

def prepare(key,opening,strategies):
    rows=plan(opening,strategies);v=opening['version'];start=opening['tick']
    prefix,cmd=ingress.prepare(key,v,start,start+STEP,rows)
    proof=canonical({'policy':'e048-two-owner-delay-v1','opening':digest(opening),'strategies':strategies,'compiled_key':cmd['key']})
    cmd['key']=prefix+ingress._hash(proof)
    return prefix,cmd

class Host(ingress.Host):
    def delayed_step(self,key,opening,strategies,generation):
        # Trusted coordinator, not module-controlled state.
        try: opening=json.loads(canonical(opening));strategies=json.loads(canonical(strategies))
        except (TypeError,ValueError,OverflowError,RecursionError) as exc: raise Rejected('snapshot/strategy encoding') from exc
        require(type(opening) is dict and type(opening.get('version')) is int and type(opening.get('tick')) is int,'opening identity')
        v=opening['version']; w=self._world; live=w.snapshot();require(0<=v<=live['version'],'future opening')
        if v==live['version']: pin=digest(live)
        elif v==0: pin=digest(native.genesis(w.profile))
        else:
            row=w.db.execute('SELECT receipt FROM journal19 WHERE version=?',(v,)).fetchone()
            require(row is not None,'opening receipt missing');pin=json.loads(row[0])['state_hash']
        require(digest(opening)==pin,'opening snapshot mismatch')
        prefix,cmd=prepare(key,opening,strategies)
        return self._commit(prefix,cmd,opening['tick'],generation)
