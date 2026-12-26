/* 規則台換上的那一份歷史：存在這台裝置的瀏覽器裡，下次打開還在。存不了就只能看比較，換不上地圖 */
window.RuleStore = (() => {
  const VER = 'a21bf6ac5a6b';
  let now = null;
  const db = () =>
      new Promise((ok, no) => {
        const r = indexedDB.open('ruledesk', 1);
        r.onupgradeneeded = () => r.result.createObjectStore('h');
        r.onsuccess = () => ok(r.result);
        r.onerror = () => no(r.error);
      }),
    run = async (mode, f) => {
      const d = await db();
      try {
        return await new Promise((ok, no) => {
          const t = d.transaction('h', mode),
            q = f(t.objectStore('h'));
          t.oncomplete = () => ok(q.result);
          t.onerror = t.onabort = () => no(t.error);
        });
      } finally {
        d.close();
      }
    },
    wait = (p, ms) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(Error('慢')), ms))]),
    ready = (async () => {
      try {
        const v = await wait(run('readonly', (s) => s.get('now')), 4000);
        if (v && v.v === VER) now = v;
      } catch (e) {}
    })();
  // 規則裡的數字，畫面自己也會用到幾個（字磨掉筆畫的年數、算成上限的速度……），跟著換
  function use() {
    const T = window.HazTech;
    if (T && !T.HARD0) T.HARD0 = Object.fromEntries(T.KEYS.map((k) => [k, T.NODES[k].hard]));
    if (!now) return;
    const M = { script: typeof Rules === 'undefined' ? null : Rules, disaster: window.Haz, tech_: T };
    for (const [k, v] of Object.entries(now.set)) {
      const a = k.split('.');
      if (a[0] === 'node' && T?.NODES[a[1]]) T.NODES[a[1]].hard = v / 10;
      const m = M[a[0]];
      if (!m) continue;
      a.shift();
      let o = Array.isArray(m[a[0]]) && a.length > 1 ? m : m.P;
      while (a.length > 1) o = o[a.shift()];
      o[a[0]] = v;
    }
  }
  return {
    VER,
    use,
    ready,
    now: () => now,
    file: (f) => now?.files[f],
    save: (v) => run('readwrite', (s) => s.put({ ...v, v: VER }, 'now')),
    clear: () => run('readwrite', (s) => s.delete('now')).catch(() => {}),
  };
})();
