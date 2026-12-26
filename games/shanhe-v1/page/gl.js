// 地形著色器：真實地球貼圖、球面、河谷細部、洪水、未知區。只讀資料，不改任何狀態。
const COMMON = `#version 300 es
precision highp float;
uniform vec2 uRes; uniform vec4 uCam,uF; uniform vec3 uV;
uniform vec2 uC; uniform vec3 uSun,uMoon; uniform float uKap,uR,uGa,uSil,uRole,uPap,uCon,uVm,uVe,uLo,uHi,uLev,uLod,uLof,uDpr,uMic,uCl,uDay,uPaper,uGrade;
uniform sampler2D tB,tS,tC,tH,tK,fB,fS,fC,vS,vH,vE,vP,tY,tN;
out vec4 o; float gSea=0.;
const vec3 SILK=vec3(.925,.885,.775);
float hh(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*13.7); }
vec3 nd(vec2 p){ vec2 i=floor(p),f=p-i,u=f*f*f*(f*(f*6.-15.)+10.),d=30.*f*f*(f*(f-2.)+1.); float a=hh(i),b=hh(i+vec2(1,0)),c=hh(i+vec2(0,1)),e=hh(i+vec2(1,1)),k=a-b-c+e; return vec3(a+(b-a)*u.x+(c-a)*u.y+k*u.x*u.y,d*(vec2(b-a,c-a)+k*u.yx)); }
vec3 lit(vec3 c,float sh){ c*=1.+sh*(sh<0.?.92:.40); c=mix(c,vec3(.05,.17,.24),clamp(-sh,0.,1.)*.24); return mix(c,vec3(1.,.95,.80),clamp(sh,0.,1.)*.20); }
vec3 unknown(vec2 p){ vec2 q=mod(p/uDpr+vec2(0.,floor(mod(p.x/uDpr/11.,2.))*5.5),11.)-5.5; return mix(vec3(.845,.805,.690),vec3(.60,.555,.44),(1.-smoothstep(.7,1.4,length(q)))*.75); }
vec3 world(vec2 uv,vec2 p,float tpp){
  vec2 fu=(uv*vec2(2048.,1024.)-uF.xy)/uF.zw, fe=min(fu,1.-fu); float fm=smoothstep(0.,.035,min(fe.x,fe.y));
  vec3 b=textureLod(tB,uv,uLod).rgb; float s=textureLod(tS,uv,uLod).r, sd=textureLod(tC,uv,uLod).r;
  if(fm>0.){ b=mix(b,textureLod(fB,fu,uLof).rgb,fm); s=mix(s,textureLod(fS,fu,uLof).r,fm); sd=mix(sd,textureLod(fC,fu,uLof).r,fm); }
  float sh=(s*255.-128.)/112.; sd=(sd*255.-128.)/5.;
  if(uMic>0.){ vec2 q=uv*vec2(2048.,1024.)*vec2(1.,1.08); float ro=clamp(abs(sh)*1.5+.10,0.,.8); vec3 n=nd(q*2.3),n2=nd(q*6.1+n.yz*.35),n3=nd(q*17.+n2.yz*.3); vec2 g=n.yz*.20+n2.yz*.22+n3.yz*.20; sh+=(g.x+g.y)*ro*.40*uMic; b*=1.+(n2.x+n3.x-1.)*.16*uMic; }
  float a=smoothstep(-.6*max(tpp,.25),.6*max(tpp,.25),sd); gSea=1.-a; vec3 b0=b;
  { float lm=dot(b,vec3(.3,.59,.11)); vec3 gl=mix(vec3(lm),b,.70)*vec3(1.06,1.,.88), gs=mix(b,vec3(.13,.26,.31)*(.75+lm),.55); b=mix(b,mix(gs,gl,a),uGrade); sh*=1.+.10*uGrade; } // 近看壓低彩度、偏暖，海面沉下去
  vec3 L=lit(b,sh);
  L=mix(L,SILK*vec3(.955,.965,.95)*(1.+clamp(sh,-1.,.5)*mix(.60,.34,step(0.,sh))),uSil);
  if(uCon>0.){ float h9=0.; for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++) h9+=textureLod(tH,uv+vec2(float(i)/2048.,float(j)/1024.)*1.7,0.).r; h9=clamp((h9*255./9.-128.)/127.,0.,1.); float E=h9*h9*6.5/.4; float w=max(fwidth(E),1e-4); float k=1.-smoothstep(.6,1.5,abs(fract(E-.5)-.5)/w); L=mix(L,vec3(.10,.20,.20),k*.34*uCon*step(w,.7)); }
  float d=max(-sd,0.), n=pow(d,.72)*.95, wn=max(.72*pow(max(d,.4),-.28)*tpp*.95,.001);
  float ln=(1.-smoothstep(.06,.06+wn*1.3,abs(fract(n)-.5)))*exp(-d/5.5)*step(.35,d);
  vec3 S=mix(b,vec3(.82,.92,.86),ln*.17*uPap*(1.-smoothstep(1.2,2.4,tpp)));
  vec3 c=mix(S,L,a);
  if(uPaper>0.){ // 天下：手繪紙圖。山用陰影和排線，海岸描墨加水紋，沒有任何建築
    vec2 pp=p/uDpr; vec3 f1=nd(pp*.42), f2=nd(pp*.031+3.), f3=nd(pp*.011+9.); vec3 P=mix(vec3(.900,.838,.690),vec3(.815,.722,.550),clamp(f2.x*.55+f3.x*.6-.2,0.,1.)); P*=1.+(f1.x-.5)*.06;
    float gr=clamp((b0.g-b0.r)*5.+.15,0.,1.), dry=clamp((b0.r-b0.g)*6.,0.,1.), sn=smoothstep(.70,.88,min(b0.r,min(b0.g,b0.b)));
    vec3 T=P*mix(vec3(1.),vec3(.84,.92,.75),gr*.8)*mix(vec3(1.),vec3(1.03,.96,.84),dry*.6); T=mix(T,vec3(.94,.93,.88),sn*.65);
    float k1=clamp(-sh*1.55,0.,1.); T*=1.-k1*.36; T+=clamp(sh,0.,1.)*.12; float u=(pp.x*.75+pp.y)*.40+f2.x*1.6; float ha=smoothstep(.27,.40,abs(fract(u)-.5)); T=mix(T,vec3(.33,.22,.13),ha*smoothstep(.20,.62,k1)*.55);
    vec3 W=mix(vec3(.690,.735,.655),vec3(.500,.590,.570),smoothstep(0.,16.,d))*(P/vec3(.86,.78,.62)); W=mix(W,vec3(.24,.30,.29),(1.-smoothstep(.05,.05+wn*1.5,abs(fract(n*1.0)-.5)))*exp(-d/3.6)*step(.35,d)*.62);
    vec3 Q=mix(W,T,a); Q=mix(Q,vec3(.22,.14,.08),exp(-abs(sd)/max(tpp*1.5,.10))*.72); c=mix(c,Q,uPaper); }
  float kn=smoothstep(.25,.75,textureLod(tK,uv,0.).r);
  c=mix(c,mix(unknown(p),unknown(p)*vec3(.86,.93,.93),1.-a),uRole*(1.-kn));
  return c; }
vec3 valley(vec2 q,vec2 p,float qpp,vec3 base){
  float sh=(texture(vS,q).r*255.-128.)/127.*1.05;
  float ev=pow(texture(vE,q).r,2.)*42.;
  float hs=(texture(vH,q).r*255.-127.5)/127.5; float H=pow(abs(hs),1./.7)*8.;
  float pr=texture(vP,q).r; vec3 n=nd(q*90.),n2=nd(q*260.+n.yz*.4);
  vec3 c=mix(vec3(.560,.590,.375),vec3(.490,.560,.330),smoothstep(.8,3.2,ev));
  c=mix(c,vec3(.345,.485,.275),smoothstep(3.4,12.,ev)); c=mix(c,vec3(.440,.470,.330),smoothstep(20.,40.,ev));
  c=mix(c,base,.22); { float lm=dot(c,vec3(.3,.59,.11)); c=mix(vec3(lm),c,.80)*vec3(1.04,1.,.90); } c*=1.+(n.x-.5)*.16+(n2.x-.5)*.14; sh+=(n2.y+n2.z)*.05*smoothstep(2.,10.,ev);
  c=mix(lit(c,sh),SILK*(1.+sh*(sh<0.?.62:.22)),uSil*.72);
  vec3 W=vec3(.150,.385,.455);
  float He=H+uLev*(step(.5,pr)*7.-.2*(1.-step(.5,pr)));
  float w=max(fwidth(H)*1.2,.02);
  float lo=1.-smoothstep(uLo-w,uLo+w,He), hi=1.-smoothstep(uHi-w,uHi+w,He);
  float hat=smoothstep(.38,.46,abs(fract((p.x+p.y)/uDpr/9.)-.5)*1.6);
  if(uHi>0.05){ c=mix(c,mix(c,vec3(.20,.52,.62),.30+.55*hat),hi*(1.-lo)); c=mix(c,mix(W,vec3(.40,.50,.42),.34)*(1.+(n2.x-.5)*.10),lo*.92);
    float rim=1.-smoothstep(0.,w*1.6,abs(He-uHi)); c=mix(c,vec3(.08,.25,.31),rim*.55*step(uLo+.03,uHi)); float r2=1.-smoothstep(0.,w*1.8,abs(He-uLo)); c=mix(c,vec3(.93,.95,.86),r2*.6*step(.05,uLo)); }
  return c; }
`;
// 平面：逐像素反算，放到田塊也不失準。河谷細部由中心向外長出來。
const FLAT =
  COMMON +
  `void main(){ vec2 p=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y), c=p-uC;
  vec2 uv=uCam.xy+vec2(c.x/(uCam.z*uCam.w),2.*c.y/uCam.z); float tpp=2048./uCam.z;
  vec3 col=world(vec2(fract(uv.x),clamp(uv.y,.002,.998)),p,tpp); if(uv.y<0.||uv.y>1.) col=mix(vec3(.075,.20,.29),vec3(.55,.60,.55),uPaper);
  if(uVm>0.){ vec2 q=(p-uV.xy)/uV.z; vec2 f=smoothstep(0.,.13,q)*smoothstep(0.,.13,1.-q);
    float d=length(q-.5)*1.45+(texture(vS,q).r-.5)*.5, m=mix(f.x*f.y,1.,uVe*step(0.,min(min(q.x,q.y),min(1.-q.x,1.-q.y))))*smoothstep(0.,1.,clamp((uVm*2.1-d)*1.1,0.,1.)); vec3 vc=valley(q,p,1./uV.z,col); if(m>0.) col=mix(col,vc,m); }
  o=vec4(col,1.); }`;
// 球面到平面：同一張網格，曲率 uKap 從 1 降到 0，球就攤成圖。
const VERT = `#version 300 es
precision highp float; uniform vec2 uRes,uC; uniform vec4 uCam; uniform float uKap,uR,uCp; out vec2 vU; out vec3 vN;
void main(){ const int NX=180,NY=96; int c=gl_VertexID/6,k=gl_VertexID%6; int i=c%NX+((k==1||k==2||k==4)?1:0), j=c/NX+((k==2||k==4||k==5)?1:0);
  float lam=(float(i)/float(NX)-.5)*6.2831853, phi=(.5-float(j)/float(NY))*3.14159265, p0=(.5-uCam.y)*3.14159265, K=max(uKap,1e-4), D=phi-p0;
  float cl=mix(uCam.w,cos(phi),uCp), h=cl*(1.-cos(K*lam))/K;
  vec3 P=vec3(cl*sin(K*lam)/K, sin(K*D)/K+h*sin(K*p0), (cos(K*D)-1.)/K-h*cos(K*p0));
  vU=vec2(uCam.x+lam/6.2831853,float(j)/float(NY)); vN=vec3(K*P.x,K*P.y,1.+K*P.z);
  vec2 s=uC+vec2(P.x,-P.y)*uR; gl_Position=vec4(s.x/uRes.x*2.-1.,1.-s.y/uRes.y*2.,clamp(-P.z/3.3,0.,1.)*1.9-.95,1.); }`;
// 球面光照：晨昏線、海面反光、雲（示意）、夜側燈火（由示範聚落的人口算出）、月影
const GLOBE =
  COMMON +
  `in vec2 vU; in vec3 vN;
void main(){ if(vN.z<-.03) discard; vec2 p=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y), uv=vec2(fract(vU.x),clamp(vU.y,.002,.998));
  vec3 col=world(uv,p,2048./uCam.z), n=normalize(vN), S=normalize(uSun);
  float li=dot(n,S), k2=uKap*uKap, L1=max(0.,uLod-2.), dr=uDay*.012+.62;
  float ty=textureLod(tY,vec2(vU.x+dr,vU.y),L1).r, ts=textureLod(tY,vec2(vU.x+dr+S.x*.006,vU.y-S.y*.012),L1).r;
  vec3 c=col*(1.-ts*.34*uCl); vec3 h=normalize(S+vec3(0.,0.,1.)); c+=vec3(1.,.90,.68)*pow(max(dot(n,h),0.),34.)*.34*gSea*(1.-ty*uCl);
  c=mix(c,vec3(.985,.99,1.),ty*.80*uCl);
  float dl=smoothstep(-.14,.34,li); vec3 day=c*mix(.60,1.12,smoothstep(0.,.75,li)); day=mix(day*vec3(1.16,.86,.66),day,smoothstep(.02,.32,li));
  vec3 ng=c*vec3(.045,.075,.125)+vec3(1.,.70,.32)*textureLod(tN,uv,max(0.,uLod-1.5)).r*1.5*(1.-ty*.6*uCl);
  c=mix(ng,day,dl);
  vec3 m=uMoon-n; float al=dot(m,S), pd=length(m-S*al); if(al>0.) c*=1.-.80*(1.-smoothstep(.10,.34,pd))*step(0.,li); // 月影
  c+=vec3(.26,.52,.86)*pow(1.-clamp(vN.z,0.,1.),2.6)*.62*smoothstep(-.2,.5,li);
  col=mix(col,c,k2); float e=fwidth(vN.z)+1e-4, a=mix(1.,smoothstep(0.,e*1.5,vN.z),step(.02,uKap)); o=vec4(col,1.)*a*uGa; }`;
const cl01 = (x) => Math.min(1, Math.max(0, x));
const TEX = {
  tB: 'wbase',
  tS: 'wshade',
  tC: 'wcoast',
  tH: 'height',
  tK: 'known',
  fB: 'fbase',
  fS: 'fshade',
  fC: 'fcoast',
  vS: 'vshade',
  vH: 'vhand',
  vE: 'velev',
  vP: 'vprot',
  tY: 'cloud',
  tN: 'night',
};
function makeGL(cv, img) {
  const g = cv.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, depth: true, powerPreference: 'low-power' });
  if (!g) return null;
  const sh = (t, s) => {
    const x = g.createShader(t);
    g.shaderSource(x, s);
    g.compileShader(x);
    if (!g.getShaderParameter(x, g.COMPILE_STATUS)) throw Error(g.getShaderInfoLog(x));
    return x;
  };
  const prog = (v, f) => {
    const P = g.createProgram(),
      L = {};
    g.attachShader(P, sh(g.VERTEX_SHADER, v));
    g.attachShader(P, sh(g.FRAGMENT_SHADER, f));
    g.linkProgram(P);
    if (!g.getProgramParameter(P, g.LINK_STATUS)) throw Error(g.getProgramInfoLog(P));
    g.useProgram(P);
    Object.keys(TEX).forEach((u, i) => g.uniform1i(g.getUniformLocation(P, u), i));
    return { P, at: (n) => (n in L ? L[n] : (L[n] = g.getUniformLocation(P, n))) };
  };
  g.bindVertexArray(g.createVertexArray());
  const A = prog('#version 300 es\nvoid main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}', FLAT),
    B = prog(VERT, GLOBE);
  g.pixelStorei(g.UNPACK_ALIGNMENT, 1);
  g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL, g.NONE);
  const an = g.getExtension('EXT_texture_filter_anisotropic');
  Object.entries(TEX).forEach(([u, f], i) => {
    const c = u[1] === 'B';
    g.activeTexture(g.TEXTURE0 + i);
    g.bindTexture(g.TEXTURE_2D, g.createTexture());
    c ? g.texImage2D(g.TEXTURE_2D, 0, g.RGB8, g.RGB, g.UNSIGNED_BYTE, img[f]) : g.texImage2D(g.TEXTURE_2D, 0, g.R8, g.RED, g.UNSIGNED_BYTE, img[f]);
    g.generateMipmap(g.TEXTURE_2D);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MIN_FILTER, g.LINEAR_MIPMAP_LINEAR);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_MAG_FILTER, g.LINEAR);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_S, u[0] === 't' ? g.REPEAT : g.CLAMP_TO_EDGE);
    g.texParameteri(g.TEXTURE_2D, g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE);
  });
  const draw = (u) => {
    g.viewport(0, 0, cv.width, cv.height);
    g.clearColor(0, 0, 0, 0);
    g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT);
    if (!u) return;
    const flat = u.uKap < 0.002,
      q = flat ? A : B;
    g.useProgram(q.P);
    for (const k in u) {
      const v = u[k],
        l = q.at(k);
      if (l) Array.isArray(v) ? g['uniform' + v.length + 'f'](l, ...v) : g.uniform1f(l, v);
    }
    if (flat) g.disable(g.DEPTH_TEST);
    else {
      g.enable(g.DEPTH_TEST);
      g.depthFunc(g.LEQUAL);
    }
    // 攤開初期墊一顆完整的球，極點裂縫後面不會露出太空
    const base = u.uKap < 0.999 ? cl01((u.uKap - 0.35) / 0.25) : 0;
    if (!flat && base > 0) {
      g.uniform1f(q.at('uKap'), 1);
      g.uniform1f(q.at('uCp'), 1);
      g.uniform1f(q.at('uGa'), base);
      g.drawArrays(g.TRIANGLES, 0, 103680);
      g.clear(g.DEPTH_BUFFER_BIT);
      g.uniform1f(q.at('uKap'), u.uKap);
      g.uniform1f(q.at('uCp'), u.uCp);
      g.uniform1f(q.at('uGa'), u.uGa);
      g.enable(g.BLEND);
      g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
    }
    g.drawArrays(g.TRIANGLES, 0, flat ? 3 : 103680);
    g.disable(g.BLEND);
  };
  draw.tex = (f, c) => {
    const i = Object.values(TEX).indexOf(f);
    g.activeTexture(g.TEXTURE0 + i);
    g.texImage2D(g.TEXTURE_2D, 0, g.R8, g.RED, g.UNSIGNED_BYTE, c);
    g.generateMipmap(g.TEXTURE_2D);
  };
  return draw;
}
