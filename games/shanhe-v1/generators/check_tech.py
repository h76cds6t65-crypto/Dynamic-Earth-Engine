# 頁面和 tech.json 比對：每一縣每一格的狀態、十七格的年份、計數、說明文字；再稽核每一次學會和忘掉說不說得通
import asyncio,json,os,sys
from playwright.async_api import async_playwright
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import tech_rules_candidate as T,tech_out as TO
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));J,H,DZ,W=map(rd,('tech.json','history.json','disaster.json','haz_world.json'));Y=H['Y'];n=573;NK=len(T.KEYS);EV=[[TO.read(s) for s in E] for E in J['ev']];SP=[[TO.spans(d) for d in E] for E in EV]
def audit():
    bad=[];N=back=ref=0;K=T.KEYS;adj=W['adj']
    has=lambda k,c,y:any(a<=y<=b for a,b in SP[T.KI[k]][c])
    for i,k in enumerate(K):
        V=T.NODES[k];live=V['live']
        for c in range(n):
            p=0;y0=-9999
            for y,s,w,r in EV[i][c]:
                N+=1
                if y<y0:bad.append(('年份倒退',k,c,y))
                if s in(2,3,4) and p<2 and w not in(1,2,3,4,11,12):bad.append(('不知道怎麼會的',k,c,y))
                if s in(2,3,4) and p>5:
                    back+=1
                    if w not in(1,2,3,4):bad.append(('忘了又自己變回來',k,c,y))
                if s in(3,4) and w in(1,2,3) and not all(any(has(p,c,y) for p in q) for q in V['need']):bad.append(('底子不齊',k,c,y))
                if s in(4,6) and not has('write',c,y):bad.append(('沒有文字卻有書',k,c,y))
                if s==5 and not V['life']:bad.append(('沒有舊設備卻還在用',k,c,y))
                if w==5 and r>=0:ref+=1;h=DZ['ev'][r];q=h['h'];cs={(ord(q[j])-35)*90+ord(q[j+1])-35 for j in range(0,len(q),10)};(c not in cs or not 0<=y-h['y']<=40+V['life']) and bad.append(('找不到那場災',k,c,y,r))
                if w==6 and r>=0:ref+=1;(not 0<=r<len(DZ['st']) or y<DZ['st'][r][3]) and bad.append(('找不到那一朝',k,c,y,r))
                p,y0=s,y
            for a,b in SP[i][c]:
                for q in live:
                    if b-a>25 and not all(any(u-20<=y<=v+25 for z in q for u,v in SP[T.KI[z]][c]) for y in range(a,min(b,2100),40)):bad.append(('底子停了還在用',k,c,a,b,q))
    return N,back,ref,bad
async def main():
    N,back,ref,bad=audit();print('學會和忘掉',N,'筆，忘了又會',back,'次，追到天災或朝代',ref,'筆；稽核問題',len(bad),bad[:4])
    h=dict(U=[list(u) for u in H['U']],K=[list(u) for u in H['K']],loss=[]);TO.history(h,J['ev']);w0=[E[0][0] if E else 9999 for E in EV[T.KI['write']]];h['U'][6]=[min(9999,max(a,b+13)) for a,b in zip(h['U'][6],H['U'][2])]      # ledger.py 規定印書至少比寫字晚十三年；同一步學會兩樣的幾縣因此晚幾年
    print('十七格的年份不同',sum(a!=b for t in range(17) for a,b in zip(h['U'][t],H['U'][t])),sum(a!=b for t in range(17) for a,b in zip(h['K'][t],H['K'][t])),'；忘掉的段落不同',int(h['loss']!=H['loss']),'；第一次寫字和帳目不同',sum(a!=b for a,b in zip(w0,H['U'][2])))
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);pg=await b.new_page(viewport=dict(width=390,height=844));er=[];pg.on('pageerror',lambda x:er.append(str(x)[:200]))
        await pg.goto(os.environ.get('URL','http://127.0.0.1:8765/index.html'));await pg.wait_for_function("document.querySelector('#load').hidden&&__map.tn()",timeout=90000);await pg.wait_for_timeout(1500);s=m=0
        for q in range(0,101,4):
            a=await pg.evaluate("(q)=>{const m=__map,y=m.years()[q],o=[];for(let i=0;i<HazTech.KEYS.length;i++)for(let c=0;c<573;c++)o.push(m.tks(i,c,y));return o}",q)
            for i in range(NK):
                on=0
                for c in range(n):
                    v=next((e[1] for e in reversed(EV[i][c]) if e[0]<=Y[q]),0);m+=1;s+=v!=a[i*n+c];on+=v in(3,4,5)
                c_=J['count'][i][q*3];s+=abs(on-c_)>(20 if T.KEYS[i] in T.GIVEN else 5) if c_>=100 or T.KEYS[i] in T.GIVEN else on!=c_      # 計數只留兩位有效數字；農耕、製陶、文字的年份是給定的，比機制的一步早幾年
        print('縣×版本×格',m,'；狀態或計數不同',s)
        a=await pg.evaluate("()=>{const m=__map,o=[];for(let t=0;t<17;t++)for(let c=0;c<573;c+=2)for(let q=0;q<101;q+=3)o.push(m.used(t,c,m.years()[q])?1:0);return o}");i=s=0
        for t in range(17):
            for c in range(0,n,2):
                z=SP[T.KI[T.OLD[t]]][c]
                if t==6:z=[[max(x,H['U'][6][c]),v] for x,v in z]
                for q in range(0,101,3):
                    u=a[i];i+=1
                    if t:s+=u!=int(any(x<=Y[q]<v for x,v in z))
        print('十七格用不用得起來',i,'；不同',s)
        t=await pg.evaluate("""async()=>{const m=__map,st=m.st;let n=0,bad=[];const ck=(t,w)=>{n++;if(!t||/undefined|NaN|null|Infinity|\\[object/.test(t))bad.length<6&&bad.push([w,t&&t.slice(0,160)])},K=HazTech.KEYS,N=K.length,Y=m.years();Object.assign(st,{mode:'year',lens:'tech',tk:'m',role:0,sel:null});
          for(let i=0;i<N;i++)for(let c=0;c<573;c++){let p=0;for(const e of m.tkE(i,c)){ck(m.tkSay(i,e,p,c),[K[i],c,e]);p=e[1]}}
          for(const w of m.tn().W)ck(m.tkEvT(w),w);
          for(let q=1;q<101;q+=9){st.p=q;const S=m.snap();for(const k of[null,3,12,30,47,60])for(let c=q%5;c<573;c+=9){st.nd=k;for(const[a,b]of m.techRows(c,S))ck(a+'：'+b,[k,c,q])}}
          for(const q of[5,20,34,43,51,59,70,80,95]){st.p=q;for(let c=q%31;c<573;c+=71){st.nd=null;m.treeOpen(c);for(const k of K){m.treePick(k,true);ck(document.querySelector('#td').innerText,['樹',k,c,q]);}
            const z=[...document.querySelectorAll('.tn')];if(z.some(b=>b.scrollWidth>b.clientWidth+1))bad.push(['字太長',z.find(b=>b.scrollWidth>b.clientWidth+1).textContent]);document.querySelectorAll('.tsw button')[1].click();for(const b of z)ck(b.getAttribute('aria-label'),['天下',b.textContent,q]);document.querySelectorAll('.tsw button')[0].click();m.treeShut();
            for(const k of[null,q%N]){st.nd=k;m.traceTech(c);ck(document.querySelector('#tr').innerText,['經過',k,c,q])}document.querySelector('#tr').hidden=true}}
          return[n,bad.length,bad]}""");print('說明文字',t)
        r=await pg.evaluate("""async()=>{const W=await(await fetch('haz_world.json')).json(),R=new HazEngine.Run(new HazEngine.World(W),{}).run(),t=R.tc,J=await(await fetch('tech.json')).json(),D=await(await fetch('disaster.json')).json();return[['ev','first','world','count','lost'].filter(k=>JSON.stringify(t[k])!==JSON.stringify(J[k])),['ev','ms','ts','mv','st','lo','mo'].filter(k=>JSON.stringify(R[k])!==JSON.stringify(D[k]))]}""");print('網頁自己跑一次，和存好的不同的欄位',r,'頁面錯誤',er);await b.close()
asyncio.run(main())
