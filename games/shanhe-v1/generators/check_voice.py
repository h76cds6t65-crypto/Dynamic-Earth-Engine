# 頁面 (app.js) 和 verse.json、turn.json 比對：每縣每版用哪套字、詩裡每個詞怎麼念、聽懂讀懂幾成、說明文字有沒有缺字
import asyncio,json,os,sys
from playwright.async_api import async_playwright
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import turn_rules_candidate as TR,verse as VX
from words import *
T=json.load(open(P_+'turn.json'));VJ=json.load(open(P_+'verse.json'));QS=list(range(0,NQ,6))+[80]
JS1='()=>{const m=__map,Y=m.years(),o=[];for(let q=0;q<Y.length;q++)for(let c=0;c<573;c++){const r=m.scr(c,Y[q]);o.push([r.s,r.u,r.a,m.used(2,c,Y[q])?1:0])}return o}'
JS2='(Q)=>{const m=__map,V=m.vs(),o=[];V.poem.forEach((p,i)=>{for(const q of Q)if(q>=p.q)for(let c=0;c<573;c++){const r=m.vrow(i,c,q);if(!V.at[i][c].length)continue;o.push([i,c,q,r?[r.ear,r.eye,r.sense,r.sound,r.craft,r.rh]:null,p.w.map((_,j)=>m.bare(m.vsay(i,j,c,q)))])}});return o}'
TX=r'''()=>{const m=__map,T=m.tu(),V=m.vs();let n=0,bad=[];const t=(s,k)=>{n++;if(!s||/undefined|null|NaN|\{|object/.test(s))bad.push([k,String(s).slice(0,140)])};
T.log.forEach((G,c)=>G.forEach(e=>{t(m.whyTurn(c,e),'why '+c+' '+e[0]);t(m.headT(e),'head '+c)}));
const st=m.st,box=document.querySelector('#tr');st.lens='word';st.mode='year';
for(const q of [20,30,40,52,64,80,95])for(let c=q%5;c<573;c+=5){m.hist2(q);st.sel={k:'p',id:c+1};for(const i of [-8,-9,-20-(c%9)]){st.img=i;m.cardNow();t(document.querySelector('#card dl').innerText,'card '+i+' '+c+' '+q);if(i!==-9){m.trace(c,i);t(box.innerText,'trace '+i+' '+c+' '+q)}}}
box.hidden=true;st.sel=null;st.img=null;return [n,bad.length,bad.slice(0,6)]}'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader']);pg=await b.new_page();er=[]
        pg.on('pageerror',lambda e:er.append(str(e)[:300]));await pg.goto(os.environ.get('URL','http://127.0.0.1:8765/index.html'));await pg.wait_for_function("window.__map&&__map.vs&&__map.vs()&&document.querySelector('#load').hidden",timeout=90000)
        r=await pg.evaluate(JS1),await pg.evaluate(JS2,QS),await pg.evaluate(TX),er;await b.close();return r
a,v,t,er=asyncio.run(main())
i=x=y=0
for q in range(NQ):
    for c in range(n):
        s,u,k=VX.XS.row(c,Y[q]);g=a[i];i+=1;x+=[s,u,k]!=g[:3];y+=int(VX.used(2,c,Y[q]))!=g[3]
print('縣×版本',i,'；用哪套字不同',x,'；有沒有文字不同',y)
home=[(p['c'],p['q']) for p in VJ['poem']];d=e=w=0;ex=[];cm='˥˦˧˨˩'
for k,c,q,sc,say in v:
    p=VX.X.POEM[k];r=VJ['row'][VX.rle(VJ['at'][k][c],q)] if VJ['at'][k][c][0]<=q else ''
    d+=(sc is None)!=(r=='') or bool(r) and sc!=[(ord(z)-40)*2 for z in r[-6:]]
    if VX.FM[c][q]!=p['f']:continue      # 這時候說的不是這個語系的話
    W=[]
    for l in p['lines']:
        for a_,_ in l:
            if p['f']==0:
                h=VX.hst(c,q);W.append(VX.hsay(a_,h)[0].rstrip(cm) if h>=0 else '')
            else:
                if a_ in VX.X.SOUND:z=rootw(c,q,a_+'~'+p['id'],(VX.X.SOUND[a_],*home[k]))
                elif a_ in VX.CON:
                    m=VX.CON.index(a_);bs=VX.basic(c,q);z=(bs[m] if VX.lexed(c,q,m)[0]==VX.lexed(*home[k],m)[0] else rootw(c,q,a_+'~'+p['id'],(VX.basic(*home[k])[m],*home[k]))) if bs else ''
                else:z=rootw(c,q,a_)
                W.append(z or '')
    w+=len(W);
    for g,h in zip(say,W):
        if g!=h and h:e+=1;ex.append((k,c,q,g,h))
print('詩×縣×版本',len(v),'；總分不同',d,'；詞的念法',w,'；不同',e,ex[:5])
bad=0;ck=[z[0] for z in T['cause']]
for c,l in enumerate(T['log']):
    bad+=len(TR.audit([dict(year=z[0],kind=T['kind'][z[1]],old=None if z[2]<0 else z[2],to=z[3],cause=ck[z[4]],ref=T['ref'][z[5]],since=z[6]) for z in l]))
    cur=[z[3] for z in l if T['kind'][z[1]] in('begin','done')]
    if not cur:bad+=T['sw'][c][0][0]<9999;continue          # 一直沒有文字的縣
    bad+=[z[1] for z in T['sw'][c] if True and z[1]!=-1][-1]!=cur[-1]
print('換文字的紀錄',sum(map(len,T['log'])),'筆，稽核問題',bad);print('說明文字',t,'頁面錯誤',er)
