"""GEO08B viewer cost harness (docs/geo08b_cost_protocol.md). Usage:
python tools/cost_geo08b_viewer.py RUN_DIR V0_DIR V1_DIR V2_DIR OUT_JSON   (Playwright + Chromium; CHROME env selects a binary)
V0 = reference viewer (rgb16 PNG, absolute coast, reference paint/mesh); V1/V2 = payload variants. Writes all raw samples."""
import functools, hashlib, http.server, json, os, pathlib, socketserver, statistics, sys, threading, zlib
import numpy as np
from playwright.sync_api import sync_playwright

ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
PAIRS, PER_BATCH = 5, 3


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(d):
    s = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=d))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f'http://127.0.0.1:{s.server_address[1]}/index.html'


def ready(pg, url):
    pg.goto(url)
    pg.wait_for_function('window.__geo08b && "ready" in window.__geo08b', timeout=300000)
    st = pg.evaluate('window.__geo08b.ready')
    if not st:
        raise RuntimeError(pg.evaluate('window.__geo08b.error'))


BATCH = '''async ([name, n]) => { const B = window.__geo08b.bench, t = performance.now(); for (let i = 0; i < n; i++) B[name](); return performance.now() - t; }'''


def decide(ref, cand, threshold):
    ratios = [c/r for r, c in zip(ref, cand)]
    med = statistics.median(ratios)
    faster = sum(c < r for r, c in zip(ref, cand))
    return dict(reference_ms=ref, candidate_ms=cand, ratios=ratios, median_ratio=med, faster_pairs=faster, adopted=bool(med <= threshold and faster >= 4))


def main():
    run, v0, v1, v2, out = sys.argv[1:6]
    h = np.frombuffer(zlib.decompress(pathlib.Path(run, 'heights_10min_int16.zlib').read_bytes()), dtype='<i2')
    ice = np.frombuffer(zlib.decompress(pathlib.Path(run, 'ice_mask_10min_u8.zlib').read_bytes()), dtype=np.uint8)
    py_heights_sha = hashlib.sha256(h.tobytes()).hexdigest()+':'+hashlib.sha256(ice.tobytes()).hexdigest()
    servers = {k: serve(d) for k, d in (('V0', v0), ('V1', v1), ('V2', v2))}
    R = dict(protocol='docs/geo08b_cost_protocol.md', environment=dict(pairs=PAIRS, calls_per_batch=PER_BATCH, renderer='headless Chrome SwiftShader'), python_heights_sha=py_heights_sha)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None, args=ARGS)
        R['environment']['chrome'] = b.version
        pg = b.new_page(viewport=dict(width=1440, height=900))
        ready(pg, servers['V0'][1])
        # equality first (O1/O2): reference vs candidate outputs, two display states for the mesh
        pg.evaluate('window.__geo08b.bench.paintRef()'); t_ref = pg.evaluate('window.__geo08b.textureSha()')
        pg.evaluate('window.__geo08b.bench.paintFast()'); t_fast = pg.evaluate('window.__geo08b.textureSha()')
        mesh = []
        for ex, sea in ((18, False), (40, True)):
            pg.fill('#ex', str(ex)); pg.set_checked('#tSea', sea)
            pg.evaluate('window.__geo08b.bench.meshRef()'); m_ref = pg.evaluate('window.__geo08b.meshSha()')
            pg.evaluate('window.__geo08b.bench.meshFast()'); m_fast = pg.evaluate('window.__geo08b.meshSha()')
            mesh.append(dict(exaggeration=ex, sea_floor=sea, reference=m_ref, candidate=m_fast, equal=m_ref == m_fast))
        pg.fill('#ex', '18'); pg.set_checked('#tSea', False)
        R['O1_equality'] = dict(reference_texture_sha256=t_ref, candidate_texture_sha256=t_fast, equal=t_ref == t_fast)
        R['O2_equality'] = mesh
        for key, (rn, cn) in (('O1_paint', ('paintRef', 'paintFast')), ('O2_mesh', ('meshRef', 'meshFast'))):
            pg.evaluate(BATCH, [rn, 1]); pg.evaluate(BATCH, [cn, 1])
            ref, cand, order = [], [], []
            for i in range(PAIRS):
                seq = (rn, cn) if i % 2 == 0 else (cn, rn)
                got = {n: pg.evaluate(BATCH, [n, PER_BATCH]) for n in seq}
                ref.append(got[rn]); cand.append(got[cn]); order.append('AB' if i % 2 == 0 else 'BA')
            R[key] = dict(order=order, **decide(ref, cand, .90))
        R['memory_used_js_heap_bytes_after_startup'] = pg.evaluate('performance.memory ? performance.memory.usedJSHeapSize : null')
        pg.close()
        # O3/O4: alternating fresh page loads
        for variant in ('V1', 'V2'):
            samples = []
            for i in range(PAIRS):
                seq = ('V0', variant) if i % 2 == 0 else (variant, 'V0')
                rec = {}
                for name in seq:
                    pg = b.new_page(viewport=dict(width=1440, height=900)); ready(pg, servers[name][1])
                    tm = pg.evaluate('window.__geo08b.timings')
                    rec[name] = dict(timings=tm, heights_sha=pg.evaluate('window.__geo08b.heightsSha()'), checksum=pg.evaluate('window.__geo08b.checksum'))
                    pg.close()
                samples.append(dict(order=list(seq), **rec))
            hv = [s['V0']['timings']['fetch_verify_bitmap_ms']+s['V0']['timings']['decode_ms'] for s in samples]
            hc = [s[variant]['timings']['fetch_verify_bitmap_ms']+s[variant]['timings']['decode_ms'] for s in samples]
            cv = [s['V0']['timings']['coast_grid_ms'] for s in samples]; cc = [s[variant]['timings']['coast_grid_ms'] for s in samples]
            exact = all(s[k]['heights_sha'] == py_heights_sha for s in samples for k in ('V0', variant))
            R['O3_O4_'+variant] = dict(samples=samples, heights_decode_exact=exact, heights_stage=decide(hv, hc, 1.10), coast_stage=decide(cv, cc, 1.10))
        b.close()
    for s, _ in servers.values():
        s.shutdown()
    sizes = {k: {f.name: f.stat().st_size for f in pathlib.Path(d).iterdir()} for k, d in (('V0', v0), ('V1', v1), ('V2', v2))}
    R['sizes'] = sizes
    pathlib.Path(out).write_text(json.dumps(R, indent=1, sort_keys=True)+'\n')
    brief = {k: {kk: R[k][kk] for kk in ('median_ratio', 'faster_pairs', 'adopted')} for k in ('O1_paint', 'O2_mesh')}
    brief.update({k: dict(exact=R[k]['heights_decode_exact'], heights=(R[k]['heights_stage']['median_ratio'], R[k]['heights_stage']['faster_pairs']), coast=(R[k]['coast_stage']['median_ratio'], R[k]['coast_stage']['faster_pairs'])) for k in ('O3_O4_V1', 'O3_O4_V2')})
    brief['O1_equal'] = R['O1_equality']['equal']; brief['O2_equal'] = [m['equal'] for m in R['O2_equality']]
    print(json.dumps(brief, indent=1))


if __name__ == '__main__':
    main()
