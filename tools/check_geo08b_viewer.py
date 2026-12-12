"""GEO08B viewer check (P13/P13b): serve a built viewer locally, compare in-browser readouts with Python node values,
verify hash pins, reopen equality and take screenshots.
Usage: python tools/check_geo08b_viewer.py VIEWER_DIR RUN_DIR SHOT_DIR   (Playwright + Chromium; CHROME env selects a binary)
"""
import functools, http.server, json, os, pathlib, random, shutil, socketserver, sys, tempfile, threading, zlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import earth_relief_candidate as er
from playwright.sync_api import sync_playwright

ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=directory))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def load(pg, url):
    pg.goto(url)
    pg.wait_for_function('window.__geo08b && "ready" in window.__geo08b', timeout=300000)
    return pg.evaluate('window.__geo08b.ready ? {ready: true, checksum: window.__geo08b.checksum} : window.__geo08b')


def main():
    view, run, shots = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    shots.mkdir(parents=True, exist_ok=True)
    h = np.frombuffer(zlib.decompress((run/'heights_10min_int16.zlib').read_bytes()), dtype='<i2').reshape(1081, 2160)
    summ = json.loads((run/'summary.json').read_text())
    probes = [(p['name'], p['lat'], p['lon']) for p in summ['checks']['P7_probes']['probes']]
    rnd = random.Random(11)
    pts = probes+[('r%d' % i, rnd.uniform(-90, 90), rnd.uniform(-180, 180)) for i in range(300)]+[('dateline', 0.0, 180.0), ('neg dateline', 10.0, -180.0), ('north pole', 90.0, 33.0)]
    expected = [int(h[er.node_index(a, o, 6)]) for _, a, o in pts]
    srv = serve(view); url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
    out = dict(python_checksum=int(h.astype(np.int64).sum()), sample_points=len(pts))
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=ARGS)
        for name, vp in (('desktop', dict(width=1440, height=900)), ('phone', dict(width=390, height=844))):
            pg = b.new_page(viewport=vp, device_scale_factor=1)
            pg.on('console', lambda m: errors.append(m.text) if m.type in ('error', 'warning') else None)
            pg.on('pageerror', lambda e: errors.append('PAGEERROR '+str(e)))
            out[name] = load(pg, url)
            if name == 'desktop':
                vals = pg.evaluate('pts => pts.map(([n,a,o]) => window.__geo08b.sample(a,o))', pts)
                out['sample_mismatches'] = [(n, a, o, v, e) for (n, a, o), v, e in zip(pts, vals, expected) if v != e]
                out['pins_text'] = pg.inner_text('#pins')
                tex1 = pg.evaluate('window.__geo08b.textureSha()')
                # adopted table-driven paint/mesh must equal the reference implementations kept in the page
                out['impl'] = pg.evaluate('window.__geo08b.impl')
                m_def = pg.evaluate('window.__geo08b.meshSha()')
                pg.evaluate('window.__geo08b.bench.meshRef()'); m_ref = pg.evaluate('window.__geo08b.meshSha()')
                pg.evaluate('window.__geo08b.bench.paintRef()'); t_ref = pg.evaluate('window.__geo08b.textureSha()')
                pg.evaluate('window.__geo08b.bench.paintFast()')
                out['texture_equals_reference'] = t_ref == tex1; out['mesh_equals_reference'] = m_ref == m_def
                pg.wait_for_timeout(1500); pg.screenshot(path=str(shots/'desktop_initial.png'))
                pg.click('.probes button[data-i="0"]'); pg.wait_for_timeout(2500)
                pg.screenshot(path=str(shots/'desktop_everest.png')); out['everest_readout'] = pg.inner_text('#elev')
                pg.fill('#ex', '40'); pg.dispatch_event('#ex', 'input'); pg.check('#tSea'); pg.click('.probes button[data-i="1"]'); pg.wait_for_timeout(2500)
                pg.screenshot(path=str(shots/'desktop_trench_sea.png'))
                # P13b reopen: a fresh load must give the same texture bytes and readouts
                pg2 = b.new_page(viewport=vp, device_scale_factor=1)
                out['reopen'] = load(pg2, url)
                tex2 = pg2.evaluate('window.__geo08b.textureSha()')
                vals2 = pg2.evaluate('pts => pts.map(([n,a,o]) => window.__geo08b.sample(a,o))', pts)
                out['texture_sha256'] = tex1; out['reopen_texture_equal'] = tex1 == tex2; out['reopen_readouts_equal'] = vals2 == vals
                pg2.close()
            else:
                pg.wait_for_timeout(1500); pg.screenshot(path=str(shots/'phone.png'), full_page=True)
            pg.close()
        # fallback control: a corrupted primary height file must be rejected by its pin and the PNG fallback used
        out['fallback_control'] = 'NOT_APPLICABLE'
        if (pathlib.Path(view)/'heights.webp').is_file():
            tmp = pathlib.Path(tempfile.mkdtemp()); bad = tmp/'v'; shutil.copytree(view, bad)
            raw = bytearray((bad/'heights.webp').read_bytes()); raw[len(raw)//2] ^= 0xFF; (bad/'heights.webp').write_bytes(bytes(raw))
            s2 = serve(str(bad)); pg = b.new_page(viewport=dict(width=800, height=600))
            st = load(pg, f'http://127.0.0.1:{s2.server_address[1]}/index.html')
            out['fallback_control'] = dict(ready=st.get('ready'), checksum_equal=st.get('checksum') == out['python_checksum'],
                                           fallback_reason=pg.evaluate('window.__geo08b.timings && window.__geo08b.timings.fallback'), pins_text=pg.inner_text('#pins'))
            pg.close(); s2.shutdown(); shutil.rmtree(tmp)
        b.close()
    srv.shutdown()
    out['console'] = errors[:20]
    out['passed'] = bool(out['desktop'].get('ready') and out['phone'].get('ready') and out['desktop']['checksum'] == out['python_checksum']
                         and not out['sample_mismatches'] and out['reopen_texture_equal'] and out['reopen_readouts_equal'] and '✓' in out['pins_text']
                         and out['texture_equals_reference'] and out['mesh_equals_reference']
                         and (out['fallback_control'] == 'NOT_APPLICABLE' or (out['fallback_control']['ready'] and out['fallback_control']['checksum_equal'] and out['fallback_control']['fallback_reason']))
                         and not any(e.startswith('PAGEERROR') for e in errors))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
