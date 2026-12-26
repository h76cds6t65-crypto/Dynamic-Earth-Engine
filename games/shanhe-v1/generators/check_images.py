# 頁面 (JS) 和 imagery.py (Python) 的圖像、工具、文明逐縣逐版比對
import asyncio,os,sys,contextlib,io
sys.path.insert(0,'.');os.environ['DRY']='1'
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        pg=await b.new_page();await pg.goto('http://127.0.0.1:8765/index.html');await pg.wait_for_function("window.__map&&__map.im&&__map.im()&&document.querySelector('#load').hidden",timeout=90000)
        r=await pg.evaluate("""(()=>{const m=__map,H=m.hist(),o=[];H.Y.forEach((y,q)=>{for(let c=0;c<573;c++){o.push([c,q,m.pst(c,y),m.civ(c,q),[0,1,2,3,4,5].map(k=>{const p=m.imgv(c,k,q);return p?[p.v,p.s]:0})])}});return o})()""")
        e=await pg.evaluate("""(()=>{const m=__map;let n=0,b=[];for(let c=0;c<573;c++)for(let k=0;k<6;k++)for(const r of m.roots(c,k,100)){n++;const s=r.t+(r.w||'')+r.s;if(/undefined|null|NaN/.test(s)||(r.p!==undefined&&!r.w))b.push(s)}return [n,b.length,b.slice(0,5)]})()""")
        await b.close();return r,e
r,e=asyncio.run(main());print('原因文字',e)
with contextlib.redirect_stdout(io.StringIO()):import imagery as X
b=[0,0,0]
for c,q,s,v,L in r:
    b[0]+=s!=X.ST[c][q];b[1]+=v!=X.CIV(c,q)
    for m in range(6):
        w=X.SNAPV[q][c][m];b[2]+=(L[m]!=0)!=(w is not None) or bool(w) and (L[m][0]!=list(w) or L[m][1]!=list(X.SNAPS[q][c][m]))
print('比對',len(r),'縣×版本；工具不同',b[0],'文明不同',b[1],'圖不同',b[2])
