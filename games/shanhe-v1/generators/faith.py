"""蓮燈信仰的傳播：從恆原一座都城出發，沿路一代一代傳。imagery.py 和 lore.py 共用同一份，免得兩邊對不上。"""
YEAR = -320


def wave(adj, F, P, h01):
    """回傳 {縣: (哪一年傳到, 從哪一縣)}。adj 是相鄰和往來程度，h01 是固定的抽籤。"""
    s = max((c for c in range(len(P)) if F[c] == 3), key=lambda c: P[c]['p'] or 0)
    FA, fr, y = {s: (YEAR, -1)}, [s], YEAR
    while y < 1500:
        y += 20
        nx = []
        for c in fr:
            for j, w in sorted(adj[c].items()):
                if j in FA:
                    continue
                if h01('faith', c, j, y) < w * (330 if F[c] == F[j] else 210) // 1000:
                    FA[j] = (y, c)
                    nx.append(j)
        fr = [c for c in fr + nx if any(j not in FA for j in adj[c])]
    return FA
