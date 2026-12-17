// The galaxy theme's shaders (the owner, 2026-12-17: "look good, now create this theme into my office to use as galaxy theme"),
// taken as they are from the approved preview cc/dashboard/frontend-design-preview/mission-control/mission-control-v6.html.
// The ray-traced black hole left the galaxy centre (the owner, 2026-12-17: "each system is separate from the blackhole, not
// blackhole at the center"); it is now the done system's centre, drawn from phenomena.ts. GALFS draws one far galaxy.
/* eslint-disable */
export const NOISE = `
float h13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+1.),f.x),f.y);}
float f2(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*n2(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+1.),f.x),f.y),f.z);}
float f3(vec3 p){float s=0.,a=.5;for(int i=0;i<6;i++){s+=a*n3(p);p=p*2.02+vec3(1.3,7.1,4.7);a*=.5;}return s;}`;
export const BGFS = `precision highp float;uniform vec2 R;uniform float T,FOV,BS,GA;uniform vec3 C,F,RT,UP;${NOISE}
vec3 sky(vec3 d){vec3 c=vec3(0);
 for(int l=0;l<2;l++){float sc=l==0?160.:380.;vec3 p=d*sc;vec3 id=floor(p);float h=h13(id);vec3 f=fract(p)-.5-(vec3(h13(id+3.),h13(id+7.),h13(id+11.))-.5)*.6;
  float th=l==0?.985:.965;if(h>th){float b=(h-th)/(1.-th);c+=exp(-dot(f,f)*(l==0?110.:220.))*b*mix(vec3(.6,.72,1.),vec3(1.,.8,.6),h13(id+5.))*(l==0?3.2:1.3);}}
 float nb=f2(vec2(atan(d.z,d.x)*2.5,d.y*5.));c+=exp(-pow(dot(d,normalize(vec3(.35,1.,.25))),2.)*10.)*(nb*nb*vec3(.22,.1,.3)+vec3(.01,.015,.04));
 return c;}
vec3 diskEm(vec3 p,float rdy){float ca=cos(GA),sa=sin(GA);vec2 x=mat2(ca,-sa,sa,ca)*p.xz;float rr=length(x);
  float an=atan(x.y,x.x);float ph=an-log(max(rr,8.)/30.)*2.6;float arm=pow(.5+.5*cos(2.*ph+f2(x*.02)*1.6),3.);
  float n=f2(x*.035),n2=f2(x*.11+7.);float fall=exp(-rr/120.)*smoothstep(300.,150.,rr);
  vec3 armc=mix(vec3(.35,.5,1.),vec3(1.,.45,.7),smoothstep(.62,.8,n2)*arm);
  float dust=smoothstep(.45,.75,f2(x*.06+vec2(ph)))*(.4+.6*arm);
  vec3 e=(armc*(arm*.9+.08)*(.5+n)+vec3(1.,.8,.55)*exp(-rr/40.)*1.4)*fall*(1.-dust*.7);
  e+=vec3(1.,.6,.8)*pow(n2,6.)*arm*fall*7.;
  return e*min(6.,.3/abs(rdy))*.75;}
vec3 galaxy(vec3 ro,vec3 rd){vec3 c=vec3(0);
 if(abs(rd.y)>1e-4){float t=-ro.y/rd.y;if(t>0.)c+=diskEm(ro+rd*t,rd.y);}
 float tb=max(dot(-ro,rd),0.);float dm=length(ro+rd*tb);c+=vec3(1.,.82,.6)*exp(-dm/30.)*.55*step(0.,tb);
 return c;}
vec3 space(vec3 ro,vec3 rd){return sky(rd)+galaxy(ro,rd);}
void main(){vec2 uv=(gl_FragCoord.xy-.5*R)/R.y*2.;vec3 rd=normalize(F+(uv.x*RT+uv.y*UP)*FOV);
 vec3 col=space(C,rd);col=1.-exp(-col*1.5);gl_FragColor=vec4(pow(col,vec3(.92)),1.);}`;
export const QVS = `attribute vec2 a;uniform vec2 R,P;uniform float S;varying vec2 q;void main(){q=a;gl_Position=vec4((P+a*S)/R*2.-1.,0.,1.);}`;
export const PHFS = `precision highp float;varying vec2 q;uniform float TY,T,SEED;uniform vec3 COL;uniform vec2 AX;uniform float AXZ,FADE;${NOISE}
vec3 pt(vec2 u,float s){float r2=dot(u,u);return vec3(exp(-r2/(s*s))*2.+s*s*.6/(r2+s*s*.6));}
vec3 spikes(vec2 u,float k,float w){vec2 v=mat2(.7071,-.7071,.7071,.7071)*u;return vec3((exp(-abs(u.y)*k)*exp(-abs(u.x)*w)+exp(-abs(u.x)*k)*exp(-abs(u.y)*w))+.35*(exp(-abs(v.y)*k*1.4)*exp(-abs(v.x)*w*2.)+exp(-abs(v.x)*k*1.4)*exp(-abs(v.y)*w*2.)));}
void main(){vec2 u=q;float r=length(u),a=atan(u.y,u.x);vec3 c=vec3(0);float al=0.;
 if(TY<.5||(TY>5.5&&TY<6.5)){float br=.17;float body=smoothstep(br,br-.01,r);
  vec3 tint=TY<.5?vec3(.82,.9,1.):vec3(1.,.8,.48);
  float gr=f2(u*38.+vec2(T*.2,-T*.15))*.6+f2(u*90.-T*.3)*.4;vec3 bc=tint*(1.25+.55*gr)*(1.-.35*smoothstep(0.,br,r));
  float cor=pow(f2(vec2(a*4.+SEED,r*5.-T*.35)),2.)*exp(-(r-br)*6.)*step(br-.01,r)*1.8;
  float halo=.022/(r+.02)*smoothstep(1.,.15,r);
  c=bc*body+tint*(cor+halo)*(1.-body)+tint*spikes(u,150.,2.4)*.8*(1.-body)+tint*exp(-r*r*14.)*.25;al=body;}
 else if(TY<1.5){float t=dot(u,AX),d=abs(u.x*AX.y-u.y*AX.x);float L=length(AX)+.001;
  float w=.006+abs(t)*.05;float beam=exp(-d*d/(w*w))*exp(-abs(t)/(.45*L+.05))*smoothstep(.0,.05,abs(t));
  float flash=pow(abs(AXZ),12.);vec3 bcol=vec3(.55,.75,1.);
  float neb=pow(f2(u*4.+vec2(T*.05,0.)),2.)*smoothstep(.75,.1,r)*1.1;
  float ring=exp(-pow((length(u*vec2(1.,2.6))-.18)*22.,2.))*.7;
  c=bcol*beam*2.2+pt(u,.025)*vec3(.8,.9,1.)*(1.+flash*6.)+vec3(.45,.3,1.)*neb+vec3(.6,.7,1.)*ring*(.5+.5*sin(T*6.))+bcol*flash*exp(-r*r*6.)*1.4;}
 else if(TY<2.5){vec2 w=u*1.6+vec2(f2(u*2.3+T*.008+SEED),f2(u*2.3+5.+SEED))*1.3;float f=f2(w),g=f2(w*1.9+3.);
  float dens=pow(f,1.6)*smoothstep(1.,.15,r)*2.6;vec3 col=mix(vec3(1.,.28,.5),vec3(.2,.85,.85),smoothstep(.35,.7,g));col=mix(col,vec3(1.,.7,.35),smoothstep(.7,.9,f)*.6);
  float dust=smoothstep(.5,.72,f2(u*4.+9.+SEED))*smoothstep(1.,.3,r);
  c=col*dens*(1.-dust*.85);al=dust*.75;
  for(int i=0;i<7;i++){vec2 sp=vec2(h12(vec2(float(i),SEED))-.5,h12(vec2(SEED,float(i)+4.))-.5)*1.1;c+=pt(u-sp,.008)*vec3(.8,.9,1.)*.7;}
  c+=pt(u,.02)*vec3(.75,.88,1.)*1.3+vec3(.8,.9,1.)*spikes(u,260.,5.)*.5;}
 else if(TY<3.5){float R0=.52+.015*sin(T*.2);float wob=f2(vec2(a*2.+SEED,1.))*.16;
  float rn=1.-abs(f2(vec2(a*5.+SEED,r*9.))*2.-1.);float fil=pow(rn,5.)*exp(-pow((r-R0-wob)*5.5,2.));
  vec3 col=mix(vec3(1.,.38,.18),vec3(.35,.95,.75),smoothstep(.3,.7,f2(vec2(a*1.5,r*3.)+SEED)));
  float shell=exp(-pow((r-R0-wob)*4.,2.))*.25;
  c=col*(fil*2.4+shell)+vec3(.35,.55,1.)*exp(-r*r*22.)*.9*(.6+.4*f2(u*12.+T*.3))+pt(u,.012)*vec3(.8,.9,1.);al=fil*.2;}
 else if(TY<4.5){float an=T*.7;vec2 p1=vec2(cos(an),sin(an)*.45)*.2,p2=-p1*1.5;
  vec2 d1=u-p1;float disk=exp(-pow((length(d1*vec2(1.,2.4))-.12)*26.,2.))*(.6+.6*f2(vec2(atan(d1.y,d1.x)*3.-T*2.,1.)));
  float st=0.;for(int i=0;i<18;i++){float k=float(i)/17.;vec2 pp=mix(p2,p1,k)+vec2(-p1.y,p1.x)*sin(k*3.14)*.9*(1.-k);st+=exp(-dot(u-pp,u-pp)/(.0009+k*.0006))*(1.-k*.4);}
  c=pt(u-p1,.05)*vec3(.6,.75,1.)*1.2+pt(u-p2,.07)*vec3(1.,.62,.3)*1.1+vec3(1.,.55,.35)*st*.45+vec3(1.,.8,.6)*disk*1.4+vec3(.7,.75,1.)*spikes(u-p1,220.,5.)*.4;
  al=smoothstep(.07,.065,length(u-p2))*.8;}
 else if(TY<5.5){float e=length(u*vec2(1.,1.35));float an2=atan(u.y*1.35,u.x);float tx=f2(vec2(an2*6.+SEED,e*10.));
  float ring=exp(-pow((e-.45)*6.,2.))*(.55+.7*tx);vec3 col=mix(vec3(.3,.8,1.),vec3(1.,.35,.3),smoothstep(.35,.62,e));
  c=col*ring*1.1+vec3(.3,.7,1.)*exp(-e*e*12.)*.35+vec3(1.,.4,.35)*exp(-pow((e-.75)*4.,2.))*.18*tx+pt(u,.012)*vec3(.9,.95,1.)*1.2;al=ring*.15;}
 c*=smoothstep(1.,.85,r);al*=smoothstep(1.,.85,r);
 gl_FragColor=vec4(c*FADE,al*FADE);}`;
export const PFS = `precision highp float;varying vec2 q;uniform vec3 L;uniform float K,SEED,T,Q,GLOW,FADE;${NOISE}
mat3 ry(float a){float c=cos(a),s=sin(a);return mat3(c,0,-s,0,1,0,s,0,c);}
mat3 rx(float a){float c=cos(a),s=sin(a);return mat3(1,0,0,0,c,s,0,-s,c);}
vec3 atmC(){return K<.5?vec3(.6,.82,1.):K<1.5?vec3(1.,.45,.18):K<2.5?vec3(.35,.68,1.):K<3.5?vec3(1.,.82,.55):K<4.5?vec3(1.,.8,.35):K<5.5?vec3(.45,.5,.58):K<6.5?vec3(1.,.75,.45):K<7.5?vec3(.5,1.,.6):K<8.5?vec3(.4,.7,1.):K<9.5?vec3(.7,1.,.2):vec3(1.,.55,.35);}
vec4 ring(vec2 u){float ta=.38;float z=-u.y*cos(ta)/sin(ta);float rr=length(vec3(u,z));
 if(rr<1.35||rr>2.15)return vec4(0.);float n=f2(vec2(rr*26.,SEED));float b=.45+.55*sin(rr*38.+n*5.);
 float a=smoothstep(1.35,1.42,rr)*smoothstep(2.15,2.05,rr)*(.35+.6*b)*(rr>1.7&&rr<1.76?.15:1.);
 float lit=.35+.65*max(dot(normalize(vec3(u,z)),L)*.5+.5,0.);vec3 c=mix(vec3(.75,.62,.45),vec3(.95,.9,.8),n)*lit;return vec4(c*a,a)*(z>0.?1.:-1.);}
void main(){vec2 u=q*Q;float r2=dot(u,u);vec4 o=vec4(0.);vec3 at=atmC();
 vec4 rg=(K>2.5&&K<3.5)?ring(u):vec4(0.);
 if(rg.a<0.&&r2>1.){o=-rg;}
 if(r2<1.){vec3 n=vec3(u,sqrt(1.-r2));vec3 pn=rx(.35)*ry(T*.05+SEED)*n;vec3 sp=pn*2.+SEED*3.7;
  float d=max(dot(n,L),0.),w=dot(n,L)*.5+.5;vec3 al,em=vec3(0.);float spec=0.;
  if(K<.5){float f=f3(sp*1.6),cr=f3(sp*5.);al=mix(vec3(.42,.5,.62),vec3(.9,.95,1.),smoothstep(.38,.68,f));al*=.75+.5*abs(cr-.5)*2.;
   al=mix(al,vec3(.2,.3,.45),smoothstep(.55,.6,f3(sp*9.))*.35);spec=smoothstep(.6,.7,f)*.4;}
  else if(K<1.5){float f=f3(sp*2.2),c=abs(f3(sp*3.2+3.)-.5);al=mix(vec3(.05,.035,.03),vec3(.26,.17,.13),f)*(.7+.6*f3(sp*7.));
   float k=smoothstep(.035,0.,c)*smoothstep(.35,.6,f3(sp*1.1+5.));em=vec3(1.,.32,.04)*k*1.7+vec3(1.,.7,.3)*pow(k,6.)*1.5;em*=.7+.3*sin(T*1.5+f*20.);}
  else if(K<2.5){float f=f3(sp*1.8);float ld=smoothstep(.5,.53,f);
   al=mix(mix(vec3(.01,.06,.2),vec3(.03,.18,.38),smoothstep(.3,.5,f)),mix(vec3(.13,.36,.12),vec3(.55,.45,.3),smoothstep(.58,.72,f)),ld);
   al=mix(al,vec3(.95),smoothstep(.85,.95,abs(pn.y)));float cl=smoothstep(.5,.78,f3(ry(T*.02)*sp*1.4+9.));al=mix(al,vec3(.96),cl);spec=(1.-ld)*(1.-cl);}
  else if(K<3.5){float w2=f3(vec3(sp.x*.6,sp.y*5.,sp.z*.6));float bd=sin(pn.y*15.+w2*6.);
   al=mix(vec3(.72,.5,.32),vec3(.96,.88,.74),bd*.5+.5);al=mix(al,vec3(.62,.28,.18),smoothstep(.62,.8,f3(sp*2.6+ry(T*.03)*vec3(1.)))*.5);}
  else if(K<4.5){vec3 cp=floor(sp*3.)+.5;float fc=h13(floor(sp*3.));float f=f3(sp*2.);
   al=mix(vec3(.45,.32,.1),vec3(1.,.84,.42),.35+.65*fc)*(.7+.5*f);em=vec3(1.,.8,.4)*pow(f3(sp*11.),7.)*3.*(.6+.4*sin(T*2.+fc*9.));spec=.8;}
  else if(K<5.5){float f=f3(sp*1.4),c1=f3(sp*4.5+2.),c2=f3(sp*9.+7.);al=vec3(.36,.35,.34)*(.65+.55*f);
   al*=1.-.45*smoothstep(.58,.62,c1)+.25*smoothstep(.52,.58,c1)*(1.-smoothstep(.58,.62,c1));al*=.85+.3*c2;}
  else if(K<6.5){float f=f3(sp*1.3),du=sin(dot(sp,vec3(9.,2.,5.))+f*12.)*.5+.5;
   al=mix(vec3(.6,.38,.18),vec3(.95,.78,.5),f)*(.8+.22*du);al=mix(al,vec3(.4,.22,.12),smoothstep(.62,.7,f3(sp*3.+4.))*.6);spec=.05;}
  else if(K<7.5){float f=f3(sp*1.7);float ld=smoothstep(.44,.48,f);
   al=mix(mix(vec3(.01,.08,.09),vec3(.02,.2,.2),f),mix(vec3(.03,.24,.06),vec3(.22,.42,.08),f3(sp*6.)),ld);
   float cl=smoothstep(.45,.8,f3(ry(T*.025)*sp*2.2+3.));al=mix(al,vec3(.92,.96,.94),cl*.85);spec=(1.-ld)*(1.-cl)*.8;}
  else if(K<8.5){float w2=f3(vec3(sp.x*.5,sp.y*6.,sp.z*.5));float bd=sin(pn.y*11.+w2*5.);
   al=mix(vec3(.1,.28,.62),vec3(.55,.82,.96),bd*.5+.5);vec2 sc=vec2(atan(pn.z,pn.x)-1.,pn.y+.3);float sd=length(sc*vec2(1.,2.2));
   al=mix(al,vec3(.04,.1,.3),smoothstep(.3,.18,sd)*.9);al=mix(al,vec3(.9,.97,1.),smoothstep(.22,.18,abs(sd-.25))*.4);spec=.15;}
  else if(K<9.5){float f=f3(sp*2.1),g=f3(sp*4.+vec3(0,T*.08,0));
   al=mix(vec3(.15,.2,.02),vec3(.62,.78,.12),f);em=vec3(.45,1.,.15)*smoothstep(.6,.72,g)*.55*(.7+.3*sin(T*2.+f*15.));spec=.3;}
  else{float f=f3(sp*1.6),cn=abs(f3(sp*3.+8.)-.5);al=mix(vec3(.3,.1,.05),vec3(.78,.4,.2),f);
   al*=.55+.45*smoothstep(.0,.06,cn);al=mix(al,vec3(.45,.43,.42),smoothstep(.55,.68,f3(sp*2.5+1.))*.7);
   al=mix(al,vec3(.95),smoothstep(.9,.97,abs(pn.y)));}
  float d2=max(dot(n,normalize(vec3(-.45,.55,.7))),0.);vec3 c=al*(d*1.1*vec3(1.,.9,.78)+d2*.55*vec3(.75,.85,1.)+.03)+em;vec3 hv=normalize(L+vec3(0,0,1));c+=spec*pow(max(dot(n,hv),0.),48.)*vec3(1.,.9,.8)*.9;
  float rim=pow(1.-n.z,2.5);c+=at*rim*(.15+w*1.1)*(.55+GLOW);
  c+=vec3(.9,.5,.25)*pow(max(dot(n,L),0.),2.)*.05;
  float a=smoothstep(1.,.97,sqrt(r2));o=vec4(c*a,a)+o*(1.-a);}
 else{float r=sqrt(r2);vec3 nn=normalize(vec3(u,0.));float w=max(dot(nn,L)*.6+.4,0.);float h=exp(-(r-1.)*12.)*(.25+.9*GLOW)*w;o+=vec4(at*h,h*.6);}
 if(rg.a>0.)o=rg+o*(1.-rg.a);
 gl_FragColor=o*FADE;}`;

/** One far galaxy as a picture on a quad: a spiral (or elliptical) seen at its tilt; ANG turns it, INC squashes it. */
export const GALFS = `precision highp float;varying vec2 q;uniform float ANG,INC,SEED,FADE,ELL;${NOISE}
void main(){float c=cos(ANG),s=sin(ANG);vec2 u=mat2(c,-s,s,c)*q;u.y/=max(INC,.12);float r=length(u),a=atan(u.y,u.x);vec3 col;
 if(ELL>.5){col=vec3(1.,.82,.62)*(exp(-r*5.)*1.2+exp(-r*12.)*1.5)*(.85+.3*f2(u*6.+SEED));}
 else{float ph=a-log(max(r,.02)/.9)*2.6+SEED;float arm=pow(.5+.5*cos(2.*ph+f2(u*3.+SEED)*1.6),3.);float n=f2(u*5.+SEED),n2=f2(u*13.+SEED*2.);
  float fall=exp(-r*3.2)*smoothstep(1.,.55,r);float dust=smoothstep(.45,.75,f2(u*8.+ph))*(.4+.6*arm);
  col=(mix(vec3(.35,.5,1.),vec3(1.,.45,.7),smoothstep(.62,.8,n2)*arm)*(arm*.9+.08)*(.5+n)+vec3(1.,.8,.55)*exp(-r*9.)*2.)*fall*(1.-dust*.6)+vec3(1.,.6,.8)*pow(n2,6.)*arm*fall*5.;}
 col*=smoothstep(1.,.8,length(q))*FADE;gl_FragColor=vec4(col,max(col.r,max(col.g,col.b)));}`;
