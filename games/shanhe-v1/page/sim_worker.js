// 規則台的背景程式：一次只算一步，算完就關掉，記憶體才還得回去。讀原本那一版的資料，前面幾步算出來的由網頁交進來。不碰畫面
importScripts('climate_core.js', 'march_core.js', 'haz_rules.js', 'haz_tech.js', 'haz_engine.js', 'sim.js');
const text = async (f) => {
    const r = await fetch(f);
    if (!r.ok) throw new Error('讀不到 ' + f);
    return r.text();
  },
  ALL = [...new Set(PIPE.ORDER.flatMap((s) => PIPE.STEPS[s][2]))];
// 原本的檔，換上 over 裡的那幾個（檔名 → 文字）
async function files(names, over) {
  const F = new Map(),
    small = JSON.parse(await text('sim_data.json'));
  for (const [f, x] of Object.entries(small)) F.set(f, x);
  for (const f of names) F.set(f, JSON.parse(over[f] ?? (await text(f))));
  for (const f in over) if (!F.has(f) || f in small) F.set(f, JSON.parse(over[f]));
  return F;
}
onmessage = async ({ data }) => {
  try {
    if (data.brief) {
      const a = PIPE.brief(await files(ALL, {}), HazTech),
        b = PIPE.brief(await files(ALL, data.over), HazTech);
      return postMessage({ t: 'brief', before: a, after: b });
    }
    MODS.$keepMax = 0; // 路網用完就丟：一步裡面不會重複用到
    const s = data.step,
      F = await files(['world.json', 'haz_world.json', 'packs.json', ...(s === 'haz' && data.clim?.length ? ['climate.json'] : []), ...ALL], data.over),
      t = performance.now(),
      out = {};
    PIPE.step(s, F, { set: data.set, clim: data.clim, war: data.war }, MODS, globalThis);
    for (const f of [...PIPE.STEPS[s][2], ...(s === 'haz' ? ['tech_first.json', 'tech_years.json'] : [])]) out[f] = JSON.stringify(F.get(f));
    postMessage({ t: 'did', s, ms: performance.now() - t, out });
  } catch (e) {
    postMessage({ t: 'err', m: e.message, at: (e.stack || '').split('\n').slice(0, 5).join(' ') });
  }
};
