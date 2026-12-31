// distance-field lettering: every glyph is its own quad with fill / gradient / outline / extrude / wipe, so type can move in 3D and stay sharp
import { THREE, v3, clamp, lerp, ss, hash } from './core.js';
import { LIB } from './glsl.js';
const EM = 224, CELL = 336, R = 40;                                 // px per em, texture cell, field reach
export const FONT = { gothic: '"Dela Gothic One"', mincho: '"Shippori Mincho B1"', heavy: '"Zen Kaku Gothic New"', antique: '"Zen Antique"', hand: '"Klee One"', brush: '"Yuji Syuku"', sc: '"Noto Sans SC"' };
const WT = { gothic: 400, mincho: 800, heavy: 900, antique: 400, hand: 400, brush: 400, sc: 500 };
const cache = new Map(), cv = document.createElement('canvas'); cv.width = cv.height = CELL;
const cx = cv.getContext('2d', { willReadFrequently: true });
const F = new Float64Array(CELL), V = new Uint16Array(CELL), Z = new Float64Array(CELL + 1);
function edt1(g, o, st, n) { V[0] = 0; Z[0] = -1e20; Z[1] = 1e20; F[0] = g[o]; for (let q = 1, k = 0, s = 0; q < n; q++) { F[q] = g[o + q * st]; const q2 = q * q; do { const r = V[k]; s = (F[q] - F[r] + q2 - r * r) / (q - r) / 2; } while (s <= Z[k] && --k > -1); k++; V[k] = q; Z[k] = s; Z[k + 1] = 1e20; } for (let q = 0, k = 0; q < n; q++) { while (Z[k + 1] < q) k++; const r = V[k]; g[o + q * st] = F[r] + (q - r) * (q - r); } }
function edt(g) { for (let x = 0; x < CELL; x++) edt1(g, x, CELL, CELL); for (let y = 0; y < CELL; y++) edt1(g, y * CELL, 1, CELL); }
export function glyph(c, font) {
  const key = font + c; if (cache.has(key)) return cache.get(key);
  cx.fillStyle = '#000'; cx.fillRect(0, 0, CELL, CELL); cx.fillStyle = '#fff'; cx.font = `${WT[font]} ${EM}px ${FONT[font]}, "Noto Sans SC"`; cx.textBaseline = 'alphabetic'; cx.textAlign = 'center';
  const m = cx.measureText(c), adv = m.width / EM; cx.fillText(c, CELL / 2, CELL / 2 + EM * .38);
  const d = cx.getImageData(0, 0, CELL, CELL).data, n = CELL * CELL, a = new Float64Array(n), b = new Float64Array(n);
  for (let i = 0; i < n; i++) { const v = d[i * 4] / 255; if (v >= 1) { a[i] = 0; b[i] = 1e20; } else if (v <= 0) { a[i] = 1e20; b[i] = 0; } else { const e = .5 - v; a[i] = e > 0 ? e * e : 0; b[i] = e < 0 ? e * e : 0; } }
  edt(a); edt(b); const u = new Uint8Array(n);
  for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { const i = y * CELL + x; u[(CELL - 1 - y) * CELL + x] = clamp(Math.round(128 + (Math.sqrt(b[i]) - Math.sqrt(a[i])) * 127 / R), 0, 255); }
  const t = new THREE.DataTexture(u, CELL, CELL, THREE.RedFormat); t.magFilter = t.minFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true;
  const r = { t, adv }; cache.set(key, r); return r;
}
const VS = `varying vec2 q;varying vec2 sp;void main(){q=uv;vec4 m=modelMatrix*vec4(position,1.);sp=m.xy;gl_Position=projectionMatrix*viewMatrix*m;}`;
const FS = `${LIB}
varying vec2 q;varying vec2 sp;uniform sampler2D map;uniform vec3 col,col2,ecol,xcol;uniform float al,txk,edge,soft,wipe,grad,xl,hol,dots;uniform vec2 xd,wd;uniform float sd;
float S(vec2 u){return (texture2D(map,clamp(u,.002,.998)).r-128./255.)*${(255 / 127 * R / EM).toFixed(5)};}      // em units, + inside
void main(){float d=S(q);float w=max(length(vec2(dFdx(d),dFdy(d)))*.75,soft+1e-4);
 float f=smoothstep(-w,w,d+soft*.3),e=edge>0.?smoothstep(-w,w,d+edge):0.;
 if(hol>0.)f*=1.-smoothstep(-w,w,d-hol);
 float x=0.;if(xl>0.){float m=-1.;for(int i=1;i<=18;i++)m=max(m,S(q-xd*xl*${(EM / CELL).toFixed(5)}*float(i)/18.));x=smoothstep(-w,w,m+edge);}
 vec3 c=mix(col,col2,grad*smoothstep(.72,.28,q.y));if(dots>0.){float g=ltone(sp,9.,smoothstep(.75,.2,q.y)*dots,.6);c=mix(c,col2,g);}
 vec3 o=mix(xcol,ecol,e);o=mix(o,c,f);float A=max(max(f,e),x);
 if(wipe<1.){float k=dot(q-.5,wd)+.5+(fbm(q*7.+sd)-.5)*.34;A*=smoothstep(wipe*1.5-.25,wipe*1.5-.33,k);}
 gl_FragColor=vec4(o*A*al*txk,A*al*txk);}`;
const quad = new THREE.PlaneGeometry(CELL / EM, CELL / EM);
export function glyphMat(c, font, o = {}) {
  const g = glyph(c, font), m = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, transparent: true, depthTest: !!o.depth, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { map: { value: g.t }, col: { value: v3(o.col || '#FFF8E8') }, col2: { value: v3(o.col2 || o.col || '#FFF8E8') }, ecol: { value: v3(o.ecol || '#120F2A') }, xcol: { value: v3(o.xcol || o.ecol || '#120F2A') }, al: { value: 1 }, txk: { value: 1 }, edge: { value: o.edge || 0 }, soft: { value: 0 }, wipe: { value: 1 }, grad: { value: o.grad ?? (o.col2 ? 1 : 0) }, xl: { value: o.ext || 0 }, xd: { value: new THREE.Vector2(...(o.xdir || [.6, -.8])) }, wd: { value: new THREE.Vector2(...(o.wdir || [.35, -.94])) }, hol: { value: o.hollow || 0 }, dots: { value: o.dots || 0 }, sd: { value: hash(c.charCodeAt(0), 5) * 40 } } });
  m.adv = g.adv; return m;
}
const KANA = /[\u3040-\u309f]/, ROT = /[ー「」（）()…―〜]/, SMALLK = /[っゃゅょぁぃぅぇぉッャュョァィゥェォ]/, PUNC = /[、。]/;
// src: array of {c,t}, or a string. rows = glyphs per row (or per column when dir:'v')
export function typeset(src, o = {}) {
  o = { font: 'mincho', size: 100, x: 0, y: 0, dir: 'h', track: 0, lead: 1.3, kana: .86, align: 'l', valign: 't', ...o };
  if (typeof src === 'string') src = [...src].map((c, i) => ({ c, t: (o.t0 || 0) + i * (o.dt || 0), i }));
  const rows = []; if (o.rows) { let k = 0; for (const n of o.rows) { rows.push(src.slice(k, k + n)); k += n; } if (k < src.length) rows.push(src.slice(k)); } else rows.push(src);
  const grp = new THREE.Group(); grp.g = []; const v = o.dir === 'v'; let off = 0;
  rows.forEach((row, r) => {
    const S = (o.sizes && o.sizes[r]) || o.size; let pos = 0; const items = [];
    for (const it of row) {
      const mat = glyphMat(it.c, (o.fonts && o.fonts[r]) || o.font, o); const k = (o.scale ? o.scale(it, r) : 1) * (KANA.test(it.c) ? o.kana : 1); const z = S * k;
      const full = v ? 1 : clamp(mat.adv, .3, 1.02), br = /[「（(]/.test(it.c) ? 'o' : /[」）)]/.test(it.c) ? 'c' : ''; let a = (br && !v ? .62 : br ? .62 : PUNC.test(it.c) ? .55 : full) * z + o.track * S;
      if (it.gap && o.gap) pos += o.gap * S;
      const m = new THREE.Mesh(quad, mat); m.frustumCulled = false; m.userData.src = it; items.push({ m, a, z, p: pos + a / 2, c: it.c, t: it.t ?? 0, i: it.i ?? 0, row: r, br }); pos += a;
    }
    const al = o.aligns ? o.aligns[r] : o.align, sh = al === 'c' ? -pos / 2 : al === 'r' ? -pos : 0; if (r) off += (S * .5 + ((o.sizes && o.sizes[r - 1]) || o.size) * .5) * (o.lead); const ind = o.indent ? (o.indent[r] || 0) : 0;
    for (const it of items) {
      let x, y; if (v) { x = o.x - off; y = o.y - it.p - sh - ind; } else { x = o.x + it.p + sh + ind; y = o.y - off; }
      it.rz = 0; if (v && ROT.test(it.c)) it.rz = -Math.PI / 2; if (v && PUNC.test(it.c)) { x += it.z * .6; y += it.z * .45; } if (v && SMALLK.test(it.c)) { x += it.z * .09; y += it.z * .07; }
      if (it.br && !v) x += it.br === 'o' ? -it.z * .17 : it.z * .17; if (it.br && v) y += it.br === 'o' ? it.z * .2 : -it.z * .2;
      Object.assign(it, { x, y }); it.m.position.set(x, y, 0); it.m.scale.setScalar(it.z); it.m.rotation.z = it.rz; it.u = it.m.material.uniforms; grp.add(it.m); grp.g.push(it);
    }
  });
  grp.width = Math.max(...grp.g.map(i => i.x + i.z / 2)) - Math.min(...grp.g.map(i => i.x - i.z / 2));
  // place(it, dx, dy, scale, alpha, rot): offsets relative to the glyph's home
  grp.place = (it, dx = 0, dy = 0, s = 1, al = 1, rot = 0, sy = 0) => { it.m.position.x = it.x + dx; it.m.position.y = it.y + dy; it.m.scale.set(it.z * s, it.z * (sy || s), 1); it.m.rotation.z = it.rz + rot; it.u.al.value = al; it.m.visible = al > .002; };
  grp.each = f => { grp.g.forEach((it, j) => f(it, j)); return grp; };
  grp.color = c => grp.each(it => { it.u.col.value.copy(v3(c)); it.u.col2.value.copy(v3(c)); });
  return grp;
}
// entrances. all are pure functions of t
export const IN = {
  slam: (g, t, it, d = .16) => { const u = clamp((t - it.t) / d), k = 1 - (1 - u) ** 4; const b = u >= 1 ? ((t - .9844) % .75 + .75) % .75 : 9; g.place(it, 0, 0, lerp(1.9, 1, k) * (1 + .030 * Math.exp(-b / .10)), clamp(u * 4), (1 - k) * (hash(it.i, 3) - .5) * .5); it.u.soft.value = (1 - k) * .10; },
  rise: (g, t, it, d = .3) => { const u = clamp((t - it.t) / d), k = 1 - (1 - u) ** 4; g.place(it, 0, -(1 - k) * it.z * .75, 1, clamp(u * 3), 0, .55 + .45 * k); },
  drop: (g, t, it, d = .34) => { const u = clamp((t - it.t) / d), k = 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2; g.place(it, 0, (1 - k) * it.z * 1.1, 1, clamp(u * 4), (1 - k) * .25); },
  soft: (g, t, it, d = .4) => { const u = clamp((t - it.t + .05) / d), k = 1 - (1 - u) ** 3; g.place(it, 0, 0, lerp(1.12, 1, k), k); it.u.soft.value = (1 - k) * .16; },
  brush: (g, t, it, d = .26) => { const u = clamp((t - it.t) / d); g.place(it, 0, 0, 1, u > 0 ? 1 : 0); it.u.wipe.value = u; },
  spin: (g, t, it, d = .3) => { const u = clamp((t - it.t) / d), k = 1 - (1 - u) ** 4; g.place(it, 0, 0, 1, clamp(u * 4)); it.m.rotation.y = (1 - k) * 2.2; },
};
export const fadeOut = (g, t, t1, d = .12) => { const k = 1 - clamp((t - (t1 - d)) / d); if (k < 1) g.each(it => { it.u.al.value *= k; }); };
