"""Build a file:// globe. No external requests or reliance on a localhost server."""
import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import tempfile

from tools.geo08b_globe_page import build

THREE_SHA = '9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2'


def standalone(root, dest):
    base = root/'integration'
    js = (root/'viewer'/'three.min.js').read_bytes()
    if sha256(js).hexdigest() != THREE_SHA:
        raise ValueError('three.js r128 pin')
    license_text = (base/'three-r128-LICENSE.txt').read_text(encoding='utf-8')
    guide = (base/'guide-art.webp').read_bytes()
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)
        total = build(root/'output',out,'three.min.js')
        page = (out/'index.html').read_text(encoding='utf-8')
        files = {name:b64encode((out/name).read_bytes()).decode('ascii')
                 for name in ('heights.webp','heights.png','coast.json')}
    page = page.replace('<script src="three.min.js"></script>',
                        '<script>'+js.decode('utf-8').replace('</script', '<\\/script')+'</script>')
    start = page.index('async function bytes(url, label)')
    end = page.index('\n}', start)+2
    page = page[:start]+"""
const packed = """+json.dumps(files,separators=(',',':'))+""";
async function bytes(url, label) {
  if (!Object.hasOwn(packed,url)) throw new Error('Missing local asset');
  const raw = atob(packed[url]);
  delete packed[url];
  const bytes = new Uint8Array(raw.length);
  for (let i=0; i<bytes.length; i++) bytes[i] = raw.charCodeAt(i);
  return new Blob([bytes], {type:url.endsWith('.json')?'application/json':'image/'+url.split('.').pop()});
}"""+page[end:]
    guide_markup = """<details class="guide"><summary>讀圖指南</summary>
<img alt="高山延伸至海底的示意插畫" src="data:image/webp;base64,"""+b64encode(guide).decode('ascii')+"""">
<small>概念插畫，未參與地形計算。</small>
<p>選「台灣」觀察中央山脈與東側海底的落差。開啟海底起伏，將垂直誇張調到 1×，可以比較山脈相對地球半徑的尺度。</p>
<p>剖面來自最近格點緯線上的 61 個值，換日線兩側連續相接。極點的一整列代表同一個地點。這份平滑模型適合看大尺度地形，不能用於街道高程或淹水判定。</p>
<p>高程由 Fatiando a Terra、NOAA NGDC、GFZ ICGEM 提供。取整為公尺並轉為圖層。
<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>。海岸與冰蓋由 Natural Earth 提供。</p>
<details><summary>Three.js r128 · MIT</summary><p>"""+escape(license_text)+"""</p></details></details>"""
    if page.count('<!-- FIELD_GUIDE -->') != 1:
        raise ValueError('template anchor')
    page = page.replace('<!-- FIELD_GUIDE -->', guide_markup)
    page = page.replace('<meta charset="utf-8">', '''<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'none'; img-src data: blob:; script-src 'unsafe-inline'; style-src 'unsafe-inline'">''')
    dest.write_bytes(page.encode('utf-8'))
    return dict(bytes=dest.stat().st_size, sha256=sha256(dest.read_bytes()).hexdigest(),checksum=total)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('dest',type=Path)
    parser.add_argument('--root',type=Path,default=Path('evidence/geo08b_raw'))
    args = parser.parse_args()
    print(json.dumps(standalone(args.root,args.dest),sort_keys=True))
