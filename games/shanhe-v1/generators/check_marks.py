# 頁面 (app.js) 和 marks.py 比對：每縣每版的名字、記號、部落，加上全部說明文字有沒有缺字
import asyncio,json,os,sys
from playwright.async_api import async_playwright
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));K,W,L,H=map(rd,('marks.json','world.json','lore.json','history.json'));P=W['P'];n=len(P);NQ=len(H['Y']);ck=[c[0] for c in K['cause']]
JS='''()=>{const m=__map,o=[];for(let q=0;q<101;q++)for(let c=0;c<573;c++){const t=m.tbi(c,q);o.push([m.cs(c,q),m.raw(c,q)?1:0,m.picsOf(c,q).join(''),t,t<0?'':m.tbP(t,q).join(''),m.old(c,q)])}return o}'''
TX=r'''()=>{const m=__map,K=m.mk(),L=m.lo();let n=0,bad=[];const t=(s,k)=>{n++;if(!s||/undefined|null|NaN|\{/.test(s))bad.push([k,String(s).slice(0,120)])};
K.pm.forEach((A,c)=>{A.forEach(e=>t(m.whyM(c,e,e[0]),'why'))});K.tb.forEach((b,i)=>{t(m.tbN(i),'n');t(m.tbW(i,b.q),'w');if(b.end)t(m.endT(i),'end')});
for(const q of [0,10,20,30,43,60,80,100])for(let c=0;c<573;c+=3){t(m.sayPl(c,q),'say '+c+' '+q)}
for(const p of [0,16,43,80])for(let c=0;c<573;c+=7){m.hist2(p);m.traceMark(c);t(document.querySelector('#tr').innerText,'trace')}
document.querySelector('#tr').hidden=true;
let s=0,k=0;for(const y of [-900,200,1082,2026])for(let c=0;c<573;c++){const p=People.person(c,2,y,{look:3,sty:0,fam:m.cu().F[c]>0});k++;t(p.name,'name');if(p.sur){s++;t(p.sur,'sur')}}
return [n,bad.length,bad.slice(0,5),k,s]}'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader']);pg=await b.new_page();er=[]
        pg.on('pageerror',lambda e:er.append(str(e)[:200]));await pg.goto(os.environ.get('URL','http://127.0.0.1:8765/index.html'));await pg.wait_for_function("window.__map&&__map.mk&&__map.mk()&&document.querySelector('#load').hidden",timeout=90000)
        r=await pg.evaluate(JS);t=await pg.evaluate(TX);await b.close();return r,t,er
r,t,er=asyncio.run(main());z=[0]*5;i=0
for q in range(NQ):
    for c in range(n):
        name,raw,pic,tb,tp,old=r[i];i+=1;A=[e for e in K['pm'][c] if e[0]<=q];N=[a for a in L['pn'][c] if a[0]<=q];rw=not any(ck[e[4]] in('sign','record','town') for e in A)
        want=(N[-1][2][:-1] if rw else N[-1][2]) if N else A[-1][2];z[0]+=name!=want;z[1]+=raw!=rw
        if not N:z[2]+=pic!=A[-1][3]
        m=K['mb'][c];v=[m[j+1] for j in range(0,len(m),2) if m[j]<=q];w=v[-1] if v else -1;o=[x for x in v if x>=0];z[3]+=tb!=w or old!=(o[-1] if o else -1)
        if w>=0:z[4]+=tp!=[x for x in K['tb'][w]['log'] if x[0]<=q][-1][2]
print('縣×版本',i,'；名字不同',z[0],'；有沒有文字不同',z[1],'；記號不同',z[2],'；部落不同',z[3],'；徽記不同',z[4]);print('說明文字',t,'頁面錯誤',er)
