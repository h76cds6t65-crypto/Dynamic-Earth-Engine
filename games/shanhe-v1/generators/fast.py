"""算得最多的幾段，抽出來放在一起。Python 用 numpy，網頁用 fast.js 裡手寫的同名函式，兩邊結果要一樣。
貨的數量一律取到 1/1024 馱、欠的帳取到 1024 的倍數，加總就不受先後影響。"""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra


def paths(I, J, W, n):
    """每一縣到每一縣最短的路，和路上的前一站。"""
    return dijkstra(csr_matrix((W, (I, J)), (n, n)), return_predecessors=True)


def gravity(mm, dist, L, diff, lv, gap, tz, scale):
    """兩縣之間一年幾馱：人多、離得近、出產不同、會做的東西差得多，貨就多。"""
    a = np.array(mm, float) ** .72
    L = np.array(L, float)
    lv = np.array(lv, float)
    tz = np.sqrt(np.array(tz, float))
    L = np.minimum(L[:, None], L[None, :])
    g = 1 + gap * np.minimum(np.abs(lv[:, None] - lv[None, :]), 2)
    f = np.outer(a, a) * diff * g * np.exp(-dist / L) / (1 + dist / 60) * 7 * scale * np.outer(tz, tz)
    np.fill_diagonal(f, 0)
    f[f < 1.5] = 0
    return np.floor(f * 1024) / 1024


def carry(f, dist, pre, n, edges):
    """貨沿最短的路走，路過的縣也經手。回傳 (每縣路過幾馱, 每段路幾馱)。"""
    thru, E = np.zeros(n), {}
    for i in range(n):
        acc = f[i].copy()
        for j in np.argsort(-dist[i], kind='stable').tolist():
            if j == i or acc[j] <= 0:
                continue
            k = int(pre[i, j])
            if k < 0:
                continue
            v = float(acc[j])
            if edges:
                e = (min(j, k), max(j, k))
                E[e] = E.get(e, 0.) + v / 2
            if k != i:
                thru[k] += v / 2
                acc[k] += v
    return thru, E


def favour(f, lg, mi, toll=.25, same=.1):
    """同盟免稅，用同一種錢省事：貨變多一點。回傳 (貨, 每縣合計)。"""
    lg, mi = np.array(lg), np.array(mi)
    f1 = f * (1 + toll * ((lg[:, None] == lg[None, :]) & (lg[:, None] >= 0))) * (1 + same * ((mi[:, None] == mi[None, :]) & (mi[:, None] >= 0)))
    f1 = np.floor(f1 * 1024) / 1024
    return f1, np.maximum(f1.sum(1), 1e-9)


def pool(X, g, k):
    """每一列照對方屬於哪一群加起來。g 是每縣的群，-1 不算。回傳 n × k"""
    g = np.array(g)
    o = np.zeros((X.shape[0], k))
    for i in range(k):
        o[:, i] = X[:, g == i].sum(1)
    return o


def pool2(X, g, k, a, b):
    """群和群之間的合計。a、b 是哪幾列、哪幾行算進去（0 或 1）。回傳 k × k"""
    y = pool(X * np.array(a, float)[:, None] * np.array(b, float)[None, :], g, k)
    g = np.array(g)
    return np.array([y[g == i].sum(0) for i in range(k)])


def settle(f1, S1, thru, v, stg, S, w0, budget):
    """結帳：買貴的賣便宜的，差額要付錢；過路的地方抽一點。銀行之間互相劃帳，不用搬金屬。
    回傳 (每縣每種金屬剩多少, 每縣淨收入)。"""
    ow = np.maximum(0, f1 / 2 * (v[None, :] - v[:, None])) * 30 * 1e6 + f1 / S1[None, :] * (thru * .04 * v * 30 * 1e6)[None, :]
    np.fill_diagonal(ow, 0)
    ow = np.floor(ow / 1024) * 1024
    stg = np.array(stg)
    bank = (stg[:, None] >= 6) & (stg[None, :] >= 6)
    bk = np.where(bank, ow, 0)
    net = bk.sum(0) - bk.sum(1)
    ow = np.where(bank | (stg[None, :] < 2), 0, ow)
    hv = np.floor(S * budget / 1000)
    r = ow / np.maximum(np.maximum(ow.sum(1), (hv * w0).sum(1)), 1e-9)[:, None]
    S = S.copy()
    for i in range(S.shape[1]):
        pay = np.floor(hv[:, i][:, None] * r)
        a, b = pay.sum(1), pay.sum(0)
        S[:, i] += b - a
        net += (b - a) * w0[:, i]
    return S, net


def alike(X, k, tales):
    """每一縣和第 k 縣有幾分像：信仰、傳說、話、圖、字各幾分（千分比，-1 是沒得比），還有兩邊合起來幾則傳說（有上限）。"""
    f, t, th, l, fam, p, ph, s = X
    o = [np.minimum(f, f[k]).sum(1)]
    any_, both = th | th[k], th & th[k]
    a = any_.sum(1)
    o.append(np.where(a > 0, ((400 + 600 * (t == t[k]).sum(2) // 7) * both).sum(1) // np.maximum(a, 1), -1))
    few = np.minimum(a, tales)
    o.append(np.where(l == l[k], 1000, np.where(fam == fam[k], 450, 0)))
    a, z = np.zeros(len(l), int), np.zeros(len(l), int)
    for m in range(len(p)):
        a += ph[:, m] | ph[k, m]
        z += 1000 * (p[m] == p[m][k]).sum(1) // p[m].shape[1] * (ph[:, m] & ph[k, m])
    o.append(np.where(a > 0, z // np.maximum(a, 1), -1))
    o.append(np.where((s < 0) & (s[k] < 0), -1, np.where(s == s[k], 1000, 0)))
    return o, few
