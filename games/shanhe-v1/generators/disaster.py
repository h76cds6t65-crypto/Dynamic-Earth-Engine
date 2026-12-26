# 示範世界七千年的大災：把世界檔交給 disaster_engine_candidate.py 跑，寫 disaster.json，再把國家失去的縣寫回 history.json。
# 讀 haz_world.json（world_prep.py 做的）、hazard.json、history.json。環境變數：CTRL=1 另外跑四個對照（不防災、不連鎖、國家不受影響、沒有天災），寫 disaster_control.json。
# CFG=檔名 用自己的數字；SEED2=種子。
import json,os,sys
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import disaster_engine_candidate as G,disaster_rules_candidate as X,tech_out as TO,tech_rules_candidate as T
P_=os.environ.get('PAGE','../page/');HZ=json.load(open(HERE_+'/hazard.json'));W=G.World(json.load(open(P_+'haz_world.json')))
CFG=json.load(open(os.environ['CFG'])) if os.environ.get('CFG') else {};CFG.setdefault('seed',int(os.environ.get('SEED2',G.SEED)))
def brief(J):S=J['stat'];return dict(era=S['era'],now=S['now'],life=S['life'],why=S['why'],n=S['n'])
CTL=HERE_+'/disaster_control.json'
if os.environ.get('CTRL'):
    CALM={k:0 for k in('quake','erupt','storm','flood','drought','plague','solar')}
    C={k:brief(G.run(W,dict(CFG,**v))) for k,v in dict(noguard=dict(off=['guard']),nochain=dict(off=['chain']),nostate=dict(off=['state']),calm=dict(dial=dict(CFG.get('dial',{}),**CALM),off=['cast'])).items()};json.dump(C,open(CTL,'w'),ensure_ascii=False,sort_keys=True)
J=G.run(W,CFG);TC=J.pop('tc');S=J['stat'];S['ctrl']=json.load(open(CTL)) if os.path.exists(CTL) else {}
w=W.W;KK=G.KK
O=dict(kind=[[k,v[0],v[1],list(v[2]),[KK.index(z) for z in v[3]]] for k,v in X.KINDS.items()],guard=[[k,v[0],v[1],v[2]] for k,v in X.GUARDS.items()],names=G.NAMES,riv=w['riv'],vol=w['vol'],co=[v[:7] for v in w['co']],q8=HZ['q8'],ts8=HZ['ts'],vk=HZ['vk'],vi=HZ['vi'],eq=[v for e in HZ['eq'] for v in e[:3]],
    trk=[[v for i in sorted({round(j*(len(r)//3-1)/8) for j in range(9)}) for v in r[1+i*3:3+i*3]] for r in HZ['trk']],span=HZ['span'],hold=w['hold'],**J)
s=json.dumps(O,ensure_ascii=False,separators=(',',':'));open(P_+'disaster.json','w').write(s)
# 科技：網頁讀的一份、別的程式讀的一份
CMP=HERE_+'/tech_compare.json'
tj=json.dumps(dict(ev=TC['ev'],first=TC['first'],world=TC['world'],count=TC['count'],lost=TC['lost'],dial=TC['dial'],seed=TC['seed'],ore=w['tw']['ore'],cmp=json.load(open(CMP)) if os.path.exists(CMP) else None),ensure_ascii=False,separators=(',',':'));open(P_+'tech.json','w').write(tj)
print('tech.json',len(tj.encode())//1024,'KB','天下的事',[(v[0],T.KEYS[v[1]],['初','失傳','復得'][v[2]],v[3],T.CAUSE[v[4]]) for v in TC['world'] if v[2]],'縣裡忘掉',sum(TC['lost']))
# 失去的縣寫回 history.json：那幾年沒有人管（0）
H=json.load(open(P_+'history.json'));Y=H['Y'];lo={}
for c,a,b,r,_ in J['lo']:lo.setdefault(c,[]).append((a,b,r))
n=0;H['own']=[]
for c in range(W.n):
    v=[0 if any(a<=Y[q]<b and r==W.own[c][q] for a,b,r in lo.get(c,())) else W.own[c][q] for q in range(W.nq)];n+=sum(x!=y for x,y in zip(v,W.own[c]));o=[]
    for q,x in enumerate(v):
        if not q or x!=v[q-1]:o+=[q,x]
    H['own'].append(o)
TO.history(H,TC['ev']);json.dump({a:(TC['first'][T.KI[b]] or [9999,0])[:2] for a,b in(('forge','bronze'),('lamp','ship'),('steam','steam'))},open(HERE_+'/tech_first.json','w'));json.dump(dict(U6=H['U'][6],K6=H['K'][6]),open(HERE_+'/tech_years.json','w'),separators=(',',':'))
open(P_+'history.json','w').write(json.dumps(H,ensure_ascii=False,separators=(',',':')))
print('disaster.json',len(s.encode())//1024,'KB',{k:len(json.dumps(v,ensure_ascii=False))//1024 for k,v in O.items()});print('大災',len(J['ev']),S['n'],'由別的引出',S['kid'],'太小沒記',S['tiny']);print('朝代',S['life'],'原因（積弊、天災、國庫空、還在、被併走）',S['why'],'失去的縣×版本',n)
for e in S['era']:print(e[0],e[1],e[2]/100,{k:v/100 for k,v in zip(KK,e[3:])})
for k in('quake','wave','erupt','storm','flood','drought','plague'):print(k,[(e['y'],e['s'],e['d'],len(e['h'])//10) for e in sorted((e for e in J['ev'] if KK[e['k']]==k),key=lambda e:-e['d'])[:5]])
