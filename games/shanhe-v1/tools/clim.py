"""氣候的底：每一縣十二個月多熱、下多少雨，還有六千年來冷暖怎麼變。

用法：python3 -m tools.clim 原始資料夾 page
原始資料夾裡要有四樣，都是公開的：
  cru/tif files/…            CRU CL 2.0（New 等 2002），1961 到 1990 年的月平均，十角分一格。用氣溫、下雨幾天、結霜幾天
  gpcp.nc                    GPCP 2.3 月降水長期平均（NOAA），兩度半一格
  temp12k/…csv               Kaufman 等 2020，過去一萬兩千年各緯度帶的氣溫，三種做法各五百個成員
  PAGES2k.txt、HadCRUT5.csv  PAGES2k 2019 的兩千年全球氣溫；HadCRUT5 的一八五〇年以後
寫出 page/climate.json（規則用，整數）和 page/clim.webp（地圖上的底圖，十二個月的冷熱和雨）。
雨量只有兩度半一格，太粗，所以照「下雨幾天」細分到十角分：同一大格裡，雨天多的地方分到的雨也多。
"""
import csv, json, sys
from pathlib import Path
import cv2, numpy as np, scipy.io, scipy.ndimage as nd, tifffile

NX, NY = 2160, 1080
def ch(v): return chr(35 + v)
def two(v): v = max(0, min(8099, int(v))); return ch(v // 90) + ch(v % 90)
def grid(p, k):
    """一張十角分的月平均，左上角是西經 180、北緯 90。沒有資料的地方用最近的補。"""
    f = tifffile.TiffFile(p); g = f.pages[0]; a = g.asarray().astype('f4'); t = g.tags['ModelTiepointTag'].value; s = g.tags['ModelPixelScaleTag'].value[0]; o = np.full((NY, NX), np.nan, 'f4')
    y, x = round((90 - t[4]) * 6), round((t[3] + 180) * 6); a = np.where((a > -1e4) & np.isfinite(a), a, np.nan); h, w = a.shape; assert abs(s - 1 / 6) < 1e-3, s; o[y:y + h, x:x + w] = a[:NY - y, :NX - x]; return o * k
def fill(a):
    i = nd.distance_transform_edt(np.isnan(a), return_distances=False, return_indices=True); return a[tuple(i)]
def curve(src):
    """每十年一個，百分之一度，零是一八五〇到一九〇〇年的平均。兩條：北緯三十度以南、以北。"""
    bands = {}
    for k, f in (('0to30', 0), ('30to60', 1)):
        S = []
        for n in (f'DCC/{k}500-6bands.csv', f'CPS/{k}500-6bands-100yr2kwindow.csv', f'PaiCo/globalPaico500Rescaled{k}.csv'):
            R = list(csv.reader(open(src / 'temp12k' / n))); i = R[0].index('binAges'); d = {float(r[i]): np.array([float(v) if v not in ('NA', 'NaN', '') else np.nan for v in r[i + 1:]]) for r in R[1:]}; S.append(d)
        ages = [a for a in range(0, 6200, 100)]; med = []
        for a in ages: med.append(float(np.nanmedian(np.concatenate([d[min(d, key=lambda q: abs(q - a))] for d in S]))))
        bands[f] = (1950 - np.array(ages, 'f8'), np.array(med))
    P = [l.split() for l in open(src / 'PAGES2k.txt') if l[:1].isdigit()]; py = np.array([float(l[0]) for l in P]); pv = np.array([float(l[2]) for l in P])   # 對 1961–1990
    H = {}
    for r in csv.DictReader(open(src / 'HadCRUT5.csv')): H.setdefault(int(r['Time'][:4]), []).append(float(r['Anomaly (deg C)']))
    hy = np.array(sorted(y for y in H if len(H[y]) == 12)); hv = np.array([np.mean(H[y]) for y in hy]); h0 = hv[(hy >= 1850) & (hy <= 1900)].mean(); ref = -h0    # 1961–1990 比十九世紀後半暖多少
    sm = lambda v, k: nd.uniform_filter1d(v, k, mode='nearest'); Y = np.arange(-4000, 3001, 10); out = []
    p31, p101 = sm(pv, 21), sm(pv, 101)
    for f, (x, v) in bands.items():
        base = np.interp(1880, x[::-1], v[::-1]); lo = np.interp(Y, x[::-1], v[::-1]) - base; o = []
        for y, a in zip(Y, lo):
            if 1 <= y < 1850: a = a + (np.interp(y, py, p31) - np.interp(y, py, p101)) * (1.0, 1.3)[f]        # 百年一格看不到的起伏，用兩千年那一份補
            if y >= 1850: b = np.interp(y, hy, sm(hv, 11)) - h0 if y <= 2020 else min(2.5, (y - 1900) * 1.2 / 126); a = b
            o.append(round(a * 100))
        out.append(o)
    return out, round(ref * 100)
# 季風的邊緣比現在濕多少（千分之幾）。照華北湖泊花粉推的雨量簡化成十幾個點，中間拉直線
WET = [(-4000, 280), (-3300, 250), (-2600, 180), (-2250, 120), (-2150, -60), (-1950, -40), (-1700, 110), (-1100, 60), (-800, 20), (0, 20), (400, -20), (700, 40), (1000, 40), (1250, 10), (1450, -40), (1650, -60), (1850, -20), (1900, 0), (3000, 0)]
def main(src, page):
    src, page = Path(src), Path(page); W = json.loads((page / 'world.json').read_text('utf-8')); H = json.loads((page / 'history.json').read_text('utf-8')); n = len(W['P'])
    T = [fill(grid(src / f'cru/tif files/temperature/tmp_{m}.tif', 1)) for m in range(1, 13)]; R = [fill(grid(src / f'cru/tif files/wet days/rd0_{m}.tif', 1)) for m in range(1, 13)]; F = [fill(grid(src / f'cru/tif files/ground frost frequency/frs_{m}.tif', 1)) for m in range(1, 13)]
    g = scipy.io.netcdf_file(src / 'gpcp.nc'); P0 = np.array(g.variables['precip'][:], 'f4').copy(); la, lo = np.array(g.variables['lat'][:]).copy(), np.array(g.variables['lon'][:]).copy(); P0[(P0 < 0) | (P0 > 200)] = np.nan
    if la[0] < la[-1]: P0 = P0[:, ::-1]
    P0 = np.roll(P0, 72, 2) if lo[0] >= 0 else P0; DAY = (31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31); P = []
    for m in range(12):
        c = cv2.resize(fill(P0[m]) * DAY[m], (NX, NY), interpolation=cv2.INTER_CUBIC); r = np.maximum(R[m], .15); k = cv2.blur(r, (15, 15), borderType=cv2.BORDER_REPLICATE); P.append(np.maximum(0, c) * np.clip((r / k) ** 1.2, .25, 3.2))
    J = dict(schema=1, src='CRU CL 2.0（New 等 2002）；GPCP 2.3（NOAA）；Temperature 12k（Kaufman 等 2020，CC BY 4.0）；PAGES2k 2019；HadCRUT5', note='t p f：每縣十二個月，兩個字一個數；t 是十分之一度加 500，p 是毫米，f 是結霜幾天乘十。c：每十年一個，百分之一度，零是 1850–1900。wet：季風邊緣多濕，千分之幾', t=[], p=[], f=[], mon=[], lat=[])
    for c in range(n):
        x, y = H['site'][c][0], H['site'][c][1]; i, j = min(NY - 1, int(y / 16384 * NY)), int(x / 32768 * NX) % NX; lat, lon = 90 - y / 16384 * 180, x / 32768 * 360 - 180
        J['t'].append(''.join(two(round(float(a[i, j]) * 10) + 500) for a in T)); J['p'].append(''.join(two(round(float(a[i, j]))) for a in P)); J['f'].append(''.join(two(round(float(a[i, j]) * 10)) for a in F)); J['lat'].append(round(lat * 10))
        b = max(0, 1 - abs(lat - 39) / 9) * max(0, min(1, (lon - 88) / 8, (132 - lon) / 8)); i_ = .7 * max(0, 1 - abs(lat - 22) / 12) * max(0, min(1, (lon - 64) / 5, (90 - lon) / 5)); J['mon'].append(round(1000 * max(.12, b, i_)))
    J['c'], J['ref'] = curve(src); J['wet'] = WET; J['chill'] = json.loads((page / 'haz_world.json').read_text('utf-8'))['chill']; (page / 'climate.json').write_text(json.dumps(J, ensure_ascii=False, separators=(',', ':')), 'utf-8')
    # 地圖的底：東經 66 到 152、南緯 12 到北緯 57，四分之一度一格；左邊三列四行是氣溫，右邊是雨
    y0, y1, x0, x1 = (90 - 57) * 6, (90 + 12) * 6, (66 + 180) * 6, (152 + 180) * 6; w, h = 344, 276; A = np.zeros((h * 3, w * 8), 'u1')
    for m in range(12):
        r, q = divmod(m, 4)
        for k, a in ((0, np.clip((T[m] + 50) * 2.5, 0, 255)), (4, np.clip(np.sqrt(np.maximum(0, P[m])) * 6, 0, 255))): A[r * h:(r + 1) * h, (q + k) * w:(q + k + 1) * w] = np.round(cv2.resize(a[y0:y1, x0:x1], (w, h), interpolation=cv2.INTER_AREA))
    cv2.imwrite(str(page / 'clim.webp'), A, [cv2.IMWRITE_WEBP_QUALITY, 90]); return J
if __name__ == '__main__':
    J = main(*sys.argv[1:3]); print({k: len(v) if hasattr(v, '__len__') else v for k, v in J.items()})
