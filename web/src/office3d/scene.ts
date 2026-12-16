// @ts-nocheck
// Office art (2.5D, own drawings in SVG, rasterised once on load and drawn by our engine). Ported from the approved
// previews in cc/dashboard/office-warm/v9/engines (scene.js, office v5, the owner 2026-12-16: "ok great, start working on this look").
export const SW=1228, SH=900, VK=720/900, VX=(1280-1228*720/900)/2;
const S=47,GX=16,GY=11,OX=545,OY=225;
export const P=(x,y,z=0)=>[OX+(x-y)*S*0.866,OY+(x+y)*S*0.5-z*S];
const pts=a=>a.map(p=>p.map(v=>v.toFixed(1)).join(',')).join(' ');
export const RC={PO:'#7a4cc2',Leader:'#c2421a',Dev:'#2d6fb0',DBA:'#c08a12',QA:'#1d8f74'};
export const SC={done:'#1d9f84',failed:'#e0442c',now:'#3b8ee0',lead:'#ffb938'};
const DEFS=`<defs><linearGradient id="fl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f6dcb6"/><stop offset="1" stop-color="#e9c193"/></linearGradient>
<linearGradient id="pl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#cfe9b0"/><stop offset="1" stop-color="#a9d48a"/></linearGradient>
<linearGradient id="wl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff1dc"/><stop offset="1" stop-color="#f3d6ae"/></linearGradient>
<linearGradient id="wr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f8e2c2"/><stop offset="1" stop-color="#e8c497"/></linearGradient>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb46b"/><stop offset="1" stop-color="#ffe2a8"/></linearGradient>
<radialGradient id="lamp"><stop offset="0" stop-color="#fff3c4" stop-opacity=".85"/><stop offset="1" stop-color="#fff3c4" stop-opacity="0"/></radialGradient></defs>`;
const wrap=(inner,w=SW,h=SH)=>`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${DEFS}${inner}</svg>`;
let s='';const poly=(a,f,x='')=>{s+=`<polygon points="${pts(a)}" fill="${f}" ${x}/>`};
const box=(x,y,z,w,d,h,top,left,right)=>{poly([P(x,y+d,z),P(x+w,y+d,z),P(x+w,y+d,z+h),P(x,y+d,z+h)],left);poly([P(x+w,y,z),P(x+w,y+d,z),P(x+w,y+d,z+h),P(x+w,y,z+h)],right);poly([P(x,y,z+h),P(x+w,y,z+h),P(x+w,y+d,z+h),P(x,y+d,z+h)],top)};
export function roomSVG(b={title:'',l1:'',l2:'',done:0}){s='';const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 poly([P(0,0,0),P(GX,0,0),P(GX,0,4),P(0,0,4)],'url(#wr)');poly([P(0,0,0),P(0,GY,0),P(0,GY,4),P(0,0,4)],'url(#wl)');
 for(const y0 of [1.2,4.4,7.6])poly([P(0,y0,1.3),P(0,y0+2.4,1.3),P(0,y0+2.4,3.5),P(0,y0,3.5)],'url(#sky)','stroke="#c98f5c" stroke-width="4"');
 for(const x0 of [11,13.6])poly([P(x0,0,1.3),P(x0+2.2,0,1.3),P(x0+2.2,0,3.5),P(x0,0,3.5)],'url(#sky)','stroke="#c98f5c" stroke-width="4"');
 poly([P(1.6,0,1.75),P(9,0,1.75),P(9,0,3.95),P(1.6,0,3.95)],'#2b1d14');
 const bd=(x,z,t,c,fs)=>{const [a,b]=P(x,0,z);s+=`<text font-family="Tahoma" font-size="${fs}" font-weight="bold" fill="${c}" transform="matrix(0.866,0.5,0,1,${a},${b})">${t}</text>`};
 const fit=(t,f)=>Math.max(11,Math.min(f,262/(0.6*Math.max(1,String(t).length))));
 // the whole title, never cut: one line, or two split at a space, each line's size fitted to the board
 const T=String(b.title),half=T.length>24?T.lastIndexOf(' ',Math.ceil(T.length/2)+4):-1,tl=half>0?[T.slice(0,half),T.slice(half+1)]:[T];
 if(tl.length===1)bd(2.1,3.6,esc(T),'#ffd27a',fit(T,28));else{const f=Math.min(fit(tl[0],26),fit(tl[1],26));bd(2.1,3.7,esc(tl[0]),'#ffd27a',f);bd(2.1,3.33,esc(tl[1]),'#ffd27a',f)}
 bd(2.1,2.95,esc(b.l1),'#9be3cf',fit(b.l1,22));bd(2.1,2.55,esc(b.l2),'#ff9a86',fit(b.l2,22));
 poly([P(2.1,0,2.15),P(8.5,0,2.15),P(8.5,0,1.95),P(2.1,0,1.95)],'#4a382b');poly([P(2.1,0,2.15),P(2.1+6.4*Math.max(0,Math.min(1,b.done)),0,2.15),P(2.1+6.4*Math.max(0,Math.min(1,b.done)),0,1.95),P(2.1,0,1.95)],'#2fbf9f');
 poly([P(0,0),P(10,0),P(10,GY),P(0,GY)],'url(#fl)');poly([P(10,0),P(GX,0),P(GX,GY),P(10,GY)],'url(#pl)');
 for(let i=1;i<GX;i++)s+=`<polyline points="${pts([P(i,0),P(i,GY)])}" stroke="#d9b083" stroke-width="1" opacity=".45" fill="none"/>`;
 for(let i=1;i<GY;i++)s+=`<polyline points="${pts([P(0,i),P(GX,i)])}" stroke="#d9b083" stroke-width="1" opacity=".45" fill="none"/>`;
 [[3,3],[7,3],[3,8],[7,8],[13,3],[13,8]].forEach(([x,y])=>{const [a,b]=P(x,y);s+=`<ellipse cx="${a}" cy="${b}" rx="170" ry="85" fill="url(#lamp)"/>`});
 return wrap(s);}
// rasterise an SVG string to a canvas; crop to its drawn pixels when asked
export async function raster(svg,crop){const im=new Image();im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);await im.decode();
 const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);
 if(!crop)return {c,x0:0,y0:0};
 const d=x.getImageData(0,0,c.width,c.height).data;let x0=c.width,y0=c.height,x1=0,y1=0;
 for(let y=0;y<c.height;y++)for(let i=0;i<c.width;i++)if(d[(y*c.width+i)*4+3]>4){if(i<x0)x0=i;if(i>x1)x1=i;if(y<y0)y0=y;if(y>y1)y1=y}
 const o=document.createElement('canvas');o.width=x1-x0+1;o.height=y1-y0+1;o.getContext('2d').drawImage(c,-x0,-y0);return {c:o,x0,y0};}
export function glowCanvas(){const c=document.createElement('canvas');c.width=c.height=64;const x=c.getContext('2d');const g=x.createRadialGradient(32,32,0,32,32,32);g.addColorStop(0,'rgba(255,255,255,1)');g.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=g;x.fillRect(0,0,64,64);return c;}
// ---- EVE-style role robots (own design): smooth white egg body, floating head, dark visor, LED eyes; drawn at scale s for smooth sprites ----
export const RW=120, RH=170, RFX=60, RFY=160;
export function robotSVG(role,{eye='#5ab8ff',blink=0,s=3}={}){const c=RC[role],a=RFX;
 const icon={PO:`<rect x="-5" y="-7" width="10" height="13" rx="1.5" fill="none" stroke="${c}" stroke-width="1.6"/><path d="M-3,-3 h6 M-3,0 h6 M-3,3 h4" stroke="${c}" stroke-width="1.2"/>`,
  Leader:`<path d="M-6,2 q6,-12 12,0" stroke="${c}" stroke-width="2" fill="none"/><circle cx="-6" cy="3" r="2.2" fill="${c}"/><circle cx="6" cy="3" r="2.2" fill="${c}"/>`,
  Dev:`<path d="M-3,-4 l-4,4 l4,4 M3,-4 l4,4 l-4,4" stroke="${c}" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`,
  DBA:`<ellipse cx="0" cy="-4" rx="5.5" ry="2.2" fill="none" stroke="${c}" stroke-width="1.4"/><path d="M-5.5,-4 v8 a5.5,2.2 0 0 0 11,0 v-8" fill="none" stroke="${c}" stroke-width="1.4"/>`,
  QA:`<circle cx="-1.5" cy="-1.5" r="4.5" fill="none" stroke="${c}" stroke-width="1.8"/><path d="M2,2 l4.5,4.5" stroke="${c}" stroke-width="2.4" stroke-linecap="round"/>`}[role];
 const eyes=blink?`<path d="M${a-9},55 h6 M${a+3},55 h6" stroke="${eye}" stroke-width="2" stroke-linecap="round"/>`:
  `<ellipse cx="${a-6}" cy="55" rx="4.6" ry="3" fill="${eye}" transform="rotate(-12 ${a-6} 55)"/><ellipse cx="${a+6}" cy="55" rx="4.6" ry="3" fill="${eye}" transform="rotate(12 ${a+6} 55)"/>`;
 return `<svg xmlns="http://www.w3.org/2000/svg" width="${RW*s}" height="${RH*s}" viewBox="0 0 ${RW} ${RH}"><defs>
<radialGradient id="w" cx=".32" cy=".28" r=".85"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#f1f3f7"/><stop offset=".85" stop-color="#d6dbe3"/><stop offset="1" stop-color="#bfc6d1"/></radialGradient>
<radialGradient id="h" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffffff"/><stop offset=".7" stop-color="#eceff4"/><stop offset="1" stop-color="#c8ced8"/></radialGradient>
<linearGradient id="v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#232838"/><stop offset="1" stop-color="#06080d"/></linearGradient>
<linearGradient id="ar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#cdd3dc"/></linearGradient></defs>
<path d="M${a},74 C${a+24},74 ${a+25},92 ${a+22},108 C${a+18},128 ${a+8},142 ${a},150 C${a-8},142 ${a-18},128 ${a-22},108 C${a-25},92 ${a-24},74 ${a},74Z" fill="url(#w)"/>
<path d="M${a-17},84 Q${a},90 ${a+17},84" stroke="${c}" stroke-width="2.6" fill="none" stroke-linecap="round" opacity=".9"/>
<g transform="translate(${a},103)">${icon}</g>
<path d="M${a-29},84 C${a-35},96 ${a-35},114 ${a-30},126 C${a-26},120 ${a-24},104 ${a-26},88Z" fill="url(#ar)"/>
<path d="M${a+29},84 C${a+35},96 ${a+35},114 ${a+30},126 C${a+26},120 ${a+24},104 ${a+26},88Z" fill="url(#ar)"/>
<ellipse cx="${a}" cy="52" rx="23" ry="18" fill="url(#h)"/>
<ellipse cx="${a}" cy="54.5" rx="17" ry="10.5" fill="url(#v)"/>${eyes}
<ellipse cx="${a-8}" cy="42" rx="7" ry="3" fill="#fff" opacity=".9"/><ellipse cx="${a-10}" cy="90" rx="3.5" ry="8" fill="#fff" opacity=".75"/></svg>`;}
// ================= v3: charging station, paths, robot kinds (own designs in the film's spirit) =================
const GR=`<radialGradient id="w" cx=".32" cy=".28" r=".85"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#f1f3f7"/><stop offset=".85" stop-color="#d6dbe3"/><stop offset="1" stop-color="#bfc6d1"/></radialGradient>
<linearGradient id="v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#232838"/><stop offset="1" stop-color="#06080d"/></linearGradient>
<linearGradient id="m" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4e3c8"/><stop offset="1" stop-color="#cdb08a"/></linearGradient>`;
const eyesAt=(pts2,eye,blink,rx=4.6,ry=3)=>pts2.map(([x,y])=>blink?`<path d="M${x-rx},${y} h${2*rx}" stroke="${eye}" stroke-width="2" stroke-linecap="round"/>`:`<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${eye}"/>`).join('');
const svgBox=(inner,sc)=>`<svg xmlns="http://www.w3.org/2000/svg" width="${RW*sc}" height="${RH*sc}" viewBox="0 0 ${RW} ${RH}"><defs>${GR}</defs>${inner}</svg>`;
// eye anchor (local) per kind, for the glow sprite
export const EYE={floater:[60,55],tread:[60,74],cube:[60,72],scrub:[60,104],planner:[60,56]};
export function kindSVG(kind,role,{eye,blink=0,f=0,s=3}={}){const c=RC[role];let g='';
 if(kind==='floater')return robotSVG(role,{eye,blink,s});
 if(kind==='tread'){ // boxy worker on treads, wide visor
  g+=`<rect x="28" y="134" width="64" height="24" rx="12" fill="#4a4f5c"/>`+[0,1,2,3].map(i=>`<circle cx="${38+i*14+(f?4:0)}" cy="146" r="6.5" fill="#2c3038" stroke="#6b7180" stroke-width="2"/>`).join('');
  g+=`<rect x="34" y="94" width="52" height="42" rx="10" fill="url(#m)"/><rect x="40" y="102" width="40" height="8" rx="4" fill="${c}"/><rect x="44" y="116" width="32" height="14" rx="4" fill="#fff" opacity=".55"/>`;
  g+=`<path d="M34,${f?104:112} q-14,${f?-6:4} -16,${f?-16:6}" stroke="#8d96a6" stroke-width="6" stroke-linecap="round" fill="none"/><path d="M86,${f?112:104} q14,${f?4:-6} 16,${f?6:-16}" stroke="#8d96a6" stroke-width="6" stroke-linecap="round" fill="none"/>`;
  g+=`<rect x="56" y="84" width="8" height="12" fill="#8d96a6"/><rect x="34" y="60" width="52" height="28" rx="12" fill="url(#w)"/><rect x="39" y="66" width="42" height="16" rx="8" fill="url(#v)"/>${eyesAt([[51,74],[69,74]],eye,blink,5,3.6)}`;}
 if(kind==='cube'){ // data keeper: cube body, window of stacked data cubes, sensor dome
  g+=`<ellipse cx="44" cy="152" rx="8" ry="5" fill="#2c3038"/><ellipse cx="76" cy="152" rx="8" ry="5" fill="#2c3038"/>`;
  g+=`<rect x="32" y="86" width="56" height="64" rx="9" fill="url(#w)"/><rect x="40" y="96" width="40" height="44" rx="5" fill="#26303f"/>`+[0,1,2].map(i=>`<rect x="${46+((i+f)%2)*10}" y="${126-i*13}" width="18" height="11" rx="2" fill="${['#ffd75a','#5ad1ff',c][i]}"/>`).join('');
  g+=`<path d="M38,86 q22,-30 44,0z" fill="url(#w)"/><rect x="44" y="66" width="32" height="14" rx="7" fill="url(#v)"/>${eyesAt([[60,73]],eye,blink,8,3.6)}<rect x="30" y="86" width="60" height="5" rx="2" fill="${c}"/>`;}
 if(kind==='scrub'){ // small inspector dome with lens eye on a stalk and a front roller
  g+=`<ellipse cx="60" cy="152" rx="30" ry="7" fill="#3a3f4a"/><path d="M30,150 q0,-34 30,-34 q30,0 30,34z" fill="url(#w)"/><path d="M32,140 h56" stroke="${c}" stroke-width="4"/>`;
  g+=`<rect x="40" y="146" width="40" height="9" rx="4.5" fill="#6b7180"/>`+[0,1,2,3,4].map(i=>`<path d="M${44+i*8+(f?4:0)},146 v9" stroke="#b9c0cc" stroke-width="2"/>`).join('');
  g+=`<path d="M60,118 L${f?64:58},100" stroke="#8d96a6" stroke-width="5" stroke-linecap="round"/><circle cx="${f?64:58}" cy="100" r="14" fill="url(#w)"/><circle cx="${f?64:58}" cy="100" r="9.5" fill="url(#v)"/>${blink?`<path d="M${(f?64:58)-6},100 h12" stroke="${eye}" stroke-width="2.4" stroke-linecap="round"/>`:`<circle cx="${f?64:58}" cy="100" r="5" fill="${eye}"/>`}`;}
 if(kind==='planner'){ // tall planner on one wheel, tablet head showing a plan chart
  g+=`<circle cx="60" cy="150" r="9" fill="#2c3038" stroke="#6b7180" stroke-width="3"/><path d="M50,142 q-4,-40 10,-62 q14,22 10,62z" fill="url(#w)"/><path d="M52,112 h16" stroke="${c}" stroke-width="4" stroke-linecap="round"/>`;
  g+=`<rect x="58" y="74" width="4" height="10" fill="#8d96a6"/><rect x="34" y="34" width="52" height="40" rx="9" fill="url(#w)"/><rect x="39" y="39" width="42" height="30" rx="6" fill="url(#v)"/>${eyesAt([[52,50],[68,50]],eye,blink,4.2,2.8)}`;
  g+=`<path d="M43,64 l7,${f?-6:-3} l7,${f?3:-5} l7,-4 l9,${f?-3:2}" stroke="#5ad1ff" stroke-width="1.8" fill="none"/><path d="M60,34 v-10" stroke="#8d96a6" stroke-width="2"/><circle cx="60" cy="22" r="3.5" fill="${c}"/>`;
  g+=`<path d="M50,96 q-14,4 -18,${f?-10:8}" stroke="#8d96a6" stroke-width="5" stroke-linecap="round" fill="none"/>`;}
 return svgBox(g,s);}
export function droneSVG(s=3){return `<svg xmlns="http://www.w3.org/2000/svg" width="${50*s}" height="${44*s}" viewBox="0 0 50 44"><defs>${GR}</defs><ellipse cx="25" cy="20" rx="15" ry="13" fill="url(#w)"/><rect x="15" y="15" width="20" height="9" rx="4.5" fill="url(#v)"/><circle cx="25" cy="19.5" r="2.8" fill="#5ad1ff"/><path d="M10,18 q-7,-2 -9,2 M40,18 q7,-2 9,2" stroke="#b9c0cc" stroke-width="3" stroke-linecap="round" fill="none"/><path d="M20,32 v6 M30,32 v6" stroke="#8d96a6" stroke-width="2"/></svg>`;}
export function cubeSVG(c,s=3){return `<svg xmlns="http://www.w3.org/2000/svg" width="${16*s}" height="${16*s}" viewBox="0 0 16 16"><path d="M8,1 l6,3.5 v7 L8,15 l-6,-3.5 v-7z" fill="${c}"/><path d="M8,1 l6,3.5 L8,8 2,4.5z" fill="#fff" opacity=".45"/></svg>`;}
export function batterySVG(s=3){return `<svg xmlns="http://www.w3.org/2000/svg" width="${30*s}" height="${16*s}" viewBox="0 0 30 16"><rect x="1" y="1" width="25" height="14" rx="3" fill="#fff" stroke="#2b1d14" stroke-width="2"/><rect x="26" y="5" width="3" height="6" rx="1" fill="#2b1d14"/></svg>`;}
// ---- v5: route network approved 2026-12-16 (dock line, main line, square branches) + two desk rows, shared desks ----
export const N5={MY:4.6,CX:12.0,PX:13.9,DXS:[1.0,3.2,5.4,7.6,9.8],DY:{PO:1.6,Leader:3.4,Dev:5.2,DBA:7.0,QA:8.8},BACK:2.9,FRONT:6.3};
export const desks5=[...N5.DXS.map(x=>({x,row:'b',spot:[x,N5.BACK]})),...N5.DXS.map(x=>({x,row:'f',spot:[x,N5.FRONT]}))];
// elementary pieces of the network, each [a,b] in floor tiles
export function pieces5(){const {MY,CX,PX,DXS,DY}=N5,out=[];const xs=[...DXS,CX];for(let i=0;i<xs.length-1;i++)out.push([[xs[i],MY],[xs[i+1],MY]]);
 const ys=[...Object.values(DY),MY].sort((a,b)=>a-b);for(let i=0;i<ys.length-1;i++)out.push([[CX,ys[i]],[CX,ys[i+1]]]);
 for(const d of desks5)out.push([[d.x,MY],d.spot]);for(const y of Object.values(DY))out.push([[CX,y],[PX,y]]);return out;}
export function floorSVG5(){s='';
 poly([P(10.6,0.6),P(15.6,0.6),P(15.6,10.6),P(10.6,10.6)],'#dfe8f5','opacity=".55"');
 for(const [role,y] of Object.entries(N5.DY)){const c=RC[role];const [a,b]=P(N5.PX,y);
  s+=`<ellipse cx="${a}" cy="${b}" rx="44" ry="22" fill="#2b3442"/><ellipse cx="${a}" cy="${b-2}" rx="38" ry="18" fill="#3c4a5e"/><ellipse cx="${a}" cy="${b-2}" rx="30" ry="14" fill="none" stroke="${c}" stroke-width="4"/>`;
  s+=`<path d="M${a+3},${b-11} l-9,12 h7 l-4,9 l10,-13 h-7z" fill="#ffd75a"/>`;}
 return wrap(s);}
export function furniture5(){const out=[];const add=(d,fn)=>{s='';fn();out.push({d,svg:wrap(s)})};
 for(const d of desks5){const x=d.x-0.8;
  if(d.row==='b'){const y=N5.BACK-1.3;add(x+y+0.3,()=>{box(x,y,0.7,1.6,0.9,0.1,'#fff6e8','#d8a673','#c48f5b');box(x+0.1,y+0.1,0,0.1,0.7,0.7,'#b98555','#a87344','#a87344');box(x+1.4,y+0.1,0,0.1,0.7,0.7,'#b98555','#a87344','#a87344');poly([P(x+0.35,y+0.25,0.82),P(x+1.25,y+0.25,0.82),P(x+1.25,y+0.25,1.4),P(x+0.35,y+0.25,1.4)],'#2b2b33')})}
  else{const y=N5.FRONT+0.4;add(x+y+0.3,()=>{box(x,y,0.7,1.6,0.9,0.1,'#fff6e8','#d8a673','#c48f5b');box(x+0.1,y+0.1,0,0.1,0.7,0.7,'#b98555','#a87344','#a87344');box(x+1.4,y+0.1,0,0.1,0.7,0.7,'#b98555','#a87344','#a87344');box(x+0.35,y+0.55,0.82,0.9,0.12,0.58,'#9aa3b0','#c9d0da','#aab3c0')})}}
 add(15.8+0.6,()=>{box(15.2,0.6,0,0.8,0.8,2.4,'#e9eef5','#c3ccd8','#aeb8c6');box(15.25,0.65,2.4,0.7,0.7,0.12,'#ffd75a','#e0b43a','#c99d2a');const [a,b]=P(15.6,1.4,1.6);s+=`<circle cx="${a}" cy="${b}" r="9" fill="#5ad1ff"/>`});
 for(const [x,y] of [[0.3,10.2],[10.0,0.3],[15.2,10.2],[0.3,0.4]])add(x+y,()=>{box(x,y,0,0.6,0.6,0.5,'#c98f5c','#b07a48','#9c6a3c');const [a,b]=P(x+0.3,y+0.3,1.1);s+=`<circle cx="${a}" cy="${b}" r="24" fill="#7cbf5a"/><circle cx="${a-10}" cy="${b-10}" r="13" fill="#a6db7d"/>`});
 return out;}

export const shadowSVG=`<svg xmlns="http://www.w3.org/2000/svg" width="80" height="24"><defs><radialGradient id="s"><stop offset="0" stop-color="#5a2a08" stop-opacity=".45"/><stop offset="1" stop-color="#5a2a08" stop-opacity="0"/></radialGradient></defs><ellipse cx="40" cy="12" rx="40" ry="12" fill="url(#s)"/></svg>`;
export const bangSVG=`<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><circle cx="16" cy="16" r="14" fill="#e0442c"/><text x="16" y="23" font-family="Tahoma" font-size="20" font-weight="bold" fill="#fff" text-anchor="middle">!</text></svg>`;
