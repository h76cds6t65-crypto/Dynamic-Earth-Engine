import asyncio,sys,base64,json,time,os
from playwright.async_api import async_playwright
# render.py [第幾份/共幾份] [名稱開頭…]
part,tot=(map(int,sys.argv[1].split('/')) if len(sys.argv)>1 else (0,1));only=sys.argv[2:]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
        pg=await b.new_page();pg.on('pageerror',lambda e:print('E',e));pg.on('console',lambda m:print('C',m.text[:200]) if m.type=='error' and '404' not in m.text else None)
        await pg.goto('http://127.0.0.1:8767/render.html');await pg.wait_for_function("document.title=='ready'",timeout=20000);J=await pg.evaluate('jobs');os.makedirs('png',exist_ok=True)
        if only:J=[k for k in J if any(k.startswith(o) for o in only)]
        meta={};t0=time.time()
        for i,k in enumerate(J):
            if i%tot!=part:continue
            r=await pg.evaluate('k=>run(k)',k);open(f'png/{k}.png','wb').write(base64.b64decode(r['url'].split(',')[1]));meta[k]=[round(r['ax'],5),round(r['ay'],5),round(r['upp'],3)];print(k,end=' ',flush=True)
        old=json.load(open(f'meta{part}.json')) if os.path.exists(f'meta{part}.json') else {};old.update(meta);json.dump(old,open(f'meta{part}.json','w'));print(len(meta),'done',round(time.time()-t0));await b.close()
asyncio.run(main())
