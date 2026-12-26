"""親手操縱：角度表、工具、對手、動物的數字和文字。產生 content/hand/hand.json。用法：python3 -m tools.hand_content
長度公釐，時間一拍是二十分之一秒，角度一圈 4096。數字是遊戲的假設。"""
import json, math, pathlib
Q = 256
SIN = [round(math.sin(i * math.pi / 2 / Q) * 10000) for i in range(Q + 1)]
ATN = [round(math.atan(i / Q) * 4096 / (2 * math.pi)) for i in range(Q + 1)]
def t(n, r, d, up, hit, back, gd=0, **x): return dict(n=n, r=r, d=d, up=up, hit=hit, back=back, gd=gd, **x)
# r 搆得到多遠；d 四個方向（左、右、上、刺）的力道；up 舉起來要幾拍才有全力；hit 第幾拍打到；back 收回來幾拍；gd 0 不能擋、1 要擋對方向、2 盾牌哪邊都擋
TOOL = {
 '': t('空手', 1150, [6, 6, 6, 8], 4, 3, 5), 'spear': t('長矛', 2700, [16, 16, 20, 34], 9, 4, 8, 1), 'blade': t('刀和盾', 1650, [25, 25, 30, 18], 7, 3, 6, 2), 'bow': t('弓', 0, [0, 0, 0, 40], 18, 1, 8, shot=1),
 'staff': t('木棍', 2100, [16, 16, 20, 18], 7, 3, 6, 1), 'hoe': t('鋤頭', 1700, [10, 10, 16, 8], 8, 4, 8), 'axe': t('斧頭', 1500, [22, 22, 26, 6], 9, 4, 8), 'hammer': t('鎚子', 1350, [12, 12, 20, 6], 7, 3, 7), 'sickle': t('鐮刀', 1500, [14, 14, 10, 6], 5, 3, 5), 'net': t('漁網', 0, [0, 0, 0, 0], 12, 2, 14, shot=2), 'torch': t('火把', 1300, [6, 6, 6, 6], 5, 3, 6), 'brush': t('筆', 1100, [2, 2, 2, 2], 3, 2, 3), 'lever': t('把手', 1300, [2, 2, 2, 2], 5, 3, 5), 'crook': t('趕羊的長棍', 2200, [6, 6, 6, 6], 5, 3, 6)}
DIR = ['左', '右', '上', '前']
FOE = {'foot': dict(hp=70, rg=2300, sk=38), 'lead': dict(hp=110, rg=2100, sk=62), 'bow': dict(hp=48, rg=1500, sk=22), 'spar': dict(hp=60, rg=2100, sk=40)}
AN = {'deer': dict(n='鹿', v=7400), 'sheep': dict(n='羊', v=2500), 'thief': dict(n='偷東西的人', v=4300), 'fish': dict(n='魚群', v=0)}
LOAD = {'water': dict(n='一桶水', k=66, sp=1), 'sheaf': dict(n='一捆稻子', k=72), 'crate': dict(n='一箱貨', k=60), 'stone': dict(n='一塊石頭', k=52), 'plank': dict(n='一塊木板', k=62), 'coal': dict(n='一簍炭', k=66), 'bowl': dict(n='一碗供品', k=80, sp=1), 'meat': dict(n='一塊肉', k=74), 'books': dict(n='一疊本子', k=80), 'med': dict(n='一盆熱水', k=72, sp=1)}
d = dict(schema=1, note='親手操縱的資料。由 tools/hand_content.py 產生，不要直接改。', sin=SIN, atn=ATN, run=3600, dash=5700, arc=[500, 500, 900, 960], tool=TOOL, dir=DIR, foe=FOE, an=AN, load=LOAD)
if __name__ == '__main__':
    p = pathlib.Path(__file__).resolve().parent.parent / 'content/hand/hand.json'; p.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('},"', '},\n"'), 'utf-8'); print(p.stat().st_size)
