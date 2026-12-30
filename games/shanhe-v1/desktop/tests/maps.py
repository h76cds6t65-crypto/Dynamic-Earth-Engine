"""Use an isolated browser profile to exercise every map and clan role."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import sys,json
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def serve(folder):
    httpd=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=folder))
    Thread(target=httpd.serve_forever,daemon=True).start()
    return 'http://127.0.0.1:%s/'%httpd.server_port

if __name__=='__main__':
    folder=Path(sys.argv[1])
    base=serve(folder)
    routes=json.loads((folder/'regions.json').read_bytes())
    expected=dict(asia=573,sea=573,steppe=573,iran=620,west=210,naf=416,meso=78,ee=383)
    assert routes.keys()==expected.keys()
    report={}
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--disable-3d-apis','--disable-gpu'],**({'executable_path':sys.argv[2]} if len(sys.argv)>2 else {}))
        context=b.new_context(viewport={'width':1440,'height':900})
        context.route('**/*',lambda r:r.continue_() if r.request.url.startswith((base,'blob:','data:')) else r.abort())
        for key,path in routes.items():
            row=report[key]={'errors':[],'families':[]}
            g=context.new_page()
            g.on('pageerror',lambda e:row['errors'].append(str(e)[:180]) if len(row['errors'])<5 else None)
            g.on('response',lambda r:row['errors'].append(str(r.status)+' '+r.url) if r.status>=400 and r.url.startswith(base) and len(row['errors'])<5 else None)
            try:
                g.goto(base+path,wait_until='domcontentloaded',timeout=50000)
                g.wait_for_function('window.Live?.J && window.__map?.st && window.Clan',timeout=50000)
                g.wait_for_timeout(700)
                g.keyboard.press('Escape')
                row['counties']=g.evaluate('Live.J.n')
                if row['counties']!=expected[key]:row['errors'].append('wrong map')
                if g.evaluate("localStorage.getItem('shanhe-test')") is not None:row['errors'].append('cross-read')
                g.evaluate("localStorage.setItem('shanhe-test','1')")
                g.wait_for_function("Array.from(document.querySelectorAll('body > div')).some(e=>e.shadowRoot?.querySelector('button:enabled'))")
                g.keyboard.press('Alt+k')
                g.wait_for_function('Clan.S.H && Clan.S.H.V.length>0',timeout=50000)
                for r in [1,2,3,4]:
                    g.evaluate('r=>Clan.open({c:Math.min(127,Live.J.n-1),r})',r)
                    g.wait_for_timeout(300)
                    z=g.evaluate("""() => {const V=Clan.S.H.V,c=Clan.S.cv;
                      return [V.length, new Set(V.map(n=>n.id)).size, c.width,c.height, c.getContext('2d').getImageData(10,10,1,1).data[3]]}""")
                    row['families'].append(z[0])
                    if z[0]!=z[1] or min(z[0],*z[2:])<=0:row['errors'].append(str(z))
                    if key=='asia' and r==1 and len(sys.argv)>3:
                        g.wait_for_timeout(900)
                        g.screenshot(path=sys.argv[3]+'/family.png')
                g.wait_for_timeout(400)
                receipt=g.evaluate("""() => {
                  if(Live.book.r.length)return 'cross-read';
                  const data={id:'receipt-map-probe',k:'life',c:12,y0:1500,y1:1501,who:'甲',sx:'f',rev:1,end:1,tx:'河谷'};
                  const send=()=>Live.hear({op:'receipt',x:data}).status;
                  return [send(),send(),Live.book.r.length];
                }""")
                row['receipt']=receipt
                if receipt!=['saved','duplicate',1]:row['errors'].append('receipt test failed')
            except Exception as e:
                row['errors'].append(str(e)[:260])
            finally:
                g.close()
            print(key,row,flush=True)
        b.close()
    print(json.dumps(report,ensure_ascii=False))
    if any(r['errors'] for r in report.values()):sys.exit(1)
