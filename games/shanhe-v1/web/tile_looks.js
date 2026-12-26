/* 地塊場景裡的人長什麼樣子。同一種隊伍只做幾個樣子，再換顏色。衣服沿用一輩子的那一套，跟著這張地圖的時代換。 */
{
const W = window.VALLEY_DATA.W, LK = window.SagaLooks, hash = t => { let h = 7; for (const c of t) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h >>> 3; };
const dna = t => Valley.founder('tile', t, W.pool), one = (id, sx, y, look, x = {}) => { const w = Cast.who('tl' + ERA + id, { dna: x.dna || dna(id), sex: sx, age: y, look, tool: x.tool, pose: x.pose || 'stand', mood: x.mood }); w.key = 'tl' + ERA + id; Object.assign(w.o, { band: look.band, len: look.len, tieC: look.tieC, size: x.size || (y < 14 ? .56 + y * .031 : 1), ...(x.wed ? { wed: x.wed } : {}), ...(x.marks ? { marks: x.marks } : {}) }); return w; };
let ERA = 'song'; const dress = (so, cls, sx, y, id) => { const l = LK.dress(so, ERA, cls, sx, y, hash(id)); if (l.outfit.kind === 'top') l.outfit = { ...l.outfit, hem: .31 }; return l; }, arm = (c, c2, b) => ({ hair: 'topknot', beard: 'goatee', outfit: { main: c, trim: '#8a7a5a', belt: b, kind: 'work', slim: 1, pat: 'lattice', patC: c2, pants: '#4a4238', boot: '#33291f' } });
const SIDE = [['#2c4f7c', '#6f8fb4', '#8a5a2c', '#27476b'], ['#33292b', '#7a3c34', '#8f2f24', '#7a2620']];
/** so、cls：主人家是哪一種社會和階級 */
function caster(so, cls, era = 'song') {
  ERA = era;
  const F = [['f', 27], ['m', 34], ['f', 44], ['m', 22]], mk = (id, sx, y, x, c = cls) => one(so + c + id, sx, y, dress(so, c, sx, y, so + c + id), { ...(so === 'tribe' && y > 7 ? { marks: y > 17 ? ['brow', sx === 'm' ? 'chin' : 'cheek'] : ['brow'] } : {}), ...x }), boss = { farm: 'lord', town: 'official', tribe: 'head', herd: 'chief', forage: 'common' }[so] || 'lord';
  return (k, i, side) => {
    const D = SIDE[side] || SIDE[0]; if (k === 'folk') return mk('folk' + i, ...F[i % 4]); if (k === 'kid') return mk('kid' + i, i ? 'm' : 'f', i ? 10 : 8); if (k === 'elder') return mk('elder' + i, i ? 'f' : 'm', i ? 66 : 71); if (k === 'band' || k === 'drum') return mk(k, 'm', 38); if (k === 'cook') return mk('cook', 'f', 48); if (k === 'work') return mk('work', 'm', 36, { tool: 'hoe', pose: 'hold' });
    if (k === 'priest') { const w = mk('priest', 'm', 62, { tool: 'slips', pose: 'book', wed: { hat: '#221d1c' } }, boss); return w; } if (k === 'aide') return mk('aide', 'm', 29, { wed: { hat: '#2b2726', plain: 1 } }, boss); if (k === 'bear') return mk('bear', 'm', 31, { tool: 'tray', pose: 'hold' });
    if (k === 'foot') return one('foot' + side + i, 'm', 24 + i * 9, arm(D[0], D[1], D[2]), { tool: { k: 'guard', c: D[3] }, wed: { helm: '#6f747a', plume: D[2] } }); if (k === 'bow') return one('bow' + side, 'm', 27, arm(D[0], D[1], D[2]), { tool: 'bow', wed: { helm: '#7a6a52' } }); if (k === 'horse') return one('horse' + side, 'm', 30, arm(D[3], D[1], D[2]), { tool: { k: 'spear' }, pose: 'hold', wed: { helm: '#7b8086', plume: D[2] } }); if (k === 'lead') return one('lead' + side, 'm', 41, { ...arm(D[0], '#d9b25a', D[2]), outfit: { ...arm(D[0], '#d9b25a', D[2]).outfit, coat: D[2], coatTrim: '#d9b25a' } }, { wed: { helm: '#a88a3f', plume: '#b3261f' } });
    if (k === 'mourn') { const [sx, y] = [['f', 46], ['m', 41], ['f', 24]][i % 3], r = caster.robe || 'white', C = { white: ['#e6e0d0', '#cfc7b2', '#b8ad92'], black: ['#26282b', '#17181a', '#3a3c40'], hide: ['#8a7250', '#6b5638', '#4c3b26'], plain: ['#8d8674', '#6f6958', '#544f42'] }[r], l = dress(so, cls, sx, y, 'mourn' + i); return one('mourn' + r + so + cls + i, sx, y, { ...l, outfit: { ...l.outfit, main: C[0], trim: C[1], belt: C[2], pat: r === 'hide' ? 'hide' : '', patC: C[1], coat: l.outfit.coat ? C[0] : l.outfit.coat, coatTrim: C[1], pants: C[1] } }, { mood: 'sad' }); }
    // 行軍的隊伍：衣服、頭盔、拿的東西跟著這支軍隊的時代（caster.army：k 哪個時代，c 這一國的顏色）
    if (k === 'sold' || k === 'rider' || k === 'porter') {
      const q = caster.army || { k: 3, c: '#2c4f7c' }, e = q.k, mix = (a, b, t) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, '0')).join(''), M = mix(q.c, '#33291f', e > 5 ? .5 : .32), N = mix(q.c, '#e8d8b0', .35), id = k + i + e + q.c, y = k === 'porter' ? 34 + i * 11 : 23 + i * 7;
      if (k === 'porter') return one(id, 'm', y, { ...dress(so, 'labor', 'm', y, id), hair: 'topknot' }, { wed: e > 1 ? { straw: '#c2a35e' } : undefined });
      if (e < 2) return one(id, 'm', y, { hair: i ? 'manlong' : 'short', beard: i ? 'goatee' : undefined, outfit: { main: i ? '#7d6243' : '#8f7350', trim: '#5d472e', belt: '#4a3826', kind: 'work', slim: 1, pat: 'hide', patC: '#5d472e', pants: '#6b5438', boot: '#4a3826' } }, { tool: { k: 'spear' }, pose: 'hold' });
      const base = arm(M, N, e > 5 ? '#3a2f22' : '#8a5a2c'); if (e > 6) Object.assign(base.outfit, { main: mix('#5b6146', M, .18), patC: '#50563e', pat: '', trim: '#474c36', pants: '#50563e' }); else if (e > 5) Object.assign(base.outfit, { pat: '', pants: mix(M, '#1d2026', .4) });
      const hat = e > 6 ? { helm: '#4c5440' } : e > 5 ? { hat: '#23262e' } : e === 2 ? { helm: '#a8813c' } : { helm: '#6f747a', plume: N };
      if (k === 'rider') return one(id, 'm', 29, base, { tool: { k: 'spear' }, pose: 'hold', wed: hat });
      return one(id, 'm', y, base, { tool: e > 5 || e === 5 && i > 0 ? 'gun' : i === 1 && e > 1 ? 'bow' : i === 2 ? { k: 'guard', c: M } : { k: 'spear' }, ...(e > 5 || i !== 1 ? { pose: 'hold' } : {}), wed: hat });
    }
    if (k === 'flag') return mk('flag', 'm', 33); if (k === 'ship') return one('sail' + i, 'm', 23 + i * 8, { ...dress('town', 'labor', 'm', 23 + i * 8, 'sail' + i), hair: 'topknot' }, i === 1 ? {} : { wed: { straw: '#c2a35e' } }); return mk('folk0', 'f', 27);
  };
}
/** 你：從一輩子帶過來的人，或預設的人 */
const me = (m, era = 'song') => { ERA = era; const so = m.so || 'farm', cls = m.cls || 'owner', y = m.y; return one('me' + (m.key || m.nm), m.sx, y, dress(so, cls, m.sx, y, 'me' + m.nm), { dna: m.dna ? Valley.decode(m.dna) : dna('me' + m.nm + (m.key || '')), mood: 'calm', ...(so === 'tribe' && y > 7 ? { marks: ['brow'] } : {}) }); };
window.TileLooks = { caster, me, one };
}
