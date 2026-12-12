"""Exercise the self-contained file on Chromium with networking disabled."""
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import sys
import time
import tempfile
import zlib

import numpy as np
from playwright.sync_api import sync_playwright

from src.earth_relief_candidate import node_index
from tools.check_geo08b_viewer import ARGS


def wait(pg, condition):
    deadline = time.monotonic() + 45
    while not pg.evaluate(condition):
        if time.monotonic() > deadline:
            raise AssertionError(pg.inner_text('#load')[:300])
        pg.wait_for_timeout(100)


def check(html, run, shots):
    shots.mkdir(parents=True, exist_ok=True)
    h = np.frombuffer(zlib.decompress((run/'heights_10min_int16.zlib').read_bytes()),
                      dtype='<i2').reshape(1081, 2160)
    probes = json.loads((run/'summary.json').read_text())['checks']['P7_probes']['probes']
    rng = random.Random(11)
    special = [(0, 180), (10, -180), (90, 33), (-90, -101), (23.5,121), (22.75,121.15)]
    pts = ([(p['lat'], p['lon']) for p in probes] +
           [(rng.uniform(-90,90),rng.uniform(-180,180)) for _ in range(300)] + special)
    expected = [int(h[node_index(a,o,6)]) for a,o in pts]
    result = dict(sha256=sha256(html.read_bytes()).hexdigest(), samples_per_load=len(pts),
                  checksum=int(h.sum(dtype=np.int64)), profiles=len(special), points_per_profile=61)
    errors, remote = [], []
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as d:
        b = pw.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=ARGS)
        result['chromium'] = b.version
        def open_page(path, w, height):
            pg = b.new_page(viewport=dict(width=w,height=height),offline=True, device_scale_factor=1)
            pg.on('pageerror', lambda ex: errors.append(str(ex)[:300]))
            pg.on('request', lambda req: remote.append(req.url[:100]) if req.url.startswith('http') else None)
            pg.goto(path.resolve().as_uri())
            wait(pg, 'window.__geo08b && "ready" in window.__geo08b')
            assert pg.evaluate('__geo08b.ready'), pg.inner_text('#load')
            assert pg.evaluate('__geo08b.checksum') == result['checksum']
            assert pg.evaluate('p=>p.map(([a,o])=>__geo08b.sample(a,o))',pts) == expected
            assert pg.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            return pg
        pg = open_page(html,1440,900)
        tex = pg.evaluate('__geo08b.textureSha()')
        mesh = pg.evaluate('__geo08b.meshSha()')
        result['texture_sha256'] = tex
        pg.wait_for_timeout(400)
        before = pg.evaluate('__geo08b.frames()')
        pg.wait_for_timeout(700)
        result['idle_draws_700ms'] = pg.evaluate('__geo08b.frames()')-before
        assert before and result['idle_draws_700ms']==0
        pg.screenshot(path=str(shots/'desktop.png'))
        pg.evaluate('__geo08b.bench.meshRef()')
        pg.evaluate('__geo08b.bench.paintRef()')
        assert pg.evaluate('__geo08b.textureSha()')==tex and pg.evaluate('__geo08b.meshSha()')==mesh
        pg.check('#tSea')
        wait(pg, f'__geo08b.frames()>{before}')
        for a,o in special:
            pg.fill('#qlat',str(a))
            pg.fill('#qlon',str(o))
            pg.click('#go')
            r,c = node_index(a,o,6)
            values = pg.evaluate("document.getElementById('strip').dataset.values.split(',').map(Number)")
            assert values == [int(h[r,(c+i)%2160]) for i in range(-30,31)]
        pg.click('#places button:nth-child(2)')
        assert pg.input_value('#qlat')=='22.75000'
        pg.close()
        pg = open_page(html,390,844)
        assert pg.evaluate('__geo08b.textureSha()')==tex
        pg.screenshot(path=str(shots/'phone.png'),full_page=True)
        pg.click('.guide > summary')
        assert pg.evaluate("document.querySelector('.guide img').naturalWidth>0")
        pg.close()
        page = html.read_bytes()
        offset = page.index(b'"heights.webp":"')+80
        bad = Path(d)/'control.html'
        bad.write_bytes(page[:offset]+(b'B' if page[offset]==65 else b'A')+page[offset+1:])
        pg = open_page(bad,840,660)
        result['fallback'] = pg.evaluate('__geo08b.timings.fallback')
        assert result['fallback'] and 'heights.png' in pg.inner_text('#pins')
        assert pg.evaluate('__geo08b.textureSha()') == tex
        b.close()
    assert not errors and not remote,(errors,remote)
    result.update(verified_loads=['desktop','mobile','corrupt_primary'], remote_requests=0,
                  page_errors=0, texture_mesh_reference_equal=True, passed=True)
    return result


if __name__ == '__main__':
    print(json.dumps(check(*map(Path,sys.argv[1:])),ensure_ascii=False,sort_keys=True))
