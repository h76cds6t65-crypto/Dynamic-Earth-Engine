/* 介面材質：八種時代的板面、邊框、像框、時計、數字寫法。全部用程式畫，沒有用任何遊戲的圖。 */
window.Skin = (() => {
  const h = (n) => {
    const v = Math.sin(n * 78.233 + 4.1) * 43758.5453;
    return v - Math.floor(v);
  };
  const cv = (w, hh = w, k = 1) => {
    const c = document.createElement('canvas');
    c.width = w * k;
    c.height = hh * k;
    const x = c.getContext('2d');
    x.scale(k, k);
    x.lineCap = x.lineJoin = 'round';
    return [c, x];
  };
  const P = (s) => new Path2D(s),
    TAU = Math.PI * 2;
  const NAME = ['獸皮與骨', '青銅', '漆木與竹簡', '裱綾與宣紙', '海圖木與黃銅', '鑄鐵與琺瑯', '烤漆與螢幕', '活葉玻璃'];
  const PAL = [
    { pn: '#4d3524', ink: '#f6e6c6', dim: '#d8bd95', line: '#8b6846', acc: '#d9703f', on: '#e2c08a', onk: '#2e1c10', well: 'rgba(24,13,6,.42)', bad: '#ff9d78', good: '#c9cf86' },
    { pn: '#22362f', ink: '#efe3b8', dim: '#b4c0a0', line: '#5f7f68', acc: '#d3a24c', on: '#d3a24c', onk: '#17241f', well: 'rgba(8,18,15,.46)', bad: '#ffa58a', good: '#a9d6a4' },
    { pn: '#2b1412', ink: '#f5dfae', dim: '#d2ab84', line: '#87352a', acc: '#e0583f', on: '#a8301f', onk: '#fdeec6', well: 'rgba(10,3,2,.5)', bad: '#ff9b84', good: '#c3cf8c' },
    { pn: '#efe5cb', ink: '#2a2217', dim: '#65563b', line: '#b7a67b', acc: '#a92f1c', on: '#2f4d47', onk: '#f6eed8', well: 'rgba(120,98,54,.13)', bad: '#a92f1c', good: '#33664d' },
    { pn: '#38251a', ink: '#f5e6c0', dim: '#cfb285', line: '#8d6a3a', acc: '#e0ac52', on: '#d0a04a', onk: '#24170d', well: 'rgba(14,8,4,.46)', bad: '#ffa184', good: '#b7d3a0' },
    { pn: '#262b2d', ink: '#f1ead9', dim: '#b7b9ac', line: '#5d6568', acc: '#e07a4c', on: '#ece2c8', onk: '#22282a', well: 'rgba(6,9,10,.46)', bad: '#ff9d7d', good: '#a9d0b4' },
    { pn: '#eeece6', ink: '#1b1f22', dim: '#555c61', line: '#c6c3ba', acc: '#c2470f', on: '#1f2a30', onk: '#f7f5ef', well: 'rgba(30,40,46,.075)', bad: '#b33a0c', good: '#1f6b4a' },
    { pn: '#e2f1e8', ink: '#0f332a', dim: '#376153', line: '#9ccab6', acc: '#0d755a', on: '#0f6b52', onk: '#effaf4', well: 'rgba(24,110,84,.1)', bad: '#a63c1a', good: '#0d755a' },
  ];
  const FONT = [
    '"LXGW WenKai TC","Kaiti TC","BiauKai",serif',
    '"LXGW WenKai TC","Kaiti TC","BiauKai",serif',
    '"LXGW WenKai TC","Kaiti TC","BiauKai",serif',
    '"Cactus Classical Serif","Noto Serif TC","Songti TC",serif',
    '"Noto Serif TC","Songti TC","PMingLiU",serif',
    '"WDXL Lubrifont TC","Noto Sans TC","PingFang TC",sans-serif',
    '"Noto Sans TC","PingFang TC",sans-serif',
    '"Chocolate Classical Sans","Noto Sans TC","PingFang TC",sans-serif',
  ];
  const RAD = [7, 3, 2, 1, 3, 3, 8, 14];

  /* ---------- 板面 ---------- */
  function tex(k) {
    const N = 256,
      [c, x] = cv(N, N),
      p = PAL[k];
    x.fillStyle = p.pn;
    x.fillRect(0, 0, N, N);
    const at = (fn, X, Y) => {
      for (const a of [-N, 0, N])
        for (const b of [-N, 0, N]) {
          x.save();
          x.translate(X + a, Y + b);
          fn();
          x.restore();
        }
    };
    const blot = (n, col, r0, r1, s = 0) => {
      for (let i = 0; i < n; i++) {
        const r = r0 + h(i + s) * (r1 - r0);
        at(
          () => {
            const g = x.createRadialGradient(0, 0, 0, 0, 0, r);
            g.addColorStop(0, col);
            g.addColorStop(1, col.replace(/[\d.]+\)$/, '0)'));
            x.fillStyle = g;
            x.fillRect(-r, -r, r * 2, r * 2);
          },
          h(i * 3 + s) * N,
          h(i * 7 + s + 2) * N,
        );
      }
    };
    if (k === 0) {
      blot(16, 'rgba(150,108,68,.24)', 26, 74);
      blot(12, 'rgba(24,12,4,.3)', 24, 70, 40);
      x.lineWidth = 0.7;
      for (let i = 0; i < 620; i++) {
        x.strokeStyle = i % 3 ? 'rgba(28,14,6,.2)' : 'rgba(224,186,134,.13)';
        at(() => x.stroke(P(`M0 0q${1 + h(i) * 2} 3 ${h(i + 9) * 3} ${5 + h(i + 5) * 5}`)), h(i * 1.7) * N, h(i * 2.3 + 1) * N);
      }
    } else if (k === 1) {
      blot(20, 'rgba(92,146,120,.2)', 14, 52);
      blot(14, 'rgba(6,14,12,.34)', 20, 60, 50);
      blot(26, 'rgba(178,146,74,.12)', 6, 22, 90);
      for (let i = 0; i < 500; i++) {
        x.fillStyle = i % 2 ? 'rgba(148,196,164,.17)' : 'rgba(4,12,10,.26)';
        x.fillRect(h(i) * N, h(i * 1.9 + 3) * N, 1.4, 1.4);
      }
    } else if (k === 2) {
      blot(8, 'rgba(142,40,26,.2)', 50, 100);
      x.strokeStyle = 'rgba(236,180,110,.055)';
      x.lineWidth = 0.8;
      for (let i = 0; i < 26; i++) at(() => x.stroke(P(`M0 0l${(h(i) - 0.5) * 30} ${14 + h(i + 4) * 26}l${(h(i + 2) - 0.5) * 22} ${10 + h(i + 6) * 20}`)), h(i * 3.1) * N, h(i * 5.7) * N);
    } else if (k === 3) {
      blot(12, 'rgba(186,152,86,.13)', 30, 90);
      x.lineWidth = 0.6;
      for (let i = 0; i < 240; i++) {
        x.strokeStyle = i % 3 ? 'rgba(146,118,68,.17)' : 'rgba(255,252,240,.5)';
        at(() => x.stroke(P(`M0 0q${(h(i) - 0.5) * 16} ${(h(i + 3) - 0.5) * 12} ${(h(i + 1) - 0.5) * 30} ${(h(i + 5) - 0.5) * 16}`)), h(i * 1.3) * N, h(i * 2.9) * N);
      }
    } else if (k === 4) {
      for (let i = 0; i < 74; i++) {
        const y = (i / 74) * N,
          a = 2 + h(i) * 5;
        x.strokeStyle = i % 3 === 0 ? 'rgba(12,6,2,.34)' : i % 3 === 1 ? 'rgba(168,118,70,.17)' : 'rgba(60,36,18,.3)';
        x.lineWidth = 0.6 + h(i + 7) * 2.2;
        x.beginPath();
        for (let q = 0; q <= N; q += 8) x.lineTo(q, y + a * Math.sin((q / N) * TAU + h(i >> 3) * 6) + 1.6 * Math.sin((q / N) * TAU * 3 + i));
        x.stroke();
      }
    } else if (k === 5) {
      blot(12, 'rgba(120,132,136,.12)', 30, 80);
      for (let i = 0; i < 2600; i++) {
        x.fillStyle = i % 2 ? 'rgba(214,224,226,.07)' : 'rgba(0,0,0,.26)';
        x.fillRect(h(i) * N, h(i * 1.37 + 8) * N, 1.3, 1.3);
      }
    } else if (k === 6) {
      const g = x.createLinearGradient(0, 0, 0, N);
      g.addColorStop(0, 'rgba(255,255,255,.5)');
      g.addColorStop(0.5, 'rgba(255,255,255,0)');
      g.addColorStop(1, 'rgba(255,255,255,.5)');
      x.fillStyle = g;
      x.fillRect(0, 0, N, N);
    } else {
      blot(9, 'rgba(255,255,255,.55)', 40, 100);
      x.strokeStyle = 'rgba(38,140,104,.12)';
      x.lineWidth = 1.2;
      for (let i = 0; i < 5; i++)
        at(() => {
          x.rotate(h(i + 3) * 6);
          x.stroke(P('M0 0Q40 -8 92 0M16 -2Q26 -18 40 -26M34 -4Q46 -18 62 -24M52 -4Q64 -14 78 -18M22 -3Q30 10 44 18M42 -4Q52 8 66 14'));
        }, h(i * 3) * N, h(i * 5 + 1) * N);
    }
    return c;
  }

  /* ---------- 邊框：九宮格，角 32、邊 32 ---------- */
  function frame(k) {
    const N = 96,
      K = 2,
      [c, x] = cv(N, N, K);
    const strip = [
      () => {
        x.fillStyle = '#2b1a0e';
        x.fillRect(0, 0, N, 9);
        x.fillStyle = 'rgba(214,170,116,.35)';
        x.fillRect(0, 8.4, N, 1);
        for (let i = 0; i < 12; i++) {
          const X = i * 8 + 4;
          for (const [w, s] of [[2.8, '#1a0e06'], [1.7, '#ecdcb8']]) {
            x.strokeStyle = s;
            x.lineWidth = w;
            x.stroke(P(`M${X - 2.4} 2L${X + 2.4} 7M${X + 2.4} 2L${X - 2.4} 7`));
          }
        }
      },
      () => {
        const g = x.createLinearGradient(0, 0, 0, 12);
        g.addColorStop(0, '#e0bd6d');
        g.addColorStop(0.25, '#8f7434');
        g.addColorStop(0.8, '#4f5f42');
        g.addColorStop(1, '#22302a');
        x.fillStyle = g;
        x.fillRect(0, 0, N, 12);
        x.strokeStyle = '#1d2a22';
        x.lineWidth = 1.5;
        for (let i = 0; i < 6; i++) {
          const X = i * 16;
          x.stroke(P(`M${X + 1.4} 10L${X + 1.4} 2.6L${X + 9} 2.6L${X + 9} 8L${X + 4.4} 8L${X + 4.4} 5.4L${X + 6.4} 5.4M${X + 12} 2.4L${X + 12} 10L${X + 14.4} 10`));
        }
        x.strokeStyle = 'rgba(248,226,158,.5)';
        x.lineWidth = 0.7;
        x.stroke(P(`M0 .6L${N} .6`));
      },
      () => {
        x.fillStyle = '#120807';
        x.fillRect(0, 0, N, 12);
        x.fillStyle = '#b5341f';
        x.fillRect(0, 1, N, 1.5);
        x.fillRect(0, 9.6, N, 1.4);
        x.strokeStyle = '#d1583a';
        x.lineWidth = 1.2;
        for (let i = 0; i < 6; i++) x.stroke(P(`M${i * 16} 7.4q4 -5 8 -1.6q2.6 2.4 -.6 2.8q-2 -.4 -.8 -1.8M${i * 16 + 8} 5.8q4 -2.6 8 1.6`));
      },
      () => {
        x.fillStyle = '#9fb8a4';
        x.fillRect(0, 0, N, 12);
        for (let i = 0; i < 12; i++)
          for (let j = 0; j < 2; j++) {
            x.fillStyle = (i + j) % 2 ? 'rgba(240,248,236,.55)' : 'rgba(62,100,82,.42)';
            const X = i * 8 + 4,
              Y = 3 + j * 6;
            x.fill(P(`M${X} ${Y - 2.3}L${X + 2.6} ${Y}L${X} ${Y + 2.3}L${X - 2.6} ${Y}Z`));
          }
        x.fillStyle = '#f8f2df';
        x.fillRect(0, 11, N, 1.6);
        x.fillStyle = '#6d5a34';
        x.fillRect(0, 0, N, 0.9);
        x.fillRect(0, 12.4, N, 0.7);
      },
      () => {
        x.fillStyle = '#1c1009';
        x.fillRect(0, 0, N, 11);
        const g = x.createLinearGradient(0, 2, 0, 9);
        g.addColorStop(0, '#f6dc98');
        g.addColorStop(0.5, '#c4923e');
        g.addColorStop(1, '#6a4515');
        x.fillStyle = g;
        x.fillRect(0, 2.2, N, 6.4);
        x.strokeStyle = 'rgba(64,38,8,.8)';
        x.lineWidth = 1.1;
        for (let i = 0; i < 24; i++) x.stroke(P(`M${i * 4 - 1} 8.6Q${i * 4 + 2.4} 6.6 ${i * 4 + 3} 2.2`));
      },
      () => {
        const g = x.createLinearGradient(0, 0, 0, 12);
        g.addColorStop(0, '#7d878a');
        g.addColorStop(0.16, '#4d5659');
        g.addColorStop(0.84, '#343b3e');
        g.addColorStop(1, '#0f1213');
        x.fillStyle = g;
        x.fillRect(0, 0, N, 12);
        for (let i = 0; i < 6; i++) {
          const X = i * 16 + 8;
          x.fillStyle = 'rgba(0,0,0,.5)';
          x.beginPath();
          x.arc(X + 0.4, 6.7, 2.7, 0, 7);
          x.fill();
          const q = x.createRadialGradient(X - 0.9, 5, 0, X, 6, 2.6);
          q.addColorStop(0, '#c3cccd');
          q.addColorStop(1, '#5b6467');
          x.fillStyle = q;
          x.beginPath();
          x.arc(X, 6, 2.4, 0, 7);
          x.fill();
        }
      },
      () => {
        x.fillStyle = '#fbfaf7';
        x.fillRect(0, 0, N, 3);
        x.fillStyle = '#aeb0ab';
        x.fillRect(0, 0, N, 1);
      },
      () => {
        x.fillStyle = 'rgba(255,255,255,.9)';
        x.fillRect(0, 0, N, 2.2);
        x.fillStyle = 'rgba(28,140,104,.5)';
        x.fillRect(0, 2.2, N, 0.8);
      },
    ][k];
    const side = (i, fn) => {
      x.save();
      x.translate(N / 2, N / 2);
      x.rotate((i * Math.PI) / 2);
      x.translate(-N / 2, -N / 2);
      fn();
      x.restore();
    };
    const T = [9, 12, 12, 13, 11, 12, 3, 3][k];
    for (let i = 0; i < 4; i++)
      side(i, () => {
        x.beginPath();
        x.moveTo(0, 0);
        x.lineTo(N, 0);
        x.lineTo(N - T, T);
        x.lineTo(T, T);
        x.clip();
        strip();
      });
    const corner = [
      () => {
        x.save();
        x.translate(8, 8);
        x.rotate(Math.PI / 4);
        x.strokeStyle = '#1a0e06';
        x.fillStyle = '#efe2c2';
        x.lineWidth = 1.3;
        const q = P('M-3 -11q-4 0 -3.4 4q2 2 1.6 7q.4 5 -1.6 7q-.6 4 3.4 4q3 1 3 -1q0 2 3 1q4 0 3.4 -4q-2 -2 -1.6 -7q-.4 -5 1.6 -7q.6 -4 -3.4 -4q-3 -1 -3 1q0 -2 -3 -1Z');
        x.fill(q);
        x.stroke(q);
        x.strokeStyle = '#7c4a26';
        x.lineWidth = 1.5;
        x.stroke(P('M-6 -2L6 -2M-6 0.4L6 0.4M-6 2.8L6 2.8'));
        x.restore();
      },
      () => {
        const g = x.createLinearGradient(0, 0, 22, 22);
        g.addColorStop(0, '#f0d083');
        g.addColorStop(0.5, '#a9853a');
        g.addColorStop(1, '#4a5c40');
        x.fillStyle = g;
        x.strokeStyle = '#18231d';
        x.lineWidth = 1.2;
        const q = P('M.8 .8L23 .8L23 10L16 16L10 23L.8 23Z');
        x.fill(q);
        x.stroke(q);
        for (const [X, Y, r] of [[9, 9, 5], [18, 5, 2], [5, 18, 2]]) {
          const b = x.createRadialGradient(X - r * 0.4, Y - r * 0.5, 0, X, Y, r);
          b.addColorStop(0, '#fff0b8');
          b.addColorStop(0.5, '#b98f3e');
          b.addColorStop(1, '#3f3a1e');
          x.fillStyle = b;
          x.beginPath();
          x.arc(X, Y, r, 0, 7);
          x.fill();
          x.lineWidth = 0.7;
          x.stroke();
        }
      },
      () => {
        const g = x.createLinearGradient(0, 0, 20, 20);
        g.addColorStop(0, '#f7dc94');
        g.addColorStop(1, '#8c6426');
        x.fillStyle = g;
        x.strokeStyle = '#1a0a06';
        x.lineWidth = 1;
        const q = P('M.6 .6L25 .6Q24 6 18 6.4Q15 7 15 10Q18.4 10.6 17.6 14.4Q14 18.4 10 15Q7 15 6.4 18Q6 24 .6 25Z');
        x.fill(q);
        x.stroke(q);
        x.fillStyle = '#7c2417';
        x.beginPath();
        x.arc(7, 7, 2.4, 0, 7);
        x.fill();
      },
      () => {
        x.fillStyle = '#5c3a22';
        x.fill(P('M0 0L15 0L0 15Z'));
        x.strokeStyle = '#d9b970';
        x.lineWidth = 1;
        x.stroke(P('M15 0L0 15M11 0L0 11'));
        x.fillStyle = '#e9d6a4';
        x.beginPath();
        x.arc(3.6, 3.6, 1.6, 0, 7);
        x.fill();
      },
      () => {
        const g = x.createLinearGradient(0, 0, 22, 22);
        g.addColorStop(0, '#fbe4a4');
        g.addColorStop(0.6, '#c08c38');
        g.addColorStop(1, '#6a4515');
        x.fillStyle = g;
        x.strokeStyle = '#1c1009';
        x.lineWidth = 1.1;
        const q = P('M.6 .6L27 .6L20 9L17 17L9 20L.6 27Z');
        x.fill(q);
        x.stroke(q);
        x.lineWidth = 0.8;
        x.strokeStyle = '#4a2c0a';
        x.beginPath();
        x.arc(10, 10, 5, 0, 7);
        x.stroke();
        x.fillStyle = '#4a2c0a';
        x.fill(P('M10 3L11.4 8.6L17 10L11.4 11.4L10 17L8.6 11.4L3 10L8.6 8.6Z'));
      },
      () => {
        const g = x.createLinearGradient(0, 0, 24, 24);
        g.addColorStop(0, '#8a9497');
        g.addColorStop(1, '#3c4447');
        x.fillStyle = g;
        x.strokeStyle = '#0c0f10';
        x.lineWidth = 1.2;
        const q = P('M.6 .6L27 .6L27 8L8 27L.6 27Z');
        x.fill(q);
        x.stroke(q);
        x.fillStyle = '#a9b3b5';
        const b = P('M10 3.4L15.6 6.6L15.6 13L10 16.2L4.4 13L4.4 6.6Z');
        x.fill(b);
        x.stroke(b);
        x.strokeStyle = '#343c3f';
        x.lineWidth = 1.6;
        x.stroke(P('M6.8 9.8L13.2 9.8'));
      },
      () => {},
      () => {
        x.strokeStyle = 'rgba(20,122,90,.8)';
        x.lineWidth = 1.2;
        x.stroke(P('M3 30Q4 14 14 9Q20 5 30 3'));
        x.fillStyle = 'rgba(52,164,122,.82)';
        x.fill(P('M14 9q1 -7 9 -7q-1 7 -9 7ZM7 17q-6 -2 -5 -9q6 2 5 9ZM10 13q7 2 7 9q-7 -2 -7 -9Z'));
      },
    ][k];
    for (let i = 0; i < 4; i++) side(i, corner);
    return c;
  }
  const url = {};
  const get = (k) => (url[k] ??= { t: tex(k).toDataURL(k === 3 || k === 5 ? 'image/png' : 'image/png'), f: frame(k).toDataURL() });
  let cur = -1;
  function apply(el, k, acc) {
    if (cur !== k) {
      const p = PAL[k],
        g = get(k),
        s = el.style;
      s.setProperty('--tx', `url(${g.t})`);
      s.setProperty('--fr', `url(${g.f})`);
      for (const q of ['pn', 'ink', 'dim', 'line', 'acc', 'on', 'onk', 'well', 'bad', 'good']) s.setProperty('--' + q, p[q]);
      s.setProperty('--hf', FONT[k]);
      s.setProperty('--rd', RAD[k] + 'px');
      s.setProperty('--isw', [2.3, 2.1, 1.9, 1.7, 1.7, 2.2, 1.7, 1.6][k]);
      s.setProperty('--fw', [9, 11, 11, 11, 10, 11, 4, 5][k] + 'px');
      el.dataset.era = k;
      if (cur >= 0) {
        el.classList.remove('turn');
        void el.offsetWidth;
        el.classList.add('turn');
      }
      cur = k;
    }
    el.style.setProperty('--me', acc);
  }

  /* ---------- 像框 ---------- */
  function medal(C, k, s, face, heir, tick) {
    // s：像素大小；face(ctx, 寬)：畫半身像
    const R = s / 2,
      u = s / 112,
      p = PAL[k];
    C.save();
    C.translate(R, R);
    C.scale(u, u);
    C.lineJoin = C.lineCap = 'round';
    const sq = k === 6,
      clip = () => {
        C.beginPath();
        sq ? C.roundRect(-42, -46, 84, 92, 9) : C.arc(0, 0, 42, 0, 7);
      };
    C.shadowColor = 'rgba(8,6,4,.5)';
    C.shadowBlur = 9 * u;
    C.shadowOffsetY = 3 * u;
    C.fillStyle = p.pn;
    C.beginPath();
    sq ? C.roundRect(-48, -52, 96, 104, 13) : C.arc(0, 0, 51, 0, 7);
    C.fill();
    C.shadowColor = 'transparent';
    C.save();
    clip();
    C.clip();
    C.translate(-50, sq ? -47 : -48);
    face(C, 100);
    C.restore();
    const ring = (r, w, c) => {
        C.strokeStyle = c;
        C.lineWidth = w;
        C.beginPath();
        C.arc(0, 0, r, 0, 7);
        C.stroke();
      },
      lin = (...a) => {
        const g = C.createLinearGradient(-40, -50, 40, 50);
        a.forEach((c, i) => g.addColorStop(i / (a.length - 1), c));
        return g;
      },
      rot = (n, fn, o = 0) => {
        for (let i = 0; i < n; i++) {
          C.save();
          C.rotate(((i + o) / n) * TAU);
          fn(i);
          C.restore();
        }
      };
    if (k === 0) {
      ring(47, 11, lin('#a5784a', '#6a4426', '#4a2c16'));
      ring(41.6, 1.4, '#22120a');
      ring(52.6, 1.4, '#22120a');
      rot(14, () => {
        C.strokeStyle = '#1f1008';
        C.lineWidth = 4.4;
        C.stroke(P('M-2.4 -53L-1 -41.6M1.8 -53L3.2 -41.6'));
        C.strokeStyle = '#d9c094';
        C.lineWidth = 2.3;
        C.stroke(P('M-2.4 -53L-1 -41.6M1.8 -53L3.2 -41.6'));
      });
      rot(7, () => {
        C.fillStyle = '#f2e6c8';
        C.strokeStyle = '#22120a';
        C.lineWidth = 1;
        const q = P('M-3 -52Q0 -54 3 -52Q3.4 -45 0 -39Q-3.4 -45 -3 -52Z');
        C.fill(q);
        C.stroke(q);
      }, 0.5);
    } else if (k === 1) {
      ring(47, 12, lin('#e8c878', '#8f7a3a', '#48624c', '#2a3a32'));
      ring(52.6, 1.3, '#101a15');
      ring(41.4, 1.3, '#101a15');
      C.fillStyle = '#1c2a22';
      rot(36, () => C.fill(P('M-3 -52L0 -48L3 -52Z')));
      rot(24, () => {
        C.fillStyle = 'rgba(255,236,170,.75)';
        C.beginPath();
        C.arc(0, -44.6, 1.3, 0, 7);
        C.fill();
      });
      rot(4, () => {
        C.fillStyle = lin('#ffe9ac', '#a9853a', '#4a4a26');
        C.strokeStyle = '#101a15';
        C.lineWidth = 1;
        C.beginPath();
        C.arc(0, -47.4, 5, 0, 7);
        C.fill();
        C.stroke();
      }, 0.5);
    } else if (k === 2) {
      ring(47, 11.4, '#130807');
      ring(52, 2, '#b5341f');
      ring(42, 1.8, '#b5341f');
      C.fillStyle = '#c8452c';
      rot(20, () => C.fill(P('M-4.6 -50.6L4.6 -50.6L0 -44.4Z')));
      C.fillStyle = '#e8c06a';
      rot(20, () => (C.beginPath(), C.arc(0, -48.8, 0.9, 0, 7), C.fill()));
      rot(4, () => {
        C.fillStyle = lin('#fbe2a0', '#a87c34');
        C.strokeStyle = '#1a0a06';
        C.lineWidth = 0.9;
        const q = P('M0 -54.6Q6 -51 4.6 -46.6Q2.6 -42.6 0 -40.6Q-2.6 -42.6 -4.6 -46.6Q-6 -51 0 -54.6Z');
        C.fill(q);
        C.stroke(q);
      });
    } else if (k === 3) {
      ring(47, 11.4, lin('#e2efdf', '#a9c6b2', '#83a693'));
      ring(52.7, 1, '#5e7a6a');
      ring(41.4, 1.6, '#6d5a34');
      C.strokeStyle = 'rgba(74,112,92,.62)';
      C.lineWidth = 1;
      rot(22, () => C.stroke(P('M-5.6 -42.4Q-6.6 -50 0 -52Q6.6 -50 5.6 -42.4M0 -50L0 -44.6')));
    } else if (k === 4) {
      ring(47, 11.6, lin('#ffe9b0', '#c9973f', '#7d5419', '#c79540'));
      ring(52.8, 1.2, '#2a1808');
      ring(41.2, 1.3, '#2a1808');
      C.strokeStyle = '#3f2608';
      rot(72, (i) => {
        C.lineWidth = i % 6 ? 0.7 : 1.5;
        C.stroke(P(i % 6 ? 'M0 -52L0 -49' : 'M0 -52L0 -46'));
      });
      rot(4, () => {
        C.fillStyle = '#3f2608';
        C.fill(P('M0 -46.6L2.6 -42L-2.6 -42Z'));
      });
    } else if (k === 5) {
      ring(47, 12, lin('#8f999c', '#525b5e', '#2b3133'));
      ring(52.8, 1.2, '#0c0f10');
      ring(42.2, 3, lin('#f0d190', '#a87a34'));
      C.fillStyle = '#c2cbcc';
      C.strokeStyle = '#14181a';
      C.lineWidth = 0.9;
      rot(12, () => {
        C.beginPath();
        C.arc(0, -48.4, 2.5, 0, 7);
        C.fill();
        C.stroke();
      });
    } else if (k === 6) {
      C.strokeStyle = '#fbfaf7';
      C.lineWidth = 6;
      C.beginPath();
      C.roundRect(-45, -49, 90, 98, 11);
      C.stroke();
      C.strokeStyle = '#8c9194';
      C.lineWidth = 1;
      C.beginPath();
      C.roundRect(-48.4, -52.4, 96.8, 104.8, 13);
      C.stroke();
    } else {
      ring(47, 10, 'rgba(240,252,246,.9)');
      ring(52.4, 1.2, 'rgba(18,116,86,.6)');
      ring(42, 1.2, 'rgba(18,116,86,.6)');
      rot(13, (i) => {
        C.fillStyle = i % 2 ? '#4fb48c' : '#8fd0b0';
        C.fill(P('M-6 -46Q0 -54 7 -47Q0 -41.6 -6 -46Z'));
      });
    }
    // 任期：走了幾成，畫成像框上的一段弧或一條線
    if (tick != null && k !== 6) {
      C.strokeStyle = 'rgba(12,8,4,.55)';
      C.lineWidth = 3.4;
      C.beginPath();
      C.arc(0, 0, 39.4, Math.PI * 0.5, Math.PI * 0.5 + TAU * tick);
      C.stroke();
      C.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue('--x') || p.acc;
      C.lineWidth = 2;
      C.beginPath();
      C.arc(0, 0, 39.4, Math.PI * 0.5, Math.PI * 0.5 + TAU * tick);
      C.stroke();
    }
    if (heir) {
      C.translate(37, 36);
      C.fillStyle = p.pn;
      C.strokeStyle = [, '#d3a24c', '#c8452c', '#6d5a34', '#d9ac58', '#a9b3b5', '#8c9194', '#1f8f6b'][k] || '#d9c094';
      C.lineWidth = 3;
      C.beginPath();
      C.arc(0, 0, 16, 0, 7);
      C.fill();
      C.save();
      C.clip();
      C.translate(-19, -17);
      heir(C, 38);
      C.restore();
      C.stroke();
      C.strokeStyle = 'rgba(12,8,4,.7)';
      C.lineWidth = 0.9;
      C.beginPath();
      C.arc(0, 0, 17.6, 0, 7);
      C.stroke();
    }
    C.restore();
  }

  /* ---------- 時計：播放鍵外圈 ---------- */
  const ray = (n, a, b, o = 0) => {
    let d = '';
    for (let i = 0; i < n; i++) {
      const t = ((i + o) / n) * TAU;
      d += `M${(24 + a * Math.sin(t)).toFixed(1)} ${(24 - a * Math.cos(t)).toFixed(1)}L${(24 + b * Math.sin(t)).toFixed(1)} ${(24 - b * Math.cos(t)).toFixed(1)}`;
    }
    return d;
  };
  const CLOCK = [
    ['看日出', `<circle cx="24" cy="24" r="14.6" fill="var(--acc)"/><path d="${ray(11, 17, 22)}" stroke="var(--on)" stroke-width="2.6"/>`],
    ['立竿測影', `<circle cx="24" cy="24" r="21" fill="var(--on)"/><circle cx="24" cy="24" r="14" fill="var(--pn)"/><path d="${ray(16, 15.6, 19.4)}" stroke="var(--pn)" stroke-width="1.8"/>`],
    ['日晷與漏刻', `<circle cx="24" cy="24" r="21.4" fill="#120807" stroke="#d9b266" stroke-width="1.6"/><path d="${ray(12, 16, 20)}" stroke="#d9b266" stroke-width="1.6"/><circle cx="24" cy="24" r="14" fill="var(--on)"/>`],
    ['水力報時', `<circle cx="24" cy="24" r="17.4" fill="none" stroke="#7d5a30" stroke-width="2"/><path d="${ray(12, 17, 22.4)}" stroke="#7d5a30" stroke-width="4.6"/><circle cx="24" cy="24" r="14.4" fill="var(--acc)"/>`],
    ['船鐘', `<circle cx="24" cy="24" r="21.6" fill="#c9973f" stroke="#2a1808"/><path d="${ray(24, 17, 20)}" stroke="#2a1808" stroke-width="1.2"/><circle cx="24" cy="24" r="14.6" fill="#24384a"/>`],
    ['鐵路標準時', `<path d="M20 2h8v5h-8z" fill="#c9a15a"/><circle cx="24" cy="25" r="20.6" fill="#ece2c8" stroke="#b58a44" stroke-width="2.6"/><path d="${ray(12, 15.6, 18.6)}" stroke="#22282a" stroke-width="1.7" transform="translate(0 1)"/><circle cx="24" cy="25" r="13.4" fill="var(--acc)"/>`],
    ['電子鐘', `<rect x="3" y="3" width="42" height="42" rx="11" fill="var(--on)"/><path d="M9 40h30" stroke="#ff8a4c" stroke-width="2"/>`],
    ['繞日位置', `<ellipse cx="24" cy="24" rx="22" ry="22" fill="none" stroke="var(--line)" stroke-width="1.4"/><circle cx="39.6" cy="8.4" r="3.4" fill="var(--acc)"/><circle cx="24" cy="24" r="15" fill="var(--on)"/>`],
  ];
  const clock = (k, on) =>
    `<svg viewBox="0 0 48 48" aria-hidden="true">${CLOCK[k][1]}<path d="${on ? 'M19 17.6h3.6v12.8H19zM25.6 17.6h3.6v12.8h-3.6z' : 'M20 16.8l11 7.2-11 7.2z'}" fill="${[3, 4, 5, 0, 2].includes(k) ? '#fff6df' : k === 1 ? 'var(--on)' : 'var(--onk)'}"/></svg>`;

  /* ---------- 數字：越早越粗略 ---------- */
  const D_ = '〇一二三四五六七八九',
    U_ = ['', '十', '百', '千'];
  function han(n) {
    n = Math.round(n);
    if (!n) return '零';
    if (n >= 1e8) return han(n / 1e8) + '億';
    if (n >= 1e4) return han(Math.floor(n / 1e4)) + '萬' + (n % 1e4 ? (n % 1e4 < 1000 ? '零' : '') + han(n % 1e4) : '');
    const s = String(n);
    let o = '',
      z = 0;
    [...s].forEach((c, i) => {
      const u = s.length - 1 - i;
      if (c === '0') z = 1;
      else {
        o += (z && o ? '零' : '') + D_[c] + U_[u];
        z = 0;
      }
    });
    return o.replace(/^一十/, '十');
  }
  // 四個字內寫得下：大數取兩位，三位數直接唸數字
  const short = (n) => {
    if (n > 9999) {
      const m = n / 1e4,
        e = 10 ** Math.max(0, Math.floor(Math.log10(m)) - 1);
      return (m >= 1e4 ? han(Math.round(m / 1e4)) + '億' : m >= 1000 ? han(Math.round(m / 1000) * 1000) + '萬' : m >= 100 ? han(Math.round(m / 100) * 100) + '萬' : han(Math.round(m / e) * e) + '萬');
    }
    return n >= 100 ? [...String(Math.round(n))].map((c) => D_[c]).join('') : han(n);
  };
  const big = (n) => (n >= 1e8 ? +(n / 1e8).toPrecision(3) + ' 億' : n >= 1e4 ? +(n / 1e4).toPrecision(3) + ' 萬' : Math.round(n).toLocaleString('en-US'));
  // 回傳 [顯示字, 小圖]；沒有文字時只給約略多寡
  function num(n, k, max = 100) {
    const t = Math.min(1, Math.max(0, n / max)),
      bar = (v, w = 5) => {
        let s = '';
        for (let i = 0; i < v; i++) {
          const x = 3 + i * 5 + Math.floor(i / 5) * 3;
          s += (i + 1) % 5 ? `M${x} 2l${((i * 7) % 3) - 1} 9` : `M${x - 19} 9L${x - 2} 3`;
        }
        return s;
      };
    const v = Math.max(1, Math.round(t * 9)),
      tw = (n) => 3 + n * 5 + Math.floor((n - 1) / 5) * 3;
    if (k < 0) k = 0;
    if (k === 0) return [t > 0.66 ? '很多' : t > 0.3 ? '夠用' : '很少', `<svg style="width:${tw(v) * 0.82}px" viewBox="0 0 ${tw(v)} 13"><path d="${bar(v)}"/></svg>`];
    if (k === 1) {
      const e = 10 ** Math.floor(Math.log10(Math.max(1, n)));
      return ['約' + han(Math.max(1, Math.round(n / e)) * e), `<svg style="width:${tw(v) * 0.82}px" viewBox="0 0 ${tw(v)} 13"><path d="${bar(v)}"/></svg>`];
    }
    if (k === 2) {
      // 算籌
      const s = String(Math.round(n > 9999 ? n / 1e4 : n)).slice(0, 4);
      let d = '';
      [...s].forEach((c, i) => {
        const a = +c,
          x = 2 + i * 14,
          vt = (s.length - i) % 2;
        if (vt) for (let j = 0; j < (a > 5 ? a - 5 : a); j++) d += `M${x + j * 2.7} ${a > 5 ? 5 : 2}v${a > 5 ? 7 : 10}`;
        else for (let j = 0; j < (a > 5 ? a - 5 : a); j++) d += `M${x} ${11.4 - j * 2.4}h9`;
        if (a > 5) d += vt ? `M${x - 0.5} 2h${(a - 6) * 2.7 + 1}` : `M${x + 4.5} 1v${9 - (a - 6) * 2.4}`;
      });
      return [short(n), `<svg style="width:${s.length * 14 * 0.82}px" viewBox="0 0 ${s.length * 14} 13"><path d="${d}"/></svg>`];
    }
    if (k === 3) return [short(n), ''];
    if (k === 4) return [big(n), `<svg viewBox="0 0 56 13"><path d="M2 11h52M2 11v-3M15 11v-3M28 11v-5M41 11v-3M54 11v-3"/><path class="f" d="M${2 + t * 52} 8l-3 -6h6z"/></svg>`];
    if (k === 5) {
      const a = Math.PI * (1 - t);
      return [big(n), `<svg viewBox="0 0 56 13"><path d="M12 12a16 11 0 0 1 32 0"/><path class="a" d="M28 12L${28 + 13 * Math.cos(a)} ${12 - 9.4 * Math.sin(a)}"/></svg>`];
    }
    if (k === 6) return [big(n), `<svg viewBox="0 0 56 13"><path class="t" d="M1 7h54"/><path class="a" d="M1 7h${Math.max(1, t * 54)}"/></svg>`];
    return [big(n), `<svg viewBox="0 0 56 13"><path class="t" d="M2 11Q28 -3 54 7"/><path class="a" pathLength="100" stroke-dasharray="${t * 100} 200" d="M2 11Q28 -3 54 7"/></svg>`];
  }
  return { NAME, PAL, FONT, apply, medal, clock, CLOCK, num, han, big, tex, frame, get };
})();
