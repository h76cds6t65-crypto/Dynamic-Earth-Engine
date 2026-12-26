// 換 N 顆種子各跑一次七千年，數一數各種大災的次數、國家的壽命，和真實紀錄放在一起。用法：node history_compare.mjs 世界檔 [N] [輸出]
import fs from 'fs';import vm from 'vm';import path from 'path';import {fileURLToPath} from 'url';
const D=path.dirname(fileURLToPath(import.meta.url))+'/';for(const f of['haz_rules.js','haz_tech.js','haz_engine.js'])vm.runInThisContext(fs.readFileSync(fs.existsSync(D+f)?D+f:D+'../page/'+f,'utf8'));
const E=HazEngine,W=JSON.parse(fs.readFileSync(process.argv[2])),N=+process.argv[3]||40;const w=new E.World(W),Y0=w.Y[0];
// [代號, 說明, 真實的次數, 出處或怎麼數的, 怎麼數]。j：0 死一千人以上、1 一萬、2 十萬、3 一百萬、4 全部
const C=(R,ks,a,b,j)=>ks.reduce((t,k)=>{for(let y=a;y<b;y+=50)t+=R.cnt[k]?.[Math.floor((y-Y0)/50)]?.[j]??0;return t},0),HUN=['drought','locust','cold'];
const ROW=[
 ['quake4','1900 到 2000 年，死一萬人以上的地震',10,'坎格拉、海原、關東、古浪、富蘊、尼泊爾、奎達、阿什哈巴德、通海、唐山',R=>C(R,['quake'],1900,2000,1)],
 ['quake5','1900 到 2000 年，死十萬人以上的地震',3,'海原、關東、唐山',R=>C(R,['quake'],1900,2000,2)],
 ['m75','每一百年，七點五級以上的地震',170,'1904 到 1972 年的 ISC-GEM 目錄，沒有拿來校準',R=>C(R,['m75'],1000,2000,4)/10],
 ['storm4','1900 到 2000 年，死一萬人以上的颱風',12,'1912、1919、1922、1937、1960、1961、1963、1965 兩場、1970、1985、1991',R=>C(R,['storm'],1900,2000,1)],
 ['storm5','1900 到 2000 年，死十萬人以上的颱風',2,'1970、1991 孟加拉',R=>C(R,['storm'],1900,2000,2)],
 ['flood4','1900 到 2000 年，死一萬人以上的洪水',6,'1931、1935、1938、1939、1954、1975；1938 是人挖開的，1975 是水庫垮了',R=>C(R,['flood'],1900,2000,1)],
 ['breach','前 602 到 1946 年，黃河決口',1593,'史書的紀錄',R=>[0,1,2].reduce((t,j)=>{for(let i=68;i<118;i++)t+=R.cnt.riv0?.[i]?.[j]??0;return t},0)],
 ['shift','前 602 到 1946 年，黃河改道',26,'史書的紀錄',R=>{let t=0;for(let i=68;i<118;i++)t+=R.cnt.riv0?.[i]?.[2]??0;return t}],
 ['famine1','1750 到 1850 年，死一百萬人以上的饑荒',3,'印度 1769、1783、1791；中國的沒有查全',R=>C(R,HUN,1750,1850,3)],
 ['famine2','1850 到 1950 年，死一百萬人以上的饑荒',11,'印度 1860、1866、1868、1876、1896、1899、1943，中國 1876、1928、1936、1942',R=>C(R,HUN,1850,1950,3)],
 ['vei6','每兩百年，六級以上的火山噴發',3,'1815 坦博拉、1883 喀拉喀托、1991 皮納圖博',R=>R.LOG.filter(e=>e.k==='erupt'&&e.vei>=6).length/35],
 ['wave4','1900 到 2000 年，死一萬人以上的海嘯',0,'2004 年南亞海嘯和 2011 年日本都在這以後',R=>C(R,['wave'],1900,2000,1)]];
const A=ROW.map(()=>[]),life=[],one=[],why=[0,0,0];let near=[0,0],far=[0,0];
for(let s=1;s<=N;s++){const R=new E.Run(w,{seed:s});for(const _ of R.steps());ROW.forEach((r,i)=>A[i].push(r[4](R)));
 const old=R.ST.filter(d=>d[4]<8&&d[3]<1900);life.push(...old.map(d=>d[3]-d[2]));old.forEach(d=>why[d[4]]++);
 // 大災（民心一次掉九十以上）以後十年，比平常容易倒幾倍
 const hit={};for(const[y,r,v]of R.BL)if(v>=90)(hit[r]??=[]).push(y);
 for(const d of old)for(let y=d[2];y<=d[3];y+=5){const h=(hit[d[0]]||[]).some(x=>x<=y&&y-x<=10&&x>=d[2]),q=h?near:far;q[1]++;if(y+5>d[3])q[0]++}
 const v=A.map(a=>a.at(-1)),fp=R.LOG.some(e=>e.k==='plague'&&e.s===1&&e.y>1750&&e.hit.length>250),sc=ROW.reduce((t,r,i)=>t+Math.abs(Math.log((v[i]+1)/(r[2]+1))),0)+(fp?9:0);one.push([+sc.toFixed(2),s,...v.map(x=>+x.toFixed(1)),R.ST.length])}
const q=(a,p)=>[...a].sort((x,y)=>x-y)[Math.min(a.length-1,Math.floor(a.length*p))],m=a=>a.reduce((x,y)=>x+y,0)/a.length;
const O={n:N,row:ROW.map((r,i)=>[r[0],r[1],r[2],r[3],+m(A[i]).toFixed(1),+q(A[i],.05).toFixed(1),+q(A[i],.95).toFixed(1)]),life:{n:life.length/N,mean:Math.round(m(life)),mid:q(life,.5),p90:q(life,.9),p99:q(life,.99),hist:Array.from({length:9},(_,i)=>+(100*life.filter(v=>v>=i*50&&(i===8||v<i*50+50)).length/life.length).toFixed(1))},why:why.map(v=>+(100*v/life.length).toFixed(1)),fall:{near:+(100*near[0]/near[1]).toFixed(2),far:+(100*far[0]/far[1]).toFixed(2),times:+((near[0]/near[1])/(far[0]/far[1])).toFixed(1)}};
if(process.argv[4])fs.writeFileSync(process.argv[4],JSON.stringify(O));console.log(O.row.map(r=>`${r[1]}｜真實 ${r[2]}｜機制平均 ${r[4]}（${r[5]} 到 ${r[6]}）`).join('\n'));console.log(JSON.stringify(O.life),O.why,O.fall);console.log('最像的種子',one.sort((a,b)=>a[0]-b[0]).slice(0,8).map(v=>v.join(' ')).join('\n'));
