# 頁面 (app.js、ledger.js) 和 ledger.json 比對：每縣每版記到第幾步、數字怎麼拼、說明文字有沒有缺字、每種帳都畫得出來
import asyncio,json,os,sys
from playwright.async_api import async_playwright
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import ledger_rules_candidate as LD
P_=os.environ.get('PAGE','../page/');rd=lambda f:json.load(open(P_+f));L,W,H=map(rd,('ledger.json','world.json','history.json'));n=len(W['P']);Y=H['Y'];NQ=len(Y);ck=[c[0] for c in L['cause']]
JS='''()=>{const m=__map,o=[];for(let q=0;q<101;q++)for(let c=0;c<573;c++)o.push([m.stg(c,q),Math.round(m.tv(c,q)*100)]);return o}'''
NJ='''()=>{const L=__map.ld(),S=[...Object.values(L.sys),L.zero],o=[];for(const s of S)for(let n=0;n<8000;n++)o.push(Ledger.numeral(n,s).map(x=>x.join('*')).join(' '));return o}'''
TX=r'''()=>{const m=__map,L=m.ld();let n=0,bad=[];const t=(s,k)=>{n++;if(!s||/undefined|null|NaN|\{/.test(s))bad.push([k,String(s).slice(0,120)])};
L.log.forEach((G,c)=>G.forEach(e=>t(m.whyL(c,e),'why '+c)));
for(let q=0;q<101;q+=3)for(let c=0;c<573;c++)if(m.stg(c,q)<4)t(m.needL(c,q),'need '+c+' '+q);
const st=m.st;st.lens='word';st.img=-7;for(const q of [0,16,30,43,60,80,100])for(let c=0;c<573;c+=5){m.hist2(q);m.traceLedger(c);t(document.querySelector('#tr').innerText,'trace')}
document.querySelector('#tr').hidden=true;
const z=document.createElement('canvas');z.width=z.height=150;const x=z.getContext('2d',{willReadFrequently:true});let k=0,empty=0,out=0;
for(const [w,h] of [[150,150],[260,96],[74,74]])for(let q=0;q<101;q+=4)for(let c=0;c<573;c+=3){const g=m.stg(c,q);if(!g)continue;z.width=w;z.height=h;m.tablet(x,w,h,c,q);const d=x.getImageData(0,0,w,h).data;let a=0,e=0;for(let i=0;i<d.length;i+=4)if(d[i+3]>20&&d[i]<120)a++;for(let i=0;i<w;i++)if(d[i*4+3]>20||d[((h-1)*w+i)*4+3]>20)e++;k++;if(a<12)empty++;if(e)out++}
return [n,bad.length,bad.slice(0,5),'帳',k,'空的',empty,'碰到邊',out]}'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader']);pg=await b.new_page();er=[]
        pg.on('pageerror',lambda e:er.append(str(e)[:200]));await pg.goto(os.environ.get('URL','http://127.0.0.1:8765/index.html'));await pg.wait_for_function("window.__map&&__map.ld&&__map.ld()&&document.querySelector('#load').hidden",timeout=90000)
        r=await pg.evaluate(JS);u=await pg.evaluate(NJ);t=await pg.evaluate(TX);await b.close();return r,u,t,er
r,u,t,er=asyncio.run(main())
LOSS={}
for l in H['loss']:
    if 2 in l['t']:
        for i in range(0,len(l['c']),3):LOSS.setdefault(l['c'][i],[]).append((l['c'][i+1],l['c'][i+2]))
i=a=b=0
for q in range(NQ):
    for c in range(n):
        g,v=r[i];i+=1;s=0
        for e in L['log'][c]:
            if e[0]<=q:s=e[3]
        if s==4 and any(x<=Y[q]<y for x,y in LOSS.get(c,[])):s=3
        a+=g!=s;b+=v!=round(2**((ord(L['t'][c][q])-35)/3)*100)
S=[*L['sys'].values(),L['zero']];w=sum(u[k*8000+m]!=' '.join(f'{g}*{x}' for g,x in LD.numeral(m,s)) for k,s in enumerate(S) for m in range(8000))
aud=sum(len(LD.audit([dict(year=e[1],old=e[2],to=e[3],cause=ck[e[4]],ref=L['ref'][e[5]],since=e[6]) for e in G])) for G in L['log'])
last=sum(G[-1][1]!=H['U'][2][c] or G[-1][3]!=4 for c,G in enumerate(L['log']))
print('縣×版本',i,'；步數不同',a,'；往來不同',b,'；數字',len(u),'不同',w,'；稽核問題',aud,'；寫字年份和 history 不同',last);print('說明文字',t,'頁面錯誤',er)
