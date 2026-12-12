"""Build the read-only GEO08B 3D globe viewer from an experiment_geo08b_real_dem output directory.

Writes index.html (from tools/geo08b_globe_template.html), heights.png (node heights as 16-bit R/G with offset,
ice tint mask in B) and coast.json. Display only: nothing here feeds a solver or writes world state.
Run:  PYTHONPATH=. python tools/geo08b_globe_page.py --run RUN_DIR --out VIEWER_DIR [--three-src three.min.js]
"""
import argparse, hashlib, html, json, pathlib, zlib
import numpy as np
from PIL import Image

OFFSET = 11000
ROWS, COLS, K = 1081, 2160, 6
TEMPLATE = pathlib.Path(__file__).with_name('geo08b_globe_template.html')
CDN_THREE = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js'


def window_text(lo, hi):
    if lo is None:
        return f'< {hi:g} m'
    if hi is None:
        return f'> {lo:g} m'
    return f'{lo:g} … {hi:g} m'


def link(url, text):
    return f'<a href="{html.escape(url, quote=True)}">{html.escape(text)}</a>'


def zigzag_rows(h):
    d = h.astype(np.int32).copy()
    d[:, 1:] = h[:, 1:].astype(np.int32)-h[:, :-1].astype(np.int32)
    z = np.where(d[:, 1:] >= 0, 2*d[:, 1:], -2*d[:, 1:]-1)
    out = np.empty_like(d); out[:, 0] = h[:, 0].astype(np.int32)+OFFSET; out[:, 1:] = z
    return out


def unzigzag_rows(v):
    d = np.where(v[:, 1:] & 1, -((v[:, 1:]+1) >> 1), v[:, 1:] >> 1)
    first = v[:, :1]-OFFSET
    return np.cumsum(np.concatenate([first, d], axis=1), axis=1)


def write_heights(out, h, ice, heights_encoding):
    v = zigzag_rows(h) if heights_encoding == 'delta16' else h.astype(np.int32)+OFFSET
    if v.min() < 0 or v.max() > 65535 or not set(np.unique(ice).tolist()) <= {0, 1}:
        raise ValueError('height/ice encoding range')
    rgb = np.stack([(v >> 8).astype(np.uint8), (v & 255).astype(np.uint8), (ice*255).astype(np.uint8)], axis=-1)
    hfile = 'heights.webp' if heights_encoding == 'rgb16-webp' else 'heights.png'
    if heights_encoding == 'rgb16-webp':
        Image.fromarray(rgb, 'RGB').save(out/hfile, format='WEBP', lossless=True, quality=100, method=6, exact=True)
    elif heights_encoding in ('rgb16', 'delta16'):
        Image.fromarray(rgb, 'RGB').save(out/hfile, compress_level=9)
    else:
        raise ValueError('heights encoding')
    back = np.asarray(Image.open(out/hfile).convert('RGB')).astype(np.int32)
    bv = (back[..., 0] << 8) | back[..., 1]
    dec = unzigzag_rows(bv) if heights_encoding == 'delta16' else bv-OFFSET
    if not np.array_equal(dec, h.astype(np.int32)) or not np.array_equal(back[..., 2] > 127, ice > 0):
        raise ValueError('height file readback')
    return dict(file=hfile, encoding='delta16' if heights_encoding == 'delta16' else 'rgb16', sha256=hashlib.sha256((out/hfile).read_bytes()).hexdigest())


# Adopted by docs/geo08b_cost_protocol.md (see evidence/GEO08B-real-dem-cost.json): lossless WebP heights with PNG fallback,
# delta coastline, table-driven painting and mesh (reference implementations stay in the page as oracles).
def build(run, out, three_src, heights_encoding='rgb16-webp', coast_encoding='delta', impl=('fast', 'fast')):
    s = json.loads((run/'summary.json').read_text(encoding='utf-8'))
    C = s['checks']
    h = np.frombuffer(zlib.decompress((run/'heights_10min_int16.zlib').read_bytes()), dtype='<i2').reshape(ROWS, COLS)
    ice = np.frombuffer(zlib.decompress((run/'ice_mask_10min_u8.zlib').read_bytes()), dtype=np.uint8).reshape(ROWS, COLS)
    out.mkdir(parents=True, exist_ok=True)
    primary = write_heights(out, h, ice, heights_encoding)
    fallback = write_heights(out, h, ice, 'rgb16') if heights_encoding == 'rgb16-webp' else None
    c = np.frombuffer(zlib.decompress((run/'coast50m_centideg_int16.zlib').read_bytes()), dtype='<i2').reshape(-1, 2)
    lines, cur = [], []
    for lon, lat in c.tolist():
        if lon == 32767:
            lines.append(cur); cur = []
        else:
            cur.extend((lon, lat))
    if coast_encoding == 'delta':
        lines = [ln[:2]+[ln[k]-ln[k-2] for k in range(2, len(ln))] for ln in lines]
    elif coast_encoding != 'abs':
        raise ValueError('coast encoding')
    (out/'coast.json').write_text('[\n'+',\n'.join(json.dumps(x, separators=(',', ':')) for x in lines)+'\n]\n', encoding='ascii')
    p9, p8, p10, p5 = C['P9_macro_ocean'], C['P8_registration_natural_earth'], C['P10_hypsometry'], C['P5_areas_aggregation']
    src = s['source']; ne = s['natural_earth']
    sources = [
        '地形高程：' + link('https://doi.org/' + src['original_doi'], 'ETOPO1 冰面版') + '（NOAA NGDC，Amante & Eakins 2009，公有領域）經 GFZ ICGEM 展開為球諧模型 etopo1-2250（最高 720 階，540–720 漸減），2021-06-11 生成 10′ 節點網格；取自 '
        + link(src['mirror'], 'fatiando-data 鏡像') + f'（commit {src["mirror_commit"][:7]}，包裝 CC-BY 4.0）。單位公尺，相對平均海平面。限制：約 28 km 以下細節被平滑，非 ETOPO 2022，逐格精度未知。',
        '海岸線、冰川與冰棚：' + link('https://github.com/nvkelso/natural-earth-vector', 'Natural Earth') + f' 1:50m v{ne["version"]}（commit {ne["commit"][:7]}，公有領域）。製圖資料，不是量測；冰蓋色調僅為顯示。',
        '球體：名義球半徑 6,371,000 m（沿用 GEO08 殼層），不是 WGS84 橢球；高程不是橢球高。',
        '顯示：色階、山影、垂直誇張、地標標記都只改畫面，不寫入任何世界狀態、時鐘或帳本；相機移動不影響模擬。',
        '本圖狀態：' + html.escape(s['status']) + '。檢核與限制見 docs/geo08b_real_dem_review.md。ETOPO 2022 因 NOAA 主機在建置環境被封鎖而未取得。',
    ]
    data = dict(
        nodes_per_degree=K, rows=ROWS, cols=COLS, offset=OFFSET, checksum=int(h.astype(np.int64).sum()),
        stops=s['display']['palette_stops'], ice_rgb=s['display']['ice_rgb'],
        sun=dict(azimuth=s['display']['sun_azimuth_deg'], altitude=s['display']['sun_altitude_deg']),
        ve=s['display']['hillshade_vertical_exaggeration'],
        probes=[dict(name=p['name'], lat=p['lat'], lon=p['lon'], value_m=p['value_m'], window=window_text(p['lower_m'], p['upper_m']), passed=p['passed'], context=p['context'])
                for p in C['P7_probes']['probes']],
        ocean=dict(area_km2=p9['sign_definition']['area_km2'], mean_depth_m=p9['sign_definition']['mean_depth_m'], volume_km3=p9['sign_definition']['volume_km3'],
                   rel=p9['relative_difference'], ref=dict(area_km2=p9['reference']['area_km2'], mean_depth_m=p9['reference']['mean_depth_m'], volume_km3=p9['reference']['volume_km3'])),
        registration=dict(zero=p8['registration']['zero_shift'], best_other=p8['registration']['best_other']),
        land_fraction=p10['land_fraction'], ne_land_fraction=p10['ne50_land_fraction'], global_mean_m=p5['global_mean_m'], mean_land_m=p10['mean_land_height_m'],
        sources=sources)
    data['heights'] = primary
    data['heights_fallback'] = fallback
    data['coast_encoding'] = coast_encoding
    data['impl'] = dict(paint=impl[0], mesh=impl[1])
    data['pins'] = dict(
                        coast_json_sha256=hashlib.sha256((out/'coast.json').read_bytes()).hexdigest(),
                        etopo_xz_sha256=C['P1_integrity']['xz_sha256'])
    page = TEMPLATE.read_text(encoding='utf-8')
    blob = json.dumps(data, ensure_ascii=False, sort_keys=True).replace('</', '<\\/')
    for token, value in (('__GEO08B_DATA__', blob), ('__THREE_SRC__', html.escape(three_src, quote=True))):
        if page.count(token) != 1:
            raise ValueError('template token '+token)
        page = page.replace(token, value)
    (out/'index.html').write_text(page, encoding='utf-8')
    return data['checksum']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', type=pathlib.Path, required=True)
    ap.add_argument('--out', type=pathlib.Path, required=True)
    ap.add_argument('--three-src', default=CDN_THREE, help='three.js r128 UMD build URL or relative file name')
    ap.add_argument('--heights-encoding', default='rgb16-webp', choices=('rgb16', 'rgb16-webp', 'delta16'))
    ap.add_argument('--coast-encoding', default='delta', choices=('abs', 'delta'))
    ap.add_argument('--paint', default='fast', choices=('ref', 'fast'))
    ap.add_argument('--mesh', default='fast', choices=('ref', 'fast'))
    a = ap.parse_args()
    print(json.dumps(dict(checksum=build(a.run, a.out, a.three_src, a.heights_encoding, a.coast_encoding, (a.paint, a.mesh)), files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(a.out.iterdir())})))


if __name__ == '__main__':
    main()
