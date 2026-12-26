"""照步驟做活的機器人：給測試用，也可以自己跑，把每一種活、每個時代都親手做一次，看走不走得完、幾分。
用法：python3 -m tests.bots [stone iron song clean now] [grow hunt …]。機器人每拍都知道正確答案，分數不代表人玩起來的難度。"""
import copy, math, sys
from src import tile_candidate as T
K,W=T.K9,T.K8;MAP=[]
def goto(X,p,ya=None):
    m=X['me'];a=K.ang(p[0]-m['x'],p[1]-m['y']);return a
def think(X,b,mem):
    """回傳一拍的輸入"""
    h,m=X['h'],X['me'];z=K.step(X);idle=[0,0,h['ya'],0,0]
    if not z: return idle
    mv=lambda p,r,fast=1:(lambda d,a:[a,(100 if fast and d>2500 else 60),a,0,0] if d>r else None)(T.hyp(p[0]-m['x'],p[1]-m['y']),goto(X,p))
    want=z.get('it','');idx=1 if want=='' else h['bag'].index(want)+2 if want in h['bag'] else 0
    if z['v'] in('hit','hand','shoot','catch') and h['it']!=want and z['v']!='catch': return [0,0,h['ya'],0,idx<<7]
    if z['v'] in('hit','hand'):
        if h['load']: return [0,0,h['ya'],0,64 if b%2 else 0]
        p=min(K.left(z),key=lambda p:T.hyp(p[0]-m['x'],p[1]-m['y']));a=goto(X,p);r=mv(p,1300)
        if r and h['a']=='': return r
        k=z['q'][p[2]%len(z['q'])] if z['v']=='hand' else next(k for k in z['ds'] if not(z.get('alt') and p[3]==k));w=K.W[h['it']]
        if h['a']=='': return [0,0,a,0,4|k<<4]
        if h['a']=='u':
            hold=h['n']<w['up']+1
            if not hold and z.get('per'): e=(h['bt']+w['hit']+2)%z['per'];hold=min(e,z['per']-e)>2
            return [0,0,a,0,(4 if hold else 0)|k<<4]
        return [0,0,a,0,0]
    if z['v']=='carry':
        if h['a']: return [0,0,h['ya'],0,0]
        t=z['b'] if h['load'] else z['a'];slow=K.H['load'][z['what']].get('sp');d=T.hyp(t[0]-m['x'],t[1]-m['y']);a=goto(X,t)
        if d>2000: return [a,60 if slow else 100,a,0,0]
        return [0,0,a,0,64 if not h['pb']&64 else 0]
    if z['v']=='visit': p=min([p for p in z['p'] if not p[2]],key=lambda p:T.hyp(p[0]-m['x'],p[1]-m['y']));return mv(p,1800) or idle
    if z['v']=='ask': r=mv(z['p'],3000);return r or idle
    if z['v']=='drive':
        l=[q for q in h['an'] if q['s'] in('','r')]
        if not l: return idle
        gx=sum(q['x'] for q in l)//len(l);gy=sum(q['y'] for q in l)//len(l);far=max(l,key=lambda q:T.hyp(q['x']-gx,q['y']-gy));t0=(far['x'],far['y']) if T.hyp(far['x']-gx,far['y']-gy)>7000 else (gx,gy);c=(gx,gy) if t0!=(gx,gy) else z['b'];dx,dy=t0[0]-c[0],t0[1]-c[1];d=max(1,T.hyp(dx,dy));t=[t0[0]+dx*7000//d,t0[1]+dy*7000//d];return mv(t,900) or [goto(X,z['b']),50,goto(X,z['b']),0,0]
    if z['v']=='catch':
        q=next((q for q in h['an'] if q['k']=='thief'),None)
        if not q: return idle
        d=T.hyp(q['x']-m['x'],q['y']-m['y']);a=goto(X,(q['x'],q['y']));return [a,100,a,0,1|(64 if d<1600 and not h['pb']&64 else 0)]
    if z['v']=='spar':
        f=next((f for f in h['fo'] if f['a']!='f'),None)
        if not f: return idle
        d=T.hyp(f['x']-m['x'],f['y']-m['y']);a=goto(X,(f['x'],f['y']))
        if f['a'] in('u','h'): return [0,0,a,0,8|f['d']<<4]
        if d>1900: return [a,100,a,0,0]
        return [0,0,a,0,(4 if h['a']=='' or h['a']=='u' and h['n']<8 else 0)|(b//40%4)<<4]
    if z['v']=='shoot':
        l=[q for q in h['an'] if q['s']!='f']
        if not l: return idle
        q=min(l,key=lambda q:T.hyp(q['x']-m['x'],q['y']-m['y']));d=T.hyp(q['x']-m['x'],q['y']-m['y']);a=goto(X,(q['x'],q['y']));w=K.W[h['it']];far=26000 if z['it']=='bow' else 9500
        if d>far and h['a']=='' : return [a,45,a,0,0]
        lead=60 if z['it']=='bow' else 0
        if h['a']=='': return [0,0,a,0,4]
        if h['a'] in('u','h'):
            need_pw=w['up']+1 if z['it']=='bow' else max(6,min(12,(d-3000)*12//9500))
            pi=0
            if z['it']=='bow': v=46000;t=d/v;dz=0 if not MAP else MAP[0].height(MAP[1]+q['x'],MAP[2]+q['y'])-MAP[0].height(MAP[1]+m['x'],MAP[2]+m['y']);pi=int(math.degrees(math.atan2(-850+dz+.5*9800*t*t,d))*4096/360)
            return [0,0,a,max(-900,min(900,pi)),4 if h['n']<need_pw else 0]
        return [0,0,a,0,0]
    return idle
def play(g,maxs=420):
    n=0;r,c=T.rc(g.s['on']['at']);MAP[:]=[T.L(g.s),c*g.s['side'],r*g.s['side']]
    while n<maxs and not g.s['on']['end']:
        x=g.s['on'];z=K.step(x)
        if not z: break
        if z['v']=='ask' and T.hyp(z['p'][0]-x['me']['x'],z['p'][1]-x['me']['y'])<=4200: sc=z['q'][z['c']][1];g.send('ans',dict(k=sc.index(max(sc))));continue
        sh=copy.deepcopy(g.s);X=sh['on'];l=[]
        for b in range(20): q=think(X,X['h']['bt'],None);q=[q[0]&4095,q[1],q[2]&4095,q[3],q[4]];K.beat(sh,X,q);l.append([1]+q)
        g.send('run',dict(n=1,i=l));n+=1
    return n
PL=dict(grow='farm1',hunt='tribe',herd='herd',fish='port',make='farm1',heal='farm1',trade='port',guard='port',fight='farm1',build='farm1',teach='farm1',book='port',rite='farm1')
if __name__=='__main__':
    ONLY=[a for a in sys.argv[1:] if a in W.J];sys.argv=[a for a in sys.argv if a not in W.J]
    for era in (sys.argv[1:] or ['song']):
        for k in (ONLY or W.J):
            g=T.Realm(dict(seed='sh1',side=1000000,era=era));p=PL[k]
            if W.can(g.s,k,p): p=next((p for p in W.PLACES if not W.can(g.s,k,p)),None)
            if not p: print(era,k,'-');continue
            g.send('job',dict(op='take',k=k,p=p,h=5));at=T.cid(*T.L(g.s).place[p]['k']);g.send('enter',dict(at=at,job=1));g.send('hand',{});st=[z['t'] for z in g.s['on']['wk']['st']]
            n=play(g);w=g.s['on']['wk'];h=g.s['on']['h'];r=g.send('leave');j=g.s['w']['js'][0];g2=T.Realm.load(g.save());g.send('day');print(era,k,W.title(g.s,k,p),p,st,'秒',n,'步',w['i'],'/',len(w['st']),'分',w['sc'],w['mx'],'→',j['tq'],'hp',h['hp'])
