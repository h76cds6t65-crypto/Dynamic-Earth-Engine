"""找出真的會走到某個場面的一局（難產、母親過世、孩子沒有活下來），給畫面測試用。存檔是指令紀錄，所以只能找，不能硬改狀態。"""
from src import valley_candidate as V, life_candidate as L
from tests import test_life as TL
HINT = dict(push=0, trans=2483, cut=0, still=4, medead=661, matedead=596, both=2, fever=135, forceps=75)  # 從這裡開始找比較快；規則改了會自動往後找
WANT = dict(push=('iron', 'f', lambda x: x['st'] == 'push' and x['r'] == 1 and not x['hard']), trans=('iron', 'm', lambda x: x['st'] == 'push' and x['pos'] == 'trans' and x['hard'] and not x['dead']), cut=('song', 'f', lambda x: x['st'] == 'cut'), still=('iron', 'f', lambda x: x['st'] == 'name' and x['dead'] and x['mom'] != 'dead'),
    medead=('iron', 'f', lambda x: x['st'] == 'name' and x['mom'] == 'dead' and not x['dead']), matedead=('iron', 'm', lambda x: x['st'] == 'name' and x['mom'] == 'dead' and not x['dead']), both=('iron', 'f', lambda x: x['st'] == 'name' and x['inside']), forceps=('clean', 'f', lambda x: x['st'] == 'push' and x['stuck'] and x['hard'] and not x['dead'] and 'forceps' in L.lab_opts(x)), fever=('iron', 'm', None))
KIT = dict(cut=['moxa', 'cloth'], forceps=['tub', 'boil', 'forceps'])
def run(seed, era, sex, stop, kit=None):
    m = TL.made(home='B', sex=sex, likes='m' if sex == 'f' else 'f'); m['mate']['sex'] = m['likes']; g = V.Game(seed, 'me', (), None, m, dict(k=era, die=1)); i = next(i for i, p in g.s['preg'].items() if p['m'] in ('me', 'mate'))
    for k in kit or L.T['eras'][L.EK.index(era)]['tools'][:2]: TL.go(g, 'prepare', id=i, k=k)
    for _ in range(12):
        if i in g.s['labor']: break
        TL.quiet(g); g.send('step')
    while i in g.s['labor']:
        x = g.s['labor'][i]['x']
        if stop and stop(x): return g
        if x['st'] == 'name':
            if stop: return None
            g.send('labor', dict(id=i, k='name', name='' if x['dead'] else '小河')); g.send('step'); TL.quiet(g); return g if g.s['bed'].get('mate', {}).get('fever') else None
        g.send('labor', dict(id=i, k=L.advice(g.s, i, 0)))
def find(what):
    era, sex, stop = WANT[what]
    for j in range(HINT[what], HINT[what] + 5000):
        g = run(f's{j}', era, sex, stop, KIT.get(what))
        if g: return g
    raise RuntimeError(what)
if __name__ == '__main__':
    import sys
    for k in sys.argv[1:] or WANT: g = find(k); print(k, g.s['seed'], len(g.cmds))
