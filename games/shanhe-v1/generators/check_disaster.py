# 頁面和生成資料比對：大災的紀錄、人口補回來多少、擋災的辦法、上色、說明文字
import asyncio,json,os,random,sys,subprocess
from playwright.async_api import async_playwright
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import disaster_rules_candidate as X,dent
P_=os.environ.get('PAGE','../page/');J=json.load(open(P_+'disaster.json'));H=json.load(open(P_+'history.json'));C=json.load(open(P_+'culture.json'));W=json.load(open(P_+'world.json'));Y=H['Y'];n=573;K=[k[0] for k in J['kind']];D=dent.Dent(J);d1=lambda s,i:ord(s[i])-35;d2=lambda s,i:d1(s,i)*90+d1(s,i+1)
TT=dict(water=4,brick=5,write=2,paper=6,ship=8,steam=9,rail=10,electric=11,net=13);LOSS={}
for l in H['loss']:
    for i in range(0,len(l['c']),3):
        for t in l['t']:LOSS.setdefault((t,l['c'][i]),[]).append((l['c'][i+1],l['c'][i+2]))
used=lambda t,c,y:y>=H['U'][t][c] and not any(a<=y<b for a,b in LOSS.get((t,c),()))
def tech(c,y):
    t={k for k,v in TT.items() if used(v,c,y)};s=max([H['U'][11][c]]+[b for a,b in LOSS.get((11,c),()) if b<=y])
    if 'electric' in t and y-s>=X.P['REBUILD']:t.add('frame')
    return t|({'wood'} if 'brick' in t and J['co'][c][0]>=700 else set())|({'earth'} if 'brick' in t and J['co'][c][0]<580 else set())
# 規則：Python 和 JavaScript 兩份逐一比對
def cases(N=20000):
    r=random.Random(9);TK=list(TT);T=[];i=r.randrange;t_=lambda:[k for k in TK+['wood','earth','frame'] if r.random()<.5]
    G=dict(lg=lambda:[i(1,10**i(1,8))],shake=lambda:[i(55,93),i(0,900)],rupture=lambda:[i(55,93)],runup=lambda:[i(70,93),i(0,4000)],surge=lambda:[i(20,180),i(0,1001),i(-250,251)],ash=lambda:[i(4,8),i(0,400)],chill=lambda:[i(5,8),i(0,1001)],dry=lambda:[i(1,4),i(0,1001),i(0,1001)],guard=lambda:[r.choice(list(X.KINDS)),t_()],crush=lambda:[i(0,1201),t_()],drown=lambda:[i(0,1500),i(0,1001),t_(),r.choice(['storm','wave'])],breach=lambda:[i(1,4),i(0,1001),t_()],sick=lambda:[r.random()<.5,i(600,1401),i(0,701),t_()],fade=lambda:[i(0,701),i(0,500)],store=lambda:[t_(),r.random()<.5,r.random()<.5],haul=lambda:[i(0,10**7),i(1,10**7),t_(),i(0,1001),i(0,600)],hunger=lambda:[i(0,1001),i(1,8),i(0,1001),i(0,1001)],outage=lambda:[i(0,1001),t_()],damage=lambda:[i(0,1001),t_()],levee=lambda:[i(1,4),i(1,4),i(0,1001),i(0,1001)],gale=lambda:[i(20,180),t_()],blaze=lambda:[i(500,1201),i(0,1001),t_()],mend=lambda:[i(50,1001),i(0,300),i(0,11)*100],cut=lambda:[r.choice(list(X.KINDS)),i(0,1500)],income=lambda:[i(0,10**9),i(1,10**9),i(0,1001)],purse=lambda:[i(-1500,2501),i(0,1500),5],relief=lambda:[i(-1500,2501),i(0,1001),i(0,900)],anger=lambda:[i(0,1001),i(0,1500)],calm=lambda:[i(50,1001),i(0,700),i(-1500,2501),i(500,2001)],topple=lambda:[i(50,1001),i(0,700),r.random()<.5],ruin=lambda:[i(50,1001),i(0,1000)],heal=lambda:[i(20,1500),i(0,300),i(0,11)*100])
    for _ in range(N):f=r.choice(list(G));a=G[f]();v=getattr(X,f)(*a);T.append([f,a,list(v) if isinstance(v,tuple) else v])
    return T
def audit():
    """每一筆：憑據、原因的先後、人數；同一場在同一縣只有一筆"""
    bad=[];L=[]
    for e in J['ev']:
        k=K[e['k']];h=e['h'];cs=[d2(h,i) for i in range(0,len(h),10)]
        if len(set(cs))!=len(cs):bad.append(('重複',e['y'],k))
        ref={r:e['s'] for r in X.KINDS[k][2]};L.append(dict(kind=k,year=e['y'],ref=ref,**({'from':e['f']} if e['f']>=0 else {})))
    return bad+X.audit(L),len(L)
async def main():
    b_,N=audit();print('大災的紀錄',N,'筆，稽核問題',len(b_),b_[:3])
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);pg=await b.new_page(viewport=dict(width=390,height=844));er=[];pg.on('pageerror',lambda x:er.append(str(x)[:200]))
        await pg.goto(os.environ.get('URL','http://127.0.0.1:8765/index.html'));await pg.wait_for_function("document.querySelector('#load').hidden",timeout=90000);await pg.wait_for_timeout(1500)
        T=cases();z=await pg.evaluate("(T)=>T.filter(([f,a,v])=>JSON.stringify(window.Haz[f](...a))!==JSON.stringify(v)).slice(0,3).concat([T.filter(([f,a,v])=>JSON.stringify(window.Haz[f](...a))!==JSON.stringify(v)).length])",T);print('規則',len(T),'組；不同',z[-1],z[:-1])
        a=await pg.evaluate("()=>{const m=__map,Y=m.years(),o=[];for(let c=0;c<573;c++)for(let q=0;q<101;q++)o.push(m.dentZ(c,Y[q]));return o}");s=sum(a[c*101+q]!=D.at(c,Y[q]) for c in range(n) for q in range(101));print('縣×版本',len(a),'；人口剩幾成不同',s)
        a=await pg.evaluate("()=>{const m=__map,Y=m.years(),o=[];for(let c=0;c<573;c++)for(let q=0;q<101;q++)o.push(m.tradeZ(c,Y[q]));return o}");s=sum(a[c*101+q]!=D.trade(c,Y[q]) for c in range(n) for q in range(101));print('買賣剩幾成不同',s)
        # 疆域＝原本的疆域減掉失去的縣；朝代接得起來
        B_=json.load(open(next(p for p in(HERE_+'/base_own.json',HERE_+'/base_own.json') if os.path.exists(p))))['own'];rl=lambda o,q:next((o[i+1] for i in range(len(o)-2,-1,-2) if o[i]<=q),0);s=0
        for c in range(n):
            L=[l for l in J['lo'] if l[0]==c]
            for q in range(101):
                b0=rl(B_[c],q);s+=rl(H['own'][c],q)!=(0 if any(l[1]<=Y[q]<l[2] and l[3]==b0 for l in L) else b0)
        dy={}
        for d in J['st']:dy.setdefault(d[0],[]).append(d)
        z=sum(a[3]>b[2] or a[1]+1!=b[1] for L in dy.values() for a,b in zip(L,L[1:]));w=sum(d[4]==1 and not(0<=d[5]<len(J['ev']) and 0<=d[3]-J['ev'][d[5]]['y']<=25) for d in J['st']);print('疆域不同',s,'；朝代',len(J['st']),'接不上',z,'；垮在天災以後的找不到那場災',w)
        g=await pg.evaluate("()=>{const m=__map,Y=m.years(),o=[];for(let c=0;c<573;c+=3)for(let q=0;q<101;q+=4){const t=m.techZ(c,Y[q]);o.push([c,q,...['quake','storm','flood','plague','wave','erupt','fire'].flatMap(k=>window.Haz.guard(k,t))])}return o}");s=0
        for c,q,*v in g:
            t=tech(c,Y[q]);s+=v!=[w for k in('quake','storm','flood','plague','wave','erupt','fire') for w in X.guard(k,t)]
        print('擋災的辦法',len(g),'；不同',s)
        # 頁面解開的紀錄
        e=await pg.evaluate("()=>__map.dz().ev.map(e=>[e.y,e.n,e.d,e.H.length,e.H.reduce((s,h)=>s+h.d,0),e.H.reduce((s,h)=>s+h.c,0)])");s=0
        for v,o in zip(e,J['ev']):
            h=o['h'];r=[(d2(h,i),d2(h,i+2)) for i in range(0,len(h),10)];s+=v!=[o['y'],K[o['k']],o['d'],len(r),sum(d if d<4000 else 4000+(d-4000)*10 for _,d in r),sum(c for c,_ in r)]
        print('解開的紀錄',len(e),'；不同',s)
        t=await pg.evaluate("""async()=>{const m=__map,st=m.st;let n=0,bad=[];const ck=(t,w)=>{n++;if(!t||/undefined|NaN|null|Infinity|\\[object/.test(t))bad.length<5&&bad.push([w,t&&t.slice(0,160)])};Object.assign(st,{mode:'year',lens:'alarm',role:0});
          for(let q=2;q<101;q+=6){st.p=q;const S=m.snap();for(const k of 'nwqvsfdptkg'){st.dz=k;for(let c=q%7;c<573;c+=7)for(const [a,b] of m.hazRows(c,S))ck(a+'：'+b,[k,c,q])}}
          for(const d of m.dz().st)ck(m.dyn(d)+m.endD(d),['朝代',d[0],d[1]]);
          for(const e of m.dz().ev){ck(m.zK(e)+m.zWhy(e)+m.zSay(e),[e.i])}
          return[n,bad.length,bad]}""");print('說明文字',t,'頁面錯誤',er);await b.close()
if __name__=='__main__':asyncio.run(main())
