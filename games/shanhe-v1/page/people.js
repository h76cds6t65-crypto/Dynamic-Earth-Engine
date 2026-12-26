/* 人物：每個地方、每種身分都有一條可重算的傳承線。長相會遺傳、會老，衣著跟著當地科技與地域走。全部虛構。 */
window.People = (() => {
  const h = (a, b = 0) => {
    const v = Math.sin(a * 127.1 + b * 311.7 + 17.3) * 43758.5453;
    return v - Math.floor(v);
  };
  const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
    lerp = (a, b, t) => a + (b - a) * t;
  const ROLE = [
    { id: 'all', n: '全知', c: '#d9a92f', d: '不扮演誰，什麼都看得到，但不能下令' },
    { id: 'lord', n: '主君', c: '#b5341f', d: '看一國：縣數、人口、存糧、誰讀得懂命令' },
    { id: 'mag', n: '縣令', c: '#1f7a80', d: '看一縣：糧、堤、人、消息' },
    { id: 'mer', n: '商人', c: '#a8691c', d: '看路：哪裡走得到、話通不通、糧價' },
    { id: 'far', n: '農家', c: '#5e8430', d: '看一家：幾口人、幾畝田、能撐幾日' },
  ];
  // 稱謂隨時代面貌換，不代表制度必須這樣走
  const TITLE = {
    lord: ['聚落長', '邑君', '國君', '國主', '國主', '總理', '議長', '議席代表'],
    mag: ['長老', '邑宰', '縣令', '縣令', '知縣', '縣長', '縣長', '縣民代表'],
    mer: ['換物人', '行腳商', '行商', '坊主', '船東', '廠商', '經理', '合作社代表'],
    far: ['種粟人', '農人', '農人', '農人', '農人', '農人', '農技員', '生態農'],
  };
  const SUR = '荻磯霜渚雁葦翠墨鶴鷺苔渡岑汀梓綾硯沅',
    GIV = '安明文遠寧平玉石山林川雨雪月星春秋禾竹蘭芷清和信永光天成元',
    TRN = ['塔蘭', '莫可', '薩里', '諾瓦', '卡迪', '尼婭', '貝魯', '奧蘭', '帝沙', '瓦倫', '米拉', '克申', '拉都', '伊姆', '哈勒', '蘇敏'];
  const TRAIT = ['勤記帳', '懂水性', '怕遠行', '識草藥', '守舊', '好奇', '慷慨', '寡言', '善算', '記仇', '愛唱歌', '手巧', '早起', '重諾', '多疑', '好客', '惜物', '膽大'];
  const line = new Map();
  // 一條傳承線：第 g 代的任期、長相種子
  function lineage(c, role) {
    const k = c * 10 + role;
    let L = line.get(k);
    if (L) return L;
    L = [];
    let y = -4120 - h(k, 1) * 25;
    for (let g = 0; y < 3060; g++) {
      const t = 17 + Math.round(h(k, g * 3 + 5) * 19),
        sex = h(k, g * 7 + 2) < (role === 1 ? 0.4 : 0.48) ? 1 : 0,
        born = y - 23 - Math.round(h(k, g * 5 + 3) * 12);
      L.push({ g, a: Math.round(y), b: Math.round(y + t), born: Math.round(born), sex });
      y += t;
    }
    line.set(k, L);
    return L;
  }
  const FE = ['w', 'jaw', 'eye', 'brow', 'nose', 'lip', 'tone', 'brx', 'chk', 'ey'];
  function face(k, g) {
    // 每代六成像上一代
    const f = {};
    FE.forEach((n, i) => {
      let v = h(k * 3.1 + i, 77);
      for (let j = Math.max(0, g - 5); j <= g; j++) v = v * 0.58 + h(k * 3.1 + i, j * 13 + 9) * 0.42;
      f[n] = cl((v - 0.5) * 1.7 + 0.5);
    });
    return f;
  }
  function person(c, role, y, o) {
    const k = c * 10 + role,
      Q = role === 1 ? window.Succ?.line(c) : null, // 主君照權力交接的規則一任一任推；還沒讀進來就用原本的
      L = Q || lineage(c, role);
    let i = L.findIndex((p) => y < p.b);
    if (i < 0) i = L.length - 1;
    const p = L[i],
      prev = L[i - 1],
      next = L[i + 1],
      I = Q ? window.Succ.info(c, p.g) : null,
      elect = Q ? p.rel === 'none' && !['first', 'new', 'war'].includes(p.how) : o.look >= 5 && (role === 1 || role === 2),
      hue = (n) => { // 換了一家就換一個姓：和前一家撞到就再抽
        const f = (v) => API.sur?.(c, h(v, 61), h(v, 67))?.k || SUR[(h(v, 3) * SUR.length) | 0]; let s = k * 31 + n * 57; const o = n > 1 ? f(k * 31 + (n - 1) * 57) : ''; for (let i = 1; i < 7 && f(s) === o; i++) s = k * 31 + n * 57 + i * 1009; return s;
      },
      kk = Q ? hue(p.hs) : elect ? k * 31 + p.g * 57 : k,
      nm = (q) => {
        const s = Q ? (o.look < 0 ? k * 31 + q.g * 57 : hue(q.hs)) : elect || o.look < 0 ? k * 31 + q.g * 57 : k,
          g1 = GIV[(h(k, q.g * 11 + 1) * GIV.length) | 0],
          g2 = GIV[(h(k, q.g * 17 + 4) * GIV.length) | 0];
        const z = API.naming?.(c, q.born, h(k, q.g * 41 + 7), h(k, q.g * 43 + 3)); // 出生那年信什麼，名字就可能帶什麼
        if (o.fam) return TRN[(h(k, q.g * 11 + 1) * TRN.length) | 0] + (z ? '·' + z.s : o.look > 1 ? '·' + TRN[(h(s, 3) * TRN.length) | 0] : '');
        const x = API.sur?.(c, h(s, 61), h(s, 67))?.k || SUR[(h(s, 3) * SUR.length) | 0]; // 姓從祖上的部落來
        if (z) return o.look < 1 ? z.s : x + z.s;
        return o.look < 1 ? g1 + g2 : x + g1 + (h(k, q.g * 19) < 0.6 && g1 !== g2 ? g2 : '');
      };
    const tr = [];
    for (let j = 0; tr.length < 3; j++) {
      const t = (h(k, p.g * 23 + j * 7) * TRAIT.length) | 0;
      if (!tr.includes(t)) tr.push(t);
    }
    return {
      c,
      role,
      g: p.g,
      sex: p.sex,
      age: Math.max(Q ? 3 : 16, Math.round(y - p.born)),
      name: nm(p),
      born: p.born,
      why: API.naming?.(c, p.born, h(k, p.g * 41 + 7), h(k, p.g * 43 + 3))?.t || '',
      sur: !o.fam && o.look > 0 ? ((s) => ((x) => (x ? `${x.k}，${x.t}` : ''))(API.sur?.(c, h(s, 61), h(s, 67))))(Q ? kk : elect ? k * 31 + p.g * 57 : k) : '',
      title: role ? TITLE[ROLE[role].id][Math.max(0, o.look)] : '',
      since: p.a,
      until: p.b,
      prev: prev && { name: nm(prev), rel: I ? I.up : elect ? '前任' : prev.sex ? '母親' : '父親', until: prev.b },
      next: next && { name: nm(next), rel: I ? I.down : elect ? '尚未選出' : next.sex ? '女兒' : '兒子', age: Math.max(0, Math.round(y - next.born)), sure: !I || next.how === 'son', how: I ? next.how : '' },
      heir: I && { tag: I.tag, say: I.say, end: I.end, how: p.how, reg: p.reg && y - p.born < 18 ? p.by : '', path: I.path },
      elect,
      traits: tr.map((t) => TRAIT[t]),
      skill: ['治理', '經營', '說服', '手藝', '學問'].map((n, j) => [n, 3 + Math.round(h(k, p.g * 29 + j * 5) * 12) + ([0, 0, 0, 1, 3][role] === j ? 4 : 0)]),
      f: face(kk, elect && !Q ? 0 : p.g),
      look: Math.max(0, o.look),
      sty: o.sty,
      seed: k * 7 + p.g,
      col: o.col || ROLE[role].c,
    };
  }

  /* ---------- 半身像：100×120 的畫面 ---------- */
  const SKIN = [
    ['#f0cfae', '#cf9f7c'],
    ['#e3b88f', '#b98760'],
    ['#cc9a70', '#9c6d49'],
    ['#a87650', '#7a5136'],
  ];
  const mix = (a, b, t) => {
    const p = (s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)),
      [x, y] = [p(a), p(b)];
    return '#' + x.map((v, i) => Math.round(lerp(v, y[i], t)).toString(16).padStart(2, '0')).join('');
  };
  const CLO = [
    ['#7a5636', '#c9a578', '#e6d2a8'],
    ['#6f5a34', '#b48a3e', '#3f5f54'],
    ['#3a2320', '#a83a28', '#d8b26a'],
    ['#5a7a72', '#e7dcc0', '#2f4640'],
    ['#2f3f5c', '#c89b48', '#7c2f2a'],
    ['#33322f', '#e9e2d2', '#7a4a34'],
    ['#38444f', '#f2f1ec', '#b5522a'],
    ['#e6efe9', '#2f9a78', '#7fc7ae'],
  ];
  function draw(C, p, S = 100, bg = true) {
    if (!p.img && p.l3 && window.Live?.face3) {
      // 3D 的臉還沒到就先畫平面的，到了自動換上
      const f = Live.face3(p, C, S);
      if (f) p.img = f;
    }
    if (p.img) {
      // 正在過的那個人：用人物那一層畫出來的臉
      const k = p.img.width / p.img.height,
        w = Math.max(S, S * 1.2 * k);
      C.drawImage(p.img, (S - w) / 2, 0, w, w / k);
      return;
    }
    const k = S / 100,
      f = p.f,
      L = p.look,
      r = p.role,
      P = (s) => new Path2D(s),
      ink = L > 5 ? '#2a2623' : '#2b1a10';
    C.save();
    C.scale(k, k);
    C.lineJoin = C.lineCap = 'round';
    if (bg) back(C, L, p);
    const st = p.sty,
      ti = st === 2 ? 2.1 : st === 5 || st === 4 ? 1.5 : st === 3 ? 1.1 : 0.55,
      tn = cl(ti + (f.tone - 0.5) * 1.2, 0, 2.98),
      [a, b] = [SKIN[tn | 0], SKIN[(tn | 0) + 1]],
      sk = mix(a[0], b[0], tn % 1),
      sd = mix(a[1], b[1], tn % 1);
    const old = cl((p.age - 38) / 34),
      grey = cl((p.age - 42) / 26),
      hc = mix(st === 3 && h(p.seed, 5) > 0.7 ? '#4a2f1c' : '#1d1614', '#cfcac0', grey * 0.94),
      hl = mix(hc, '#ffffff', 0.13),
      fem = p.sex;
    const W = lerp(12.4, 15.2, f.w) * (fem ? 0.94 : 1.02),
      J = lerp(0.6, 0.84, f.jaw) * (fem ? 0.9 : 1.03),
      cx = 50,
      ty = 27,
      chin = lerp(63.5, 67.5, f.w * 0.4 + f.jaw * 0.6) - (fem ? 1 : 0),
      ey = 46.5 + (f.ey - 0.5) * 2.2;
    const [c1, c2, c3] = CLO[L];
    let cm = L === 3 || L === 2 ? mix(c1, p.col, r === 2 || r === 1 ? 0.62 : 0.2) : L < 2 ? mix(c1, p.col, 0.12) : mix(c1, p.col, r === 1 ? 0.35 : 0.22);
    if (L === 7) cm = mix(c1, p.col, 0.1);
    if (r === 4 && L < 6) cm = mix(cm, '#8a7a5a', 0.45);
    const lite = mix(cm, '#fff4dc', 0.2),
      dark = mix(cm, '#0c0806', 0.42);
    // 後髮
    const longH = fem && (L < 6 || h(p.seed, 8) > 0.4);
    if (longH && L !== 5) {
      C.fillStyle = hc;
      C.fill(P(`M${cx - W - 3} 40C${cx - W - 7} 62 ${cx - W - 5} 78 ${cx - W - 1} ${L > 5 ? 84 : 80}L${cx + W + 1} ${L > 5 ? 84 : 80}C${cx + W + 5} 78 ${cx + W + 7} 62 ${cx + W + 3} 40Z`));
    }
    // 頸
    C.fillStyle = sd;
    C.fill(P(`M${cx - 6.6} 58L${cx - 7.4} 80L${cx + 7.4} 80L${cx + 6.6} 58Z`));
    C.fillStyle = sk;
    C.fill(P(`M${cx - 6.6} 66C${cx - 4} 71 ${cx + 1} 72 ${cx + 2} 71L${cx + 1} 82L${cx - 7.4} 82Z`));
    C.save();
    C.translate(0, -5.5);
    body(C, P, p, { L, r, cx, cm, lite, dark, c2, c3, sk, sd, ink });
    C.restore();
    // 耳
    C.fillStyle = mix(sk, sd, 0.35);
    for (const s of [-1, 1]) {
      C.beginPath();
      C.ellipse(cx + s * (W + 0.6), ey + 3, 2.1, 4, s * 0.12, 0, 7);
      C.fill();
    }
    if (fem && L > 0 && L < 7) {
      C.fillStyle = L === 2 ? '#7fb59a' : '#e2b64e';
      for (const s of [-1, 1]) {
        C.beginPath();
        C.arc(cx + s * (W + 1), ey + 8.6, 1.1, 0, 7);
        C.fill();
      }
    }
    // 臉
    const F = P(
      `M${cx - W} ${ty + 12}C${cx - W - 0.8} ${ey + 6} ${cx - W * 0.98} ${ey + 11} ${cx - W * J} ${chin - 7.4}C${cx - W * J * 0.72} ${chin - 1.6} ${cx - 4} ${chin} ${cx} ${chin}C${cx + 4} ${chin} ${cx + W * J * 0.72} ${chin - 1.6} ${cx + W * J} ${chin - 7.4}C${cx + W * 0.98} ${ey + 11} ${cx + W + 0.8} ${ey + 6} ${cx + W} ${ty + 12}C${cx + W} ${ty - 2} ${cx - W} ${ty - 2} ${cx - W} ${ty + 12}Z`,
    );
    C.fillStyle = sk;
    C.fill(F);
    C.save();
    C.clip(F);
    let g = C.createLinearGradient(cx - W, 0, cx + W, 0);
    g.addColorStop(0, 'rgba(255,240,214,.24)');
    g.addColorStop(0.5, 'rgba(255,240,214,0)');
    g.addColorStop(1, sd);
    C.fillStyle = g;
    C.fillRect(20, 20, 60, 60);
    C.globalAlpha = 0.5;
    C.fillStyle = sd;
    C.fill(P(`M${cx + 1.2} ${ey - 2}C${cx + 3.4} ${ey + 4} ${cx + 3.6} ${ey + 9} ${cx + 1} ${ey + 10.4}L${cx + 5} ${ey + 11}C${cx + 6} ${ey + 5} ${cx + 5} ${ey} ${cx + 5.2} ${ey - 3}Z`));
    C.globalAlpha = 0.3 + (fem ? 0.14 : 0);
    C.fillStyle = '#c9603f';
    for (const s of [-1, 1]) {
      const q = C.createRadialGradient(cx + s * 8.6, ey + 8, 0, cx + s * 8.6, ey + 8, 6);
      q.addColorStop(0, 'rgba(201,86,58,.55)');
      q.addColorStop(1, 'rgba(201,86,58,0)');
      C.fillStyle = q;
      C.fillRect(20, 20, 60, 60);
    }
    C.globalAlpha = 0.34;
    C.fillStyle = sd;
    C.beginPath();
    C.ellipse(cx, chin + 1.6, W * J, 4.4, 0, 0, 7);
    C.fill();
    C.restore();
    // 五官
    const ew = lerp(4.3, 5.4, f.eye),
      eh = lerp(1.5, 2.5, f.eye) * (1 - old * 0.25) * (fem ? 1.12 : 1),
      ex = lerp(6.2, 7.2, f.w),
      tilt = (f.brx - 0.5) * 0.8 + 0.05,
      mood = (h(p.seed, 21) - 0.4) * 1.2;
    for (const s of [-1, 1]) {
      const x = cx + s * ex;
      const E_ = P(`M${x - s * ew} ${ey + 0.7}Q${x - s * 0.6} ${ey - eh * 1.75} ${x + s * ew} ${ey - 0.5 + tilt}Q${x + s * 0.8} ${ey + eh * 1.15} ${x - s * ew} ${ey + 0.7}Z`);
      C.fillStyle = '#f7efe0';
      C.fill(E_);
      C.save();
      C.clip(E_);
      C.fillStyle = '#2a1a12';
      C.beginPath();
      C.arc(x + 0.35, ey - 0.15, 2.05, 0, 7);
      C.fill();
      C.fillStyle = '#fff';
      C.beginPath();
      C.arc(x - 0.4, ey - 0.95, 0.55, 0, 7);
      C.fill();
      C.restore();
      C.strokeStyle = ink;
      C.lineWidth = fem ? 1.15 : 0.95;
      C.stroke(P(`M${x - s * ew} ${ey + 0.7}Q${x - s * 0.6} ${ey - eh * 1.75} ${x + s * (ew + (fem ? 0.9 : 0.2))} ${ey - 0.6 + tilt}`));
      C.lineWidth = 0.4;
      C.globalAlpha = 0.55;
      C.stroke(P(`M${x - s * (ew - 0.6)} ${ey - 2.2}Q${x} ${ey - eh * 1.7 - 1.6} ${x + s * ew} ${ey - 1.8 + tilt}`));
      if (old > 0.15) C.stroke(P(`M${x - s * 3} ${ey + 3.2}Q${x} ${ey + 4.4} ${x + s * 3.6} ${ey + 2.8}`));
      C.globalAlpha = 1;
      // 眉
      C.fillStyle = mix(hc, '#3a2a20', 0.2);
      const by = ey - 5.4 - (fem ? 0.5 : 0),
        bt = lerp(0.8, 2, f.brow) * (fem ? 0.62 : 1);
      C.fill(P(`M${x - s * (ew - 0.2)} ${by + 0.1 + mood}Q${x + s * 0.8} ${by - 1.7} ${x + s * (ew + 1.4)} ${by + 1.5}Q${x} ${by - 1.6 + bt} ${x - s * (ew - 0.2)} ${by + 0.1 + mood + bt * 0.9}Z`));
    }
    const nw = lerp(2.3, 3.5, f.nose),
      ny = ey + 10;
    C.strokeStyle = mix(sd, ink, 0.42);
    C.lineWidth = 0.75;
    C.stroke(P(`M${cx + 0.9} ${ey - 0.5}Q${cx + 2.3} ${ey + 5} ${cx + nw * 0.9} ${ny - 1.6}Q${cx + nw} ${ny + 0.4} ${cx + 0.6} ${ny + 0.7}Q${cx - nw * 0.6} ${ny + 0.9} ${cx - nw * 0.8} ${ny - 0.7}`));
    const my = lerp(ny + 4.6, chin - 6, 0.36),
      mw = lerp(3.9, 5.4, f.lip);
    C.fillStyle = fem ? '#b5493c' : mix(sd, '#9a4a3a', 0.5);
    C.fill(P(`M${cx - mw} ${my}Q${cx - 1.6} ${my - 1.7} ${cx} ${my - 0.9}Q${cx + 1.6} ${my - 1.7} ${cx + mw} ${my}Q${cx} ${my + 2.7} ${cx - mw} ${my}Z`));
    C.strokeStyle = '#4e2018';
    C.lineWidth = 0.6;
    {
      const sm = lerp(0.2, 1.5, h(p.seed, 22));
      C.stroke(P(`M${cx - mw - 0.6} ${my - sm * 0.7}Q${cx} ${my + 0.9 + sm * 0.6} ${cx + mw + 0.6} ${my - sm * 0.7}`));
    }
    if (old > 0.05) {
      C.strokeStyle = mix(sd, ink, 0.3);
      C.lineWidth = 0.55;
      C.globalAlpha = old * 0.85;
      C.stroke(P(`M${cx - 5.4} ${ny + 0.8}Q${cx - 7.6} ${my - 1} ${cx - 6.8} ${my + 2.4}M${cx + 5.4} ${ny + 0.8}Q${cx + 7.6} ${my - 1} ${cx + 6.8} ${my + 2.4}`));
      C.stroke(P(`M${cx - 7} ${ey - 10.4}Q${cx} ${ey - 11.6} ${cx + 7} ${ey - 10.4}M${cx - 6} ${ey - 13}Q${cx} ${ey - 14} ${cx + 6} ${ey - 13}`));
      C.globalAlpha = 1;
    }
    // 鬍
    const bd = !fem && L < 7 && h(p.seed, 3) < [0.8, 0.75, 0.7, 0.62, 0.6, 0.6, 0.2][L] * (0.4 + cl((p.age - 24) / 30));
    if (bd) {
      C.fillStyle = hc;
      C.globalAlpha = 0.94;
      C.fill(P(`M${cx - 0.4} ${ny + 2.2}Q${cx - 5} ${ny + 2.4} ${cx - mw - 2.4} ${my + 1.6}Q${cx - 4} ${my - 0.4} ${cx} ${my - 1.5}Q${cx + 4} ${my - 0.4} ${cx + mw + 2.4} ${my + 1.6}Q${cx + 5} ${ny + 2.4} ${cx + 0.4} ${ny + 2.2}Z`));
      const full = L < 2 || L === 5 || h(p.seed, 4) > 0.62,
        ln = L === 5 ? 3 : lerp(6, 17, cl((p.age - 30) / 40));
      if (full) C.fill(P(`M${cx - W * 0.93} ${ey + 6}C${cx - W * 0.9} ${chin - 4} ${cx - 7} ${chin + 2} ${cx} ${chin + 2 + ln * 0.7}C${cx + 7} ${chin + 2} ${cx + W * 0.9} ${chin - 4} ${cx + W * 0.93} ${ey + 6}C${cx + W * 0.7} ${my + 1} ${cx + 5} ${my + 1} ${cx + 3} ${my + 2.7}Q${cx} ${my + 3.6} ${cx - 3} ${my + 2.7}C${cx - 5} ${my + 1} ${cx - W * 0.7} ${my + 1} ${cx - W * 0.93} ${ey + 6}Z`));
      else C.fill(P(`M${cx - 3} ${my + 3.4}Q${cx - 3.4} ${chin} ${cx - 0.6} ${chin + ln}Q${cx + 3.6} ${chin} ${cx + 3} ${my + 3.4}Z`));
      C.globalAlpha = 1;
    }
    hair(C, P, p, { L, r, cx, W, ty, ey, hc, hl, fem, longH });
    hat(C, P, p, { L, r, cx, W, ty, ey, hc, cm, lite, dark, c2, c3, ink, fem });
    C.restore();
  }
  const band = (C, P, d, col, w, ink) => {
    C.strokeStyle = ink;
    C.lineWidth = w + 1.2;
    C.stroke(P(d));
    C.strokeStyle = col;
    C.lineWidth = w;
    C.stroke(P(d));
  };
  function body(C, P, p, o) {
    const { L, r, cx, cm, lite, dark, c2, c3, ink, sk } = o,
      B = P(`M${cx - 8} 77C${cx - 18} 82 ${cx - 34} 85 ${cx - 39} 97L${cx - 43} 132L${cx + 43} 132L${cx + 39} 97C${cx + 34} 85 ${cx + 18} 82 ${cx + 8} 77Z`);
    const g = C.createLinearGradient(10, 78, 90, 120);
    g.addColorStop(0, lite);
    g.addColorStop(0.45, cm);
    g.addColorStop(1, dark);
    C.fillStyle = g;
    C.fill(B);
    C.strokeStyle = 'rgba(20,10,4,.55)';
    C.lineWidth = 0.9;
    C.stroke(B);
    C.save();
    C.clip(B);
    // 衣褶
    C.strokeStyle = 'rgba(12,8,6,.2)';
    C.lineWidth = 1.2;
    C.stroke(P(`M${cx - 27} 90Q${cx - 24} 106 ${cx - 29} 132M${cx + 27} 90Q${cx + 24} 106 ${cx + 29} 132M${cx - 19} 98Q${cx - 16} 112 ${cx - 18} 132M${cx + 19} 98Q${cx + 16} 112 ${cx + 18} 132`));
    if (L === 0) {
      // 皮披肩
      C.fillStyle = mix(cm, '#d8b88a', 0.34);
      let d = `M${cx - 42} 132L${cx - 40} 92L${cx - 10} 78L${cx + 4} 88`;
      for (let i = 0; i <= 12; i++) d += `L${cx + 4 - i * 4 + (i % 2 ? 1.4 : -1.4)} ${90 + i * 2.6 + (i % 2 ? 3.6 : 0)}`;
      C.fill(P(d + 'Z'));
      C.strokeStyle = 'rgba(60,34,14,.5)';
      C.lineWidth = 0.6;
      for (let i = 0; i < 26; i++) {
        const x = cx - 38 + h(i, 2) * 34,
          y = 88 + h(i, 3) * 30;
        C.stroke(P(`M${x} ${y}l1.2 3`));
      }
      C.restore();
      C.strokeStyle = '#5a3a1e';
      C.lineWidth = 0.7;
      C.stroke(P(`M${cx - 12} 80Q${cx} 97 ${cx + 12} 80`));
      for (let i = 0; i < 9; i++) {
        const t = i / 8,
          x = lerp(cx - 12, cx + 12, t),
          y = 80 + Math.sin(t * Math.PI) * 8.6;
        C.fillStyle = i === 4 ? p.col : '#efe2c4';
        C.strokeStyle = '#5a3a1e';
        C.lineWidth = 0.4;
        const q = i % 2 ? P(`M${x - 1.1} ${y}L${x + 1.1} ${y}L${x} ${y + 4.4}Z`) : P(`M${x - 1.3} ${y}a1.3 1.3 0 1 0 2.6 0a1.3 1.3 0 1 0 -2.6 0`);
        C.fill(q);
        C.stroke(q);
      }
      return;
    }
    if (L < 3 || (L === 3 && r !== 2 && r !== 1)) {
      // 交領右衽
      const tr = L === 1 ? c2 : L === 2 ? (r === 4 ? '#8a7350' : c2) : c2,
        w = r === 4 ? 4 : 5.6;
      C.fillStyle = '#efe6d2';
      C.fill(P(`M${cx - 9} 77L${cx + 9} 77L${cx + 2} 92Z`));
      C.fillStyle = sk;
      C.fill(P(`M${cx - 6} 76L${cx + 6} 76L${cx + 0.6} 85Z`));
      band(C, P, `M${cx - 9.4} 77Q${cx - 5} 90 ${cx + 6} 104`, tr, w, 'rgba(24,12,6,.6)');
      const ov = C.createLinearGradient(30, 80, 80, 120);
      ov.addColorStop(0, lite);
      ov.addColorStop(1, dark);
      C.fillStyle = ov;
      C.fill(P(`M${cx + 9.4} 77Q${cx + 3} 97 ${cx - 15} 132L${cx + 42} 132L${cx + 40} 98C${cx + 30} 84 ${cx + 18} 82 ${cx + 9.4} 77Z`));
      C.strokeStyle = 'rgba(12,8,6,.2)';
      C.lineWidth = 1.2;
      C.stroke(P(`M${cx + 27} 90Q${cx + 24} 106 ${cx + 29} 130M${cx + 18} 98Q${cx + 14} 112 ${cx + 15} 130`));
      band(C, P, `M${cx + 9.4} 77Q${cx + 3} 97 ${cx - 15} 132`, tr, w, 'rgba(24,12,6,.6)');
      if (r !== 4) {
        C.fillStyle = L === 1 ? '#3f5f54' : L === 2 ? '#e2bd72' : mix(p.col, '#ffffff', 0.1);
        for (let i = 0; i < 9; i++) {
          const t = i / 8,
            x = lerp(cx + 8.4, cx - 14.2, t ** 1.12) + Math.sin(t * 3) * 0.7,
            y = lerp(80, 130, t);
          C.save();
          C.translate(x, y);
          C.rotate(0.42);
          L === 1 ? C.fillRect(-1.3, -1.3, 2.6, 2.6) : L === 2 ? C.fill(P('M0 -2L1.6 0L0 2L-1.6 0Z')) : (C.beginPath(), C.arc(0, 0, 0.9, 0, 7), C.fill());
          C.restore();
        }
      }
      if (r === 1 || (r === 2 && L < 3)) {
        C.fillStyle = L === 1 ? '#8fb79c' : '#d9c07a';
        C.strokeStyle = 'rgba(24,12,6,.7)';
        C.lineWidth = 0.7;
        for (const x of [cx - 27, cx + 28]) {
          C.beginPath();
          C.arc(x, 101, 5.4, 0, 7);
          C.fill();
          C.stroke();
          C.beginPath();
          C.arc(x, 101, 2, 0, 7);
          C.stroke();
        }
      }
    } else if (L === 3) {
      // 圓領袍
      band(C, P, `M${cx - 10.5} 77Q${cx} 90 ${cx + 10.5} 77`, lite, 4.2, 'rgba(24,12,6,.6)');
      C.fillStyle = '#f3ead6';
      C.fill(P(`M${cx - 8} 75Q${cx} 85 ${cx + 8} 75L${cx + 7} 79Q${cx} 87.4 ${cx - 7} 79Z`));
      C.strokeStyle = 'rgba(24,12,6,.42)';
      C.lineWidth = 0.9;
      C.stroke(P(`M${cx + 9} 85Q${cx + 17} 100 ${cx + 16} 132`));
      C.strokeStyle = C.fillStyle = mix(c2, p.col, 0.1);
      C.lineWidth = 1;
      C.beginPath();
      C.arc(cx - 2, 107, 10, 0, 7);
      C.stroke();
      for (let i = 0; i < 6; i++) {
        const a = (i / 6) * 6.283;
        C.beginPath();
        C.arc(cx - 2 + 5.6 * Math.cos(a), 107 + 5.6 * Math.sin(a), 2.5, a, a + 3.6);
        C.stroke();
      }
    } else if (L === 4) {
      // 立領、盤扣、披風
      C.fillStyle = mix(c3, p.col, 0.3);
      C.fill(P(`M${cx - 44} 132L${cx - 40} 95C${cx - 30} 84 ${cx - 20} 82 ${cx - 12} 80Q${cx - 24} 100 ${cx - 22} 132Z`));
      C.fill(P(`M${cx + 44} 132L${cx + 40} 95C${cx + 30} 84 ${cx + 20} 82 ${cx + 12} 80Q${cx + 24} 100 ${cx + 22} 132Z`));
      C.strokeStyle = c2;
      C.lineWidth = 1.5;
      C.stroke(P(`M${cx - 12} 80Q${cx - 24} 100 ${cx - 22} 132M${cx + 12} 80Q${cx + 24} 100 ${cx + 22} 132`));
      const co = P(`M${cx - 9.4} 73L${cx + 9.4} 73L${cx + 10.6} 82Q${cx} 86.4 ${cx - 10.6} 82Z`);
      C.fillStyle = r === 4 ? '#cbb98f' : '#f0e4c6';
      C.fill(co);
      C.strokeStyle = 'rgba(24,12,6,.7)';
      C.lineWidth = 0.8;
      C.stroke(co);
      C.stroke(P(`M${cx} 74L${cx} 132`));
      C.strokeStyle = c2;
      C.lineWidth = 1.6;
      for (let i = 0; i < 4; i++) C.stroke(P(`M${cx - 6} ${90 + i * 10}L${cx + 6} ${90 + i * 10}`));
    } else if (L === 5) {
      if (r === 4) {
        C.fillStyle = '#e4dac2';
        C.fill(P(`M${cx - 8} 77L${cx + 8} 77L${cx + 22} 132L${cx - 22} 132Z`));
        band(C, P, `M${cx - 17} 83L${cx - 14} 132`, '#5a4634', 4.6, 'rgba(24,12,6,.5)');
        band(C, P, `M${cx + 17} 83L${cx + 14} 132`, '#5a4634', 4.6, 'rgba(24,12,6,.5)');
        C.fillStyle = '#a8452e';
        C.fill(P(`M${cx - 10} 76Q${cx} 83 ${cx + 10} 76L${cx + 4} 85L${cx} 94L${cx - 4} 85Z`));
      } else {
        C.fillStyle = '#f2ecdf';
        C.fill(P(`M${cx - 9} 75L${cx + 9} 75L${cx + 8} 132L${cx - 8} 132Z`));
        C.fillStyle = mix(c3, p.col, 0.45);
        C.fill(P(`M${cx - 12} 98L${cx} 106L${cx + 12} 98L${cx + 12} 132L${cx - 12} 132Z`));
        C.fillStyle = r === 1 ? p.col : '#1f1c1a';
        C.fill(P(`M${cx - 7.6} 80Q${cx - 4} 77.6 ${cx} 80.4Q${cx + 4} 77.6 ${cx + 7.6} 80L${cx + 7} 85Q${cx + 3} 86 ${cx} 83.4Q${cx - 3} 86 ${cx - 7} 85Z`));
        C.fillStyle = mix(cm, '#ffffff', 0.07);
        C.strokeStyle = 'rgba(8,6,4,.6)';
        C.lineWidth = 0.8;
        for (const s of [-1, 1]) {
          const l = P(`M${cx + s * 9.4} 76L${cx + s * 20} 84L${cx + s * 21} 94L${cx + s * 16.4} 95.6L${cx + s * 4} 132L${cx + s * 7} 100Z`);
          C.fill(l);
          C.stroke(l);
        }
        C.fillStyle = '#d9b45c';
        for (let i = 0; i < 3; i++) {
          C.beginPath();
          C.arc(cx + 3, 109 + i * 5, 0.9, 0, 7);
          C.fill();
        }
        if (r === 1 || r === 2) {
          C.beginPath();
          C.arc(cx - 23, 101, 3.6, 0, 7);
          C.fill();
          C.fillStyle = p.col;
          C.beginPath();
          C.arc(cx - 23, 101, 1.8, 0, 7);
          C.fill();
        }
      }
    } else if (L === 6) {
      if (r === 1 || r === 2 || r === 3) {
        C.fillStyle = '#fbfaf6';
        C.fill(P(`M${cx - 10} 76L${cx + 10} 76L${cx + 7} 132L${cx - 7} 132Z`));
        C.fillStyle = r === 3 ? '#fbfaf6' : p.col;
        if (r !== 3) C.fill(P(`M${cx - 2.6} 83L${cx + 2.6} 83L${cx + 1.8} 87.5L${cx + 4.4} 112L${cx} 118L${cx - 4.4} 112L${cx - 1.8} 87.5Z`));
        C.fillStyle = '#fff';
        C.strokeStyle = 'rgba(20,20,20,.32)';
        C.lineWidth = 0.6;
        for (const s of [-1, 1]) {
          const q = P(`M${cx + s * 8.6} 74.4L${cx + s * 1} 83.6L${cx + s * 7.6} 90L${cx + s * 11.4} 79Z`);
          C.fill(q);
          C.stroke(q);
        }
        C.fillStyle = mix(cm, '#ffffff', 0.09);
        for (const s of [-1, 1]) {
          const l = P(`M${cx + s * 10.4} 77.4L${cx + s * 18} 82L${cx + s * 18.6} 91L${cx + s * 14.6} 93L${cx + s * 2.4} 132L${cx + s * 5.6} 104Z`);
          C.fill(l);
          C.stroke(l);
        }
      } else {
        C.fillStyle = '#3f6b4a';
        C.fillRect(0, 70, 100, 70);
        band(C, P, `M${cx - 10} 78Q${cx} 91 ${cx + 10} 78`, '#35593e', 4.4, 'rgba(10,20,12,.5)');
        C.fillStyle = '#f4f1e6';
        C.fillRect(cx + 10, 100, 15, 9);
        C.fillStyle = '#3f6b4a';
        C.fillRect(cx + 12, 102.4, 11, 1.5);
        C.fillRect(cx + 12, 105.4, 7, 1.5);
      }
    } else {
      // 生態城市：一體成形的領與光線
      const q = P(`M${cx - 9.8} 72L${cx + 9.8} 72L${cx + 12.6} 85Q${cx} 91 ${cx - 12.6} 85Z`);
      C.fillStyle = '#f7fbf8';
      C.fill(q);
      C.strokeStyle = 'rgba(20,70,54,.4)';
      C.lineWidth = 0.7;
      C.stroke(q);
      C.strokeStyle = r === 4 ? '#6fae4a' : p.col;
      C.lineWidth = 2;
      C.stroke(P(`M${cx + 10.6} 86Q${cx + 5} 104 ${cx - 14} 132`));
      C.lineWidth = 1;
      C.globalAlpha = 0.6;
      C.stroke(P(`M${cx + 15} 87Q${cx + 10} 106 ${cx - 8} 132M${cx - 30} 89Q${cx - 27} 106 ${cx - 31} 132M${cx + 31} 90Q${cx + 28} 106 ${cx + 32} 132`));
      C.globalAlpha = 1;
      C.fillStyle = '#2f9a78';
      C.fill(P(`M${cx - 24} 105q-1 -7 6 -9q2 7 -6 9`));
    }
    C.restore();
  }
  function hair(C, P, p, o) {
    const { L, cx, W, ty, ey, hc, hl, fem } = o,
      sh = (d) => {
        C.fillStyle = hc;
        C.fill(P(d));
      };
    const bald = !fem && p.age > 52 && h(p.seed, 9) > 0.62 && L > 4;
    if (L >= 5 && !fem) {
      if (bald) sh(`M${cx - W - 1.2} ${ey}C${cx - W - 3} ${ty + 12} ${cx - W} ${ty + 6} ${cx - W * 0.7} ${ty + 4}Q${cx - W * 0.86} ${ty + 12} ${cx - W + 1} ${ey - 1}ZM${cx + W + 1.2} ${ey}C${cx + W + 3} ${ty + 12} ${cx + W} ${ty + 6} ${cx + W * 0.7} ${ty + 4}Q${cx + W * 0.86} ${ty + 12} ${cx + W - 1} ${ey - 1}Z`);
      else {
        const s = h(p.seed, 6) > 0.5 ? 1 : -1;
        sh(`M${cx - W - 1.4} ${ey + 1}C${cx - W - 4.6} ${ty + 4} ${cx - W + 1} ${ty - 6.4} ${cx} ${ty - 7}C${cx + W - 1} ${ty - 6.4} ${cx + W + 4.6} ${ty + 4} ${cx + W + 1.4} ${ey + 1}L${cx + W - 0.6} ${ey - 1}Q${cx + W - 0.4} ${ty + 11} ${cx + s * W * 0.6} ${ty + 6.4}Q${cx} ${ty + 9.4} ${cx - s * W * 0.72} ${ty + 6}Q${cx - W + 0.6} ${ty + 11} ${cx - W + 0.6} ${ey - 1}Z`);
        C.strokeStyle = hl;
        C.lineWidth = 0.8;
        C.stroke(P(`M${cx - s * 5} ${ty - 5}Q${cx + s * 5} ${ty - 4} ${cx + s * 10} ${ty + 4}M${cx - s * 5.6} ${ty - 3}Q${cx - s * 9} ${ty} ${cx - s * 11} ${ty + 5}`));
      }
      return;
    }
    if (fem && L >= 6) {
      sh(`M${cx - W - 2} ${ey + 14}C${cx - W - 6} ${ty + 6} ${cx - W} ${ty - 7} ${cx} ${ty - 7.4}C${cx + W} ${ty - 7} ${cx + W + 6} ${ty + 6} ${cx + W + 2} ${ey + 14}Q${cx + W - 0.4} ${ey + 2} ${cx + W - 0.6} ${ty + 16}Q${cx + 6} ${ty + 11} ${cx - 3} ${ty + 4}Q${cx - 8} ${ty + 11} ${cx - W + 0.4} ${ty + 16}Q${cx - W + 0.2} ${ey + 2} ${cx - W - 2} ${ey + 14}Z`);
      C.strokeStyle = hl;
      C.lineWidth = 0.8;
      C.stroke(P(`M${cx - 3} ${ty - 5}Q${cx + 9} ${ty - 3} ${cx + W} ${ty + 12}M${cx - 4} ${ty - 5}Q${cx - 11} ${ty - 1} ${cx - W - 0.6} ${ty + 12}`));
      return;
    }
    // 古代：束髮或盤髮
    sh(`M${cx - W - 1.6} ${ey + 2}C${cx - W - 4.4} ${ty + 6} ${cx - W + 1} ${ty - 5.6} ${cx} ${ty - 6}C${cx + W - 1} ${ty - 5.6} ${cx + W + 4.4} ${ty + 6} ${cx + W + 1.6} ${ey + 2}Q${cx + W - 0.6} ${ty + 15} ${cx + W * 0.5} ${ty + 8.6}Q${cx} ${ty + 5.4} ${cx - W * 0.5} ${ty + 8.6}Q${cx - W + 0.6} ${ty + 15} ${cx - W - 1.6} ${ey + 2}Z`);
    C.strokeStyle = hl;
    C.lineWidth = 0.7;
    C.stroke(P(`M${cx - 9} ${ty + 6.5}Q${cx - 7} ${ty} ${cx - 2} ${ty - 5}M${cx + 9} ${ty + 6.5}Q${cx + 7} ${ty} ${cx + 2} ${ty - 5}M${cx - 4} ${ty + 6}Q${cx - 3} ${ty} ${cx - 0.6} ${ty - 5}M${cx + 4} ${ty + 6}Q${cx + 3} ${ty} ${cx + 0.6} ${ty - 5}`));
    if (L === 0 && !fem) {
      C.fillStyle = hc;
      for (const s of [-1, 1]) C.fill(P(`M${cx + s * W} ${ty + 12}C${cx + s * (W + 6)} ${ey + 8} ${cx + s * (W + 5)} ${ey + 24} ${cx + s * (W + 1)} ${ey + 31}L${cx + s * (W - 3)} ${ey + 24}Q${cx + s * (W + 1.6)} ${ey + 10} ${cx + s * (W - 0.6)} ${ey + 1}Z`));
    }
    if (L > 0) {
      C.fillStyle = hc;
      C.beginPath();
      if (fem) {
        C.ellipse(cx, ty - 8.4, L === 3 ? 9 : 7, L === 3 ? 6.4 : 5.4, 0, 0, 7);
        if (L === 3 || L === 4) {
          C.moveTo(cx - 6, ty - 5);
          C.ellipse(cx - 11, ty - 3, 5, 6, 0.5, 0, 7);
          C.moveTo(cx + 16, ty - 3);
          C.ellipse(cx + 11, ty - 3, 5, 6, -0.5, 0, 7);
        }
      } else C.ellipse(cx, ty - 8, 4.6, 4.6, 0, 0, 7);
      C.fill();
      C.strokeStyle = hl;
      C.stroke(P(`M${cx - 4} ${ty - 9}Q${cx} ${ty - 13} ${cx + 4} ${ty - 9}`));
    }
  }
  function hat(C, P, p, o) {
    const { L, r, cx, W, ty, cm, dark, c2, ink, fem } = o,
      st = p.sty,
      ol = (d, c, w = 0.9) => {
        C.fillStyle = c;
        C.fill(P(d));
        C.strokeStyle = 'rgba(20,10,4,.72)';
        C.lineWidth = w;
        C.stroke(P(d));
      };
    if (L < 5 && st === 3) {
      // 草原：毛邊帽
      ol(`M${cx - W - 1} ${ty + 6}Q${cx - 9} ${ty - 17} ${cx} ${ty - 20}Q${cx + 9} ${ty - 17} ${cx + W + 1} ${ty + 6}Z`, mix(cm, p.col, 0.4));
      let d = `M${cx - W - 4} ${ty + 9}`;
      for (let i = 0; i <= 12; i++) d += `Q${lerp(cx - W - 4, cx + W + 4, (i + 0.5) / 13)} ${ty - 3.4 + (i % 2) * 1.6} ${lerp(cx - W - 4, cx + W + 4, (i + 1) / 13)} ${ty + 1.6 + (i % 2) * 1.4}`;
      ol(d + `L${cx + W + 4} ${ty + 9}Q${cx} ${ty + 3} ${cx - W - 4} ${ty + 9}Z`, '#8a6a48');
      return;
    }
    if (L < 5 && st === 5) {
      // 旱地：頭巾
      ol(`M${cx - W - 3} ${ty + 34}C${cx - W - 8} ${ty + 8} ${cx - W} ${ty - 9} ${cx} ${ty - 9}C${cx + W} ${ty - 9} ${cx + W + 8} ${ty + 8} ${cx + W + 3} ${ty + 34}Q${cx + W + 1} ${ty + 18} ${cx + W - 1} ${ty + 9}Q${cx} ${ty + 2} ${cx - W + 1} ${ty + 9}Q${cx - W - 1} ${ty + 18} ${cx - W - 3} ${ty + 34}Z`, '#e8dcc0');
      band(C, P, `M${cx - W - 1.6} ${ty + 5}Q${cx} ${ty - 3} ${cx + W + 1.6} ${ty + 5}`, r === 4 ? '#6b4a2c' : p.col, 2.8, 'rgba(20,10,4,.6)');
      return;
    }
    if (L < 5 && st === 2 && L > 0) {
      ol(`M${cx - W - 2} ${ty + 8}Q${cx - W - 1} ${ty - 7} ${cx} ${ty - 9}Q${cx + W + 1} ${ty - 7} ${cx + W + 2} ${ty + 8}Q${cx} ${ty + 1} ${cx - W - 2} ${ty + 8}Z`, mix(p.col, '#e9d9a8', 0.35));
      C.strokeStyle = 'rgba(20,10,4,.35)';
      C.lineWidth = 0.8;
      C.stroke(P(`M${cx - W} ${ty + 3}Q${cx - 2} ${ty - 7} ${cx + W} ${ty}M${cx - W} ${ty - 1}Q${cx} ${ty - 9} ${cx + W - 3} ${ty - 4}`));
      return;
    }
    if (L === 0) {
      band(C, P, `M${cx - W - 1.6} ${ty + 9}Q${cx} ${ty + 4} ${cx + W + 1.6} ${ty + 9}`, r === 1 ? p.col : '#9a7248', 2.4, 'rgba(20,10,4,.6)');
      if (r === 1 || r === 2) {
        for (const q of r === 1 ? [-1, 1] : [1]) {
          C.save();
          C.translate(cx + q * 3, ty - 5);
          C.rotate(q * 0.72);
          ol('M-1.3 6L-0.9 -13Q0 -16 0.9 -13L1.3 6Z', '#eadfc2', 0.6);
          C.restore();
        }
        ol(`M${cx} ${ty + 2.4}a4 4 0 1 0 0.01 0Z`, '#7fae98', 0.7);
        C.fillStyle = '#3f2a1a';
        C.beginPath();
        C.arc(cx, ty + 6.4, 1.2, 0, 7);
        C.fill();
        if (r === 1)
          for (const q of [-1, 1]) {
            C.fillStyle = '#eadfc2';
            C.beginPath();
            C.ellipse(cx + q * 8, ty + 6.8, 1.5, 2.2, q * 0.3, 0, 7);
            C.fill();
          }
      }
      return;
    }
    const pin = (c) => {
      C.strokeStyle = 'rgba(20,10,4,.7)';
      C.lineWidth = 2.6;
      C.stroke(P(`M${cx - 10} ${ty - 7}L${cx + 10} ${ty - 9}`));
      C.strokeStyle = c;
      C.lineWidth = 1.5;
      C.stroke(P(`M${cx - 10} ${ty - 7}L${cx + 10} ${ty - 9}`));
      C.fillStyle = c;
      C.beginPath();
      C.arc(cx + 10.6, ty - 9.1, 1.8, 0, 7);
      C.fill();
    };
    if (L === 1) {
      if (r === 1) {
        ol(`M${cx - W - 1.4} ${ty + 7}Q${cx} ${ty - 1} ${cx + W + 1.4} ${ty + 7}L${cx + W} ${ty - 1}Q${cx} ${ty - 9} ${cx - W} ${ty - 1}Z`, '#c79a45');
        for (let i = -2; i < 3; i++) ol(`M${cx + i * 5.6 - 1.9} ${ty - 3 + Math.abs(i) * 0.8}L${cx + i * 5.6} ${ty - 12 + Math.abs(i) * 1.6}L${cx + i * 5.6 + 1.9} ${ty - 3 + Math.abs(i) * 0.8}Z`, '#d9b25c', 0.6);
        C.fillStyle = '#5f8f7a';
        C.beginPath();
        C.arc(cx, ty + 0.4, 2.1, 0, 7);
        C.fill();
      } else pin(r === 4 ? '#a5835a' : '#d2a550');
      return;
    }
    if (L === 2) {
      if (r === 1) {
        // 平頂冠與垂珠
        ol(`M${cx - 8} ${ty + 1}L${cx - 6.6} ${ty - 11}L${cx + 6.6} ${ty - 11}L${cx + 8} ${ty + 1}Q${cx} ${ty - 2} ${cx - 8} ${ty + 1}Z`, '#241613');
        ol(`M${cx - 18} ${ty - 10}L${cx + 18} ${ty - 10}L${cx + 16} ${ty - 14}L${cx - 16} ${ty - 14}Z`, '#8f2f22');
        C.fillStyle = '#ecd9a0';
        for (let i = -3; i < 4; i++)
          for (let j = 0; j < 4; j++) {
            C.beginPath();
            C.arc(cx + i * 5, ty - 7.4 + j * 2.7, 0.85, 0, 7);
            C.fill();
          }
      } else if (r === 2) {
        ol(`M${cx - 9} ${ty + 2}L${cx - 8} ${ty - 9}Q${cx} ${ty - 17} ${cx + 8} ${ty - 9}L${cx + 9} ${ty + 2}Q${cx} ${ty - 2} ${cx - 9} ${ty + 2}Z`, '#1d1614');
        C.strokeStyle = '#a07a40';
        C.lineWidth = 0.8;
        C.stroke(P(`M${cx} ${ty - 12}L${cx} ${ty - 0.4}M${cx - 5} ${ty - 11}L${cx - 5.4} ${ty}M${cx + 5} ${ty - 11}L${cx + 5.4} ${ty}`));
        pin('#caa050');
      } else if (!fem) ol(`M${cx - 6} ${ty - 3}Q${cx - 8} ${ty - 14} ${cx + 1} ${ty - 14}Q${cx + 9} ${ty - 13} ${cx + 6} ${ty - 3}Q${cx} ${ty - 6} ${cx - 6} ${ty - 3}Z`, r === 3 ? mix(p.col, '#2a1a10', 0.4) : '#7a6a4c');
      else pin('#caa050');
      return;
    }
    if (L === 3) {
      if (r === 1 || r === 2) {
        // 硬裹頭巾，兩側短腳
        for (const s of [-1, 1]) ol(`M${cx + s * 9} ${ty - 5}Q${cx + s * 20} ${ty - 9} ${cx + s * 27} ${ty - 4}Q${cx + s * 20} ${ty - 3} ${cx + s * 9} ${ty - 1}Z`, '#1f1a18', 0.7);
        ol(`M${cx - W - 1.4} ${ty + 6}Q${cx - W - 1} ${ty - 6} ${cx - 8} ${ty - 7}Q${cx - 7} ${ty - 17} ${cx} ${ty - 17}Q${cx + 7} ${ty - 17} ${cx + 8} ${ty - 7}Q${cx + W + 1} ${ty - 6} ${cx + W + 1.4} ${ty + 6}Q${cx} ${ty - 0.6} ${cx - W - 1.4} ${ty + 6}Z`, '#26201d');
        C.strokeStyle = 'rgba(255,240,210,.22)';
        C.stroke(P(`M${cx - 8} ${ty - 6}Q${cx} ${ty - 9} ${cx + 8} ${ty - 6}`));
        if (r === 1) {
          C.fillStyle = '#d9b25c';
          C.beginPath();
          C.arc(cx, ty - 3.4, 2.4, 0, 7);
          C.fill();
        }
      } else if (r === 4) {
        ol(`M${cx - 27} ${ty + 6}Q${cx - 9} ${ty - 5} ${cx} ${ty - 15}Q${cx + 9} ${ty - 5} ${cx + 27} ${ty + 6}Q${cx} ${ty - 1} ${cx - 27} ${ty + 6}Z`, '#d3b06c');
        C.strokeStyle = 'rgba(90,58,20,.5)';
        C.lineWidth = 0.6;
        for (let i = -4; i < 5; i++) C.stroke(P(`M${cx} ${ty - 14}Q${cx + i * 3.4} ${ty - 5} ${cx + i * 6} ${ty + 4 - (4 - Math.abs(i)) * 0.9}`));
      } else if (!fem) ol(`M${cx - 9} ${ty + 1}L${cx - 10} ${ty - 11}Q${cx} ${ty - 16} ${cx + 10} ${ty - 11}L${cx + 9} ${ty + 1}Q${cx} ${ty - 2.6} ${cx - 9} ${ty + 1}Z`, mix(p.col, '#241a14', 0.62));
      else pin('#e2bd6a');
      return;
    }
    if (L === 4) {
      if (r === 4) return hat(C, P, { ...p, look: 3 }, { ...o, L: 3 });
      const c = r === 3 ? '#3a2a1c' : mix(p.col, '#1c1614', 0.66);
      ol(`M${cx - 24} ${ty + 4}Q${cx - 14} ${ty - 3} ${cx - 11} ${ty - 5}Q${cx - 10} ${ty - 17} ${cx} ${ty - 17}Q${cx + 10} ${ty - 17} ${cx + 11} ${ty - 5}Q${cx + 14} ${ty - 3} ${cx + 24} ${ty + 4}Q${cx} ${ty - 3} ${cx - 24} ${ty + 4}Z`, c);
      band(C, P, `M${cx - 11} ${ty - 4.4}Q${cx} ${ty - 7.6} ${cx + 11} ${ty - 4.4}`, c2, 1.8, 'rgba(20,10,4,.5)');
      if (r !== 3) {
        ol(`M${cx + 9} ${ty - 6}Q${cx + 18} ${ty - 23} ${cx + 5} ${ty - 27}Q${cx + 11} ${ty - 17} ${cx + 9} ${ty - 6}Z`, r === 1 ? '#efe4c8' : '#5f8f8a', 0.6);
      }
      return;
    }
    if (L === 5) {
      if (r === 1 || r === 3) {
        ol(`M${cx - 12} ${ty - 1}L${cx - 11} ${ty - 23}Q${cx} ${ty - 26} ${cx + 11} ${ty - 23}L${cx + 12} ${ty - 1}Z`, '#24201e');
        ol(`M${cx - 20} ${ty + 2}Q${cx} ${ty - 5} ${cx + 20} ${ty + 2}Q${cx} ${ty + 7} ${cx - 20} ${ty + 2}Z`, '#2b2624');
        band(C, P, `M${cx - 11.8} ${ty - 5}Q${cx} ${ty - 8} ${cx + 11.8} ${ty - 5}`, p.col, 2.8, 'rgba(0,0,0,.4)');
      } else {
        const c = r === 2 ? '#26333a' : '#6a5844';
        ol(`M${cx - W - 2} ${ty + 3}Q${cx - W - 4} ${ty - 10} ${cx} ${ty - 11.4}Q${cx + W + 4} ${ty - 10} ${cx + W + 2} ${ty + 3}Q${cx} ${ty - 2} ${cx - W - 2} ${ty + 3}Z`, c);
        ol(`M${cx - 12} ${ty + 2.4}Q${cx} ${ty - 2} ${cx + 12} ${ty + 2.4}Q${cx} ${ty + 8} ${cx - 12} ${ty + 2.4}Z`, r === 2 ? '#14181a' : '#5a4a38');
        if (r === 2) {
          C.fillStyle = '#d9b45c';
          C.beginPath();
          C.arc(cx, ty - 4.4, 2.2, 0, 7);
          C.fill();
        }
      }
      return;
    }
    if (L === 6) {
      if (h(p.seed, 14) > 0.42 && r !== 4) {
        C.strokeStyle = '#2a2a2c';
        C.lineWidth = 1;
        const ey = o.ey + 0.2;
        for (const s of [-1, 1]) {
          C.beginPath();
          C.roundRect(cx + s * 7 - 5.6, ey - 4, 11.2, 8, 3);
          C.stroke();
          C.fillStyle = 'rgba(210,232,240,.16)';
          C.fill();
        }
        C.stroke(P(`M${cx - 1.4} ${ey - 1}Q${cx} ${ey - 2} ${cx + 1.4} ${ey - 1}`));
      }
      if (r === 4) {
        ol(`M${cx - W - 2} ${ty + 5}Q${cx - W - 3} ${ty - 9} ${cx} ${ty - 10}Q${cx + W + 3} ${ty - 9} ${cx + W + 2} ${ty + 5}Q${cx} ${ty - 1} ${cx - W - 2} ${ty + 5}Z`, '#4f7f55');
        ol(`M${cx - 13} ${ty + 3}Q${cx} ${ty - 2} ${cx + 13} ${ty + 3}Q${cx} ${ty + 8.4} ${cx - 13} ${ty + 3}Z`, '#3c6643');
      }
      return;
    }
    // 生態城市：耳側的薄片
    C.strokeStyle = 'rgba(255,255,255,.95)';
    C.lineWidth = 2;
    C.stroke(P(`M${cx + W + 1.4} ${o.ey - 3}Q${cx + W + 3.4} ${o.ey + 4} ${cx + W - 1} ${o.ey + 10}`));
    C.strokeStyle = p.col;
    C.lineWidth = 0.9;
    C.stroke(P(`M${cx + W + 1.4} ${o.ey - 3}Q${cx + W + 3.4} ${o.ey + 4} ${cx + W - 1} ${o.ey + 10}`));
    if (r === 1 || fem) {
      C.fillStyle = '#5fb08a';
      C.fill(P(`M${cx - W} ${ty + 3}q-2 -9 7 -12q3 9 -7 12`));
      C.fill(P(`M${cx - W + 5} ${ty - 1}q1 -9 10 -9q-1 9 -10 9`));
    }
  }
  // 背景：每個時代一間屋子的一角
  function back(C, L, p) {
    const A = [
        ['#b98a55', '#5a3a20'],
        ['#a89058', '#3a4a3a'],
        ['#a4402c', '#2c1310'],
        ['#cfe0d2', '#7f9f93'],
        ['#6f8fa0', '#24323f'],
        ['#a99a80', '#3a3a38'],
        ['#dfe4e2', '#98a6aa'],
        ['#eaf7ee', '#8fcbb0'],
      ][L],
      g = C.createRadialGradient(36, 34, 4, 50, 60, 84);
    g.addColorStop(0, A[0]);
    g.addColorStop(1, A[1]);
    C.fillStyle = g;
    C.fillRect(0, 0, 100, 124);
    const P = (s) => new Path2D(s);
    C.globalAlpha = 0.3;
    C.strokeStyle = L > 5 ? '#ffffff' : L === 3 ? '#f7fbf4' : '#1a0f08';
    C.fillStyle = C.strokeStyle;
    C.lineWidth = 2;
    if (L === 0) C.stroke(P('M-4 40L50 -8L104 40M8 124L24 18M92 124L76 18M0 60L100 52M0 84L100 78'));
    else if (L === 1) {
      for (let y = 0; y < 124; y += 9) C.stroke(P(`M0 ${y}L100 ${y + 1.5}`));
    } else if (L === 2) {
      C.fillRect(4, 0, 10, 124);
      C.fillRect(86, 0, 10, 124);
      C.stroke(P('M14 14L86 14M14 20L86 20'));
    } else if (L === 3) {
      C.lineWidth = 1.4;
      C.stroke(P('M-6 92Q14 62 28 80Q44 52 62 76Q82 50 108 84M-6 104Q30 86 56 98Q80 84 108 100'));
      C.beginPath();
      C.arc(78, 26, 9, 0, 7);
      C.fill();
    } else if (L === 4) {
      C.lineWidth = 1.4;
      C.stroke(P('M16 90L16 22M16 26L34 40L16 42M16 44L36 60L16 62M84 90L84 14M84 18L64 36L84 38M84 42L60 60L84 62M0 92L100 92'));
    } else if (L === 5) {
      C.fillRect(8, 30, 9, 94);
      C.fillRect(80, 16, 10, 108);
      C.beginPath();
      C.arc(16, 20, 7, 0, 7);
      C.arc(26, 14, 9, 0, 7);
      C.fill();
    } else if (L === 6) {
      C.globalAlpha = 0.5;
      for (const [x, y, w] of [[2, 40, 15], [20, 20, 12], [72, 28, 13], [87, 48, 14]]) C.fillRect(x, y, w, 124);
    } else {
      C.globalAlpha = 0.6;
      C.lineWidth = 1.2;
      C.stroke(P('M8 124Q6 70 30 34M20 80Q34 72 36 58M14 96Q0 86 2 70M92 124Q96 74 74 40M84 78Q72 70 70 56'));
      C.beginPath();
      C.arc(76, 24, 10, 0, 7);
      C.stroke();
    }
    C.globalAlpha = 1;
  }
  const API = { ROLE, TITLE, person, draw, h, mix };
  return API;
})();
