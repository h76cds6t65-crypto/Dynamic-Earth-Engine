'use strict'
// Public evidence audit only. No writes and no formal result registration.
const INDEX = '36e5f8f462bc5f9f8fd733a4f8259d9fbb94d2c7b9038249ff3b29da7ab2b7f0'

function check(ok, label) {
  if (!ok) throw Error(label)
}

function csv(text) {
  text = text.replace(/^\uFEFF/, '').replace(/\r\n/g, '\n')
  const rows = []
  let row = [], s = '', quoted = false, closed = false
  if (!text.endsWith('\n')) text += '\n'
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c !== '"') s += c
      else if (text[i + 1] === '"') { s += '"'; i++ }
      else { quoted = false; closed = true }
    } else if (c === ',' || c === '\n') {
      row.push(s)
      s = ''
      closed = false
      if (c === '\n') { rows.push(row); row = [] }
    } else if (c === '"') {
      check(!s && !closed, 'unexpected quote')
      quoted = true
    } else {
      check(!closed, 'bad field tail')
      s += c
    }
  }
  check(!quoted && rows.length > 1, 'unclosed CSV')
  const fields = rows.shift()
  check(new Set(fields).size === fields.length, 'duplicate header')
  return rows.map(r => {
    check(r.length === fields.length, 'wrong column count')
    return Object.fromEntries(fields.map((k, i) => [k, r[i]]))
  })
}

function unique(rows, key, expected) {
  const idx = new Map(rows.map(x => [x[key], x]))
  check(idx.size === rows.length && !idx.has(undefined), 'duplicate or missing ' + key)
  if (expected) check(idx.size === expected.length && expected.every(k => idx.has(k)), 'membership')
  return idx
}

function audit(read, sha, indexBytes, indexed = true) {
  check(sha(indexBytes) === INDEX, 'evidence index changed')
  const {parent, files, tableNames, runs, rows} = JSON.parse(indexBytes)
  const memo = new Map(), used = new Set()
  let reads = 0
  function verified(path, expected = files[path]) {
    // Validate each caller's pin even on a hit. The map is local to this invocation.
    check(Object.hasOwn(files, path) && expected === files[path], 'conflicting evidence: ' + path)
    if (indexed && memo.has(path)) return memo.get(path)
    const bytes = read(path)
    check(typeof bytes === 'string' && sha(bytes) === expected, 'evidence bytes: ' + path)
    reads++
    used.add(path)
    if (indexed) memo.set(path, bytes)
    return bytes
  }
  const load = path => JSON.parse(verified(path))
  const list = (prefix, n, len, start = 1) => Array.from({length:n},
    (_, i) => prefix + String(i + start).padStart(len, '0'))
  const [e, drafts, families, play] = tableNames.map(p => csv(verified(p)))
  const all = unique(e, 'id', list('E', 331, 3))
  unique(play, 'id', list('PLAY', 13, 2))
  unique(families, 'id', list('E', 31, 3, 301))
  unique(drafts, 'draft_id')
  check(e.every(x => x.execution_status === 'NOT_RUN') &&
    [...drafts, ...families, ...play].every(x => x.status === 'NOT_RUN'), 'formal change')
  const groups = new Map([...families, ...play].map(x => [x.id, []]))
  check(drafts.length === 88 && drafts.filter(x => x.primary_family.startsWith('PLAY')).length === 23,
    'draft counts')
  for (const d of drafts) {
    check(groups.has(d.primary_family) || all.has(d.primary_family), 'unknown draft')
    if (groups.has(d.primary_family)) groups.get(d.primary_family).push(d.draft_id)
  }
  for (const x of [...families,...play]) {
    check((x.draft_subcases || x.primary_subcases).split('/').sort().join('/') ===
          groups.get(x.id).sort().join('/'), 'draft membership')
  }
  const map = load('validation/m3c01_candidates.json')
  const prior = load('validation/m0r219_evidence_index.json')
  const required = rows.map(r => r.id)
  unique(prior, 'id', required)
  const roster = unique(load(runs[248]).gate_review, 'id', required)
  const stages = {
    M0: required.slice(0, 15),
    M1: required.slice(15),
    M2: [...list('E',13,3,28),'E119','E173','E174','E304'],
    M3c: ['E299']
  }
  const open = Object.values(stages).flat()
  check(new Set(open).size === 44 && required.length === 26, 'prerequisites')
  for (const [stage, ids] of Object.entries(stages)) {
    for (const id of ids) check(map[id].stage === stage, 'stage ' + id)
  }
  for (const x of play) check(map[x.id].disposition === 'HUMAN_NOT_RUN', 'human evidence')
  let citations = 0
  const cited = new Set()
  for (const item of [...Object.values(map),...prior]) {
    for (const ref of item.references) {
      verified(ref.path, ref.sha256)
      cited.add(ref.path)
      citations++
    }
  }
  const run = n => load(runs[n])
  check(run(248).original_register_sha256 === files[tableNames[0]], 'register pin')
  const camera = run(265)
  check(camera.full_science_completed === 1 && camera.full_science_repeat === 'TIMEOUT' &&
    new Set(Object.values(camera.modes).map(m => m.authority_hash)).size === 1,
    'do not conceal incomplete repeat')
  check(run(257).independent_host === 'BLOCKED', 'LC07')
  const coast = run(260).original_coupled_convergence
  check(coast.status === 'FAIL' && coast.threshold === 0.1 &&
    coast.relative_error > coast.threshold && run(261).original_relative === coast.relative_error,
    'coastal convergence')
  const matrix = rows.map(({id, ns, limited, gap}) => {
    const original = all.get(id)
    check(roster.get(id).formal_status === 'NOT_RUN', id)
    const references = ns.map(n => {
      const rec = run(n)
      let status = rec.formal_status ?? rec.formal
      if (n === 248) status = rec.local_results[id].formal_status
      if (n === 258) status = rec.formal[id]
      if (n === 260 || n === 261) status = rec.criteria.find(x => x.id === id).formal
      check(status === 'NOT_RUN', id + ' formal')
      return runs[n]
    })
    return {
      id, stage:map[id].stage, criterion:original?.original_pass_condition ||
        'LC07 independent clean environment and offline reproducibility',
      local:limited ? 'PARTIAL' : 'PASS_FIXTURE', formal:'NOT_RUN', open:true,
      owner:original?.execution_owner || 'PENDING', tolerance:original?.tolerance_state || 'PENDING',
      historical:map[id].disposition, references, gap
    }
  })
  // Verify remaining sources too, even if a report is only cited indirectly.
  for (const file of Object.keys(files)) if (!used.has(file)) verified(file)
  return {reads, result:{
    parent, admission:'BLOCKED', formalChanges:0, formalE:{NOT_RUN:e.length},
    formalPLAY:{NOT_RUN:play.length}, draftRows:drafts.length, open, stages,
    pinned:used.size, citations, distinctReferences:cited.size,
    coupled:coast, cameraRepeat:camera.full_science_repeat, independentHost:'BLOCKED',
    carbonE017:'NOT_RUN', matrix
  }}
}

module.exports = {audit, csv, unique, check}
