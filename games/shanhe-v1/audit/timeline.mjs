// Isolated reference for the review, never loaded by the game.
// Last committed version at or before the cursor, including same-tick remaps.
import {readFileSync} from 'node:fs';
const [line, queries] = JSON.parse(readFileSync(0,'utf8'));
const ticks = line.stops.map(s=>BigInt(s.tick_ns));
if(line.audience !== 'privileged-diagnostic' || line.forecast!==null || !ticks.length ||
   ticks.some((t,i)=>line.stops[i].version!==i || (i && t<ticks[i-1]))) throw Error('invalid timeline');
function version(at) {
  if(at<ticks[0] || at>ticks.at(-1)) throw RangeError('outside history');
  let lo=0, hi=ticks.length;
  while(lo<hi) {
    const mid=Math.floor((lo+hi)/2);
    if(ticks[mid]<=at) lo=mid+1;
    else hi=mid;
  }
  return line.stops[lo-1].version;
}
console.log(JSON.stringify(queries.map(s=>version(BigInt(s)))));
