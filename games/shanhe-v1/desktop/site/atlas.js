// Scope all eight independent map and character stores before their scripts run.
(() => {
  const tag=document.currentScript,map=tag.dataset.map,base=new URL('.',tag.src);
  const q=new URLSearchParams(location.search),hash=new URLSearchParams(location.hash.slice(1));
  const which=map==='west'?'r':map==='naf'?'land':null;
  const variant=which && (q.get(which)||hash.get(which));
  const key='shanhe.desktop.1.'+map+'.'+(variant||'default')+'.';
  try{
    for(const name of ['getItem','setItem','removeItem']){
      const old=Storage.prototype[name];
      Storage.prototype[name]=function(k,...rest){return old.call(this,key+k,...rest)};
    }
    const open=indexedDB.open.bind(indexedDB);
    indexedDB.open=(name,...args)=>open(key+name,...args);
  }catch{ /* The receipt adapter also checks region and history identity. */ }
  if(tag.hasAttribute('data-person'))return;
  addEventListener('DOMContentLoaded',()=>{
    const node=document.createElement('div');
    node.style.cssText='position:fixed;top:17px;left:130px;z-index:99990';
    const root=node.attachShadow({mode:'open'});
    root.innerHTML=`<style>nav{display:flex;align-items:center;background:#142e30ee;border:1px solid #bca477;border-radius:5px;box-shadow:0 2px 9px #0005}a,button{font:14px/1.4 system-ui;letter-spacing:1px;color:#ffedbf;cursor:pointer;text-decoration:none;border:0;background:transparent;padding:6px 13px;white-space:nowrap}a:hover,button:hover{background:#976339}button:disabled{opacity:.55;cursor:wait}</style><nav><a href="${base}">換地圖</a><button disabled>家族樹</button><a href="${base}museum.html?area=${map}" target="_blank" rel="noopener">模型館</a></nav>`;
    document.body.append(node);
    const btn=root.querySelector('button');
    const check=setInterval(()=>{
      if(window.Live?.J && window.Clan && window.__map?.st){
        btn.disabled=false;clearInterval(check);
      }
    },250);
    btn.onclick=async()=>{
      btn.disabled=true;
      try{await Clan.open();}
      catch(e){console.error(e);window.__map?.toast?.('家族樹無法開啟，請重新載入地圖。');}
      finally{btn.disabled=false;}
    };
    node.onpointerdown=node.onclick=e=>e.stopPropagation();
    addEventListener('keydown',e=>{
      if(e.altKey&&e.code==='KeyK'&&!btn.disabled){e.preventDefault();e.stopPropagation();btn.click();}
    },true);
  });
})();
