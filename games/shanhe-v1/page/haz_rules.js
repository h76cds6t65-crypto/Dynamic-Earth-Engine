/* 天災：規則和說明段落的互動。規則和 disaster_rules_candidate.py 逐步相同，全用整數 */
(() => {
  const fl = Math.floor,
    mn = Math.min,
    mx = Math.max,
    P = {"GEN": 30, "HEAL": 90, "HEAL_HUB": 45, "MOUTH": 5, "RUSH": 350, "STARVE": 60, "LEAN": 130, "EDGE": 200, "WORST": 220, "FLEE": 90, "BACK": 600, "ROOM": 30, "IMMUNE": 700, "FADE": 60, "WARM": 70, "COLD": 1400, "PLOUGH": 4000, "REBUILD": 50, "KEEP": 1000, "MEND": 20, "MEND_HUB": 8, "NEED": 930, "POT": 2500, "DEBT": 1500, "GRAIN": 5, "REACH": 120, "NEGLECT": 1500, "TRUST": 860, "AGE": 800, "SPARK": 4000, "RUST": 60, "ANGER": 250},
    QD = [0, 0, 0, 0, 0, 0, 0, 5, 150, 2200, 10000, 22000, 32000],
    DR = [0, 0, 0, 60, 160, 400, 1000, 2500, 6200, 15600, 30000, 35000],
    CUT = {"quake": 800, "wave": 900, "slide": 1000, "erupt": 900, "cold": 350, "storm": 800, "flood": 900, "drought": 450, "locust": 300, "plague": 1000, "fire": 700, "solar": 800},
    GD = {"hut": ["茅屋和帳篷，倒了也壓不死多少人", null, {"quake": 200, "fire": 500}], "brick": ["磚瓦房，倒下來很要命", "brick", {"quake": 1000, "fire": 1000}], "earth": ["夯土牆和窯洞，屋頂又厚又重，一塌就整個埋住", "earth", {"quake": 4000, "fire": 500}], "wood": ["木頭和竹子的房子，搖了會晃，不容易整片壓下來", "wood", {"quake": 200, "fire": 1000}], "concrete": ["鋼骨水泥，可是沒照耐震的規矩蓋", "frame", {"quake": 60, "fire": 350}], "code": ["房子照耐震的規矩蓋", "net", {"quake": 30, "fire": 60}], "dyke": ["修堤、挖水道", "water", {"flood": 700, "storm": 850}], "dam": ["水庫和水文站", "electric", {"flood": 100}], "radio": ["廣播叫大家先走", "electric", {"storm": 800, "wave": 600, "erupt": 100}], "alarm": ["衛星看著，警報傳到每個人手上", "net", {"storm": 40, "wave": 150, "erupt": 20, "flood": 20, "fire": 40}], "isolate": ["外來的船和人先隔離四十天", "ship", {"plague": 800}], "sewer": ["自來水和下水道", "steam", {"plague": 250}], "vaccine": ["疫苗和抗生素", "electric", {"plague": 25}], "gene": ["幾週就做得出新疫苗", "net", {"plague": 6}]},
    LAST = [0, 1000, 1800, 2400, 2800, 3100, 3300, 3400],
    WORTH = [[null, 60], ['brick', 300], ['ship', 450], ['steam', 900], ['electric', 2600], ['net', 5200]],
    has = (t, k) => (t.has ? t.has(k) : t.includes(k));
  const lg = (n) => {
      if (n <= 0) throw new Error('要大於零');
      const b = BigInt(n.toString(2).length - 1);
      let x = (BigInt(n) << 20n) >> b,
        r = b * 1024000n,
        s = 512000n;
      for (let i = 0; i < 10; i++) {
        x = (x * x) >> 20n;
        if (x >= 2n << 20n) (x >>= 1n), (r += s);
        s /= 2n;
      }
      return Number(r / 1024n);
    },
    ramp = (t, x, u = 100) => {
      if (x <= 0) return t[0];
      const i = fl(x / u),
        f = x % u;
      return i >= t.length - 1 ? t.at(-1) : t[i] + fl(((t[i + 1] - t[i]) * f) / u);
    },
    shake = (m, km) => mx(0, mn(1200, 13 * m + 536 - fl((6931 * lg(km * km + 225)) / 100000))),
    rupture = (m) => {
      const t = { 60: 12, 65: 25, 70: 49, 75: 97, 80: 190, 85: 375, 90: 740 },
        a = mx(60, mn(90, fl(m / 5) * 5)),
        b = mn(90, a + 5);
      return t[a] + fl(((t[b] - t[a]) * mx(0, mn(5, m - a))) / 5);
    },
    runup = (m, km) => (m < 75 || km > 3000 ? 0 : fl(((300 + (m - 75) * 110) * 250) / (250 + mx(0, km)))),
    surge = (w, sh, tide = 0) => {
      const a = fl((mx(0, w - 30) * (1000 + 2 * sh)) / 470);
      return a ? mx(0, a + tide) : 0;
    },
    ash = (v, km) => {
      const r = { 5: 12, 6: 30, 7: 80 }[v] || 0,
        h = fl(r / 2);
      return !r || km >= r * 4 ? 0 : km <= h ? 1000 : fl((1000 * (r * 4 - km) ** 2) / (r * 4 - h) ** 2);
    },
    chill = (v, n) => fl((({ 6: 100, 7: 280 })[v] || 0) * (300 + n) / 1000),
    dry = (s, core, rain) => mn(950, fl((fl(({ 1: 640, 2: 800, 3: 930 }[s] * core) / 1000) * (520 + (rain >= 400 ? 1000 - rain : 500 + fl(rain / 4)))) / 1000)),
    guard = (k, t) => {
      let b = 1000,
        h = null;
      for (const g in GD) {
        const [, need, e] = GD[g];
        if (k in e && (need === null || has(t, need)) && (k === 'quake' || k === 'fire' || e[k] <= b)) (b = e[k]), (h = g);
      }
      return [b, h];
    },
    crush = (l, t) => fl((ramp(QD, l) * guard('quake', t)[0]) / 1000),
    drown = (cm, low, t, k = 'storm') => fl((fl(((k === 'wave' ? fl(mx(0, mn(40000, (cm - 200) * 60)) / 14) : ramp(DR, cm)) * low) / 1000) * guard(k, t)[0]) / 1000),
    gale = (w, t) => fl((fl((mx(0, w - 50) * 3) / 10) * guard('storm', t)[0]) / 1000),
    blaze = (l, town, t) => fl((fl((mx(0, l - 700) * 30 * town) / 1000) * guard('fire', t)[0]) / 1000),
    breach = (s, pl, t) => fl((fl(({ 1: 570, 2: 2140, 3: 12900 }[s] * pl) / 1000) * guard('flood', t)[0]) / 1000),
    sick = (fresh, luck, im, t) => fl((fl((fl(((fresh ? 40000 : 4000) * luck) / 1000) * (1000 - im)) / 1000) * guard('plague', t)[0]) / 1000),
    fade = (i, y) => (y < P.FADE ? fl((i * 1000) / mx(1000, 1000 + fl((1000 * y) / P.FADE))) : fade(fl(i / 2), y - P.FADE)),
    store = (t, st, lgue) => {
      let s = 50 + (has(t, 'water') ? 30 : 0) + (lgue ? 30 : 0);
      if (st && has(t, 'write')) s = mx(s, 120 + (has(t, 'paper') ? 40 : 0));
      for (const [k, v] of [['steam', 180], ['electric', 500], ['net', 1000]]) if (has(t, k)) s = v;
      return s;
    },
    haul = (loads, ppl, t, safe, aid = 0) => {
      const r = P.RUSH * (has(t, 'rail') ? 2 : 1) * (has(t, 'electric') ? 8 : 1) * (has(t, 'net') ? 5 : 1);
      return mn(1000, fl((fl(fl((loads * r * 2) / P.MOUTH) / mx(1, ppl)) * safe) / 1000) + aid);
    },
    hunger = (lost, y, kept, br) => {
      const s = mx(0, fl((mx(0, lost - br) * LAST[mn(7, y)]) / 1000) - kept);
      return [s, mn(P.WORST, fl((P.STARVE * s * s) / 1e6) + fl((P.LEAN * mx(0, s - P.EDGE)) / 1000)) * 100, mn(300, fl((P.FLEE * s) / 1000))];
    },
    outage = (l, t) => (has(t, 'electric') ? fl((l * (has(t, 'net') ? 20 : 45)) / 1000) : 0),
    damage = (l, t) => {
      let w = 60;
      for (const [k, v] of WORTH) if (k === null || has(t, k)) w = v;
      return fl((w * l) / 1000);
    },
    levee = (s, silt, pl, od = 1000) => {
      const a = fl(({ 1: [40, 80, 220], 2: [2, 4, 9], 3: [0, 2, 5] }[s][silt - 1] * (1000 + fl((fl((P.PLOUGH * pl) / 1000) * silt) / 3))) / 1000);
      return fl((a * (1000 + fl((P.NEGLECT * (1000 - od)) / 1000))) / 1000);
    },
    heal = (s, y, l, slow = P.HEAL, fast = P.HEAL_HUB) => {
      if (s === 1000 || y <= 0) return s;
      const tau = slow - fl(((slow - fast) * mn(1000, l)) / 1000);
      let g = 1000 - s;
      for (let i = fl(y / 5); i > 0; i--) g = g > 0 ? fl((g * tau) / (tau + 5)) : -fl((-g * tau) / (tau + 5));
      return 1000 - g;
    },
    mend = (s, y, l) => heal(s, y, l, P.MEND, P.MEND_HUB),
    cut = (k, h) => mn(900, fl((mx(0, h) * CUT[k]) / 1000)),
    income = (p, u, t) => fl((fl((1000 * p) / mx(1, u)) * (600 + fl((400 * t) / 1000))) / 1000),
    purse = (pot, got, y) => mx(-P.DEBT, mn(P.POT, pot + (got - P.NEED) * y)),
    relief = (pot, od, want) => {
      if (want <= 0 || pot <= 0 || od < 300) return [0, 0];
      const c = want * P.GRAIN,
        s = mn(1000, fl((pot * 1000) / c));
      return [s, fl((c * s) / 1000)];
    },
    anger = (d, u) => mn(450, d * 3 + fl(u / 2)),
    calm = (od, age, pot, tax = 1000) => {
      const aim = P.TRUST - mn(250, fl((age * P.AGE) / 1000)) - (pot < 0 ? mn(200, fl(-pot / 5)) : 0) - fl((tax - 1000) / 4),
        d = mx(50, mn(1000, aim)) - od;
      return od + (d >= 0 ? fl(d / 8) : -fl(-d / 8));
    },
    topple = (od, age, modern = false) => {
      const a = P.SPARK + P.RUST * mn(400, age) + fl(((1000 - od) ** 2 * P.ANGER) / 1000);
      return modern ? fl(a / 2) : a;
    },
    ruin = (od, luck) => {
      if (od >= 550) return [luck % 4, luck % 20, 850];
      const g = 550 - od;
      return [5 + fl((g * (200 + luck)) / 30000) * 5, 30 + fl((g * (300 + luck)) / 2000), 700 - fl((g * 6) / 10)];
    };
  (typeof window === 'undefined' ? globalThis : window).Haz = { P, GD, QD, DR, LAST, CUT, WORTH, lg, ramp, shake, rupture, runup, surge, ash, chill, dry, guard, crush, drown, gale, blaze, breach, sick, fade, store, haul, hunger, outage, damage, levee, heal, mend, cut, income, purse, relief, anger, calm, topple, ruin };
})();
