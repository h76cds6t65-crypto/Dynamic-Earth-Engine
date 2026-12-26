"""改了氣候以後七千年重算一次：Python 和網頁各跑一次，整份結果的雜湊要相同。用法：python3 -m tests.fuzz_clim_history 0 1 2 | node tests/check_clim_history.js（一組約四十秒）"""
import hashlib, json, sys
from pathlib import Path
from src import climate_candidate as K, disaster_engine_candidate as G
SETS = [[], [dict(a=1300, b=1850, t=8)], [dict(a=-2200, b=-1900, t=-5, p=-350, w=['lat', 280, 480]), dict(a=2030, b=3000, t=30, p=80)], [dict(a=900, b=1400, t=-25, p=-200)]]
def dig(o): return hashlib.sha256(json.dumps(o, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()).hexdigest()
if __name__ == '__main__':
    P = Path(__file__).resolve().parents[1] / 'page'; W = G.World(json.loads((P / 'haz_world.json').read_text('utf-8'))); o = []
    for i in map(int, sys.argv[1:] or '123'):
        J = G.run(W, dict(clim=K.load(P, SETS[i]), off=['tech'])); o.append(dict(L=SETS[i], h=dig(J), n=len(J['ev']), st=len(J['st'])))
    print(json.dumps(o))
