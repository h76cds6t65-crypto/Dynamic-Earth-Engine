"""人物基因體參考實作：純函式、全整數、可重播。候選，未接入引擎。"""
import hashlib
B32 = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
# (id, 名稱, 表現規則, 等位型別)；q=數量型 0..255，d=離散 0/1
LOCI = [
 ('F01','臉長','add','q'),('F02','臉寬','add','q'),('F03','額高','add','q'),('F04','眉骨','add','q'),
 ('F05','眉形','add','q'),('F06','眼距','add','q'),('F07','眼大小','add','q'),('F08','眼角','add','q'),
 ('F09','眼皮摺','max','q'),('F10','鼻長','add','q'),('F11','鼻寬','add','q'),('F12','鼻樑','add','q'),
 ('F13','鼻尖','add','q'),('F14','顴骨','add','q'),('F15','頰豐','add','q'),('F16','嘴寬','add','q'),
 ('F17','上唇','add','q'),('F18','下唇','add','q'),('F19','下巴長','add','q'),('F20','下巴寬','add','q'),
 ('F21','下顎角','add','q'),('F22','耳大小','add','q'),('F23','耳形','add','q'),('F24','髮捲度','add','q'),
 ('P01','膚色深淺','add','q'),('P02','膚色冷暖','add','q'),('P03','髮黑素','max','q'),('P04','髮紅素','min','q'),
 ('P05','眼色深淺','max','q'),('P06','雀斑','max','q'),
 ('B01','身高','add','q'),('B02','骨架','add','q'),('B03','四肢比例','add','q'),('B04','肌肉傾向','add','q'),
 ('B05','脂肪傾向','add','q'),('B06','嗓音音高','add','q'),
 ('V01','代謝效率','add','q'),('V02','耐熱','add','q'),('V03','耐寒','add','q'),('V04','日照耐受','add','q'),
 ('V05','睡眠需求','add','q'),('V06','生育力','add','q'),('V07','老化速度','add','q'),('V08','免疫傾向','add','q'),
 ('M01','白化','rec','d'),('M02','色覺差異','rec','d'),('M03','乳糖耐受','dom','d'),('M04','凝血偏慢','rec','d'),
]
N = len(LOCI)
MUT_Q, MUT_D = 200, 10          # 每百萬次傳遞

def _h(*parts): return hashlib.sha256('|'.join(map(str, parts)).encode()).digest()

def founder(world, person, pool):
    """pool[id]=(平均, 標準差) 或離散型的萬分比頻率；由聚落族群統計抽樣，標記 synthetic。"""
    g = []
    for lid, _, _, t in LOCI:
        pair = []
        for side in 'MP':
            h = _h(world, 'founder', person, lid, side)
            if t == 'd':
                pair.append(int(int.from_bytes(h[:4], 'big') % 10000 < pool.get(lid, 0)))
            else:
                mean, sd = pool.get(lid, (128, 36))
                pair.append(max(0, min(255, mean + (sum(h[:4]) - 510) * sd // 148)))
        g.append(tuple(pair))
    return tuple(g)

def child(world, birth_id, mother, father):
    """每個基因座由父母各傳一個等位；同一 birth_id 重送必得同一結果。"""
    g = []
    for i, (lid, _, _, t) in enumerate(LOCI):
        pair = []
        for side, parent in (('M', mother), ('P', father)):
            h = _h(world, 'birth', birth_id, lid, side)
            a = parent[i][h[0] & 1]
            roll = int.from_bytes(h[1:5], 'big') % 1_000_000
            if t == 'd': a = 1 - a if roll < MUT_D else a
            elif roll < MUT_Q:
                step = 1 + h[5] % 16
                a = max(0, min(255, a + (step if h[6] & 1 else -step)))
            pair.append(a)
        g.append(tuple(pair))
    return tuple(g)

def express(g):
    out = {}
    for (lid, _, rule, _), (a, b) in zip(LOCI, g):
        out[lid] = {'add': (a + b) // 2, 'max': max(a, b), 'min': min(a, b),
                    'rec': a & b, 'dom': a | b}[rule]
    return out

def encode(g):
    raw = bytes(x for pair in g for x in pair)
    raw += hashlib.sha256(b'DEE1' + raw).digest()[:4]
    n = int.from_bytes(raw, 'big')
    return 'DEE1-' + ''.join(B32[(n >> (5 * i)) & 31] for i in range(159, -1, -1))

def decode(s):
    if not (s.startswith('DEE1-') and len(s) == 165): raise ValueError('format')
    n = 0
    for c in s[5:]: n = n * 32 + B32.index(c)
    raw = n.to_bytes(100, 'big'); body, tag = raw[:96], raw[96:]
    if hashlib.sha256(b'DEE1' + body).digest()[:4] != tag: raise ValueError('checksum')
    g = tuple((body[2*i], body[2*i+1]) for i in range(N))
    if any(t == 'd' and max(p) > 1 for (_, _, _, t), p in zip(LOCI, g)): raise ValueError('allele')
    return g
