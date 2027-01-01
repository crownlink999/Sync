/* Вид «Со схемой»: рассказ простыми фразами, 3D-башни, потоки по кабелям, плитки, пузыри скважин.
   Чистый JS + Canvas 2D + один WebGL-шейдер. Прежний вид не затрагивается: всё под body.x-on / #xapp.
   Данные берутся из тех же D / WS / SE, что и в прежнем виде. */
(function(){
'use strict';
const $=s=>document.querySelector(s), H=document.documentElement, RM=matchMedia('(prefers-reduced-motion:reduce)');
const X=window.X={on:false,tab:'home',t:'m',z3:'3d',pick:null,hero:null};
const f=(n,d=0)=>fmt(n,d), esc2=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;');
const word=(n,a,b,c)=>{ const m=Math.abs(Math.round(n))%100, k=m%10; return m>10&&m<20?c:k===1?a:k>1&&k<5?b:c; };
const svgI=p=>`<svg viewBox="0 0 24 24">${p}</svg>`;
const MN=['январь','февраль','март','апрель','май','июнь','июль','август','сентябрь','октябрь','ноябрь','декабрь'];
const ZC=['#22c55e','#0ea5e9','#a855f7','#f59e0b','#14b8a6','#ef4444','#6366f1','#ec4899'];
try{ X.t=localStorage.getItem('svodki.xt')||'m'; X.z3=localStorage.getItem('svodki.xz')||'3d'; }catch(e){}

/* ---------- холсты: общий цикл анимации ---------- */
let scenes=[],raf=0;
function scene(cv,draw){ const s={cv,g:cv.getContext('2d'),draw,w:0,h:0}; scenes.push(s); return s; }
function fit(s){ const w=s.cv.offsetWidth,h=s.cv.offsetHeight,d=Math.min(devicePixelRatio||1,2); if(w==s.w&&h==s.h) return; s.w=w;s.h=h;s.cv.width=w*d;s.cv.height=h*d;s.g.setTransform(d,0,0,d,0,0); }
function loop(t){ scenes=scenes.filter(s=>s.cv.isConnected); if(!scenes.length){ raf=0; return; }
  const T=RM.matches?0:t/1000; for(const s of scenes){ fit(s); const r=s.cv.getBoundingClientRect(); if(r.bottom<-50||r.top>innerHeight+50) continue; s.g.clearRect(0,0,s.w,s.h); s.draw(s.g,T,s.w,s.h); }
  raf=requestAnimationFrame(loop); }
const run=()=>{ if(!raf&&scenes.length) raf=requestAnimationFrame(loop); };
const css=v=>getComputedStyle(document.body).getPropertyValue(v).trim();
const bez=(p,t)=>{ const u=1-t,a=u*u*u,b=3*u*u*t,c=3*u*t*t,d=t*t*t; return [a*p[0]+b*p[2]+c*p[4]+d*p[6],a*p[1]+b*p[3]+c*p[5]+d*p[7]]; };
function cable(g,p,width,color,T,count,speed,seed){ seed=seed||0; g.lineCap='round'; g.strokeStyle=color;
  const path=()=>{ g.beginPath(); g.moveTo(p[0],p[1]); g.bezierCurveTo(p[2],p[3],p[4],p[5],p[6],p[7]); g.stroke(); };
  g.globalAlpha=.13; g.lineWidth=width*2.6; path(); g.globalAlpha=.42; g.lineWidth=width; path();
  g.fillStyle=color; const r=Math.max(1.6,width*.32);
  for(let i=0;i<count;i++){ const t=(T*speed+i/count+seed)%1;
    for(let j=0;j<4;j++){ const tt=t-j*.018; if(tt<0) break; const q=bez(p,tt); g.globalAlpha=(1-j*.26)*.95; g.beginPath(); g.arc(q[0],q[1],r*(1-j*.17),0,7); g.fill(); }
    const q=bez(p,t); g.globalAlpha=.16; g.beginPath(); g.arc(q[0],q[1],r*3,0,7); g.fill(); }
  g.globalAlpha=1; }

/* ---------- 3D-башни: высота = значение, красная часть = недобор ---------- */
let yaw=-.35,drag=null,dragged=false;
function cityHtml(h){ return `<div class="x-city"><canvas role="img" aria-label="3D-модель: высота башни равна значению"></canvas><div class="x-total${h.hit?' hit':''}"><b>${h.total}</b><span>${h.tl}</span></div><small>крутите пальцем · нажмите на башню</small></div>`; }
function cityScene(h){ const cv=document.querySelector('.x-city canvas'); if(!cv) return;
  const l=h.items.slice().sort((a,b)=>b.v-a.v), max=l[0]?l[0].v||1:1, n=l.length, born=performance.now()/1000; let hits=[],last=0;
  const s=scene(cv,(g,T,w,hh)=>{ if(!drag&&T) yaw+=Math.min(.05,T-last)*.09; last=T;
    const k=Math.min(w/620,hh/470),cx=w/2,cy=hh*.64,cos=Math.cos(yaw),sin=Math.sin(yaw),R=225,tilt=.5;
    const P=(x,y,z)=>{ const xr=x*cos-z*sin,zr=x*sin+z*cos,q=1100/(1100-zr); return [cx+xr*k*q,cy+(zr*tilt-y*.86)*k*q,zr]; };
    const poly=(pts,fill,a,stroke)=>{ g.beginPath(); pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1])); g.closePath(); g.globalAlpha=a==null?1:a; g.fillStyle=fill; g.fill(); if(stroke){ g.globalAlpha=1; g.strokeStyle=stroke; g.lineWidth=1; g.stroke(); } g.globalAlpha=1; };
    const ring=(r,y)=>Array.from({length:48},(_,i)=>P(r*Math.cos(i*Math.PI/24),y,r*Math.sin(i*Math.PI/24)));
    for(const r of [90,165,R+55]) poly(ring(r,0),'transparent',1,css('--x-line'));
    const items=l.map((o,i)=>{ const a=i*2*Math.PI/n+(i%2?.12:0),x=R*Math.cos(a),z=R*Math.sin(a),grow=T?1-Math.pow(1-Math.min(1,Math.max(0,(T-born-i*.07)/.8)),3):1;
      return Object.assign({},o,{i,a,x,z,H:(34+170*o.v/max)*(grow||.01),d:P(x,0,z)[2]}); });
    items.forEach(o=>{ const p0=P(0,0,0),p1=P(o.x,0,o.z),m=P(o.x*.5-o.z*.16,0,o.z*.5+o.x*.16);
      cable(g,[p0[0],p0[1],m[0],m[1],m[0],m[1],p1[0],p1[1]],(1.5+6*o.v/max)*k,o.cut>.5?css('--x-red'):o.c,T,o.cut>=.999?0:Math.max(1,Math.round((2+4*o.v/max)*(1-o.cut))),.14+.2*o.v/max,o.i*.137); });
    const box=(x,z,r,y0,y1,col,alpha,lit)=>{ const c=[[-r,-r],[r,-r],[r,r],[-r,r]],lo=c.map(([a,b])=>P(x+a,y0,z+b)),up=c.map(([a,b])=>P(x+a,y1,z+b));
      [0,1,2,3].map(i=>({i,j:(i+1)%4,d:(lo[i][2]+lo[(i+1)%4][2])/2})).sort((a,b)=>a.d-b.d).slice(2).forEach((q,m)=>{ const face=[lo[q.i],lo[q.j],up[q.j],up[q.i]];
        const gr=g.createLinearGradient(0,up[q.i][1],0,lo[q.i][1]); gr.addColorStop(0,col); gr.addColorStop(1,'#0b1520'); poly(face,gr,alpha*(m?1:.72)); });
      poly(up,col,alpha); if(lit) poly(up,'#ffffff',.35*alpha); };
    hits=[];
    items.concat([{core:1,d:0}]).sort((a,b)=>a.d-b.d).forEach(o=>{ const base=P(o.core?0:o.x,0,o.core?0:o.z),rad=(o.core?90:62)*k,col=o.core?css('--x-em'):o.cut>.5?css('--x-red'):o.c;
      const gl=g.createRadialGradient(base[0],base[1],0,base[0],base[1],rad); gl.addColorStop(0,col); gl.addColorStop(1,'transparent'); g.save(); g.translate(base[0],base[1]); g.scale(1,.5); g.translate(-base[0],-base[1]); g.globalAlpha=.32+(o.core&&T?.12*Math.sin(T*2):0); g.fillStyle=gl; g.fillRect(base[0]-rad,base[1]-rad,rad*2,rad*2); g.restore(); g.globalAlpha=1;
      if(o.core){ box(0,0,30,0,26,css('--x-em'),.95,1); box(0,0,14,34+(T?5*Math.sin(T*2):0),60+(T?5*Math.sin(T*2):0),css('--x-em'),.9,1); return; }
      const full=o.H*(1-o.cut); if(full>1) box(o.x,o.z,23,0,full,o.c,.93,1); if(o.cut) box(o.x,o.z,23,full,o.H,css('--x-red'),.3);
      g.strokeStyle='#04101a'; g.globalAlpha=.35; for(let y=14;y<full-4;y+=14){ const q=[[-23,23],[23,23],[23,-23]].map(([a,b])=>P(o.x+a*(cos<0?-1:1),y,o.z+b*(cos<0?-1:1))); g.beginPath(); q.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1])); g.stroke(); } g.globalAlpha=1;
      const top=P(o.x,o.H,o.z); hits.push({o,x:top[0],y0:top[1]-46*k,y1:base[1]+18*k,r:34*k,top}); });
    const ink=css('--x-ink'),bg=css('--x-bg'),used=[]; g.textAlign='center'; g.lineJoin='round';
    hits.slice().reverse().forEach(({o,top})=>{ const fs=Math.max(11,Math.min(15,15*k)),x=Math.max(46,Math.min(w-46,top[0])); let y=top[1]-fs-12*k;
      for(let t=0;t<8&&used.some(u=>Math.abs(u[0]-x)<92&&Math.abs(u[1]-y)<fs*2.3);t++) y-=fs*.8; used.push([x,y]);
      const text=(s2,dy,size,col)=>{ g.font=`800 ${size}px Manrope,sans-serif`; g.strokeStyle=bg; g.lineWidth=4; g.strokeText(s2,x,y+dy); g.fillStyle=col; g.fillText(s2,x,y+dy); };
      text(o.lab,0,fs+2,o.cut>.05?css('--x-red'):ink); text(o.b,fs+1,fs-2,o.c); }); });
  const at2=e=>{ const r=cv.getBoundingClientRect(),x=(e.clientX-r.left)*s.w/r.width,y=(e.clientY-r.top)*s.h/r.height; return hits.slice().reverse().find(q=>Math.abs(x-q.x)<q.r&&y>q.y0&&y<q.y1); };
  cv.onpointerdown=e=>{ drag={x:e.clientX,yaw}; dragged=false; };
  cv.onpointermove=e=>{ if(drag){ const d=e.clientX-drag.x; if(Math.abs(d)>6){ dragged=true; cv.setPointerCapture(e.pointerId); } if(dragged) yaw=drag.yaw+d*.01; } else cv.style.cursor=at2(e)?'pointer':'grab'; };
  cv.onpointerup=e=>{ const q=!dragged&&at2(e); drag=null; if(q) X.choose(q.o.b); };
  cv.onpointercancel=()=>{ drag=null; }; }

/* ---------- поток: источники → узел → потребители, по кабелям ---------- */
function flowHtml(){ return `<div class="x-flow"><canvas role="img" aria-label="Схема: откуда и куда идёт поток"></canvas></div>`; }
function flowScene(h){ const cv=document.querySelector('.x-flow canvas'); if(!cv) return;
  const Lm=Math.max(1,...h.L.map(a=>a.v||0),...h.R.map(a=>a.v||0));
  scene(cv,(g,T,w,hh)=>{ const narrow=w<560, lx=narrow?w*.17:w*.15, rx=narrow?w*.83:w*.85, hx=w/2, hy=hh/2, k=Math.min(1,w/620);
    const ys=(n)=>Array.from({length:n},(_,i)=>hh*(.13+.74*(n===1?.5:i/(n-1))));
    const ink=css('--x-ink'),bg=css('--x-bg'),mut=css('--x-mut');
    const L=h.L.map((a,i)=>Object.assign({},a,{x:lx,y:ys(h.L.length)[i]})), R=h.R.map((a,i)=>Object.assign({},a,{x:rx,y:ys(h.R.length)[i]}));
    const wid=v=>(1.6+7.5*Math.sqrt((v||0)/Lm))*Math.max(.7,k);
    L.forEach((a,i)=>{ const mx=(lx+hx)/2; cable(g,[a.x,a.y,mx,a.y,mx,hy,hx,hy],wid(a.v),a.c,T,Math.max(1,Math.round(1+3*(a.v||0)/Lm)),.16+.12*(a.v||0)/Lm,i*.21); });
    R.forEach((a,i)=>{ const mx=(rx+hx)/2; cable(g,[hx,hy,mx,hy,mx,a.y,a.x,a.y],wid(a.v),a.bad?css('--x-red'):a.c,T,Math.max(1,Math.round(1+3*(a.v||0)/Lm)),.16+.12*(a.v||0)/Lm,i*.17); });
    const node=(a,side)=>{ const r=(11+10*Math.sqrt((a.v||0)/Lm))*Math.max(.8,k); g.beginPath(); g.arc(a.x,a.y,r,0,7); g.fillStyle=css('--x-card2'); g.fill(); g.lineWidth=2.5; g.strokeStyle=a.bad?css('--x-red'):a.c; g.stroke();
      g.textAlign='center'; g.lineJoin='round'; const fs=Math.max(11,12*Math.max(.9,k)), mw=narrow?w*.3:w*.28;
      const t1=a.lab==null?f(a.v):a.lab; g.font=`800 ${fs+2}px Manrope,sans-serif`; g.strokeStyle=bg; g.lineWidth=4; g.strokeText(t1,a.x,a.y-r-6,mw); g.fillStyle=a.bad?css('--x-red'):ink; g.fillText(t1,a.x,a.y-r-6,mw);
      g.font=`700 ${fs-1}px Manrope,sans-serif`; g.strokeText(a.n,a.x,a.y+r+fs+2,mw); g.fillStyle=a.c; g.fillText(a.n,a.x,a.y+r+fs+2,mw); };
    L.forEach(a=>node(a)); R.forEach(a=>node(a));
    g.beginPath(); g.arc(hx,hy,(narrow?46:58),0,7); const gr=g.createRadialGradient(hx,hy,4,hx,hy,60); gr.addColorStop(0,css('--x-card2')); gr.addColorStop(1,css('--x-card')); g.fillStyle=gr; g.fill(); g.lineWidth=2; g.strokeStyle=css('--x-em'); g.shadowColor=css('--x-em'); g.shadowBlur=22+(T?8*Math.sin(T*2):0); g.stroke(); g.shadowBlur=0;
    g.textAlign='center'; g.fillStyle=ink; g.font=`800 ${narrow?19:23}px Manrope,sans-serif`; g.fillText(h.hub.t,hx,hy+4); g.fillStyle=mut; g.font='600 11px Manrope,sans-serif'; g.fillText(h.hub.s,hx,hy+20); }); }

/* ---------- плитка-карта (площадь = значение) ---------- */
function treemap(l,x,y,w,h,out){ if(!l.length) return out; if(l.length==1){ out.push(Object.assign({},l[0],{x,y,w,h})); return out; }
  const tot=l.reduce((s,a)=>s+a.v,0); let acc=0,i=0; while(i<l.length-1&&acc+l[i].v/2<tot/2) acc+=l[i++].v; if(!i) acc=l[i++].v; const k=acc/tot;
  if(w>=h){ treemap(l.slice(0,i),x,y,w*k,h,out); treemap(l.slice(i),x+w*k,y,w*(1-k),h,out); } else { treemap(l.slice(0,i),x,y,w,h*k,out); treemap(l.slice(i),x,y+h*k,w,h*(1-k),out); } return out; }
function tilesHtml(items){ const mob=innerWidth<600, l=items.filter(a=>a.v>0).sort((a,b)=>b.v-a.v); if(!l.length) return '<div class="x-loading">Нет значений</div>';
  const W=mob?100:200; const T=treemap(l,0,0,W,100,[]);
  return `<div class="x-map" style="aspect-ratio:${mob?'1/1.15':'2/1'}">${T.map((a,i)=>`<button class="x-tile${a.bad?' bad':''}" data-p="${esc2(a.b)}" style="left:${a.x/W*100}%;top:${a.y}%;width:${a.w/W*100}%;height:${a.h}%;--c:${a.c};--i:${i}${a.w<(mob?16:9)||a.h<13?';padding:0':''}"><b${a.w<(mob?16:9)||a.h<13?' style="display:none"':''}>${a.lab}</b><span${a.w<(mob?16:9)||a.h<13?' style="display:none"':''}>${esc2(a.b)}</span></button>`).join('')}</div>`; }

/* ---------- пузыри скважин ---------- */
function bubblesHtml(items){ const mx=Math.max(1e-6,...items.map(a=>a.v)); return `<div class="x-wells">${items.map((a,i)=>{ const s=Math.round(46+50*Math.sqrt(a.v/mx)); return `<button class="x-well${a.v>=mx*.55?' big':''}" data-w="${esc2(a.b)}" style="--s:${s}px;--wc:${Math.max(0,Math.min(100,a.w||0))}%;--i:${i}"><span><b>${esc2(a.b)}</b><em>${a.lab}</em></span></button>`; }).join('')}</div>`; }

/* ---------- живой фон (WebGL) ---------- */
let bgc,bgl,bgu,bgt=0;
function background(){ if(bgc===null) return;
  if(!bgc){ const c=document.createElement('canvas'); c.className='x-bg'; c.setAttribute('aria-hidden','true'); const gl=c.getContext('webgl',{antialias:false,alpha:false,powerPreference:'low-power'}); if(!gl){ bgc=null; return; }
    const sh=(t,src)=>{ const o=gl.createShader(t); gl.shaderSource(o,src); gl.compileShader(o); return o; }, pr=gl.createProgram();
    gl.attachShader(pr,sh(gl.VERTEX_SHADER,'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'));
    gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,'precision mediump float;uniform vec2 r;uniform float t;uniform vec3 a,b,c,d;void main(){vec2 u=gl_FragCoord.xy/r;vec2 q=u;q.x+=.18*sin(u.y*3.+t*.23)+.08*sin(u.y*7.-t*.31);q.y+=.16*cos(u.x*2.6-t*.19)+.07*cos(u.x*6.+t*.27);float m=smoothstep(.75,0.,distance(q,vec2(.85+.1*sin(t*.11),.9)));float n=smoothstep(.7,0.,distance(q,vec2(.05,.45+.2*cos(t*.13))));float o=smoothstep(.65,0.,distance(q,vec2(.6+.25*sin(t*.09),.02)));vec3 col=a;col=mix(col,b,m);col=mix(col,c,n);col=mix(col,d,o);col+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/180.;gl_FragColor=vec4(col,1.);}'));
    gl.linkProgram(pr); if(!gl.getProgramParameter(pr,gl.LINK_STATUS)){ bgc=null; return; } gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW); const loc=gl.getAttribLocation(pr,'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc,2,gl.FLOAT,false,0,0);
    bgc=c; bgl=gl; bgu=Object.fromEntries(['r','t','a','b','c','d'].map(k=>[k,gl.getUniformLocation(pr,k)]));
    const step=t=>{ if(!c.isConnected) return; requestAnimationFrame(step); if(t-bgt<50) return; bgt=t; paint(t/1000); }; c.step=step; }
  if(!bgc.isConnected){ document.body.prepend(bgc); requestAnimationFrame(bgc.step); }
  const pal={l:['#eef3f6','#c4ece4','#d9ddfb','#fdeccd'],m:['#0b1117','#0d3b3b','#1d1e4a','#2b2012'],d:['#03060a','#08282a','#13143a','#1d1508']}[X.t]||[];
  bgc.width=Math.max(2,innerWidth>>2); bgc.height=Math.max(2,innerHeight>>2); bgl.viewport(0,0,bgc.width,bgc.height);
  pal.forEach((h,i)=>bgl.uniform3fv(bgu['abcd'[i]],[1,3,5].map(j=>parseInt(h.slice(j,j+2),16)/255))); paint(performance.now()/1000); }
function paint(t){ bgl.uniform2f(bgu.r,bgc.width,bgc.height); bgl.uniform1f(bgu.t,RM.matches?3:t); bgl.drawArrays(bgl.TRIANGLES,0,3); }

function counts(){ if(RM.matches) return; document.querySelectorAll('#xapp [data-count]').forEach(el=>{ const v=+el.dataset.count,d=+el.dataset.d||0,t0=performance.now(); el.textContent=f(0,d);
  const step=t=>{ const k=Math.min(1,(t-t0)/900); el.textContent=f(v*(1-Math.pow(1-k,4)),d); if(k<1&&el.isConnected) requestAnimationFrame(step); }; requestAnimationFrame(step); setTimeout(()=>{ if(el.isConnected) el.textContent=f(v,d); },1100); }); }

/* ======================= ДАННЫЕ ПО ВКЛАДКАМ ======================= */
const mk=(t)=>`<mark>${t}</mark>`, mo=(t)=>`<mark class="oil">${t}</mark>`;
const M=()=>curM(), I=()=>S.day-1, Y=()=>D.meta.year||+D.meta.date.slice(0,4);
const dstr=(d)=>{ const dt=new Date(Y(),M()-1,d); return dt.getFullYear()+'-'+String(dt.getMonth()+1).padStart(2,'0')+'-'+String(dt.getDate()).padStart(2,'0'); };
const note=(key)=>{ const n=(typeof notesOf==='function')?notesOf(key,dstr(S.day)):[]; return n&&n.length?`<span class="x-warn">Причина в рапорте: ${esc2(n.join('; '))}</span>`:''; };
const stat=(v,u,l,c,d)=>({v,u,l,c:c||'',d:d||0});
const rowH=(a,i)=>`<button class="x-row${a.crit?' crit':''}" data-p="${esc2(a.id||a.n)}" style="--i:${i}"><span class="x-rn"><strong>${a.hub?'<i class="x-hub"></i>':''}${a.n}${a.tag?`<u>${a.tag}</u>`:''}</strong><small>${a.s||''}</small></span><span class="x-ro">${a.o!=null?`<b>${a.o}</b><small>${a.ou||''}</small>${a.ob!=null?`<i style="width:${a.ob}%"></i>`:''}`:''}</span><span class="x-rm">${a.m!=null?`<b>${a.m}</b><small>${a.mu||''}</small>${a.mb!=null?`<i style="width:${a.mb}%"></i>`:''}`:''}</span><span class="x-go">›</span></button>`;

const TAB={};
/* --- Главная --- */
TAB.home=function(){ const ks=['oil','sd','steam','volga','ozpv'].filter(k=>D.series&&D.series[k]); const A=ks.map(k=>K(k,S.day));
  const SH={oil:'Нефть',sd:'Сдача нефти',steam:'Пар',volga:'Волжская вода',ozpv:'Опреснённая вода'}, CL={oil:'#ffbe45',sd:'#0ea5e9',steam:'#a855f7',volga:'#14b8a6',ozpv:'#22c55e'};
  const o=A.find(a=>a.key==='oil'), dpl=o&&o.dayPlan?o.dayFact-o.dayPlan:null, mp=o?pct(o.mtdFact,o.mtdPlan):null;
  const items=A.map(a=>{ const p=pct(a.mtdFact,a.mtdPlan)||100, sh=Math.max(0,100-p); return {b:SH[a.key],v:100,c:CL[a.key],cut:Math.min(.6,sh*5/100),lab:(p>=100?'+':'−')+f(Math.abs(p-100),1)+'%',id:a.key}; });
  const story=o?`Добыча нефти за ${S.day} ${MG[M()-1]}: ${mo(f(o.dayFact)+' т')} при плане ${f(o.dayPlan)}${dpl!=null?` (${sgn(dpl)} т)`:''}. С начала месяца ${mk(sgn(o.mtdDev)+' т')} к плану, это ${f(mp,1)}% плана.${note('oil')}`:'Нет данных за выбранный день.';
  const sd=A.find(a=>a.key==='sd'), st=A.find(a=>a.key==='steam');
  return {hero:{kind:'towers',items,total:f(mp,1)+'%',tl:'плана нефти с начала месяца',hit:mp<100},story,
    stats:[stat(o?f(o.dayFact):'—','т/сут','Нефть за сутки','oil',0),stat(sd?f(sd.dayFact):'—','т','Сдача нефти',''),stat(st?f(st.dayFact):'—','т/сут','Пар','')],
    title:'Главные показатели',rows:A.map((a,i)=>{ const p=pct(a.mtdFact,a.mtdPlan), dp=a.dayPlan?a.dayFact-a.dayPlan:null; return {id:a.key,n:SH[a.key],s:`план за сутки ${f(a.dayPlan)} ${a.unit}${dp!=null?' · '+sgn(dp)+' к плану':''}`,o:f(a.dayFact),ou:a.unit+'/сут',m:f(p,1)+'%',mu:'с нач. месяца',mb:Math.min(100,p),crit:p<97,tag:p<97?'ниже плана':''}; })}; };

/* --- Добыча: где нефть по участкам --- */
function secAt(sec,key,off){ let di=sec.d.indexOf(dstr(S.day)); if(di<0) di=sec.d.length-1; di-=(off||0); return di>=0?sec.v[key][di]:null; }
function secDate(){ const s=SE&&SE.secs[0]; if(!s) return ''; let di=s.d.indexOf(dstr(S.day)); if(di<0) di=s.d.length-1; const d=s.d[di].split('-'); return +d[2]+' '+MG[+d[1]-1]; }
TAB.oil=function(){ if(!SE){ loadSec(); if(typeof SEP!=='undefined'&&SEP) SEP.then(()=>X.on&&X.tab==='oil'&&X.draw()); return {wait:1}; }
  const S2=SE.secs.map((s,i)=>({id:s.id,n:s.name,o:secAt(s,'n'),po:secAt(s,'n',1),q:secAt(s,'q'),w:secAt(s,'w'),k:secAt(s,'wk')})).filter(a=>a.o!=null);
  const oil=S2.reduce((s,a)=>s+a.o,0), poil=S2.reduce((s,a)=>s+(a.po||0),0), q=S2.reduce((s,a)=>s+(a.q||0),0), wc=q?(1-oil/q)*100:null, wk=S2.reduce((s,a)=>s+(a.k||0),0);
  const dl=S2.map(a=>({a,d:a.po!=null?a.o-a.po:null})).filter(x=>x.d!=null).sort((x,y)=>x.d-y.d), worst=dl[0];
  const items=S2.map((a,i)=>{ const d=a.po!=null?a.o-a.po:0; return {b:a.n,v:a.o,c:ZC[i%ZC.length],bad:d<-.03*a.o,lab:f(a.o)+' т',id:a.id}; });
  const story=`По участкам на ${secDate()}: ${mo(f(oil)+' т нефти')} (${sgn(oil-poil)} т к вчера), жидкости ${f(q)} м³, обводнённость ${mk(f(wc,1)+'%')}. ${worst&&worst.d<-1?`Больше всего просел <mark>${worst.a.n}</mark>: ${sgn(worst.d)} т.`:'Заметных падений к вчера нет.'}${note('oil')}`;
  return {hero:{kind:'tiles',items},story,stats:[stat(f(oil),'т/сут','Нефть по участкам','oil'),stat(f(q),'м³/сут','Жидкость',''),stat(f(wc,1),'%','Обводнённость','')],
    title:'Участки',src:'Сводка по участкам, данные за '+secDate(),rows:S2.slice().sort((a,b)=>b.o-a.o).map((a,i)=>{ const d=a.po!=null?a.o-a.po:null; return {id:a.id,n:a.n,s:`${f(a.k)} скв. в работе · обводнённость ${f(a.w,1)}%${d!=null?' · '+sgn(d)+' т к вчера':''}`,o:f(a.o),ou:'т/сут',ob:oil?a.o/S2[0].o*100:0,m:f(a.q),mu:'м³/сут',crit:d!=null&&d<-.03*a.o,tag:d!=null&&d<-.03*a.o?'падение':''}; })}; };

/* --- Простои --- */
TAB.idle=function(){ const m=M(), i=I(), L=(D.idleProd[m]||[]).filter(c=>!/^ИТОГО|^Из них/i.test(c.l)); const tot=idleTotal(m,i), tq=idleTotalQ(m,i), ptot=i>0?idleTotal(m,i-1):null;
  const C=L.map((c,j)=>({n:cleanL(c.l),w:at(c.w,i)||0,pw:i>0?at(c.w,i-1)||0:null,q:at(c.q,i)||0})).filter(c=>c.w>0||c.q>0).sort((a,b)=>b.q-a.q), top=C[0];
  const wp=C.find(c=>/^Ожидание ПРС/i.test(c.n));
  const items=C.map((c,j)=>({b:c.n,v:Math.max(.1,c.q),c:ZC[j%ZC.length],lab:f(c.q,1)+' т',id:c.n}));
  const story=`В простое ${mk(f(tot)+' '+word(tot,'скважина','скважины','скважин'))}${ptot!=null?` (${sgn(tot-ptot)} к вчера)`:''}, теряем ${mo(f(tq,1)+' т нефти в сутки')}. ${top?`Главная причина: <mark>${top.n}</mark> (${f(top.w)} ${word(top.w,'скважина','скважины','скважин')}, ${f(top.q,1)} т).`:''}${wp&&wp.w>=50?'<span class="x-warn">Ожидание ПРС большое: нужны бригады.</span>':''}`;
  return {hero:{kind:'tiles',items},story,stats:[stat(f(tot),'скв.','В простое','red'),stat(f(tq,1),'т/сут','Потери нефти','oil'),stat(wp?f(wp.w):'—','скв.','Ожидают ПРС','')],
    title:'Причины простоя',rows:C.map((c,j)=>({n:c.n,s:c.pw!=null?sgn(c.w-c.pw)+' к вчера':'',o:f(c.q,1),ou:'т/сут',ob:C[0].q?c.q/C[0].q*100:0,m:f(c.w),mu:'скв.',crit:j===0&&c.q>50}))}; };

/* --- ППД --- */
function injRow(re){ const R=(D.inj||{})[M()]||[]; const r=R.find(x=>re.test(x.l)); return r?at(r.v,I()):null; }
TAB.ppd=function(){ const vn=injRow(/^Всего внутриконтурная закачка \(по замеру/i), zk=injRow(/^Всего законтурная закачка \(по замеру/i), tot=(vn||0)+(zk||0); const pv=D.today.water&&D.today.water.podtov; const fi=D.today.fundInj||{};
  if(!tot&&!pv) return {wait:0,story:'Нет данных по закачке за выбранный день.',hero:null,stats:[],rows:[]};
  const pp=pv?pct(pv.dayFact,pv.dayPlan):null;
  const story=`Закачали ${mo(f(tot)+' м³ воды')}: внутриконтурная ${mk(f(vn))} м³, законтурная ${mk(f(zk))} м³. ${pv?`Подтоварная вода: ${f(pv.dayFact)} м³ при плане ${f(pv.dayPlan)} (${f(pp,0)}%).`:''}${pp!=null&&pp<90?'<span class="x-warn">Подтоварной воды закачано заметно меньше плана.</span>':''}`;
  const hero={kind:'flow',L:[{n:'Подтоварная вода',v:pv?pv.dayFact:0,c:'#14b8a6',bad:pp!=null&&pp<90},{n:'Пар (тепло)',v:0,c:'#a855f7',lab:'—'}].slice(0,1),hub:{t:f(tot),s:'м³ закачки'},R:[{n:'Внутриконтурная',v:vn||0,c:'#0ea5e9'},{n:'Законтурная',v:zk||0,c:'#22c55e'}]};
  return {hero,story,stats:[stat(f(tot),'м³/сут','Закачка воды','oil'),stat(pp!=null?f(pp,0):'—','%','Подтоварная к плану',pp<90?'red':''),stat(fi.active!=null?f(fi.active):'—','скв.','Нагнетательных в работе','')],
    title:'Закачка',rows:[{n:'Внутриконтурная закачка',s:'по замеру скважин',o:f(vn),ou:'м³/сут',ob:tot?vn/tot*100:0,m:tot?f(vn/tot*100,0)+'%':'',mu:'доли'},{n:'Законтурная закачка',s:'по замеру скважин',o:f(zk),ou:'м³/сут',ob:tot?zk/tot*100:0,m:tot?f(zk/tot*100,0)+'%':'',mu:'доли'}].concat(pv?[{n:'Подтоварная вода (план / факт)',s:`план ${f(pv.dayPlan)} м³`,o:f(pv.dayFact),ou:'м³',ob:Math.min(100,pp),m:f(pp,0)+'%',mu:'плана',crit:pp<90}]:[])}; };

/* --- Вода: приём → расход --- */
TAB.water=function(){ const m=M(), VB=(D.volgaBal||{})[m]||[]; if(!VB.length) return {story:'Нет данных баланса воды.',hero:null,stats:[],rows:[]}; const i=Math.max(0,Math.min(S.day,(VB[0].v||[]).length)-1);
  const g=(re,j)=>{ const r=balRow('volgaBal',re,m); return r?at(r.v,i-(j||0)):null; };
  const inAll=g(/^Всего$/), inV=g(/^Прием Волжской воды/), inO=g(/^Прием опресненной воды от ОЗПВ/), out=g(/^Расход Волжской и опресненной воды/);
  const P=[['Пар (парогенераторы)',/^Выработка пара/,'#a855f7'],['ЦППН: подготовка нефти',/^Волжская вода на ЦППН/,'#0ea5e9'],['Посёлок (ЦТВС)',/^ЦТВС/,'#14b8a6']].map(([n,re,c])=>({n,v:g(re),p:g(re,1),c}));
  const oth=(out||0)-P.reduce((s,a)=>s+(a.v||0),0); const bal=(inAll||0)-(out||0);
  const steamSh=out?P[0].v/out*100:0;
  const story=`Приняли ${mo(f(inAll)+' м³ воды')}: опреснённой ${mk(f(inO))}, Волжской ${mk(f(inV))}. Израсходовали ${f(out)} м³, из них ${mk(f(steamSh,0)+'%')} ушло на пар. ${Math.abs(bal)>300?`<span class="x-warn">Приём и расход расходятся на ${sgn(bal)} м³ — разница идёт из накопления.</span>`:''}`;
  const hero={kind:'flow',L:[{n:'Опреснённая (ОЗПВ)',v:inO||0,c:'#22c55e'},{n:'Волжская (ТОО МВ)',v:inV||0,c:'#0ea5e9'}],hub:{t:f(inAll),s:'м³ приём'},R:P.map(a=>({n:a.n.replace(/ \(.*/,'').replace('ЦППН: подготовка нефти','ЦППН'),v:a.v||0,c:a.c})).concat([{n:'Прочее',v:Math.max(0,oth),c:'#f59e0b'}])};
  return {hero,story,stats:[stat(f(inAll),'м³/сут','Приём воды','oil'),stat(f(out),'м³/сут','Расход воды',''),stat(sgn(bal),'м³','Приём − расход',Math.abs(bal)>300?'red':'')],
    title:'Куда расходуется вода',rows:P.map(a=>({n:a.n,s:a.p!=null&&a.v!=null?sgn(a.v-a.p)+' к вчера':'',o:f(a.v),ou:'м³',ob:out?(a.v||0)/out*100:0,m:out?f((a.v||0)/out*100,0)+'%':'',mu:'расхода'})).concat([{n:'Прочее (регенерация и др.)',s:'',o:f(oth),ou:'м³',ob:out?Math.max(0,oth)/out*100:0,m:out?f(oth/out*100,0)+'%':'',mu:'расхода'}])}; };

/* --- Пар --- */
TAB.steam=function(){ const U=(D.today&&D.today.unitIssues)||[]; const ks=K('steam',S.day); if(!U.length) return {story:`Пар за сутки: ${mo(f(ks.dayFact)+' т')} при плане ${f(ks.dayPlan)}.`,hero:null,stats:[stat(f(ks.dayFact),'т/сут','Пар','oil')],rows:[]};
  const G={}; U.forEach(u=>{ const k=u.kind||'Прочее'; const g=G[k]||(G[k]={n:k,st:0,ref:0,loss:0,c:0,low:0}); g.st+=u.steam||0; g.ref+=u.ref||0; g.loss+=u.loss||0; g.c++; if(u.status&&u.status!=='ok') g.low++; });
  const GL=Object.values(G).sort((a,b)=>b.st-a.st), tot=GL.reduce((s,g)=>s+g.st,0), ref=GL.reduce((s,g)=>s+g.ref,0), loss=GL.reduce((s,g)=>s+g.loss,0);
  const items=GL.map((g,j)=>({b:g.n,v:Math.max(1,g.ref),c:ZC[j%ZC.length],cut:g.ref?Math.min(.6,g.loss/g.ref*2.5):0,lab:f(g.st)+' т',id:g.n}));
  const worst=U.filter(u=>u.loss>0).sort((a,b)=>b.loss-a.loss).slice(0,3);
  const story=`Пар за сутки: ${mo(f(ks.dayFact)+' т')} при плане ${f(ks.dayPlan)} (${sgn(ks.dayFact-ks.dayPlan)}). Установки недодали ${mk(f(loss)+' т')} до паспорта.${worst.length?` Больше всего: ${worst.map(u=>`<mark>${esc2(u.name)}</mark> (−${f(u.loss)})`).join(', ')}.`:''}${note('steam')}`;
  return {hero:{kind:'towers',items,total:f(tot),tl:'т пара за сутки',hit:loss>0},story,stats:[stat(f(ks.dayFact),'т/сут','Пар за сутки','oil'),stat(f(loss),'т','Недовыработка','red'),stat(f(U.length),'шт.','Установок','')],
    title:'Типы установок',rows:GL.map((g,j)=>({n:g.n,s:`${g.c} ${word(g.c,'установка','установки','установок')} · недодали ${f(g.loss)} т`,o:f(g.st),ou:'т',ob:GL[0].st?g.st/GL[0].st*100:0,m:g.ref?f(g.st/g.ref*100,0)+'%':'',mu:'от паспорта',crit:g.ref&&g.st/g.ref<.93}))}; };

/* --- Жидкость по цехам --- */
function shopDates(){ return [dstr(S.day),dstr(S.day-1)]; }
TAB.liq=function(){ if(typeof shVal!=='function') return {story:'Нет данных по цехам.',hero:null,stats:[],rows:[]}; if(!WS&&typeof loadWS==='function'){ loadWS(); const t=setInterval(()=>{ if(WS||!X.on||X.tab!=='liq'){ clearInterval(t); if(WS&&X.on&&X.tab==='liq') X.draw(); } },400); }
  const [d0,d1]=shopDates(); const has=!!(WS&&WS.daily&&WS.daily.shop);
  const C=SHOPS.map((s,j)=>({n:s,v:shVal(s,'nr',d0),p:shVal(s,'nr',d1),qz:shVal(s,'qz',d0),qn:shVal(s,'qn',d0),w:shVal(s,'w',d0),c:ZC[j]})).filter(a=>a.v);
  if(!C.length) return {story:'Нет данных по цехам за выбранный день.',hero:null,stats:[],rows:[]};
  const tot=C.reduce((s,a)=>s+a.v,0), ptot=C.reduce((s,a)=>s+(a.p||0),0), qn=has?shTot('qn',d0):null, wc=has?shTot('w',d0):null;
  const items=C.map(a=>{ const d=a.p?a.v-a.p:0; return {b:a.n,v:a.v,c:a.c,cut:d<0?Math.min(.6,-d/a.v*12):0,lab:f(a.v),id:a.n}; });
  const dl=C.map(a=>({a,d:a.p?a.v-a.p:null})).filter(x=>x.d!=null).sort((x,y)=>x.d-y.d), w0=dl[0];
  const story=`Жидкость без регенерации: ${mo(f(tot)+' м³')} (${sgn(tot-ptot)} к вчера). ${w0&&w0.d<0?`Сильнее всех просел <mark>${w0.a.n}</mark>: ${sgn(w0.d)} м³.`:'Падения к вчера нет ни в одном цехе.'}${has&&qn?` Нефть по замеру ${mk(f(qn,1)+' т')}, обводнённость ${f(wc,1)}%.`:''}`;
  return {hero:{kind:'towers',items,total:f(tot),tl:'м³ жидкости за сутки',hit:tot<ptot},story,stats:[stat(f(tot),'м³/сут','Жидкость без регенерации','oil'),stat(qn!=null?f(qn,1):'—','т/сут','Нефть по замеру',''),stat(wc!=null?f(wc,1):'—','%','Обводнённость','')],
    title:'Цеха',rows:C.map(a=>{ const d=a.p?a.v-a.p:null; return {n:a.n,s:`${d!=null?sgn(d)+' к вчера':''}${a.qn!=null?' · нефть '+f(a.qn,1)+' т':''}${a.w!=null?' · обводнённость '+f(a.w,1)+'%':''}`,o:f(a.v),ou:'м³/сут',ob:a.v/C[0].v*100,m:a.qz!=null?f(a.qz):'',mu:'по замеру',crit:d!=null&&d<-.015*a.v}; })}; };

/* --- Газ: приём → расход --- */
TAB.gas=function(){ const G=D.gas; if(!G||!Object.keys(G).length) return {story:'Нет данных по газу.',hero:null,stats:[],rows:[]};
  const val=(k,j)=>{ const fl=gFlat(k); const x=fl[fl.length-1-(j||0)]; return x?x.v:null; }, fl=gFlat('in_total'), last=fl[fl.length-1];
  const inV=val('in_total'), outV=val('out_total'); const SRC=[['АГРС-4','in_a4','#0ea5e9'],['АГРС-3','in_a3','#14b8a6'],['АГРС-1','in_a1','#a855f7'],['Попутный','in_assoc','#f59e0b']];
  const boil=['out_ppg','out_spgu','out_mpgu'].reduce((s,k)=>s+(val(k)||0),0);
  const USE=[['Пар (котлы)',boil,'#a855f7'],['ЦППН','out_cppn','#0ea5e9'],['ДНС-2','out_dns2','#14b8a6'],['ЦДН-3','out_cdn3','#22c55e'],['ЦТВС','out_ctvs','#ec4899'],['ЦДН-1','out_cdn1','#6366f1']].map(([n,k,c])=>({n,v:typeof k==='number'?k:(val(k)||0),c}));
  const rest=(outV||0)-USE.reduce((s,a)=>s+a.v,0), diff=(inV||0)-(outV||0), dp=inV?Math.abs(diff)/inV*100:0;
  const story=`Газа пришло ${mo(f(inV)+' м³')}, израсходовано ${mk(f(outV)+' м³')}, из них ${f(outV?boil/outV*100:0,0)}% на пар. ${dp>5?`<span class="x-warn">Разница приёма и расхода ${f(dp,1)}% — погрешность счётчиков, потери или неучтённое.</span>`:'Приём и расход сходятся.'}${note('gas')}`;
  const hero={kind:'flow',L:SRC.map(([n,k,c])=>({n,v:val(k)||0,c})),hub:{t:f(inV),s:'м³ приём'},R:USE.filter(a=>a.v>0).map(a=>({n:a.n,v:a.v,c:a.c}))};
  return {hero,story,stats:[stat(f(inV),'м³','Приём газа','oil'),stat(f(outV),'м³','Расход газа',''),stat(sgn(diff),'м³','Приём − расход',dp>5?'red':'')],title:'Куда уходит газ · '+last.d+' '+MG[last.m-1],
    rows:USE.map(a=>({n:a.n,s:'',o:f(a.v),ou:'м³',ob:USE[0].v?a.v/USE[0].v*100:0,m:outV?f(a.v/outV*100,0)+'%':'',mu:'расхода'})).concat(Math.abs(rest)>1000?[{n:'Не распределено',s:'прочие потребители',o:f(rest),ou:'м³',m:'',mu:''}]:[])}; };

/* --- Скважины --- */
TAB.wells=function(){ if(!WS){ if(typeof loadWS==='function') loadWS(); const t=setInterval(()=>{ if(WS||!X.on||X.tab!=='wells'){ clearInterval(t); if(WS&&X.on&&X.tab==='wells') X.draw(); } },400); return {wait:1}; }
  const W=WS.wells||[], wk=W.filter(w=>w.c==='work'), fp=D.today.fundProd||{};
  const top=wk.filter(w=>w.n>0).sort((a,b)=>b.n-a.n).slice(0,26), qn=wk.reduce((s,w)=>s+(w.n||0),0), qz=wk.reduce((s,w)=>s+(w.q||0),0);
  const drop=wk.filter(w=>w.pq>=10&&w.q!=null).map(w=>({w,d:w.q-w.pq})).filter(x=>x.d<=-Math.max(5,.1*x.w.pq)).sort((a,b)=>a.d-b.d);
  const items=top.map(w=>({b:w.id,v:w.n,w:w.w,lab:f(w.n,1)+' т'}));
  const story=`Действующий фонд ${mk(f(fp.active)+' '+word(fp.active,'скважина','скважины','скважин'))}, в простое ${f(fp.idle)}. По замеру нефти ${mo(f(qn)+' т')} и жидкости ${f(qz)} м³. ${drop.length?`Жидкость упала более чем на 10% у ${mk(f(drop.length)+' '+word(drop.length,'скважины','скважин','скважин'))}; самое сильное падение у <mark>${esc2(drop[0].w.id)}</mark> (${sgn(drop[0].d)} м³).`:''}`;
  return {hero:{kind:'bubbles',items},story,stats:[stat(f(fp.active),'скв.','Действующий фонд','oil'),stat(f(fp.idle),'скв.','В простое','red'),stat(f(wk.length),'скв.','Работают по Well Status','')],
    title:'Самое сильное падение жидкости',find:1,rows:drop.slice(0,10).map(x=>({id:'w:'+x.w.id,n:'Скв. '+x.w.id,s:`${x.w.g||''} · обводнённость ${f(x.w.w,0)}%`,o:sgn(x.d),ou:'м³',m:f(x.w.q),mu:'м³ сейчас',crit:x.d<-20}))}; };

/* --- Ещё: бригады и химреагенты --- */
TAB.more=function(){ const cr=D.crews||{}, k=dstr(S.day), crews=cr[k]; const R=((D.chem||{})[M()]||[]).filter(r=>/^Всего|общий расход/i.test(r.l)); const i=I();
  const CH=R.map((r,j)=>({n:cleanL(r.l).replace(/\s+л\.?\s*[A-Z+\s]*$/,'').slice(0,44),v:at(r.v,i)||0,p:i>0?at(r.v,i-1):null,c:ZC[j%ZC.length]})).filter(a=>a.v>0);
  const items=CH.map(a=>({b:a.n,v:a.v,c:a.c,lab:f(a.v),id:a.n}));
  const story=`${crews!=null?`Сегодня работают ${mk(f(crews)+' '+word(crews,'бригада','бригады','бригад')+' КПРС')}. `:''}${CH.length?`По химреагентам ведущая статья: <mark>${esc2(CH.slice().sort((a,b)=>b.v-a.v)[0].n)}</mark> (${f(CH.slice().sort((a,b)=>b.v-a.v)[0].v)}).`:'Данных по химреагентам за этот день нет.'}`;
  return {hero:items.length?{kind:'tiles',items}:null,story,stats:[stat(crews!=null?f(crews):'—','шт.','Бригад КПРС','oil'),stat(f(CH.length),'шт.','Сводных строк реагентов','')],title:'Химреагенты (сводные строки)',rows:CH.sort((a,b)=>b.v-a.v).map(a=>({n:a.n,s:a.p!=null?sgn(a.v-a.p)+' к вчера':'',o:f(a.v),ou:'',ob:CH[0].v?a.v/CH[0].v*100:0}))}; };

/* ======================= ОТРИСОВКА ======================= */
const NAMES={home:'Главная',oil:'Добыча',idle:'Простои',ppd:'ППД',water:'Вода',steam:'Пар',liq:'Жидкость',gas:'Газ',wells:'Скважины',more:'Ещё'};
X.choose=function(name){ X.pick=name; const it=X.hero&&X.hero.items&&X.hero.items.find(a=>a.b===name||a.id===name); const el=$('#xapp .x-row[data-p="'+CSS.escape(name)+'"]'); if(el){ el.scrollIntoView({block:'center',behavior:'smooth'}); el.classList.add('pick'); setTimeout(()=>el.classList.remove('pick'),1400); } };
X.draw=function(fresh){ if(!X.on) return; let T; try{ T=TAB[X.tab](); }catch(e){ console.error(e); T={story:'Не удалось построить этот экран. Откройте «Таблицы».',hero:null,stats:[],rows:[]}; }
  scenes=[]; X.hero=T.hero||null;
  const root=$('#xapp'), y=fresh?0:scrollY;
  const hero=T.wait?'<div class="x-loading">Загрузка данных…</div>':T.hero?(T.hero.kind==='towers'?cityHtml(T.hero):T.hero.kind==='flow'?flowHtml():T.hero.kind==='tiles'?tilesHtml(T.hero.items):bubblesHtml(T.hero.items)):'';
  const stats=(T.stats||[]).slice(0,3).map(s=>`<div class="x-stat ${s.c}"><b><span data-count="${String(s.v).replace(/[^\d.,-]/g,'').replace(',','.').replace(/\s/g,'')||0}" data-d="${/,/.test(String(s.v))?String(s.v).split(',')[1].length:0}">${s.v}</span><em>${s.u}</em></b><small>${s.l}</small></div>`).join('');
  const nav=TABS.map(t=>`<button data-xt="${t[0]}" class="${t[0]===X.tab?'on':''}">${svgI(t[2])}${NAMES[t[0]]||t[1]}</button>`).join('');
  root.className='xr'+(fresh?' fresh':'');
  root.innerHTML=`<header class="x-top"><div class="x-brand"><i></i>Основные <b>сводки</b><small>${S.day} ${MG[M()-1]}</small></div>
    <div class="x-day"><button id="xd-" ${S.day<=1?'disabled':''} title="Вчера">‹</button><b>${S.day} ${MG[M()-1]}</b><button id="xd+" ${S.day>=D.meta.day?'disabled':''} title="Завтра">›</button></div>
    <div class="x-sw"><div class="seg"><button data-xm="0">Текущая</button><button data-xm="1" class="on">✦ Со схемой</button></div></div>
    <div class="x-tools"><button id="xtheme" title="Тема">◐</button></div></header>
    <h1>${NAMES[X.tab]}</h1>
    <section class="x-head"><div class="x-hero">${hero}</div><div class="x-say"><div id="xsay"><p class="x-story">${T.story||''}</p></div><div class="x-stats">${stats}</div></div></section>
    ${T.rows&&T.rows.length?`<h2>${T.title||''}</h2>${T.find?`<div class="x-find"><input type="search" id="xfind" placeholder="Номер скважины: например 81-31" autocomplete="off"><div style="position:relative"><div id="xres" style="display:none"></div></div></div>`:''}<div class="x-bus">${T.rows.map(rowH).join('')}</div>${T.src?`<p class="x-src">${T.src}</p>`:''}`:(T.find?`<div class="x-find"><input type="search" id="xfind" placeholder="Номер скважины"><div id="xres"></div></div>`:'')}
    <button class="x-more" data-xm="0" data-tab="${X.tab}">Таблицы этой вкладки ›</button>
    <nav class="x-nav">${nav}</nav>`;
  if(T.hero){ if(T.hero.kind==='towers') cityScene(T.hero); else if(T.hero.kind==='flow') flowScene(T.hero); }
  counts(); run(); window.scrollTo({top:y}); };

function click(e){ const b=e.target.closest('button,[data-w]'); if(!b||!$('#xapp').contains(b)) return;
  if(b.dataset.xt){ X.tab=b.dataset.xt; X.pick=null; try{ S.tab=X.tab; }catch(_){} X.draw(true); return; }
  if(b.dataset.xm!=null){ X.exit(b.dataset.xm==='0'&&b.dataset.tab?b.dataset.tab:null); return; }
  if(b.id==='xd-'){ S.day=Math.max(1,S.day-1); X.draw(); return; } if(b.id==='xd+'){ S.day=Math.min(D.meta.day,S.day+1); X.draw(); return; }
  if(b.id==='xtheme'){ X.t={m:'d',d:'l',l:'m'}[X.t]; try{ localStorage.setItem('svodki.xt',X.t); }catch(_){} document.body.dataset.xt=X.t; H.style.background=css('--x-bg'); background(); return; }
  if(b.dataset.w){ if(typeof showWell==='function') showWell(b.dataset.w); return; }
  if(b.classList.contains('x-row')||b.classList.contains('x-tile')){ const p=b.dataset.p||''; if(p.indexOf('w:')===0){ showWell(p.slice(2)); return; } if(X.tab==='home'){ S.tab='home'; } X.choose(p); } }

X.enter=function(){ if(X.on) return; X.on=true; try{ localStorage.setItem('svodki.xm','1'); }catch(_){}
  if(!$('#xcss')){ const l=document.createElement('link'); l.id='xcss'; l.rel='stylesheet'; l.href='x.css?v=1'; document.head.appendChild(l); }
  if(!$('#xfont')){ const l=document.createElement('link'); l.id='xfont'; l.rel='stylesheet'; l.href='https://fonts.googleapis.com/css2?family=Manrope:wght@500;700;800&display=swap'; document.head.appendChild(l); }
  const root=document.createElement('div'); root.id='xapp'; root.className='xr'; document.body.appendChild(root);
  document.body.classList.add('x-on'); document.body.dataset.xt=X.t; X.tab=S.tab&&NAMES[S.tab]?S.tab:'home';
  root.addEventListener('click',click); H.style.background=css('--x-bg'); background(); X.draw(true);
  document.addEventListener('keydown',X.key); addEventListener('resize',X.rs);
  root.addEventListener('input',e=>{ if(e.target.id!=='xfind') return; const q=e.target.value.trim().toLowerCase(), res=$('#xres'); if(!q||!WS){ res.style.display='none'; return; }
    const L=WS.wells.filter(w=>String(w.id).toLowerCase().includes(q)).slice(0,8); res.style.display='block'; res.innerHTML=L.length?L.map(w=>`<button data-w="${esc2(w.id)}">Скв. ${esc2(w.id)}<small>${esc2(w.st||'')}${w.n?' · '+f(w.n,1)+' т':''}</small></button>`).join(''):'<p>Не найдено</p>'; }); };
X.key=e=>{ if(e.key==='Escape'&&X.on&&X.pick){ X.pick=null; } };
let rt=0; X.rs=()=>{ if(!X.on) return; clearTimeout(rt); rt=setTimeout(()=>{ background(); X.draw(); },200); };
X.exit=function(tab){ if(!X.on) return; X.on=false; try{ localStorage.setItem('svodki.xm','0'); }catch(_){}
  scenes=[]; const r=$('#xapp'); if(r) r.remove(); document.body.classList.remove('x-on'); delete document.body.dataset.xt; H.style.background=''; if(bgc&&bgc.isConnected) bgc.remove();
  document.removeEventListener('keydown',X.key); removeEventListener('resize',X.rs);
  if(tab) S.tab=tab; render(true); };
})();
