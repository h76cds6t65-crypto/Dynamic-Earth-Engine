"""把核心、3D 人物、畫面與內容資料合成單一 HTML。用法：python -m tools.build_web page/human.html
地圖 page/index.html 會把這個檔放進同一頁；也可以單獨打開。
3D 程式改過之後，先在 web/body3d 執行 npm install 與 npm run build。"""
import base64, json, pathlib, sys
B = pathlib.Path(__file__).resolve().parent.parent
def build():
    read = lambda n: json.loads((B / 'content/valley' / n).read_text('utf-8'))
    data = dict(W=read('world.json'), EV=read('events.json'), BD=read('bonds.json'), LK=read('looks.json'), TX=read('text.zh-Hant.json'), GD=read('guides.json'), LF=read('life.json'), TL={**json.loads((B / 'content/tile/tile.json').read_text('utf-8')), 'VL': json.loads((B / 'content/tile/valley.json').read_text('utf-8'))}, PL=json.loads((B / 'content/polity/polity.json').read_text('utf-8')), WD=json.loads((B / 'content/world/world.json').read_text('utf-8')), HD=json.loads((B / 'content/hand/hand.json').read_text('utf-8')), WK=json.loads((B / 'content/work/work.json').read_text('utf-8')), SG={k: json.loads((B / 'content/saga' / f'{k}.json').read_text('utf-8')) for k in ('base', 'events', 'alive', 'wed', 'wedstat', 'grow')})
    for so, q in data['SG']['base']['cls'].items():  # 存活表要和社會、階級對得上
        for era, c in q.items(): assert set(data['SG']['alive']['list'].get(so, {}).get(era, {})) == set(c), f'content/saga/alive.json 缺 {so} {era}，先跑 node tests/lives.js 1000 table'
    j = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    body = base64.b64encode((B / 'web/body.bin').read_bytes()).decode()
    s = f'<script type="text/plain" id="body3d-data">{body}</script>\n' + ''.join(f'<script>\n{(B / ("page" if n in ("burg_core.js", "land_core.js") else "web") / n).read_text("utf-8")}</script>\n' for n in ('body3d.min.js', 'life.js', 'core.js', 'fate_core.js', 'portrait.js', 'map.js', 'cast.js', 'link.js', 'folk.js', 'wed_core.js', 'grow_core.js', 'saga_core.js', 'saga_looks.js', 'saga_scene.js', 'saga_wed.js', 'saga.js', 'hand_core.js', 'work_core.js', 'span_core.js', 'burg_core.js', 'land_core.js', 'tile_core.js', 'tile_looks.js', 'big.js', 'hand.js', 'craft.js', 'tile.js', 'polity_core.js', 'polity.js', 'desk.js', 'ui.js'))
    return (B / 'web/page.html').read_text('utf-8').replace('<!--DATA-->', f'<script>window.VALLEY_DATA={j}</script>').replace('<!--SCRIPTS-->', s)
def land():
    """地圖那一頁要用的地形規則表：和 3D 讀的是同一份 tile.json。"""
    t = json.loads((B / 'content/tile/tile.json').read_text('utf-8')); return json.dumps({k: t[k] for k in ('rows', 'cols', 'hgt', 'rgh', 'oct', 'place', 'wild')}, ensure_ascii=False, separators=(',', ':'))
if __name__ == '__main__':
    (B / 'page/land.json').write_text(land(), 'utf-8')
    p = pathlib.Path(sys.argv[1]); p.write_text(build(), 'utf-8'); print(p, p.stat().st_size)
