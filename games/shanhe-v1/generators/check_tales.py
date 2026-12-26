# 頁面和生成程式逐縣逐版比對：講法、信仰比例、文化、和核心有多像。先在 page/ 開 http.server
import asyncio,os,sys,json
os.environ['DRY']='1';URL=os.environ.get('URL','http://127.0.0.1:8765/index.html')
from playwright.async_api import async_playwright
import lore as L
from lore import *
L.run();J_=json.load(open(P_+'lore.json'))
QS=[0,6,14,20,26,33,40,43,51,60,72,80,90,100]
def core(k,q):
    r=None
    for a,z in J_['core'][k]:
        if a<=q:r=z
    return r
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);pg=await b.new_page(viewport=dict(width=390,height=844));er=[];pg.on('pageerror',lambda e:er.append(str(e)[:300]))
        await pg.goto(URL);await pg.wait_for_function("window.__map?.lo?.()&&document.querySelector('#load').hidden",timeout=90000)
        a=await pg.evaluate("(Q)=>{const m=__map,F=m.lo().fact.length;return Q.map(q=>[...Array(573)].map((_,c)=>[Array.from({length:F},(_,e)=>m.told(c,e,q)?.v||null),m.faiths(c,q),m.culOf(c,q)]))}",QS)
        t=await pg.evaluate("(Q)=>{const m=__map;let n=0,bad=[];for(const q of Q)for(let c=0;c<573;c++)for(let e=0;e<m.lo().fact.length;e++){const r=m.told(c,e,q);if(!r)continue;n++;const s=m.telling(c,e,q).map(x=>x[0]).join('')+m.rootsT(c,e,q).map(x=>x.t+(x.w||'')+(x.s||'')).join('');if(/undefined|null|NaN|\\{/.test(s))bad.push([c,e,q,s.slice(0,200)])}return [n,bad.length,bad.slice(0,3)]}",QS)
        k=await pg.evaluate("(Z)=>{const m=__map;return Z.map(([a,b,q])=>m.kin(m.bond(m.trait(a,q),m.trait(b,q))))}",Z:=[[h01('p',i)*573//1000,h01('r',i)*573//1000,QS[i%len(QS)]] for i in range(1200)])
        g=await pg.evaluate("(Q)=>{const m=__map;return Q.map(q=>[...Array(573)].map((_,c)=>[m.cs(c,q),m.cnl(c,q),m.local(c,q),m.raw(c,q)]))}",QS)
        S_=[[h01('nm',i,j)*(1 if h01('nz',i,j)>300 else 0) for j in range(1+h01('nl',i)%9)] for i in range(2000)]
        w=await pg.evaluate("(S)=>S.map(s=>[__map.bornNamed(s),__map.livingNamed(s)])",S_)
        u=await pg.evaluate("""()=>{const m=__map,L=m.lo();let n=0,bad=[];const t=(s,k)=>{n++;if(/undefined|null|NaN|\\{/.test(s))bad.push([k,s.slice(0,160)])};
          L.pn.forEach((A,c)=>A.forEach(a=>{t(m.whyP(c,a),'why');m.traceTale;m.trace(c,-5);t(document.querySelector('#tr').innerText,'trace')}));document.querySelector('#tr').hidden=true;L.fact.forEach((f,e)=>t(JSON.stringify(m.leftOf(e).key)+'','left'));
          let w=0,k=0;for(const y of [-900,200,1082,1800,2026,2300])for(let c=0;c<573;c++)for(const r of [1,2,3,4]){const p=People.person(c,r,y,{look:3,sty:0,fam:m.cu().F[c]>0});k++;t(p.name+(p.why||''),'name');if(p.why)w++}return [n,bad.length,bad.slice(0,4),k,w]}""")
        await b.close();return a,t,k,Z,er,g,S_,w,u
a,t,k,Z,er,g,S_,w,u=asyncio.run(main());bad=[0,0,0,0];n_=[0,0,0,0]
for i,q in enumerate(QS):
    for c in range(n):
        for e in range(NE):n_[0]+=1;bad[0]+=(a[i][c][0][e] or None)!=(list(L.SNAPT[q][c][e]) if L.SNAPT[q][c][e] else None)
        n_[1]+=1;bad[1]+=sorted((b,v) for v,b in a[i][c][1])!=[(b,v) for b,v in enumerate(L.SNAPB[q][c]) if v];n_[2]+=1;bad[2]+=a[i][c][2]!=L.SNAPC[q][c]
ims={q:L.imgs(q) for q in QS}
for (x,y,q),v in zip(Z,k):
    R_=lambda c:dict(faith=[w*10 for w in L.SNAPB[q][c]],tale=[list(w) if w else None for w in L.SNAPT[q][c]],lang=(LG[c][q],L.FQ[c][q]),pic=ims[q][c],script=SF[c][q])
    n_[3]+=1;bad[3]+=LR.kin(LR.bond(R_(x),R_(y)))!=v
for nm,x,y in zip(('講法','信仰比例','文化','有多像'),n_,bad):print(nm,x,'筆，不同',y)
print('講法和來歷的文字',t[0],'段，有缺字',t[1],t[2],'頁面錯誤',er)
z=[0]*6;import json;MK_=json.load(open(os.environ.get('PAGE','../page/')+'marks.json'))
for i,q in enumerate(QS):
    for c in range(n):
        nm=None;lo_=None
        for x in L.PNL[c]:
            if x[0]<=q:nm=x[2]
        rn=nm is not None
        if rn:nm=nm[:-1] if g[i][c][3] else nm      # 還沒有文字的時候只叫前半
        else:nm=[e for e in MK_['pm'][c] if e[0]<=q][-1][2]
        for x in L.PLL[c]:
            if x[0]<=q:lo_=x[1]
        z[0]+=1;z[1]+=g[i][c][0]!=nm;want=lo_ if rn and hst(c,q)<0 else None;z[2]+=1;z[3]+=g[i][c][1]!=want or want is not None and g[i][c][2]!=want
print('地名',z[0],'筆，不同',z[1],'；當地口語的地名不同',z[3],'；最後一年和規則狀態不同',sum(g[-1][c][0]!=L.PN[c]['name'] for c in range(n) if not g[-1][c][3] and L.PNL[c]))
print('人名比例',len(w),'筆，不同',sum([LR.born_named(s),LR.living_named(s)]!=v for s,v in zip(S_,w)),'；地名、來歷、人名文字',u)
