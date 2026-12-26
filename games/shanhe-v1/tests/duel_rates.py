"""近身對打的統計：機器人帶隊上戰場，擋得準的機率不同，看能打倒幾個。數字用來調整，不是驗收。
用法：python3 -m tests.duel_rates [每種幾場]"""
import copy, random, sys
from src import tile_candidate as T
K=T.K9
def ready(g,k):
    for _ in range(12):
        q=next((c for c in g.s['cue'] if c['k']==k),None)
        if q and q['d0']<=g.s['day']<=q['d1']: return q
        g.send('day')
def bot(g,secs,skill=.8,item=2,seed=1):
    R=random.Random(seed);x=lambda:g.s['on'];st=dict(hold=0,sw=0)
    for sec in range(secs):
        h,m=x()['h'],x()['me']
        if h['dn'] or x()['end']: break
        # 用影子預測
        sh=copy.deepcopy(g.s);X=sh['on'];l=[]
        for b in range(20):
            h,m=X['h'],X['me'];f=min((f for f in h['fo'] if f['a']!='f'),key=lambda f:T.hyp(f['x']-m['x'],f['y']-m['y']),default=None);bits=0;M=0;A=h['ya'];ya=h['ya']
            if f:
                dx,dy=f['x']-m['x'],f['y']-m['y'];d=T.hyp(dx,dy);ya=K.ang(dx,dy);A=ya;rg=K.W[h['it']]['r']
                if f['a'] in('u','h') and d<f['rg']+500:
                    if R.random()<skill or st.get('g'): bits|=K.GRD|(f['d']<<4);st['g']=1
                else:
                    st['g']=0
                    if d>rg-300: M=100
                    if d<rg+200:
                        if h['a']=='': st['k']=R.randrange(4)
                        if h['a']=='' or h['a']=='u' and h['n']<K.W[h['it']]['up']: bits|=K.ATK
                        bits|=st.get('k',0)<<4
            else:
                e=[q for q in X['gr'] if q['sd']==1 and T.up(q)]
                if e: q=min(e,key=lambda q:T.hyp(q['x']-m['x'],q['y']-m['y']));A=ya=K.ang(q['x']-m['x'],q['y']-m['y']);M=100;bits|=K.DASH if T.hyp(q['x']-m['x'],q['y']-m['y'])>30000 else 0
            q=[A&4095,M,ya,0,bits];K.beat(sh,X,q);l.append([1]+q)
        g.send('run',dict(n=1,i=l))
        assert g.s['on']['me']['x']==X['me']['x'] or g.s['on']['end'],(g.s['on']['me'],X['me'])
    return x()
if __name__=='__main__':
    N=int(sys.argv[1]) if len(sys.argv)>1 else 8
    for item,name in ((2,'刀和盾'),(1,'長矛')):
        for sk in (0,.6,.95):
            km=[];dn=0
            for i in range(N):
                g=T.Realm(dict(seed=f'hb{i}',side=1000000));q=ready(g,'battle');g.send('enter',{'at':q['at'],'cue':q['i'],'as':'lead'});g.send('hand',{});g.send('run',dict(n=50));h=g.s['on']['h'];g.send('run',dict(n=1,i=[[20,0,0,h['ya'],0,(item+1)<<7]]));h=bot(g,160,sk,item,i)['h'];km.append(h['km']);dn+=h['dn']
            print(f'{name}，擋對的機會 {int(sk*100)}%：{N} 場，平均打倒 {sum(km)/N:.1f} 個（{min(km)} 到 {max(km)}），倒下 {dn} 場',flush=True)
