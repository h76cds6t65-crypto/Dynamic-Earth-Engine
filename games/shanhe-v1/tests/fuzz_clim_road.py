"""改過氣候以後，路壞得快慢也跟著變：兩種語言算出來的路要一樣。用法：python3 -m tests.fuzz_clim_road | node tests/check_clim_road.js"""
import json
from pathlib import Path
from src import climate_candidate as K, road_candidate as RD, world_candidate as X
from src.tech_rules_candidate import KEYS, NODES
from tests.fuzz_march import dig
if __name__ == '__main__':
    P = Path(__file__).resolve().parents[1] / 'page'; W = X.load(P); way = json.loads((P / 'way.json').read_text('utf-8'))['l']; L = [dict(a=-3000, b=3000, p=900, w=['lat', 280, 480]), dict(a=0, b=1500, p=-600, w=['at', 300, 1500])]
    R0 = RD.Roads(W, way); a = [dig(x) for x in R0.S]; W.clim = K.load(P, L); R = RD.Roads(W, way); b = [dig(x) for x in R.S]
    # 雨多的地方，同一年路面平均比較差
    q = R.tick(1200) if hasattr(R, 'tick') else 500
    print(json.dumps(dict(keys=KEYS, names={k: NODES[k]['name'] for k in KEYS}, L=W.clim.L, S=b, diff=sum(x != y for x, y in zip(a, b)), log=dig(R.log)), ensure_ascii=False))
