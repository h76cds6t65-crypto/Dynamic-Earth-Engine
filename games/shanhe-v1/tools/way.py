"""大地圖上 664 條路各怎麼走：照真的高低，挑最平、最省力的走法，不劈山。

用法：python -m tools.way etopo1.gdf.xz [page 資料夾]        需要 gcc、numpy、scipy、opencv
輸出 page/way.json（每條路的走法、公里、難不難修）和 page/hard.webp（每一格走起來多費力，給縣裡的鄉路用）。
history.json 一個字都不改：哪兩縣之間有路還是照它，這裡只換中間怎麼走。

高低從哪裡來：ETOPO1 十角分（十八公里一點）給大形，地圖上看得到的地勢陰影（fshade.webp，三點七公里一點）給細節。
陰影是坡度的影子，沿著光的方向積分回去就是高低；兩種資料在共同的頻段相關 0.72。所以路避開的山，就是畫面上看得到的山。
"""
import json, pathlib, struct, subprocess, sys, tempfile
import cv2, numpy as np
from scipy import ndimage as nd
from tools import relief
LON0, LON1, LAT0, LAT1, W, H = 66., 152., -12., 57., 2580, 2070
gx = lambda x: ((np.asarray(x) / 32768 * 360 - 180) - LON0) / (LON1 - LON0) * W - .5
gy = lambda y: (LAT1 - (90 - np.asarray(y) / 16384 * 180)) / (LAT1 - LAT0) * H - .5
ux = lambda x: ((LON0 + (np.asarray(x) + .5) / W * (LON1 - LON0)) + 180) / 360 * 32768
uy = lambda y: (90 - (LAT1 - (np.asarray(y) + .5) / H * (LAT1 - LAT0))) / 180 * 16384
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
def heights(src, page):
    """每一格的高度（公尺）、附近多崎嶇、是不是陸地。"""
    g = relief.grid(src); Z = np.zeros((1081, 2160), 'f4')
    for (r, c), v in g.items(): Z[r, c] = v
    Z = np.c_[Z, Z[:, :4]]; X, Y = np.meshgrid(((np.arange(W) + .5) / W * (LON1 - LON0) + LON0) * 6, (90 - ((1 - (np.arange(H) + .5) / H) * (LAT1 - LAT0) + LAT0)) * 6); z = cv2.remap(Z, X.astype('f4'), Y.astype('f4'), cv2.INTER_CUBIC)
    land = cv2.imread(str(page / 'fcoast.webp'), 0).astype('f4') > 128; lf = land.astype('f4'); s = (cv2.imread(str(page / 'fshade.webp'), 0).astype('f4') - 128) / 112
    k = W / (LON1 - LON0); b, a = np.gradient(blur(np.log1p(np.maximum(z, 0) / 350), max(1, k * .12))); d = (s - np.clip((a + b) * k * .55, -.35, .35) * lf) * lf                                # 扣掉大形，剩下細節
    zs = np.where(land, np.maximum(z, 0), 0); band = lambda q: blur(q, 4) - blur(q, 14); zy, zx = np.gradient(band(zs)); m = nd.binary_erosion(land, iterations=20) & (zs > 200); A = np.stack([zx[m], zy[m]], 1); db = band(d)[m]; c = np.linalg.lstsq(A, db, rcond=None)[0]; print('陰影和真坡度的相關', round(float(np.corrcoef(A @ c, db)[0, 1]), 3), c)
    KX, KY = np.meshgrid(np.fft.rfftfreq(W) * 2 * np.pi, np.fft.fftfreq(H) * 2 * np.pi); P = 1j * (KX + KY); K2 = KX ** 2 + KY ** 2; hp = 1 - np.exp(-K2 / (2 * (2 * np.pi / 14) ** 2)); det = np.fft.irfft2(np.conj(P) * np.fft.rfft2(d) / (np.abs(P) ** 2 + .22 * K2 + 1e-4) * hp, s=(H, W)).astype('f4')
    h = z + np.clip(det / np.abs(c).mean(), -1500, 1500) * lf * np.clip(zs / 300, .15, 1); h = np.where(land, np.maximum(h, 1), np.minimum(z, -1)).astype('f4'); return h, blur(cv2.absdiff(h, blur(h, 2.5)), 1.5).astype('f4'), land.astype('u1')
def main(src, page='page'):
    page = pathlib.Path(page); D, HH = (json.loads((page / n).read_text('utf-8')) for n in ('world.json', 'history.json')); h, rel, land = heights(src, page); S, R = HH['site'], HH['road']; pop = [p['p'] or 60 for p in D['P']]
    riv = np.zeros((H, W), 'u1')
    for v in D['V']: p = np.array(v[1:], 'f8').reshape(-1, 2); m = np.zeros((H, W), 'u1'); cv2.polylines(m, [np.round(np.stack([gx(p[:, 0]), gy(p[:, 1])], 1) * 16).astype('i4')], False, 1, 1, cv2.LINE_4, 4); riv = np.maximum(riv, m * (v[0] + 1))
    rng = np.random.default_rng(7); wob = sum(blur(rng.standard_normal((H, W)).astype('f4'), s) * s for s in (2.5, 6)); wob = np.clip(1 + wob / wob.std() * .13, .78, 1.35).astype('f4')    # 平地上的路也不會是一條尺畫的線
    trunk = {(min(a, b) - 1, max(a, b) - 1) for t in D['T'] if not t['s'] for a, b in zip(t['id'], t['id'][1:])}; order = sorted(range(len(R)), key=lambda i: ((min(R[i][:2]), max(R[i][:2])) not in trunk, -(pop[R[i][0]] + pop[R[i][1]]), i))
    xy = lambda c: (int(np.clip(round(float(gx(S[c][0]))), 1, W - 2)), int(np.clip(round(float(gy(S[c][1]))), 1, H - 2))); E = np.array([[*xy(R[i][0]), *xy(R[i][1])] for i in order], 'i4')
    lat = LAT1 - (np.arange(H) + .5) / H * (LAT1 - LAT0); ky = np.float32((LAT1 - LAT0) / H * 111.2); kx = ((LON1 - LON0) / W * 111.2 * np.cos(np.radians(lat))).astype('f4')
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t); (t / 'in.bin').write_bytes(struct.pack('iii', W, H, len(E)) + ky.tobytes() + kx.tobytes() + h.tobytes() + rel.tobytes() + wob.tobytes() + land.tobytes() + riv.tobytes() + E.tobytes()); subprocess.run(['gcc', '-O3', '-o', t / 'way', pathlib.Path(__file__).with_suffix('.c'), '-lm'], check=True); subprocess.run([t / 'way', t / 'in.bin', t / 'out.bin'], check=True); b = (t / 'out.bin').read_bytes()
    PA, o = [None] * len(R), 0
    for i in order: n, _ = struct.unpack_from('if', b, o); q = np.frombuffer(b, 'i4', n, o + 8); o += 8 + 4 * n; PA[i] = np.stack([q % W, q // W], 1).astype('f8')
    def walk(p):
        """沿著走一趟：幾公里、爬幾公尺、每一小段的坡（一公里幾公尺）、哪些在水上。"""
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.arange(0, s[-1] + 1e-9, .5); x, y = np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1]); z = cv2.remap(h, x.astype('f4')[None], y.astype('f4')[None], cv2.INTER_LINEAR)[0]; at = lambda a: a[np.clip(np.round(y).astype(int), 0, H - 1), np.clip(np.round(x).astype(int), 0, W - 1)]; on = at(land) > 0
        d = np.hypot(np.diff(x) * kx[np.clip(y.astype(int), 0, H - 1)][1:], np.diff(y) * ky); dz = np.abs(np.diff(z)); ok = on[1:] & on[:-1]; g = dz[ok] / np.maximum(d[ok], 1e-6); return d.sum(), dz[ok].sum(), g, at(rel)[1:][ok]
    out = []; st = [[], []]
    for i, r in enumerate(R):
        q = PA[i]; s = np.stack([nd.gaussian_filter1d(q[:, k], 1.1, mode='nearest') for k in (0, 1)], 1); s[0], s[-1] = q[0], q[-1]; km, up, g, rr = walk(s); wet = land[np.clip(np.round(s[:, 1]).astype(int), 0, H - 1), np.clip(np.round(s[:, 0]).astype(int), 0, W - 1)] == 0
        hard = float(np.mean(np.minimum(6, (g / 14) ** 2) + np.maximum(0, rr - 15) / 60)) if len(g) else 0; keep = cv2.approxPolyDP(s.astype('f4')[:, None], .32, False)[:, 0]; ix = [int(np.argmin(np.hypot(*(s - k).T))) for k in keep]; pt = np.stack([ux(s[ix, 0]), uy(s[ix, 1])], 1); pt[0], pt[-1] = S[r[0]][:2], S[r[1]][:2]
        sea = [j for j in range(len(ix) - 1) if wet[ix[j]:ix[j + 1] + 1].mean() > .5]; out.append([round(km * 1.2), 100 + round(min(220, hard * 75)), round(up), round(float(np.percentile(g, 95))) if len(g) else 0, sea, [int(v) for v in np.round(pt * 4).ravel()]])
        p = np.array(r[2:], 'f8').reshape(-1, 2); st[0].append(walk(np.stack([gx(p[:, 0]), gy(p[:, 1])], 1))); st[1].append((km, up, g, rr))
    for n, l in zip(('以前', '現在'), st): g = np.concatenate([a[2] for a in l]); print(n, '總長', int(sum(a[0] for a in l)), '公里；一公里爬', round(sum(a[1] for a in l) / sum(a[0] for a in l), 1), '公尺；陡坡（一公里超過三十公尺）占', round(float((g > 30).mean() * 100), 2), '%')
    f = np.array([a[1] for a in out]); print('難度', np.percentile(f, [5, 25, 50, 75, 95]), '有過海的', sum(bool(a[4]) for a in out), '點數', sum(len(a[5]) // 2 for a in out))
    (page / 'way.json').write_text(json.dumps(dict(schema=1, note='每條路 [公里, 修起來的難度百分比, 一路爬幾公尺, 最陡的那幾段一公里升幾公尺, 在水上的是第幾段, 走法 x,y…（大地圖座標 × 4）]，順序和 history.json 的 road 相同。由 tools/way.py 產生。', src='ETOPO1（NOAA，公有領域；fatiando 10 角分版 CC BY 4.0）、Natural Earth 地勢陰影（公有領域）', l=out), ensure_ascii=False, separators=(',', ':')), 'utf-8')
    b, a = np.gradient(blur(h, .8)); sl = np.hypot(a / kx[:, None], b / ky); F = 1 + np.minimum(40, (sl / 14) ** 2) + np.maximum(0, rel - 15) / 45 + np.maximum(0, h - 3000) / 800 + riv * .5; v = np.where(land > 0, np.clip(36 * np.log2(F), 0, 200), 255); cv2.imwrite(str(page / 'hard.webp'), v.astype('u1'), [cv2.IMWRITE_WEBP_QUALITY, 62]); print({n: (page / n).stat().st_size for n in ('way.json', 'hard.webp')})
    if len(sys.argv) > 3: np.save(sys.argv[3], h)
    return PA
if __name__ == '__main__': main(*sys.argv[1:3])
