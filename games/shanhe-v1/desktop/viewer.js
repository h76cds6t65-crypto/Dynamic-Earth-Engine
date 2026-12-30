import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const $=s=>document.querySelector(s);
const scene=new T.Scene(), camera=new T.PerspectiveCamera(36,1,.01,5000);
const stage=$('#stage'), status=$('#status'), area=$('#area'), list=$('#list'), lod=$('#lod');
let renderer, controls, current, box, seq=0, far=false;
const loader=new GLTFLoader();
const draw=()=>renderer?.render(scene,camera);
function init(){
  renderer=new T.WebGLRenderer({alpha:true, antialias:true});
  stage.append(renderer.domElement);
  renderer.setPixelRatio(Math.min(2,devicePixelRatio));
  scene.add(new T.HemisphereLight(0xfff7e4,0xd9eced,1.85));
  const sun=new T.DirectionalLight(0xfff4d9,2.1);
  sun.position.set(4,8,5);
  scene.add(sun);
  controls=new OrbitControls(camera,renderer.domElement);
  controls.addEventListener('change',draw);
  new ResizeObserver(()=>{
    const w=stage.clientWidth,h=Math.max(1,stage.clientHeight);
    camera.aspect=w/h;
    renderer.setSize(w,h,false);
    camera.updateProjectionMatrix();
    if(current)reset();else draw();
  }).observe(stage);
}
function reset(){
  if(!current)return;
  const center=box.getCenter(new T.Vector3());
  const radius=Math.max(.01,box.getBoundingSphere(new T.Sphere()).radius);
  const distance=radius*1.12/Math.sin(Math.atan(Math.tan(camera.fov*Math.PI/360)*Math.min(camera.aspect,1)));
  camera.position.copy(center).addScaledVector(new T.Vector3(.85,.57,1.35).normalize(),distance);
  camera.near=distance/2000;
  camera.far=distance*35;
  controls.target.copy(center);
  controls.minDistance=distance*.04;
  controls.maxDistance=distance*12;
  controls.update();
  camera.updateProjectionMatrix();
  draw();
}
function dispose(group){
  const resources=new Set();
  group.traverse(o=>{
    if(o.geometry)resources.add(o.geometry);
    for(const m of [].concat(o.material||[])){
      for(const item of Object.values(m))if(item?.isTexture)resources.add(item);
      resources.add(m);
    }
  });
  for(const x of resources){if(x.isTexture)x.image?.close?.();x.dispose();}
}
function clear(){
  if(current){scene.remove(current);dispose(current);current=null;draw();}
  lod.hidden=true;
  delete stage.dataset.active;
}
function level(){
  current.traverse(n=>{if(/_LOD[01]$/.test(n.name))n.visible=n.name.endsWith(far?'LOD1':'LOD0');});
  lod.textContent=far?'切換近景':'切換遠景';
  draw();
}
$('#reset').onclick=reset;
lod.onclick=()=>{if(current){far=!far;level();}};
const region={sea:'東南亞',iran:'伊朗',naf:'北非與埃及',ee:'東歐'};
async function show(item,button,links){
  const ticket=++seq;
  clear();
  list.querySelector('.selected')?.classList.remove('selected');
  button.classList.add('selected');
  $('#label').textContent=item.name;
  $('#note').textContent=[region[item.area],item.note,item.file.split('/').pop()].filter(Boolean).join('　·　');
  $('.dl').href=item.file;
  $('#visit').href=links[item.area];
  if(!renderer){status.textContent='此瀏覽器無法使用 WebGL 2，仍可下載模型。';return;}
  status.textContent='正在讀取模型…';
  try{
    const result=await loader.loadAsync(item.file);
    if(ticket!==seq){dispose(result.scene);return;}
    current=result.scene;
    scene.add(current);
    box=new T.Box3().setFromObject(current);
    if(box.isEmpty())throw Error('模型沒有可見幾何');
    far=false;
    current.traverse(n=>{if(/_LOD1$/.test(n.name))lod.hidden=false;});
    reset();level();
    stage.dataset.active=item.file;
    status.textContent='拖曳旋轉　·　滾輪縮放　·　右鍵平移';
  }catch(e){if(ticket===seq){clear();status.textContent='無法顯示這個模型，請檢查檔案。';console.error(e);}}
}
async function main(){
  try{init();}catch(e){renderer=null;}
  const [items,links]=await Promise.all(['models.json','regions.json'].map(x=>fetch(x).then(r=>r.json())));
  const requested=new URLSearchParams(location.search).get('area');
  if(Object.hasOwn(region,requested))area.value=requested;
  function filter(){
    const q=$('#find').value.trim().toLowerCase();
    const visible=items.filter(x=>(area.value==='all'||area.value===x.area)&&[x.name,x.file,x.note].join(' ').toLowerCase().includes(q));
    $('#count').textContent=visible.length+' 件';
    list.replaceChildren();
    for(const item of visible){
      const button=document.createElement('button');
      button.textContent=item.name;
      button.title=item.file;
      button.onclick=()=>show(item,button,links);
      list.append(button);
    }
    if(visible.length){list.scrollTop=0;list.firstChild.click();}
    else{++seq;clear();status.textContent='沒有符合的館藏';$('#label').textContent='請更換關鍵字';$('#note').textContent='';$('.dl').removeAttribute('href');}
  }
  $('#find').oninput=filter;
  area.onchange=filter;
  filter();
}
main().catch(e=>{status.textContent='館藏讀取失敗';console.error(e);});
