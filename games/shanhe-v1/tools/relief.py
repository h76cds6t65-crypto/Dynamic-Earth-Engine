"""每一縣主聚落周圍的真實地勢，給「走進這塊地」用。

來源：ETOPO1（NOAA NGDC，DOI 10.7289/V5C8276M，公有領域）的 10 角分整理版，Fatiando a Terra，CC BY 4.0，要標示。
用法：python -m tools.relief etopo1.gdf.xz [page 資料夾]
輸出 page/relief.json：每縣一塊 9 列 × 15 欄，間隔 10 角分，中心是主聚落；一個數兩個字，值是公尺 ＋ 2500，寫法和 disaster.json 相同（字碼 − 35，九十進位），深過兩千五百公尺的海當作兩千五百。
十角分大約十八公里一點，所以大形是真的，十八公里以內的起伏是規則補的（tile_candidate.Land.rough）。
"""
import hashlib, json, lzma, math, pathlib, sys
ROWS, COLS, OFF = 9, 15, 2500
def grid(p):
    """整顆地球的高程：g[緯度列][經度欄]，北緯 90 在第 0 列，經度從 0 開始。"""
    g = {}; body = 0
    with lzma.open(p, 'rt') as f:
        for l in f:
            if not body: body = l.startswith('end_of_head'); continue
            a, b, h = l.split()[:3]; g[round((90 - float(b)) * 6), round(float(a) * 6) % 2160] = float(h)
    return g
def at(g, r, c):
    """雙線性。r、c 是十角分格的小數座標。"""
    i, j = int(r // 1), int(c // 1); u, v = r - i, c - j; q = lambda a, b: g[min(1080, max(0, a)), b % 2160]
    return (q(i, j) * (1 - v) + q(i, j + 1) * v) * (1 - u) + (q(i + 1, j) * (1 - v) + q(i + 1, j + 1) * v) * u
def main(src, page='page'):
    page = pathlib.Path(page); H = json.loads((page / 'history.json').read_text('utf-8')); g = grid(src); need = len(g); assert need >= 1081 * 2160, need; out = []; K = []
    for s in H['site']:
        lon, lat = s[0] * 360 / 32768 - 180, 90 - s[1] * 180 / 16384; r, c = (90 - lat) * 6, lon * 6; t = ''
        for i in range(ROWS):
            for j in range(COLS): n = min(8099, max(0, round(at(g, r + i - ROWS // 2, c + j - COLS // 2)) + OFF)); t += chr(35 + n // 90) + chr(35 + n % 90)
        out.append(t); K.append(round(math.cos(math.radians(lat)) * 65536))
    d = dict(schema=1, note='每縣 9 列 × 15 欄，間隔 10 角分，中心是主聚落。一個數兩個字：(字碼 − 35) × 90 ＋ (字碼 − 35)，減 2500 是公尺。k 是緯度的餘弦 × 65536。', src='ETOPO1, NOAA NGDC, DOI 10.7289/V5C8276M；10 角分整理版 Fatiando a Terra，CC BY 4.0', sha=hashlib.sha256(pathlib.Path(src).read_bytes()).hexdigest(), rows=ROWS, cols=COLS, off=OFF, k=K, g=out)
    (page / 'relief.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf-8'); print(len(out), (page / 'relief.json').stat().st_size)
if __name__ == '__main__': main(*sys.argv[1:])
