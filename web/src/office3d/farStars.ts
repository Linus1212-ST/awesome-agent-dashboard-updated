// Far space made of stars (the owner, 2026-12-18: "can you make like the current galaxy view with the star stream, super
// cluster and stars in the far galaxy instead of repeat spiral all over the space?"; approved 2026-12-18: "ok build and push it"). Replaces the one spiral
// picture (GALFS) stamped on every far galaxy: each far galaxy is now a cloud of real 3D star points of its own kind
// (elliptical, lenticular, irregular, spiral with 2 to 4 arms), galaxies gather in superclusters along the filaments, and
// thin star streams loop round galaxies and bridge close pairs. Points far away fade by their screen area, so a far galaxy
// keeps its surface brightness and turns into single stars as you fly in.
/* eslint-disable */
type GL = WebGLRenderingContext;
type V3 = [number, number, number];
export type FarHost = { c: V3; r: number; n: V3 };

const VS = `attribute vec3 p;attribute vec4 c;uniform vec3 C,F,RT,UP;uniform vec2 R;uniform float K0,CX,DPR,G;varying vec3 vc;
void main(){vec3 v=p-C;float z=dot(v,F);if(z<1.){gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=0.;vc=vec3(0.);return;}
 float k=K0/z;vec2 s=vec2(CX+dot(v,RT)*k,R.y*.5-dot(v,UP)*k);gl_Position=vec4(s.x/R.x*2.-1.,1.-s.y/R.y*2.,0.,1.);
 float gw=step(c.a,0.);float px=abs(c.a)*k*DPR;float sz=mix(clamp(px*1.6,1.5,3.5*DPR),clamp(px,1.5,48.*DPR),gw);gl_PointSize=sz;
 vc=c.rgb*G*mix(min(1.,px*px*2.56/(sz*sz)*3.),.05*min(1.,px*px/(sz*sz)),gw);}`;
const FS = `precision mediump float;varying vec3 vc;void main(){vec2 d=gl_PointCoord-.5;float r2=dot(d,d)*4.;
 float a=exp(-r2*5.)+.25*exp(-r2*1.2);gl_FragColor=vec4(vc*a*(1.-smoothstep(.8,1.,r2)),0.);}`;

export function farStarsGL(gl: GL, hosts: FarHost[], fil: V3[][], homeR: number) {
  let sd = 20261218; const rnd = () => { sd = (sd * 1664525 + 1013904223) >>> 0; return sd / 4294967296; };
  const gs = () => Math.sqrt(-2 * Math.log(rnd() || 1e-9)) * Math.cos(6.2832 * rnd());
  const nrm = (a: V3): V3 => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  const crs = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const P: number[] = [], Cc: number[] = [];
  const put = (x: number, y: number, z: number, r: number, g: number, b: number, s: number) => { P.push(x, y, z); Cc.push(r, g, b, s); };
  // star colours: old (warm), young (blue-white), star-forming knots (pink)
  const OLD: V3 = [1, 0.8, 0.58], MID: V3 = [1, 0.93, 0.82], YNG: V3 = [0.62, 0.76, 1], HII: V3 = [1, 0.5, 0.72];
  const tint = (c: V3, j: number): V3 => [c[0] * (1 + gs() * j), c[1] * (1 + gs() * j), c[2] * (1 + gs() * j)];
  const kinds = { E: 0, S0: 0, Irr: 0, Sp: 0 };

  /** one galaxy of stars at c, radius r, normal n; kind picked by weight, cluster cores lean to ellipticals (as in real clusters) */
  function galaxy(c: V3, r: number, n: V3, N: number, core = false) {
    const e1 = nrm(crs(Math.abs(n[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0], n)), e2 = crs(n, e1);
    const at = (a: number, b: number, h: number, col: V3, s: number) => { const q = tint(col, 0.06);
      put(c[0] + e1[0] * a + e2[0] * b + n[0] * h, c[1] + e1[1] * a + e2[1] * b + n[1] * h, c[2] + e1[2] * a + e2[2] * b + n[2] * h, q[0], q[1], q[2], s);
      if (rnd() < 0.12) put(c[0] + e1[0] * a + e2[0] * b + n[0] * h, c[1] + e1[1] * a + e2[1] * b + n[1] * h, c[2] + e1[2] * a + e2[2] * b + n[2] * h, q[0], q[1], q[2], -r * 0.09); }; // unresolved light
    const u = rnd(), k = core ? (u < 0.55 ? "E" : u < 0.8 ? "S0" : u < 0.9 ? "Irr" : "Sp") : u < 0.25 ? "E" : u < 0.37 ? "S0" : u < 0.57 ? "Irr" : "Sp";
    kinds[k as keyof typeof kinds]++; const ss = r * 0.006;
    if (k === "E") { const qa = 0.55 + 0.45 * rnd(), qb = 0.45 + 0.5 * rnd(), re = r * 0.32;
      for (let i = 0; i < N; i++) { const m = Math.pow(rnd(), 1.6) * 2.6; const d = nrm([gs(), gs(), gs()]); at(d[0] * re * m, d[1] * re * m * qa, d[2] * re * m * qb, rnd() < 0.85 ? OLD : MID, ss * (0.8 + rnd())); } }
    else if (k === "S0") { for (let i = 0; i < N; i++) { if (rnd() < 0.45) { const d = nrm([gs(), gs(), gs()]), m = Math.pow(rnd(), 1.8) * r * 0.35; at(d[0] * m, d[1] * m, d[2] * m * 0.7, OLD, ss); }
      else { const rr = -Math.log(1 - rnd() * 0.97) * r * 0.22, a = rnd() * 6.2832; at(Math.cos(a) * rr, Math.sin(a) * rr, gs() * r * 0.015, rnd() < 0.8 ? OLD : MID, ss); } } }
    else if (k === "Irr") { const K = 4 + Math.floor(rnd() * 5), cl: V3[] = [];
      for (let j = 0; j < K; j++) cl.push([gs() * r * 0.35, gs() * r * 0.3, gs() * r * 0.12]);
      for (let i = 0; i < N; i++) { const q = cl[Math.floor(rnd() * K)], w = r * (0.05 + 0.1 * rnd()); const y = rnd(); at(q[0] + gs() * w, q[1] + gs() * w, q[2] + gs() * w * 0.6, y < 0.5 ? YNG : y < 0.7 ? HII : MID, ss * (0.8 + rnd() * 1.4)); } }
    else { const arms = 2 + Math.floor(rnd() * 3), pitch = 1.6 + rnd() * 2.6, bar = rnd() < 0.35 ? r * (0.12 + 0.1 * rnd()) : 0, ph0 = rnd() * 6.2832, wind = 0.25 + 0.3 * rnd();
      for (let i = 0; i < N; i++) { const y = rnd();
        if (y < 0.2) { const d = nrm([gs(), gs(), gs()]), m = Math.pow(rnd(), 1.7) * r * 0.16; at(d[0] * m, d[1] * m, d[2] * m * 0.6, OLD, ss); continue; }
        if (bar && y < 0.28) { at((rnd() * 2 - 1) * bar, gs() * bar * 0.12, gs() * r * 0.01, OLD, ss); continue; }
        const rr = Math.max(bar, r * 0.08) + -Math.log(1 - rnd() * 0.96) * r * 0.24, onArm = rnd() < 0.7;
        const arm = Math.floor(rnd() * arms), a = ph0 + arm * 6.2832 / arms + Math.log(rr / (r * 0.1)) * pitch * 0.5 + (onArm ? gs() * wind * 0.35 : rnd() * 6.2832);
        const young = onArm && rnd() < 0.55; at(Math.cos(a) * rr, Math.sin(a) * rr, gs() * r * 0.012, young ? (rnd() < 0.15 ? HII : YNG) : rnd() < 0.5 ? MID : OLD, ss * (young ? 1.3 : 1)); } }
  }
  /** a thin stream of old stars along a curve f(t), t 0..1, width w */
  function stream(f: (t: number) => V3, N: number, w: number, s: number, sb = 0.45) {
    for (let i = 0; i < N; i++) { const t = rnd(), q = f(t), ww = w * (0.4 + 0.6 * Math.sin(Math.PI * t)); const c = tint(rnd() < 0.8 ? OLD : MID, 0.05);
      put(q[0] + gs() * ww, q[1] + gs() * ww, q[2] + gs() * ww, c[0] * sb, c[1] * sb, c[2] * sb, s); }
  }
  /** a tidal loop: a precessing ellipse round centre c, from a galaxy torn apart (like the Sagittarius stream round the Milky Way) */
  function loop(c: V3, R0: number, n: V3, N: number, w: number, s: number, sb = 0.45) {
    const e1 = nrm(crs(Math.abs(n[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0], n)), e2 = crs(n, e1), ecc = 0.2 + 0.35 * rnd(), turns = 1.2 + rnd() * 0.8, a0 = rnd() * 6.2832, prec = 0.3 + 0.4 * rnd();
    stream((t) => { const a = a0 + t * turns * 6.2832, rr = R0 * (1 - ecc * Math.cos(a - a0 - t * prec)), h = Math.sin(a * 0.5) * R0 * 0.08;
      return [c[0] + (e1[0] * Math.cos(a) + e2[0] * Math.sin(a)) * rr + n[0] * h, c[1] + (e1[1] * Math.cos(a) + e2[1] * Math.sin(a)) * rr + n[1] * h, c[2] + (e1[2] * Math.cos(a) + e2[2] * Math.sin(a)) * rr + n[2] * h]; }, N, w, s, sb);
  }
  const bz = (Q: V3[], t: number): V3 => { const m = 1 - t; return [0, 1, 2].map((i) => m * m * m * Q[0][i] + 3 * m * m * t * Q[1][i] + 3 * m * t * t * Q[2][i] + t * t * t * Q[3][i]) as V3; };

  // 1) the far galaxies that hold the 31 phenomena and the plain ones: same places and sizes as today, now made of stars
  for (const h of hosts) galaxy(h.c, h.r, h.n, Math.round(1400 + h.r * 4));
  // 2) superclusters: 10 knots along the three filaments, each a cluster of 10 to 24 small galaxies round a bright core
  const knots: { c: V3; R: number }[] = [];
  for (let k = 0; k < 400 && knots.length < 10; k++) { const c = bz(fil[k % 3], 0.08 + rnd() * 0.84); const R = 700 + rnd() * 600;
    if (Math.hypot(...c) > homeR + R + 1200 && knots.every((o) => Math.hypot(c[0] - o.c[0], c[1] - o.c[1], c[2] - o.c[2]) > o.R + R + 900)) knots.push({ c, R }); }
  let members = 0;
  for (const kn of knots) { const M = 10 + Math.floor(rnd() * 15);
    galaxy(kn.c, 260 + rnd() * 120, nrm([gs(), gs(), gs()]), 2600, true); members++; // the bright central giant
    for (let j = 0; j < M; j++) { const d = nrm([gs(), gs(), gs()]), m = kn.R * Math.pow(rnd(), 0.7); galaxy([kn.c[0] + d[0] * m, kn.c[1] + d[1] * m, kn.c[2] + d[2] * m], 50 + rnd() * 110, nrm([gs(), gs(), gs()]), 160 + Math.floor(rnd() * 260), m < kn.R * 0.5); members++; }
    stream((t) => { const d = [Math.cos(t * 6.2832), Math.sin(t * 6.2832 * 2) * 0.4, Math.sin(t * 6.2832)]; return [kn.c[0] + d[0] * kn.R * 0.5, kn.c[1] + d[1] * kn.R * 0.5, kn.c[2] + d[2] * kn.R * 0.5]; }, 700, kn.R * 0.35, 3, 0.12); // intracluster light
  }
  // 3) star streams: loops round a third of the far galaxies, bridges between close pairs, and one loop round the home galaxy
  let loops = 0, bridges = 0;
  hosts.forEach((h, i) => { if (i % 3 === 0) { loop(h.c, h.r * (1.4 + rnd()), nrm([gs(), gs(), gs()]), 700, h.r * 0.025, h.r * 0.005, 0.35); loops++; } });
  for (let i = 0; i < hosts.length; i++) for (let j = i + 1; j < hosts.length; j++) { const a = hosts[i], b = hosts[j]; const d = Math.hypot(a.c[0] - b.c[0], a.c[1] - b.c[1], a.c[2] - b.c[2]);
    if (d < 2600 && bridges < 10) { const mid: V3 = [(a.c[0] + b.c[0]) / 2 + gs() * d * 0.25, (a.c[1] + b.c[1]) / 2 + gs() * d * 0.25, (a.c[2] + b.c[2]) / 2 + gs() * d * 0.25];
      const Q: V3[] = [a.c, mid, mid, b.c]; stream((t) => bz(Q, t), 900, d * 0.01, 2.2, 0.3); bridges++; } }
  loop([0, 0, 0], homeR * 1.9, nrm([0.5, 0.3, 0.8]), 2600, 7, 0.7, 0.28); loop([0, 0, 0], homeR * 2.6, nrm([-0.6, 0.5, 0.2]), 1800, 10, 0.8, 0.22); loops += 2;
  // 4) a halo of near stars round home: real points that pass by as you fly
  for (let i = 0; i < 6000; i++) { const d = nrm([gs(), gs(), gs()]), m = homeR * 1.3 + Math.pow(rnd(), 0.6) * 3200; const y = rnd(); const c = y < 0.6 ? MID : y < 0.85 ? OLD : YNG;
    put(d[0] * m, d[1] * m * 0.7, d[2] * m, c[0] * 0.5, c[1] * 0.5, c[2] * 0.5, 0.8); }

  const vs = gl.createShader(gl.VERTEX_SHADER)!; gl.shaderSource(vs, VS); gl.compileShader(vs);
  const fs = gl.createShader(gl.FRAGMENT_SHADER)!; gl.shaderSource(fs, FS); gl.compileShader(fs);
  const pr = gl.createProgram()!; gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.linkProgram(pr);
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) console.warn("farStars", gl.getShaderInfoLog(vs), gl.getShaderInfoLog(fs));
  const bp = gl.createBuffer(), bc = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, bp); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(P), gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, bc); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(Cc), gl.STATIC_DRAW);
  const count = P.length / 3, U = (n: string) => gl.getUniformLocation(pr, n), lp = gl.getAttribLocation(pr, "p"), lc = gl.getAttribLocation(pr, "c");
  const stats = { stars: count, galaxies: hosts.length + members, clusters: knots.length, loops, bridges, kinds };
  return {
    stats,
    /** draw every star point; C camera, F RT UP its axes, W H css size, cx css centre x, k0 = H/2/FOV */
    draw(C: V3, F: V3, RT: V3, UP: V3, W: number, H: number, cx: number, k0: number, DPR: number) {
      gl.useProgram(pr); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
      gl.bindBuffer(gl.ARRAY_BUFFER, bp); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, bc); gl.enableVertexAttribArray(lc); gl.vertexAttribPointer(lc, 4, gl.FLOAT, false, 0, 0);
      gl.uniform3f(U("C"), ...C); gl.uniform3f(U("F"), ...F); gl.uniform3f(U("RT"), ...RT); gl.uniform3f(U("UP"), ...UP);
      gl.uniform2f(U("R"), W, H); gl.uniform1f(U("K0"), k0); gl.uniform1f(U("CX"), cx); gl.uniform1f(U("DPR"), DPR); gl.uniform1f(U("G"), 0.55);
      gl.drawArrays(gl.POINTS, 0, count); gl.disableVertexAttribArray(lc);
    },
  };
}
