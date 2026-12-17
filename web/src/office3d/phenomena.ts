// The 31 space phenomena of the approved preview phenomena-v2.html (the owner, 2026-12-17: "find me many more phenomenon and
// show as preview so I can pick the center of each center orbit"; picked "Keep my 7 picks", "I want to see all phenomenon
// in the vast far galaxy", "Build into the Office"). Each is a fragment shader drawn into a small texture, then put on
// screen as a camera-facing picture: a system's centre, or one phenomenon in each far galaxy.
/* eslint-disable */
export const NOISE=`
float h13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+1.),f.x),f.y);}
float f2(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n2(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+1.),f.x),f.y),f.z);}
float f3(vec3 p){float s=0.,a=.5;for(int i=0;i<6;i++){s+=a*n3(p);p=p*2.02+vec3(1.3,7.1,4.7);a*=.5;}return s;}`;
export const HEAD=`precision highp float;uniform vec2 R,M;uniform float T,SKY;${NOISE}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
vec3 pt(vec2 u,float s){float r2=dot(u,u);return vec3(exp(-r2/(s*s))*2.+s*s*.6/(r2+s*s*.6));}
vec3 spikes(vec2 u,float k,float w){vec2 v=mat2(.7071,-.7071,.7071,.7071)*u;return vec3((exp(-abs(u.y)*k)*exp(-abs(u.x)*w)+exp(-abs(u.x)*k)*exp(-abs(u.y)*w))+.35*(exp(-abs(v.y)*k*1.4)*exp(-abs(v.x)*w*2.)+exp(-abs(v.x)*k*1.4)*exp(-abs(v.y)*w*2.)));}
float wor(vec3 p){vec3 i=floor(p),f=fract(p);float d=1.5;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){vec3 g=vec3(float(x),float(y),float(z));vec3 o=vec3(h13(i+g),h13(i+g+17.),h13(i+g+31.));d=min(d,length(g+o-f));}return d;}
vec3 sky(vec2 u){vec3 c=vec3(.004,.006,.016);for(int l=0;l<3;l++){float sc=l==0?9.:l==1?21.:47.;vec2 p=u*sc+float(l)*13.7;vec2 id=floor(p);float h=h12(id);vec2 f=fract(p)-.5-(vec2(h12(id+3.1),h12(id+7.7))-.5)*.7;float th=l==0?.9:l==1?.88:.82;
 if(h>th){float b=(h-th)/(1.-th);c+=exp(-dot(f,f)*(l==0?90.:l==1?170.:300.))*b*mix(vec3(.6,.72,1.),vec3(1.,.82,.62),h12(id+5.3))*(l==0?2.2:l==1?1.:.5);}}
 float nb=f2(u*1.3+4.);return c+vec3(.06,.03,.09)*nb*nb;}
vec3 sky3(vec3 d){vec3 c=vec3(.004,.006,.016);for(int l=0;l<2;l++){float sc=l==0?60.:140.;vec3 p=d*sc;vec3 id=floor(p);float h=h13(id);vec3 f=fract(p)-.5-(vec3(h13(id+3.),h13(id+7.),h13(id+11.))-.5)*.6;float th=l==0?.97:.95;
 if(h>th){float b=(h-th)/(1.-th);c+=exp(-dot(f,f)*(l==0?70.:140.))*b*mix(vec3(.6,.72,1.),vec3(1.,.8,.6),h13(id+5.))*(l==0?3.:1.2);}}
 float nb=f2(vec2(atan(d.z,d.x)*2.,d.y*4.));return c+exp(-d.y*d.y*8.)*nb*nb*vec3(.16,.08,.22);}
vec3 sphere(vec2 u,float Rr){float r2=dot(u,u)/(Rr*Rr);return r2<1.?vec3(u/Rr,sqrt(1.-r2)):vec3(0.);}
vec3 rotY(vec3 p,float a){float c=cos(a),s=sin(a);return vec3(c*p.x+s*p.z,p.y,-s*p.x+c*p.z);}
vec3 starBody(vec2 u,float Rr,vec3 tint,float sc,float t,float spin){vec3 n=sphere(u,Rr);if(n.z<=0.)return vec3(0.);vec3 p=rotY(n,t*spin+M.x);
 float w=wor(p*sc+vec3(0.,0.,t*.05));float gr=1.15-.55*smoothstep(0.,.9,w)+.25*f3(p*sc*2.5+t*.1);return tint*gr*(.35+.65*pow(n.z,.6))*1.5;}
`;
export const MAIN=`
void main(){vec2 u=(gl_FragCoord.xy-.5*R)/(.5*min(R.x,R.y));vec3 c=ph(u,T);
#ifndef OWNSKY
c+=SKY*sky(u*.9);
#endif
if(SKY<.5)c*=smoothstep(1.,.72,length(u));
c=1.-exp(-c*1.35);gl_FragColor=vec4(pow(c,vec3(.92)),1.);}`;

export type Ph = { id: string; n: string; ex: string; f: string; fit: string; k: "real" | "hypo"; g: string };
export const PH: Ph[] = [
{id:'blackhole',n:'Black hole',ex:'M87*, Sagittarius A*',f:'Gravity so strong light cannot leave; the hot disk is bent over the top and under it.',fit:'done: finished work falls in',k:'real',g:`#define OWNSKY
vec3 ph(vec2 u,float t){float el=.16+M.y,az=M.x+t*.03;vec3 ro=vec3(sin(az)*cos(el),sin(el),-cos(az)*cos(el))*26.;
vec3 f=normalize(-ro),r=normalize(cross(vec3(0.,1.,0.),f)),up=cross(f,r);vec3 rd=normalize(f+(u.x*r+u.y*up)*.36);
vec3 p=ro,v=rd;vec3 cr=cross(p,v);float h2=dot(cr,cr);vec3 col=vec3(0.);float tr=1.;
for(int i=0;i<280;i++){float rr=length(p);if(rr<1.){tr=0.;break;}float dt=clamp(.07*rr,.012,1.2);vec3 pp=p;v+=-1.5*h2*p/pow(rr,5.)*dt;p+=v*dt;
 if(pp.y*p.y<0.){vec3 q=mix(pp,p,pp.y/(pp.y-p.y));float qr=length(q.xz);
  if(qr>2.3&&qr<11.){float a=t*pow(qr,-1.5)*1.6;vec2 qq=rot(a)*q.xz;
   float n=f2(qq*1.4)*.55+f2(vec2(qr*4.,qr*.5)+qq*.35)*.45;float st=.75+.25*sin(qr*7.+n*9.+f2(qq*3.)*4.);
   float dens=smoothstep(2.3,2.9,qr)*smoothstep(11.,5.,qr)*(.25+1.1*n*st);float tp=pow(2.3/qr,.85);
   vec3 base=mix(vec3(.9,.25,.05),vec3(1.,.8,.5),smoothstep(.3,.8,tp))+vec3(.5,.5,.55)*pow(tp,3.);
   vec3 ov=normalize(vec3(-q.z,0.,q.x))*sqrt(.5/qr);float g=1.+dot(ov,-normalize(v))*1.35;
   col+=tr*base*dens*pow(max(g,.15),3.)*4.2*tp*tp;tr*=1.-clamp(dens*.8,0.,1.);}}
 if(rr>32.&&dot(p,v)>0.)break;if(tr<.01)break;}
return col+tr*sky3(normalize(v))*SKY;}`},
{id:'quasar',n:'Quasar',ex:'3C 273',f:'A feeding giant black hole brighter than its whole galaxy, with two jets.',fit:'build: the busiest place, all power out',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 v=rot(.4)*u;float ay=abs(v.y),sy=sign(v.y);
 float w=.01+ay*.05;float jet=exp(-v.x*v.x/(w*w))*exp(-ay*.9)*smoothstep(0.,.05,ay);
 float kn=.4+2.2*pow(f2(vec2(ay*7.-t*1.2,sy*3.+1.)),3.);
 vec2 dl=(v-vec2(0.,sy*.78))*vec2(1.,1.5);float lobe=exp(-dot(dl,dl)*14.)*(.5+f2(v*7.+sy*2.-t*.05));
 float host=exp(-length(u*vec2(1.,1.7))*4.)*(.6+.4*f2(u*5.));
 float disk=exp(-pow((length(v*vec2(1.,5.))-.11)*28.,2.))*(.6+.7*f2(vec2(atan(v.y*5.,v.x)*3.-t*2.,1.)));
 vec3 c=vec3(1.,.85,.65)*host*.5+vec3(.5,.72,1.)*jet*kn*1.6+vec3(.75,.45,1.)*lobe*.9+vec3(1.,.7,.45)*disk*1.5;
 return c+pt(u,.03)*vec3(.9,.95,1.)*2.+vec3(.8,.9,1.)*spikes(u,180.,3.)*.6;}`},
{id:'blazar',n:'Blazar',ex:'Markarian 421',f:'A quasar whose jet points straight at us; it flickers within hours.',fit:'verify: flashes right at you',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);float fl=.7+1.3*pow(n2(vec2(t*1.7,0.)),4.)+.4*pow(n2(vec2(t*6.,3.)),6.);
 float rays=pow(f2(vec2(a*9.,t*.3)),3.)*exp(-r*3.)*2.;
 float sh=0.;for(int k=0;k<3;k++){float rk=fract(t*.18+float(k)/3.);sh+=exp(-pow((r-rk*.9)*24.,2.))*(1.-rk)*(.5+.6*f2(vec2(a*5.,float(k)+t*.1)));}
 vec2 jd=u-vec2(.08,.05);float jx=dot(jd,normalize(vec2(1.,.6))),jy=dot(jd,normalize(vec2(-.6,1.)));
 float jet=exp(-jy*jy/.0012)*exp(-max(jx,0.)*2.)*step(0.,jx)*(.4+f2(vec2(jx*9.-t,1.)));
 float host=exp(-length(u*vec2(1.,1.4))*5.)*.3;
 return vec3(.55,.7,1.)*(pt(u,.04)*fl*1.5+rays*fl)+vec3(.7,.5,1.)*sh*fl*.8+vec3(.5,.75,1.)*jet*.8+vec3(1.,.85,.6)*host+spikes(u,140.,2.2)*vec3(.7,.8,1.)*fl*.7;}`},
{id:'pulsar',n:'Pulsar',ex:'Crab Pulsar, 30 turns a second',f:'A spinning neutron star; its beams sweep like a lighthouse.',fit:'verify: its beams sweep and check',k:'real',g:`
vec3 ph(vec2 u,float t){float an=t*2.4;vec2 AX=vec2(cos(an),sin(an)*.42)*.85;float AXZ=sin(an);float r=length(u);
 float tp=dot(u,AX),d=abs(u.x*AX.y-u.y*AX.x);float L=length(AX)+.001;float w=.006+abs(tp)*.05;
 float beam=exp(-d*d/(w*w))*exp(-abs(tp)/(.45*L+.05))*smoothstep(0.,.05,abs(tp));
 float flash=pow(abs(AXZ),12.);vec3 bc=vec3(.55,.75,1.);float neb=pow(f2(u*4.+vec2(t*.05,0.)),2.)*smoothstep(.75,.1,r)*1.1;
 float ring=exp(-pow((length(u*vec2(1.,2.6))-.18)*22.,2.))*.7;
 return bc*beam*2.2+pt(u,.025)*vec3(.8,.9,1.)*(1.+flash*6.)+vec3(.45,.3,1.)*neb+vec3(.6,.7,1.)*ring*(.5+.5*sin(t*6.))+bc*flash*exp(-r*r*6.)*1.4;}`},
{id:'magnetar',n:'Magnetar',ex:'SGR 1806-20, giant flare 2004',f:'A neutron star with the strongest magnets known; starquakes throw flares along its field loops.',fit:'held: work that waits on you',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 v=rot(.35*sin(t*.25))*u;float r=length(v)+1e-4;float s=abs(v.x)/r;float Lp=r/max(s*s,1e-3);
 float th=atan(v.x,v.y);float q=log(Lp)*3.+.25*sin(th*3.+t*1.3)*smoothstep(.1,.5,r);
 float line=pow(1.-abs(fract(q)*2.-1.),14.)*step(Lp,1.6)*smoothstep(.07,.12,r);
 float id=floor(q);float fl=pow(max(sin(t*.9+id*1.7),0.),30.);
 vec3 lc=mix(vec3(.35,.6,1.),vec3(1.,.35,.95),.5+.5*sin(id*2.1));
 vec3 c=lc*line*(.35+2.5*fl)*exp(-r*1.5);
 float burst=pow(max(sin(t*.45),0.),40.);c+=vec3(.9,.6,1.)*burst*exp(-r*r*5.)*2.;
 float rr=length(u);c+=starBody(u,.075,vec3(.75,.85,1.),14.,t,1.5)*1.6;if(rr>.075)c+=vec3(.7,.6,1.)*(.012/(rr-.07)+pow(f2(vec2(atan(u.y,u.x)*4.,rr*5.-t)),2.)*exp(-(rr-.075)*14.))+vec3(.6,.7,1.)*spikes(u,200.,4.)*.5;
 return c;}`},
{id:'whitestar',n:'Blue-white star',ex:'Sirius A',f:'A hot young star burning hydrogen fast.',fit:'build: work burns here',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);float br=.22;vec3 tint=vec3(.82,.9,1.);vec3 c=starBody(u,br,tint,9.,t,.4);
 if(r>br){c+=tint*(pow(f2(vec2(a*4.+1.3,r*5.-t*.35)),2.)*exp(-(r-br)*6.)*1.8+.03/(r-br+.02))+tint*spikes(u,150.,2.4)*.8+tint*exp(-r*r*14.)*.25;}return c;}`},
{id:'sun',n:'Yellow star',ex:'the Sun',f:'A calm middle-aged star with spots and loops of fire at its edge.',fit:'a quiet project',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);float br=.26;vec3 tint=vec3(1.,.8,.48);vec3 c=starBody(u,br,tint,12.,t,.15);
 vec3 n=sphere(u,br);if(n.z>0.){vec3 p=rotY(n,t*.15+M.x);float sp=smoothstep(.62,.7,f3(p*3.+2.))*smoothstep(.5,.2,abs(p.y));c*=1.-.8*sp;}
 if(r>br){float d=r-br;float prom=pow(1.-abs(f2(vec2(a*3.,t*.05))*2.-1.),8.)*exp(-d*25.)*smoothstep(.5,.6,f2(vec2(a*2.,4.)));
  c+=vec3(1.,.4,.25)*prom*2.+tint*(pow(f2(vec2(a*4.+1.3,r*5.-t*.35)),2.)*exp(-d*6.)*1.4+.03/(d+.02))+tint*spikes(u,150.,2.4)*.6;}return c;}`},
{id:'redsg',n:'Red supergiant',ex:'Betelgeuse',f:'A dying giant wider than the orbit of Mars, with a few huge boiling cells.',fit:'remove: old and near its end',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);float br=.6;vec3 n=sphere(u,br);vec3 c=vec3(0.);
 if(n.z>0.){vec3 p=rotY(n,t*.03+M.x);float w=wor(p*2.6+vec3(0.,t*.02,0.));float w2=wor(p*7.+3.);float g=1.25-.9*smoothstep(.1,.8,w)-.25*smoothstep(.2,.8,w2);
  float limb=pow(n.z,.9);c=mix(vec3(.45,.08,.02),vec3(1.,.62,.28),clamp(g*limb,0.,1.))*(.35+1.2*g*limb);}
 else{float d=r-br;float pl=pow(f2(vec2(a*3.,d*4.-t*.05)),2.5)*exp(-d*4.);c=vec3(.8,.25,.08)*pl*1.6+vec3(1.,.4,.15)*.04/(d+.03)*exp(-d*3.)+vec3(.35,.12,.05)*pow(f2(u*3.+t*.01),3.)*smoothstep(1.,.6,r)*.8;}
 return c;}`},
{id:'bluesg',n:'Blue supergiant',ex:'Rigel',f:'Huge, very hot, blowing a fast wind; lives only a few million years.',fit:'build: burns hottest and fastest',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);float br=.3;vec3 tint=vec3(.6,.75,1.);vec3 c=starBody(u,br,tint*1.2,11.,t,.3);
 if(r>br){float d=r-br;float wind=pow(f2(vec2(a*14.,d*2.5-t*.9)),3.)*exp(-d*2.2)*2.2;c+=tint*(wind+.05/(d+.02))+tint*spikes(u,120.,1.8)*1.1;}return c;}`},
{id:'wr',n:'Wolf-Rayet pinwheel',ex:'WR 104',f:'Two stars in orbit wind their dusty wind into one turning spiral.',fit:'optimize: two pull one shape into tune',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 v=u*vec2(1.,1.12);float r=length(v),a=atan(v.y,v.x);float s=a/6.2832-r/.24+t*.12;float arm=pow(.5+.5*cos(6.2832*s),5.);
 float tx=.4+.9*f2(vec2(a*3.,r*8.-t*.3));float fall=smoothstep(.02,.1,r)*exp(-r*2.6);
 vec3 c=mix(vec3(1.,.82,.45),vec3(.9,.25,.06),smoothstep(0.,.7,r))*arm*tx*fall*2.6;
 float o=t*3.;vec2 b1=vec2(cos(o),sin(o))*.018,b2=-b1*1.4;return c+pt(u-b1,.018)*vec3(.7,.8,1.)*1.4+pt(u-b2,.014)*vec3(.95,.9,1.)+spikes(u,190.,4.)*vec3(.8,.85,1.)*.5;}`},
{id:'etacar',n:'Eta Carinae lobes',ex:'Eta Carinae, eruption in the 1840s',f:'A giant star that blew out two huge lobes of gas and dust.',fit:'remove: a big tear-down',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 v=rot(.55)*u;vec3 c=vec3(0.);
 for(int k=0;k<2;k++){float sg=k==0?1.:-1.;vec2 d=(v-vec2(0.,sg*.33))/vec2(.25,.34);float e=length(d);
  float sh=smoothstep(1.02,.9,e)*(.25+.75*e*e*e);float tx=f2(v*9.+sg*4.)*.7+f2(v*22.)*.4;float dk=smoothstep(.55,.75,f2(v*6.+sg))*.6;
  c+=mix(vec3(.55,.22,.1),vec3(1.,.72,.45),tx)*sh*tx*(1.-dk)*1.5*(.6-.4*sg*d.x);}
 c+=vec3(1.,.6,.4)*exp(-v.y*v.y/.0015)*smoothstep(.75,.05,abs(v.x))*(.3+f2(vec2(v.x*10.,1.+t*.02)));
 c+=vec3(.8,.15,.12)*pow(f2(u*2.5+7.),3.)*smoothstep(1.,.3,length(u))*1.2;
 return c+pt(u,.03)*vec3(1.,.95,.85)*2.4+spikes(u,140.,2.)*vec3(1.,.9,.8)*.9;}`},
{id:'ringwd',n:'White dwarf in a ring nebula',ex:'Ring Nebula M57',f:'What a sun-like star leaves: a cooling ember inside its thrown-off shell.',fit:'closed: parked work cools',k:'real',g:`
vec3 ph(vec2 u,float t){float e=length(u*vec2(1.,1.35));float an=atan(u.y*1.35,u.x);float tx=f2(vec2(an*6.+2.1,e*10.+t*.02));
 float ring=exp(-pow((e-.45)*6.,2.))*(.55+.7*tx);vec3 col=mix(vec3(.3,.8,1.),vec3(1.,.35,.3),smoothstep(.35,.62,e));
 return col*ring*1.1+vec3(.3,.7,1.)*exp(-e*e*12.)*.35+vec3(1.,.4,.35)*exp(-pow((e-.75)*4.,2.))*.18*tx+pt(u,.012)*vec3(.9,.95,1.)*1.2;}`},
{id:'catseye',n:"Cat's Eye nebula",ex:'NGC 6543',f:'Nested shells thrown off in pulses by a dying sun-like star.',fit:'closed: layers of finished rounds',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);vec3 c=vec3(0.);
 for(int k=0;k<4;k++){float fk=float(k);float rk=.42+fk*.12;float wob=f2(vec2(a*2.+fk*3.,1.))*.05;c+=vec3(.9,.3,.35)*exp(-pow((r-rk-wob)*28.,2.))*(.25-.04*fk)*(.5+f2(vec2(a*6.,fk)));}
 for(int k=0;k<2;k++){float fk=float(k);vec2 v=rot(.5+fk*1.1)*u;float e=length(v/vec2(.34,.17-fk*.03));
  float tx=1.-abs(f2(v*12.+fk*5.+t*.02)*2.-1.);float sh=exp(-pow((e-1.)*7.,2.))*(.4+tx*1.4);
  c+=mix(vec3(.25,1.,.7),vec3(1.,.45,.35),smoothstep(.85,1.1,e))*sh*.9+vec3(.2,.8,.7)*smoothstep(1.,.3,e)*.18*tx;}
 return c+pt(u,.015)*vec3(.85,.95,1.)*1.4;}`},
{id:'supernova',n:'Supernova, live',ex:'SN 1987A',f:'A star explodes and for weeks outshines its whole galaxy; loops every 10 s here.',fit:'remove: the blast that clears',k:'real',g:`
vec3 ph(vec2 u,float t){float tau=mod(t,10.)/10.;float r=length(u),a=atan(u.y,u.x);
 float Rs=.06+.72*sqrt(tau);float fing=f2(vec2(a*5.,tau*1.5+2.))*.12+f2(vec2(a*14.,3.))*.05;float rr=r/(Rs*(1.+fing));
 float wsh=.06+.1*tau;float shell=exp(-pow((rr-1.)/wsh,2.))*(.4+1.2*f2(u*9./max(Rs,.1)+4.));
 float inner=smoothstep(1.,.2,rr)*(.3+.7*f2(u*6./max(Rs,.1)))*.5;
 vec3 sc=mix(vec3(.8,.9,1.),vec3(1.,.45,.2),smoothstep(.05,.6,tau));float fade=1.-.6*tau;
 vec3 c=sc*(shell*2.+inner)*fade;float fl=exp(-tau*28.);c+=vec3(1.,.95,.9)*fl*(pt(u,.12)*2.+spikes(u,60.,1.2)*2.);
 c+=pt(u,.012)*vec3(.6,.75,1.)*smoothstep(.0,.2,tau);c+=vec3(.5,.6,1.)*exp(-pow((r-Rs*1.25)*40.,2.))*.25*fade;return c;}`},
{id:'remnant',n:'Supernova remnant',ex:'Crab Nebula, from 1054',f:'The torn shell of an old blast, still glowing round its pulsar.',fit:'remove: what is torn down',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);float R0=.52+.015*sin(t*.2);float wob=f2(vec2(a*2.+3.3,1.))*.16;
 float rn=1.-abs(f2(vec2(a*5.+3.3,r*9.))*2.-1.);float fil=pow(rn,5.)*exp(-pow((r-R0-wob)*5.5,2.));
 vec3 col=mix(vec3(1.,.38,.18),vec3(.35,.95,.75),smoothstep(.3,.7,f2(vec2(a*1.5,r*3.)+3.3)));float shell=exp(-pow((r-R0-wob)*4.,2.))*.25;
 return col*(fil*2.4+shell)+vec3(.35,.55,1.)*exp(-r*r*22.)*.9*(.6+.4*f2(u*12.+t*.3))+pt(u,.012)*vec3(.8,.9,1.);}`},
{id:'kilonova',n:'Kilonova',ex:'GW170817, 2017',f:'Two neutron stars spiral in and merge; the blast makes gold and platinum.',fit:'done: two parts become one',k:'real',g:`
vec3 ph(vec2 u,float t){float tau=mod(t,9.)/9.,m=.5;vec3 c=vec3(0.);float r=length(u);
 if(tau<m){float x=tau/m;float s=.28*pow(1.-x,.25)+.005;float an=-12.*log(1.-x*.995+.001);vec2 p1=vec2(cos(an),sin(an)*.55)*s;
  c+=pt(u-p1,.018)*vec3(.7,.85,1.)*1.6+pt(u+p1,.018)*vec3(.7,.85,1.)*1.6;
  float gw=sin(r*38.-t*12.-atan(u.y,u.x)*2.)*.5+.5;c+=vec3(.3,.4,.8)*pow(gw,6.)*exp(-r*2.)*.25*x;}
 else{float y=(tau-m)/(1.-m);float Rr=.08+.55*pow(y,.6);float cl=exp(-r*r/(Rr*Rr))*(.5+.8*f2(u*6./Rr+3.));
  vec3 col=mix(vec3(.6,.7,1.),mix(vec3(1.,.6,.2),vec3(.85,.15,.08),smoothstep(.3,.9,y)),smoothstep(0.,.25,y));
  c+=col*cl*(1.6-y)*1.2+vec3(1.)*exp(-y*30.)*(pt(u,.1)*2.+spikes(u,80.,1.4)*2.);
  vec2 v=rot(.3)*u;c+=vec3(.8,.85,1.)*exp(-v.x*v.x/.0006)*exp(-abs(v.y)*2.5)*exp(-y*5.)*3.+pt(u,.015)*vec3(.7,.8,1.);}
 return c;}`},
{id:'grb',n:'Gamma-ray burst',ex:'GRB 221009A, 2022',f:'A dying giant star fires two thin jets; the brightest blasts seen.',fit:'build: a big push in a short time',k:'real',g:`
vec3 ph(vec2 u,float t){float tau=mod(t,6.)/6.;vec2 v=rot(-.5)*u;float r=length(u);
 vec3 c=vec3(.5,.6,1.)*exp(-r*r/.05)*.5*(.6+.6*f2(u*8.+t*.1));
 float L=.15+1.2*smoothstep(0.,.3,tau);float pw=exp(-tau*6.)*2.5+.15;float w=.004+abs(v.y)*.02;
 float jet=exp(-v.x*v.x/(w*w))*step(abs(v.y),L)*exp(-abs(v.y)*1.2)*(.6+.8*f2(vec2(v.y*10.-t*6.,1.)));
 c+=vec3(.85,.9,1.)*jet*pw*2.+vec3(1.,.55,.3)*exp(-pow(length(v/vec2(.12,.35))-1.,2.)*10.)*.4*smoothstep(0.,.2,tau);
 return c+pt(u,.02)*vec3(1.,.95,.9)*(1.+3.*exp(-tau*20.))+spikes(u,120.,2.)*vec3(.8,.9,1.)*exp(-tau*8.)*2.;}`},
{id:'binary',n:'Binary stars, feeding',ex:'Beta Lyrae',f:'Two stars in orbit; one pours gas onto a disk round the other.',fit:'optimize: two pull each other into tune',k:'real',g:`
vec3 ph(vec2 u,float t){float an=t*.7;vec2 p1=vec2(cos(an),sin(an)*.45)*.2,p2=-p1*1.5;vec2 d1=u-p1;
 float disk=exp(-pow((length(d1*vec2(1.,2.4))-.12)*26.,2.))*(.6+.6*f2(vec2(atan(d1.y,d1.x)*3.-t*2.,1.)));
 float st=0.;for(int i=0;i<18;i++){float k=float(i)/17.;vec2 pp=mix(p2,p1,k)+vec2(-p1.y,p1.x)*sin(k*3.14)*.9*(1.-k);st+=exp(-dot(u-pp,u-pp)/(.0009+k*.0006))*(1.-k*.4);}
 return pt(u-p1,.05)*vec3(.6,.75,1.)*1.2+pt(u-p2,.07)*vec3(1.,.62,.3)*1.1+vec3(1.,.55,.35)*st*.45+vec3(1.,.8,.6)*disk*1.4+vec3(.7,.75,1.)*spikes(u-p1,220.,5.)*.4;}`},
{id:'contact',n:'Contact binary',ex:'W Ursae Majoris',f:'Two stars so close they touch and share one skin.',fit:'optimize: two tied tight',k:'real',g:`
float smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}
vec3 ph(vec2 u,float t){float an=t*.8;vec2 p1=vec2(cos(an),sin(an)*.25)*.17,p2=-p1*1.25;
 float d1=length(u-p1)-.17,d2=length(u-p2)-.13;float d=smin(d1,d2,.08);vec3 c=vec3(0.);
 if(d<0.){float w=clamp(-d/.15,0.,1.);vec3 col=mix(vec3(1.,.9,.7),vec3(1.,.65,.35),smoothstep(-.05,.05,d1-d2));c=col*(.4+.9*pow(w,.5))*(.8+.4*f2(u*30.+t*.3))*1.4;}
 else c=vec3(1.,.8,.55)*(.05/(d+.03))*exp(-d*3.)+vec3(1.,.75,.5)*pow(f2(vec2(atan(u.y,u.x)*4.,length(u)*4.-t*.3)),2.)*exp(-d*7.)+spikes(u,170.,2.8)*vec3(1.,.9,.75)*.5;
 return c;}`},
{id:'nova',n:'Nova',ex:'RS Ophiuchi',f:'A white dwarf steals gas from a red giant until its skin blows off; again and again.',fit:'verify: a check that flashes each round',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 g=vec2(-.42,-.05);float gr=.3;vec2 w=vec2(.38,.08);vec3 c=vec3(0.);
 vec3 n=sphere(u-g,gr);if(n.z>0.){vec3 p=rotY(n,t*.05);float gg=1.2-.7*smoothstep(.1,.8,wor(p*4.));c=mix(vec3(.5,.08,.02),vec3(1.,.5,.2),gg*n.z)*(.4+gg*n.z);}
 else c+=vec3(1.,.35,.15)*.04/(length(u-g)-gr+.03);
 vec2 dd=u-w;c+=vec3(1.,.75,.5)*exp(-pow((length(dd*vec2(1.,3.))-.08)*30.,2.))*(.6+.7*f2(vec2(atan(dd.y*3.,dd.x)*3.-t*3.,1.)))*1.4;
 float st=0.;for(int i=0;i<20;i++){float k=float(i)/19.;vec2 pp=mix(g+vec2(gr,0.),w+vec2(0.,.06),k)+vec2(0.,1.)*sin(k*3.14)*.08;st+=exp(-dot(u-pp,u-pp)/(.0006+k*.0004));}c+=vec3(1.,.5,.3)*st*.25;
 float tau=mod(t,7.)/7.;float rs=.04+.55*sqrt(tau);c+=vec3(.7,.85,1.)*exp(-pow((length(u-w)-rs)*20.,2.))*(1.-tau)*(.5+f2((u-w)*10.))*1.3;
 return c+pt(u-w,.012)*vec3(.85,.9,1.)*(1.+6.*exp(-tau*25.))+spikes(u-w,150.,2.5)*vec3(.8,.9,1.)*exp(-tau*12.)*1.5;}`},
{id:'nursery',n:'Star nursery nebula',ex:'Orion Nebula M42',f:'A glowing cloud where new stars are born.',fit:'explore: new ideas are born',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u);vec2 w=u*1.6+vec2(f2(u*2.3+t*.008+1.7),f2(u*2.3+6.7))*1.3;float f=f2(w),g=f2(w*1.9+3.);
 float dens=pow(f,1.6)*smoothstep(1.,.15,r)*2.6;vec3 col=mix(vec3(1.,.28,.5),vec3(.2,.85,.85),smoothstep(.35,.7,g));col=mix(col,vec3(1.,.7,.35),smoothstep(.7,.9,f)*.6);
 float dust=smoothstep(.5,.72,f2(u*4.+10.7))*smoothstep(1.,.3,r);vec3 c=col*dens*(1.-dust*.85);
 for(int i=0;i<7;i++){vec2 sp=vec2(h12(vec2(float(i),1.7))-.5,h12(vec2(1.7,float(i)+4.))-.5)*1.1;c+=pt(u-sp,.008)*vec3(.8,.9,1.)*.7;}
 return c+pt(u,.02)*vec3(.75,.88,1.)*1.3+vec3(.8,.9,1.)*spikes(u,260.,5.)*.5;}`},
{id:'pillars',n:'Pillars of creation',ex:'Eagle Nebula M16',f:'Towers of dust lit at the tips; stars form inside them.',fit:'explore: ideas still taking shape',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 w=u+vec2(f2(u*2.+t*.01),f2(u*2.+5.))*.3;float bg=f2(w*1.7);float bg2=f2(w*4.+2.);
 vec3 c=mix(vec3(.02,.16,.2),vec3(.75,.5,.22),smoothstep(.4,.8,bg))*(.15+1.3*bg*bg)+vec3(.15,.5,.55)*pow(bg2,3.)*.6;
 float m=0.,lit=0.;for(int k=0;k<3;k++){float fk=float(k);float xc=-.5+fk*.47+.07*sin(u.y*2.6+fk*2.)+.06*f2(vec2(u.y*3.,fk));float top=k==0?.45:k==1?.6:.2;
  float wd=(.16-.03*fk)*(1.-.45*smoothstep(-1.1,top,u.y))+.02*f2(vec2(u.y*8.,fk+3.));float e=(abs(u.x-xc)-wd)+.07*f2(u*6.+fk)+.03*f2(u*18.)-.05;
  float tp=u.y-top-.08*f2(vec2(u.x*8.,fk))+.03*abs(u.x-xc)*8.;float d=max(e,tp);float mk=smoothstep(.015,-.03,d);m=max(m,mk);
  lit+=exp(-pow(d/.02,2.))*(.4+1.4*smoothstep(top-.6,top,u.y))+mk*smoothstep(top-.25,top,u.y)*.25;}
 vec3 dust=mix(vec3(.05,.03,.02),vec3(.32,.2,.11),f2(u*9.))*(1.+.6*f2(u*25.));c=mix(c,dust,m*.95)+vec3(1.,.72,.42)*lit*1.1;
 for(int i=0;i<9;i++){float fi=float(i);vec2 sp=(vec2(h12(vec2(fi,4.4)),h12(vec2(8.8,fi)))-.5)*1.8;c+=pt(u-sp,.006)*vec3(1.,.9,.8)*.8;}
 return c+pt(u-vec2(-.49,.42),.009)*vec3(1.,.9,.8)+pt(u-vec2(-.03,.57),.008)*vec3(1.,.85,.7);}`},
{id:'hh',n:'Herbig-Haro jet',ex:'HH 47',f:'A newborn star inside its dusty disk shoots two jets that hit gas in bow shocks.',fit:'explore: a new start pushing out',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 v=rot(.25)*u;float ay=abs(v.y),sy=sign(v.y);vec3 c=vec3(0.);
 float w=.012+ay*.03;float jet=exp(-v.x*v.x/(w*w))*smoothstep(.05,.1,ay)*step(ay,.72);float kn=pow(f2(vec2(ay*9.-t*.8,sy*5.)),4.)*4.+.2;c+=vec3(1.,.3,.45)*jet*kn*.9;
 float bd=(ay-.72-.03*sin(t*.5))+v.x*v.x*4.;c+=mix(vec3(.3,.9,1.),vec3(1.,.4,.5),f2(v*5.))*exp(-bd*bd/.0012)*smoothstep(.35,0.,abs(v.x))*(.5+f2(v*14.+sy))*1.4;
 float dk=exp(-v.y*v.y/.004)*smoothstep(.4,0.,abs(v.x));c+=vec3(1.,.7,.45)*exp(-length(v*vec2(1.,2.5))*5.)*.6*(1.-dk)+vec3(1.,.8,.6)*exp(-pow(ay-.03,2.)/.002)*smoothstep(.3,0.,abs(v.x))*.3;
 return c*(1.-dk*.9)+pt(u,.01)*vec3(1.,.8,.6)*.4;}`},
{id:'hltau',n:'Planet-forming disk',ex:'HL Tauri',f:'A young star in a dust disk; the dark gaps are where planets sweep their paths.',fit:'explore: plans forming round an idea',k:'real',g:`
vec3 ph(vec2 u,float t){vec2 v=rot(.5)*u;v.y/=.62;float r=length(v);float a=atan(v.y,v.x);
 float g=1.;for(int k=0;k<6;k++){float rk=.12+float(k)*.12+.01*float(k*k);g-=.75*exp(-pow((r-rk)/.014,2.));}
 float ds=exp(-r/.32)*smoothstep(.95,.7,r)*g*(.85+.3*f2(vec2(a*4.+t*.05,r*20.)));
 return mix(vec3(1.,.8,.4),vec3(.9,.35,.12),smoothstep(0.,.8,r))*ds*2.2+pt(u,.02)*vec3(1.,.9,.8)*1.5;}`},
{id:'globular',n:'Globular cluster',ex:'Omega Centauri, about 10 million stars',f:'An old, tight ball of stars that all formed together.',fit:'done: a crowd of finished work',k:'real',g:`
vec3 ph(vec2 u,float t){float r=length(u);vec3 c=vec3(1.,.85,.6)*exp(-r/.09)*.9+vec3(1.,.8,.6)*exp(-r/.3)*.25;
 for(int l=0;l<3;l++){float sc=l==0?22.:l==1?48.:95.;vec2 o=vec2(float(l)*9.1);vec2 p=u*sc+o;vec2 id=floor(p);float h=h12(id);vec2 f=fract(p)-.5-(vec2(h12(id+3.1),h12(id+7.7))-.5)*.7;
  float rc=length((id+.5-o)/sc);float pr=1./(1.+pow(rc/.18,2.))*(l==0?.5:l==1?.8:1.);
  if(h<pr){float b=h12(id+11.);vec3 col=b>.85?vec3(.6,.75,1.):mix(vec3(1.,.7,.4),vec3(1.,.95,.85),b);c+=col*exp(-dot(f,f)*(l==0?40.:l==1?70.:120.))*(l==0?2.:l==1?1.2:.7)*(.4+b)*(.85+.15*sin(t*2.+b*30.));}}
 return c;}`},
{id:'pleiades',n:'Open cluster in blue haze',ex:'Pleiades M45',f:'Young sister stars lighting the dust they pass through.',fit:'build: a team of young agents',k:'real',g:`
vec3 ph(vec2 u,float t){vec3 c=vec3(0.);vec2 sv=vec2(u.x*.6+u.y*.8,(-u.x*.8+u.y*.6)*6.);float stre=f2(sv*2.+vec2(t*.02,0.))*f2(u*3.);float neb=0.;
 for(int i=0;i<7;i++){float fi=float(i);vec2 s=(vec2(h12(vec2(fi,2.3)),h12(vec2(5.1,fi)))-.5)*1.25;float b=.5+h12(vec2(fi,9.));neb+=exp(-length(u-s)/.22)*b;
  c+=pt(u-s,.012*b)*vec3(.75,.85,1.)*1.4*b+spikes(u-s,170.,3.)*vec3(.7,.82,1.)*.45*b;}
 return c+vec3(.3,.5,1.)*neb*pow(stre,1.5)*2.2;}`},
{id:'lens',n:'Einstein ring',ex:'the Cosmic Horseshoe',f:'A near galaxy bends the light of a far one into a ring.',fit:'verify: a lens that shows what hides behind',k:'real',g:`#define OWNSKY
vec3 ph(vec2 u,float t){float tE=.42;vec2 b=u-tE*tE*u/max(dot(u,u),1e-4);vec2 d=b-vec2(.035,.02)-.02*vec2(cos(t*.2),sin(t*.2));float rs=length(d),as=atan(d.y,d.x);
 float src=exp(-rs/.035)*1.2+exp(-rs/.09)*pow(.5+.5*cos(2.*(as-log(rs+.001)*2.5)),3.)*.9;vec3 c=vec3(.45,.6,1.)*src*1.6;
 float r=length(u);c+=vec3(1.,.82,.55)*(exp(-length(u*vec2(1.,1.3))/.07)*1.2+exp(-r/.25)*.25);return c+sky(b)*SKY;}`},
{id:'brown',n:'Brown dwarf',ex:'Luhman 16B',f:'Too small to burn hydrogen; a failed star with cloud bands and storms.',fit:'closed: never caught fire',k:'real',g:`
vec3 ph(vec2 u,float t){float br=.46;vec3 n=sphere(u,br);vec3 c=vec3(0.);float r=length(u);
 if(n.z>0.){vec3 p=rotY(n,t*.25+M.x);float wv=f3(p*3.+vec3(0.,0.,t*.05));float bd=sin(p.y*16.+wv*4.);vec3 al=mix(vec3(.35,.08,.12),vec3(.8,.35,.25),bd*.5+.5);
  float storm=smoothstep(.15,.08,length(vec2(atan(p.z,p.x)-.8,(p.y+.3)*2.)));al=mix(al,vec3(1.,.55,.4),storm*.7);c=al*(.3+.8*pow(n.z,.7))*(.8+.3*f3(p*9.));}
 else c=vec3(.6,.15,.2)*.03/(r-br+.03);return c;}`},
{id:'cepheid',n:'Pulsing star (Cepheid)',ex:'Delta Cephei',f:'Swells and shrinks in a steady beat; the beat tells its true brightness.',fit:'optimize: a steady measured beat',k:'real',g:`
vec3 ph(vec2 u,float t){float q=t*1.6;float br=.3*(1.+.09*sin(q));float lum=1.+.55*sin(q+.9);vec3 tint=mix(vec3(1.,.72,.42),vec3(1.,.92,.75),.5+.5*sin(q+.9));float r=length(u),a=atan(u.y,u.x);
 vec3 c=starBody(u,br,tint,9.,t,.2)*lum;if(r>br)c+=tint*(.03/(r-br+.02)+spikes(u,150.,2.4)*.5+pow(f2(vec2(a*4.,r*5.-t*.3)),2.)*exp(-(r-br)*6.))*lum;return c;}`},
{id:'wormhole',n:'Wormhole',ex:'none seen; Einstein\'s equations allow it',f:'A tunnel to another place in space; you see the other side through it.',fit:'a link to another project',k:'hypo',g:`#define OWNSKY
vec3 ph(vec2 u,float t){u=rot(M.x)*u;float r=length(u),rt=.3;vec3 c;
 if(r<rt){float k=r/rt;vec2 w=u/max(r,1e-4)*pow(k,1.6)*1.8+vec2(t*.01,0.);float nb=f2(w*2.+3.);c=(mix(vec3(.9,.4,.2),vec3(.3,.5,1.),f2(w*1.3))*nb*nb*1.5+sky(w*1.3+7.)*1.5)*(.3+.7*k);}
 else{vec2 b=u*(1.-rt*rt/(r*r));c=sky(b)*SKY+vec3(.7,.8,1.)*exp(-pow((r-rt)*60.,2.))*.6+vec3(.5,.6,1.)*.005/(r-rt+.01);}
 return c;}`},
{id:'whitehole',n:'White hole',ex:'none seen; a black hole run backwards',f:'Nothing can go in; light and matter only pour out.',fit:'explore: ideas pour out',k:'hypo',g:`
vec3 ph(vec2 u,float t){float r=length(u),a=atan(u.y,u.x);float st=pow(f2(vec2(a*10.,r*3.-t*1.6)),2.)*exp(-r*1.8)*2.;float st2=pow(f2(vec2(a*25.+3.,r*6.-t*2.4)),4.)*exp(-r*2.5)*2.;
 float rings=0.;for(int k=0;k<4;k++){float rk=fract(t*.12+float(k)*.25);rings+=exp(-pow((r-rk*.95)*30.,2.))*(1.-rk);}
 return vec3(.85,.92,1.)*(st+st2)+vec3(.7,.75,1.)*rings*.6+vec3(1.)*(pt(u,.12)*1.2+exp(-r*4.)*.8)+spikes(u,90.,1.6)*vec3(.9,.95,1.)*.8;}`},
];
export const PHI: Record<string, Ph> = Object.fromEntries(PH.map((p) => [p.id, p]));
/** The owner's centre for each status (question 58e4b3b2, "Keep my 7 picks"). */
export const PICKS: Record<string, string> = { explore: "pillars", build: "bluesg", verify: "pulsar", remove: "supernova", optimize: "wr", done: "blackhole", closed: "ringwd" };
export const PICK_WHY: Record<string, string> = { explore: "stars are born inside the dust towers", build: "the hottest, fastest-burning star", verify: "its beams sweep and check, on a steady beat",
  remove: "the blast that clears the old star", optimize: "two stars tune one perfect spiral", done: "finished work falls in and stays", closed: "a cooling ember inside its old shell" };
const QV = "attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";
const BV = "attribute vec2 a;uniform vec2 R,P;uniform float S;varying vec2 q;void main(){q=a;gl_Position=vec4((P+a*S)/R*2.-1.,0.,1.);}";
const BF = "precision mediump float;varying vec2 q;uniform sampler2D TX;uniform float A;void main(){vec3 c=texture2D(TX,q*.5+.5).rgb*A;gl_FragColor=vec4(c,max(c.r,max(c.g,c.b)));}";
type GL = WebGLRenderingContext;
/** Phenomena on one GL context: shaders compile in the background (KHR_parallel_shader_compile), each drawn into its own texture. */
export function phenomenaGL(gl: GL) {
  const ext = gl.getExtension("KHR_parallel_shader_compile") as { COMPLETION_STATUS_KHR: number } | null;
  const quad = gl.createBuffer()!; gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const link = (vs: string, fs: string) => { const sh = (t: number, src: string) => { const o = gl.createShader(t)!; gl.shaderSource(o, src); gl.compileShader(o); return o; };
    const p = gl.createProgram()!; gl.attachShader(p, sh(gl.VERTEX_SHADER, vs)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p); return p; };
  const U = (p: WebGLProgram) => { const m: Record<string, WebGLUniformLocation | null> = {}; return (n: string) => (n in m ? m[n] : (m[n] = gl.getUniformLocation(p, n))); };
  const progs: Record<string, { p: WebGLProgram; u: (n: string) => WebGLUniformLocation | null; ok: boolean }> = {};
  const ready = (id: string) => { let o = progs[id]; if (!o) { const p = link(QV, HEAD + PHI[id].g + MAIN); o = progs[id] = { p, u: U(p), ok: false }; }
    if (!o.ok) { if (ext && !gl.getProgramParameter(o.p, ext.COMPLETION_STATUS_KHR)) return false; if (!gl.getProgramParameter(o.p, gl.LINK_STATUS)) throw new Error(id + ": " + gl.getProgramInfoLog(o.p)); o.ok = true; } return true; };
  const bp = link(BV, BF), bu = U(bp);
  const tex: Record<string, { tx: WebGLTexture; f: WebGLFramebuffer; S: number; done: boolean }> = {};
  const slot = (key: string, S: number) => { if (tex[key]) return tex[key]; const tx = gl.createTexture()!; gl.bindTexture(gl.TEXTURE_2D, tx); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, S, S, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const f = gl.createFramebuffer()!; gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tx, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null); return (tex[key] = { tx, f, S, done: false }); };
  const attr = (p: WebGLProgram) => { gl.bindBuffer(gl.ARRAY_BUFFER, quad); const l = gl.getAttribLocation(p, "a"); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0); };
  return {
    ready,
    /** draw phenomenon id into its texture (key), when its shader is ready; false when not yet */
    render(key: string, id: string, S: number, t: number) { if (!ready(id)) return false; const o = progs[id], T = slot(key, S); gl.bindFramebuffer(gl.FRAMEBUFFER, T.f); gl.viewport(0, 0, S, S); gl.disable(gl.BLEND);
      gl.useProgram(o.p); attr(o.p); gl.uniform2f(o.u("R"), S, S); gl.uniform1f(o.u("T"), t); gl.uniform1f(o.u("SKY"), 0); gl.uniform2f(o.u("M"), 0, 0); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); T.done = true; return true; },
    has: (key: string) => !!tex[key]?.done,
    /** put a drawn texture on screen at pixel x, y (from the bottom), half size s, adding its light */
    blit(key: string, W: number, H: number, x: number, y: number, s: number, a: number) { const T = tex[key]; if (!T?.done) return; gl.useProgram(bp); attr(bp); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ONE, gl.ONE);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, T.tx); gl.uniform1i(bu("TX"), 0); gl.uniform2f(bu("R"), W, H); gl.uniform2f(bu("P"), x, y); gl.uniform1f(bu("S"), s); gl.uniform1f(bu("A"), a); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); },
  };
}
