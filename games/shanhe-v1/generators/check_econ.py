# 頁面和生成資料比對：買賣走到第幾步、用什麼錢、聯盟、人口、金屬值多少、改口的規則、說明文字
import asyncio,json,os,random,sys
from playwright.async_api import async_playwright
HERE_=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE_,HERE_+'/../src']
import econ_rules_candidate as E,tongue_rules_candidate as T
P_=os.environ.get('PAGE','../page/');import dent;DZ,_=dent.load(P_);J=json.load(open(P_+'econ.json'));C=json.load(open(P_+'culture.json'));W=json.load(open(P_+'world.json'));Y=json.load(open(P_+'history.json'))['Y'];n=573
def at(a,y,k=1,d=None):
    r=d
    for x in a:
        if x[0]<=y:r=x[k]
    return r
def rle(a,q,d=-1,w=2):
    r=d
    for i in range(0,len(a),w):
        if a[i]<=q:r=a[i+1]
    return r
def worth(i,c,q):
    k=J['wk'][i]
    if k:v=ord(J['wo'][i][c][q]);return None if v==35 else k[0]*2**((v-36)/k[1])/1e6
    v=rle(J['wo'][i][c],q);return None if v<0 else v/1e6
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg=await b.new_page(viewport=dict(width=390,height=844));er=[];pg.on('pageerror',lambda e:er.append(str(e)[:300]))
        await pg.goto(os.environ.get('URL','http://127.0.0.1:8765/index.html'));await pg.wait_for_function("window.__map&&__map.ek&&__map.ek()&&window.Tongue&&document.querySelector('#load').hidden",timeout=90000)
        a=await pg.evaluate("""()=>{const m=__map,Y=m.years(),o=[];for(let c=0;c<573;c++)for(let q=0;q<Y.length;q++)o.push([m.stgE(c,Y[q]),m.monE(c,Y[q]),m.trdM(c,Y[q]),m.lgeE(c,Y[q]),m.folks(c,Y[q]),['金','銀','銅','錫','鐵','鋁'].map(x=>m.worE(x,c,q))]);return o}""")
        bad=[0]*6;i=0
        for c in range(n):
            for q in range(len(Y)):
                y=Y[q];v=a[i];i+=1;g=2**((ord(J['gr'][c][q])-60)/24)*DZ(c,Y[q])
                bad[0]+=v[0]!=at(J['st'][c],y,1,0);bad[1]+=v[1]!=at(J['mo'][c],y);bad[2]+=v[2]!=at(J['tm'][c],y);bad[3]+=v[3]!=rle(J['lm'][c],y)
                bad[4]+=abs(v[4]-(W['P'][c]['p'] or 60)*C['pi'][C['F'][c]][q]*g)>1
                for k in range(6):
                    w=worth(k,c,q);bad[5]+=(w is None)!=(v[5][k] is None) or w is not None and abs(w-v[5][k])>1e-9*max(1,w)
        print('縣×版本',i,'；第幾步不同',bad[0],'；用什麼錢不同',bad[1],'；結帳金屬不同',bad[2],'；聯盟不同',bad[3],'；人口不同',bad[4],'；金屬價錢不同',bad[5])
        R=random.Random(5);X=[[R.randrange(0,1001),R.randrange(0,1001),R.randrange(0,1001),R.random()<.5,dict(court=R.randrange(0,200),reach=R.randrange(0,1001),trade=R.randrange(0,1001),book=R.random()<.5,school=R.randrange(0,1001))] for _ in range(20000)]
        z=await pg.evaluate("([X,P])=>X.map(([x,s,k,a,u])=>[Tongue.tide(P,x,s,k,a),Tongue.use(P,u),Tongue.root16(x,5)])",[X,T.P])
        print('改口的規則',len(X),'組；不同',sum(v!=[T.tide(x,s,k,a_),T.use(**u),T.root16(x,5)] for v,(x,s,k,a_,u) in zip(z,X)))
        # 每次搬來、改口、融進去，都查得到憑據
        d=0
        for m in C['mv']:
            L=[dict(kind=T.KINDS[e[2]],year=e[1],lang=e[3],old=e[4],cause=C['mc'][e[5]][0],ref=C['mr'][e[6]],share=e[7],since=e[8]) for e in m]
            d+=sum(1 for x in T.audit(L) if x[1]!='沒來過')
        print('改口的紀錄',sum(map(len,C['mv'])),'筆，稽核問題',d,'；買賣的紀錄',sum(map(len,J['st'])),'筆，稽核問題',sum(len(E.audit([dict(year=e[0],old=(l[k-1][1] if k else 0),to=e[1],cause=J['cause'][e[2]][0],ref=J['ref'][e[3]],since=e[4]) for k,e in enumerate(l)])) for l in J['st']))
        t=await pg.evaluate("""()=>{const m=__map,Y=m.years(),box=document.createElement('div');let n=0,bad=[];const ck=(s,w)=>{n++;if(/undefined|NaN|null|Infinity/.test(s))bad.push([w,s.slice(0,140)])};
          m.st.lens='trade';for(let c=0;c<573;c+=2)for(let q=(c*7)%9;q<101;q+=9){m.hist2(q);for(const k of [null,'s','m','l','w','c','g']){m.st.ec=k;ck(JSON.stringify(m.econRows(c,m.snap())),[c,q,k])}ck(JSON.stringify(m.tongueRows(c,m.snap())),[c,q,'v']);if(c%6===0)for(const k of 'sml'){m.traceEcon(c,k,box);ck(box.innerText||box.textContent,[c,q,'t'+k])}if(c%6===0){m.traceTongue(c,box);ck(box.textContent,[c,q,'tv'])}}
          m.st.ec=null;return [n,bad.length,bad.slice(0,4)]}""")
        print('說明文字',t,'頁面錯誤',er);await b.close()
asyncio.run(main())
