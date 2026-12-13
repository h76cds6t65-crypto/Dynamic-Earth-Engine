'use strict'
function paired(sample, now) {
  const start = sample(false), signature = JSON.stringify(start.output)
  const slices = []
  function time(indexed) {
    const t = now()
    const r = sample(indexed)
    const elapsed = now() - t
    if (JSON.stringify(r.output) !== signature || !(elapsed > 0)) throw Error('pair mismatch or timing resolution')
    return {ms: elapsed, work: r.work}
  }
  const warm = time(true)
  for (let i = 0; i < 5; i++) {
    const times = {}
    for (const indexed of (i % 2 === 0 ? [false, true] : [true, false])) {
      times[indexed ? 'candidate':'reference'] = time(indexed)
    }
    slices.push(times)
  }
  const ratios = slices.map(p => p.candidate.ms / p.reference.ms)
  return {pairs:slices, baselineWork:start.work, candidateWork:warm.work,
          wins:ratios.filter(x => x < 1).length, medianRatio:ratios.sort((a,b) => a-b)[2],
          peakMemory:'NOT_RUN', decision:'EXPERIMENTAL'}
}
module.exports = {paired}
