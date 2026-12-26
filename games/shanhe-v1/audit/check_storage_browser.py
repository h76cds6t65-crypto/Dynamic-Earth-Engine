"""Optional offline Chromium smoke test with a fresh, temporary profile.

Supply a trusted private v1 page directory for the map step. No network
responses or persistent player data are used. Requires Python Playwright.
"""
import argparse
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

PUBLIC = Path(__file__).resolve().parents[1] / 'page'
SITE = 'http://local.test/'
RECEIPT = """i => Live.hear({op:'receipt',x:{
    id:'probe-'+i,k:'life',c:127,y0:1500,y1:1501,who:'甲',sx:'f',
    rev:1,end:1,tx:'河谷'}}).status"""


def smoke(chromium, private=None):
    def files(route):
        url = urlsplit(route.request.url)
        if url.hostname != 'local.test':
            return route.abort()
        name = unquote(url.path.lstrip('/'))
        root = PUBLIC if name in ('live.js','human.html','shell.css') or not private else private
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            return route.fulfill(status=404,body='file missing')
        return route.fulfill(path=path)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=chromium, headless=True,
            args=['--disable-webgl','--disable-gpu','--disable-background-networking'])
        try:
            context = browser.new_context(viewport=dict(width=1100,height=690),
                                          service_workers='block')
            context.route('**/*', files)
            page = context.new_page()
            page.set_default_timeout(120_000)
            errors = []
            page.on('pageerror', lambda err: errors.append(err))
            page.goto(SITE+'human.html')
            page.get_by_text('以沈禾開始', exact=True).click()
            page.wait_for_function("""() => {
                const text = document.body.innerText;
                return text.includes('沈禾') && text.includes('第 1 旬') && text.includes('糧');
            }""")
            result = dict(chromium=browser.version, standalone_start='PASS',
                          map_reload='NOT_RUN', webgl='DISABLED')
            if private:
                page.goto(SITE+'index.html',wait_until='domcontentloaded')
                ready = '() => !!window.Live?.book'
                page.wait_for_function(ready)
                assert page.evaluate('Live.book.r.length') == 0
                assert page.evaluate(RECEIPT,42) == 'saved'
                assert page.evaluate(RECEIPT,42) == 'duplicate'
                page.reload(wait_until='domcontentloaded')
                page.wait_for_function(ready)
                assert page.evaluate(RECEIPT,42) == 'duplicate'
                assert page.evaluate('Live.book.r.length') == 1
                result.update(map_reload='PASS', persisted_receipts=1, resend='duplicate')
            if errors:
                raise RuntimeError('page errors: '+str(len(errors)))
            return result
        finally:
            browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium',type=Path)
    parser.add_argument('--map-page',type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(smoke(args.chromium,args.map_page.resolve() if args.map_page else None),
                     indent=2))
