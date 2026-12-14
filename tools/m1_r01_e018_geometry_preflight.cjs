// R01 geometry preflight: independent JS translation, not native E018 replay.
function audit(mask) {
 const cells=[], edges=new Map(), side=500, s=2*side;
 const eq=(a,b)=>a[0]===b[0]&&a[1]===b[1];
 const cmp=(a,b)=>a[0]-b[0]||a[1]-b[1];
 for(let r=0;r<2;r++)for(let c=0;c<3;c++){
  const x=c*s,y=-r*s, k='r'+r+'c'+c, p=[[x,y],[x,y-s],[x+s,y-s],[x+s,y]],m=[x+side,y-side];
  if(mask.some(v=>v[0]===r&&v[1]===c))for(let i=0;i<4;i++)cells.push([k+'/t'+i,[p[i],p[(i+1)%4],m]]);
  else cells.push([k,p]);
 }
 for(const [k,p] of cells)for(let i=0;i<p.length;i++){
  const a=p[i],b=p[(i+1)%p.length],key=JSON.stringify([a,b].sort(cmp));
  if(!edges.has(key))edges.set(key,[]); edges.get(key).push([k,a,b]);
 }
 let mixed=0,whole=0,interior=0,boundary=0,opposite=0;
 for(const e of edges.values()){
  if(e.length===1){boundary++;continue;}
  if(e.length!==2)throw Error('owner count');
  interior++;
  const [a,b]=e;
  if(!eq(a[1],b[2])||!eq(a[2],b[1]))throw Error('orientation');opposite++;
  if(a[0].includes('/t')!==b[0].includes('/t')){
   mixed++;
   const dx=Math.abs(a[1][0]-a[2][0]),dy=Math.abs(a[1][1]-a[2][1]);
   if((dx===s&&dy===0)||(dy===s&&dx===0))whole++;
  }
 }
 if(whole!==mixed||boundary!==10||opposite!==interior)throw Error('geometry');
 return {mask,cells:cells.length,edges:edges.size,mixed,whole,interior,boundary,opposite};
}
function quantization(){
 // exact rational ng, denominator 3; integer truncation toward zero
 const n=[2n,2n,-1n],d=3n,net=n.reduce((a,b)=>a+b,0n);
 const separately=n.reduce((a,b)=>a+b/d,0n);
 const grossPositive=n.filter(v=>v>0n).reduce((a,b)=>a+b,0n);
 const grossNegative=-n.filter(v=>v<0n).reduce((a,b)=>a+b,0n);
 const paid=net/d,residual=net-paid*d;
 if(paid!==1n||separately!==0n||grossPositive-grossNegative!==net||residual!==0n)throw Error('quantization');
 const second=2n, secondPaid=second/d,secondResidual=second-secondPaid*d;
 if(secondResidual!==2n)throw Error('remainder');
 return {input_ng:['2/3','2/3','-1/3'],net_ng:String(paid),individually_truncated_ng:String(separately),gross_positive_ng:'4/3',gross_negative_ng:'1/3',noninteger_control:{exact_ng:'2/3',paid_ng:String(secondPaid),retained_remainder_ng:'2/3'}};
}
const rows=[audit([[0,1]]),audit([[0,0],[1,1]])];
if(rows[0].mixed!==3||rows[1].mixed!==5)throw Error('expected mixed count');
const result={scope:'JS_TRANSLATED_GEOMETRY_AND_MANUFACTURED_RATIONAL_CONTROL_ONLY',rows,quantization:quantization(),native_E018:'NOT_RUN',formal:'NOT_RUN'};
console.log(JSON.stringify(result,null,2));
