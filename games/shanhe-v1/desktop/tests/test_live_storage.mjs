// Local-only adapter checks. No DOM renderer, network or real player data.
import { readFileSync } from 'node:fs';
import { join,basename } from 'node:path';
import { createContext, runInContext } from 'node:vm';
import assert from 'node:assert/strict';
import test from 'node:test';
const path = process.env.PAGE;
if (!path) throw new Error('Point PAGE at a built map folder');
const source = file => readFileSync(join(path,basename(path)==='ee' && file==='world_core.js'?'..':'.',file),'utf8');
const core = source('world_core.js'), live = source('live.js');
const snow = { set: { food: 1, rain: 2 }, clim: [{ a: 1300, b: 1850, t: -20 }], war: [] };
const rec = (id, patch = {}) => ({
  id: 'id-' + id, k: 'life', c: 127, y0: 1500, y1: 1501, who: '甲', sx: 'f',
  rev: 1, end: 1, tx: '河谷', ...patch
});
function fixture() {
  const disk = new Map();
  const io = {
    writes: 0,
    getItem(k) {
      if (this.readError) throw Error('denied');
      return disk.get(k) ?? null;
    },
    setItem(k, value) {
      if (this.full) throw Error('quota');
      disk.set(k, value);
      this.writes++;
    }
  };
  async function open(config = snow, origin, version = 'v1') {
    const notices = [];
    const ctx = createContext({
      localStorage: io, fetch: async () => ({ ok: false }), TextEncoder,
      RuleStore: { now: () => config, VER: version },
      __map: { paint() {}, hud() {}, toast: (...args) => notices.push(args) },
      Shell: { ready() {}, tick() {} }, HazTech: { KEYS: [] },
      document: { querySelector: q => q === '#mine' ? {} : null }
    });
    ctx.window = ctx;
    if (basename(path)==='west') {
      ctx.Rt = x=>x;
      ctx.Region = {id:'weu', url:x=>x, get:(k,d)=>d};
    }
    runInContext(core, ctx);
    ctx.Join.World = class {};
    runInContext(live, ctx);
    await ctx.Live.load({}, origin);
    const send = x => ctx.Live.hear({ op: 'receipt', x });
    return { live: ctx.Live, send, notices, join: ctx.Join };
  }
  return { open, disk, io };
}
test('stable ordering for objects, significant ordering for arrays and complete rules', async () => {
  const { open } = fixture();
  const one = await open();
  one.send(rec(1));
  const same = await open({ war: [], set: { rain: 2, food: 1 }, clim: [{ t: -20, b: 1850, a: 1300 }] });
  assert.equal(same.live.book.r.length, 1);
  for (const cfg of [null, { ...snow, set: {} }, { ...snow, clim: [] }, { ...snow, war: [{ y: 1500 }] }])
    assert.equal((await open(cfg)).live.book.r.length, 0);
  const two = [...snow.clim, { t: 9, a: 1900, b: 2000 }];
  (await open({ ...snow, clim: two })).send(rec(9));
  assert.equal((await open({ ...snow, clim: [...two].reverse() })).live.book.r.length, 0);
});
test('same rules on distinct world, branch, genesis, or data version are isolated', async () => {
  const { open } = fixture();
  const id = { world: 'w', branch: 'b', genesis: 'g', dataVersion: 'v' };
  (await open(snow, id)).send(rec(2));
  for (const k of Object.keys(id))
    assert.equal((await open(snow, { ...id, [k]: 'x' })).live.book.r.length, 0);
  (await open(null)).send(rec(4));
  assert.equal((await open(null, undefined, 'v2')).live.book.r.length, 0);
  assert.equal((await open(null)).live.book.r.length, 1);
});
test('reopen 241+, replay earliest once, reject conflicting body, preserve valid revisions', async () => {
  const { open, io } = fixture();
  const a = await open();
  for (let i=0; i<241; i++) a.send(rec(i));
  const b = await open();
  assert.equal(b.live.book.r.length,241);
  const old = io.writes;
  const dup = b.send(rec(0));
  assert.equal(dup.status, 'duplicate');
  assert.equal(dup.receipt.tx,'河谷');
  assert.equal(b.send(rec(0, { tx: '不同' })).status,'CONFLICT');
  assert.equal(io.writes,old);
  assert.equal(b.send(rec(300,{end:0})).status,'saved');
  assert.equal(b.send(rec(300,{rev:2,y1:1502})).status,'saved');
  const c=await open();
  assert.equal(c.live.book.r.length,242);
  assert.equal(c.live.book.r.at(-1).rev,2);
  assert.equal(c.live.book.r[0].tx,'河谷');
});
test('quota or interruption leaves durable receipts unchanged and allows retry', async () => {
  const { open, disk, io } = fixture();
  const a = await open();
  a.send(rec(1,{end:0}));
  const baseline = [...disk];
  io.full=true;
  assert.equal(a.send(rec(1,{rev:2})).status,'unsaved');
  assert.equal(a.send(rec(2)).status,'unsaved');
  assert.equal(a.live.book.r.length,1);
  assert.equal(a.live.book.r[0].rev,1);
  assert.ok(a.notices.length);
  assert.deepEqual([...disk], baseline);
  const b = await open();
  assert.equal(b.live.book.r[0].rev,1);
  io.full=false;
  assert.equal(b.send(rec(2)).status,'saved');
  assert.equal((await open()).live.book.r.length,2);
});
test('ambiguous v1 data is never imported or overwritten', async () => {
  const { open, disk } = fixture();
  const { join } = await open();
  const oldKey = 'dee.live.v1.' + join.hex(join.canon(snow.set)).slice(0,12);
  const old = JSON.stringify({ L: null, r: [rec(10)] });
  disk.set(oldKey, old);
  const next = await open();
  assert.equal(next.live.book.r.length,0);
  assert.ok(next.notices.length);
  next.send(rec(11));
  assert.equal(disk.get(oldKey),old);
  assert.equal(disk.size,2);
  assert.equal((await open()).live.book.r[0].id,'id-11');
});
test('damaged, swapped or unreadable snapshots never get replaced by an empty book', async () => {
  const { open, disk, io } = fixture();
  (await open()).send(rec(1));
  (await open(null)).send(rec(2));
  const [ [key, data], [,other] ]=[...disk];
  for (const bad of ['{',other,data.replace('河谷','新字')]) {
    disk.set(key,bad);
    const a=await open();
    assert.equal(a.live.book.r.length,0);
    assert.ok(a.notices.length);
    assert.equal(a.send(rec(9)).status,'unsaved');
    assert.equal(disk.get(key),bad);
  }
  disk.set(key,data);
  io.readError=true;
  const b=await open();
  io.readError=false;
  assert.equal(b.send(rec(3)).status,'unsaved');
  assert.equal(disk.get(key),data);
});
test('an older window cannot replace a newer saved snapshot', async () => {
  const { open } = fixture();
  const old = await open(), fresh = await open();
  fresh.send(rec(7));
  assert.equal(old.send(rec(8)).status,'unsaved');
  assert.equal((await open()).live.book.r[0].id,'id-7');
});
