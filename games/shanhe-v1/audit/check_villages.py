# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Compare the desktop observer against the isolated Python ledger."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from src.river_trial import projections

ROOT = Path(__file__).resolve().parents[1]


def check(executable):
    runs = projections()['runs']
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=executable,args=['--disable-gpu','--disable-webgl'])
        try:
            tab = b.new_page(viewport={'width':1366,'height':768}, service_workers='block')
            errors = []
            tab.on('pageerror',lambda err:errors.append(str(err)))
            tab.on('request',lambda r:None if r.url.startswith('file:') else errors.append('network'))
            tab.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
            tab.goto((ROOT/'page/river.html').as_uri())
            tab.locator('a[href="villages.html"]').click()
            ui = lambda k:tab.locator('#'+k)
            ui('ledger').wait_for()
            assert '19' in ui('when').inner_text()
            for width,height in ((1024,768),(1366,768),(1440,900),(1920,1080)):
                tab.set_viewport_size(dict(width=width,height=height))
                assert tab.evaluate("()=>document.documentElement.scrollWidth<=innerWidth")
                assert ui('reachMap').bounding_box()['width']>500
                assert ui('seek').bounding_box()['y']<height
            # Read all cells of each ledger. Slider changes do not settle anything.
            n = 0
            for key,rows in runs.items():
                flood,gate = key.split('-')
                ui('wet' if flood=='1' else 'dry').click()
                ui('g'+gate).click()
                actual = tab.evaluate("""() => Array.from({length:36},(_,i)=>{
                    const s=document.querySelector('#seek');
                    s.value=i+1;s.dispatchEvent(new Event('input'));
                    return [Number(document.querySelector('#water').getAttribute('height')),
                            Object.fromEntries(Array.from(document.querySelectorAll('#ledger td'),
                            e=>[e.id,Number(e.textContent.replaceAll(',',''))])),
                            document.querySelector('#family').textContent,
                            document.querySelector('#meal').textContent];
                })""")
                for (peak,stats,home,meal),row in zip(actual,rows,strict=True):
                    assert stats=={v+'_'+k:val for v in ('A','B') for k,val in row[v].items()}
                    assert peak==2*row['reach']
                    h = row['shen']
                    assert home==f"收成 {h['net']} 份，洪損 {h['loss']} 份。吃飯後還有 {h['store']} 份糧。"
                    assert meal==f"吃到 {h['ate']} / {h['need']} 份"
                    n += 1
            assert ui('next').is_disabled()
            ui('prev').click()
            assert ui('seek').input_value()=='35'
            tab.keyboard.press('ArrowRight')
            assert ui('seek').input_value()=='36'
            ui('play').click()
            tab.wait_for_function("()=>document.querySelector('#seek').value==='2'",timeout=5000)
            tab.keyboard.press('Escape')
            assert ui('play').inner_text()=='播放'
            ui('chart').click(position={'x':2,'y':10})
            assert ui('prev').is_disabled()
            tab.reload()
            assert ui('B_net').inner_text()=='0' and ui('A_store').inner_text()=='638'
            assert not errors and tab.evaluate('()=>localStorage.length+sessionStorage.length===0')
            return dict(desktop='PASS',chromium=b.version,rows=n,resolutions=4)
        finally:
            b.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--chromium',required=True)
    print(json.dumps(check(parser.parse_args().chromium)))
