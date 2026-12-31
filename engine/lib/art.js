// the user's own illustrations, untouched in style: lighting, rim light, silhouette, hair sway and expression swaps only
import { THREE, v3, hex, clamp, lerp, hash, floor } from './core.js';
import { LIB } from './glsl.js';
import { FACE, EYE, PT, OPT, OWN } from '/data.js';
// where the face is on every drawing, in px of the drawing: f centre of the face, z size correction, maps = whose light maps it uses, full = fills the frame
export const META = Object.fromEntries(Object.entries(FACE).map(([k, v]) => [k, { w: 1536, h: 1024, ...v }]));
// a point of a drawing seen from the centre of its face, in stage px at scale 1
export const off = (id, p) => { const M = META[id], z = M.z || 1; return [(p[0] - M.f[0]) * z, (M.f[1] - p[1]) * z]; };
// the two eyes and the mouth on the front view: here another expression can be laid over it
const [EL, ER] = EYE.CH_A1, ED = Math.hypot(ER[0] - EL[0], ER[1] - EL[1]), EU = [(ER[0] - EL[0]) / ED, (ER[1] - EL[1]) / ED], F1 = META.CH_A1.f, MP = PT.CH_A1.mouth || [(EL[0] + ER[0]) / 2 - EU[1] * ED * .565, (EL[1] + ER[1]) / 2 + EU[0] * ED * .565];
const v2 = (x, y) => `vec2(${x.toFixed(2)},${y.toFixed(2)})`, EA = v2(EL[0] - EU[0] * ED * .115 - F1[0], EL[1] - EU[1] * ED * .115 - F1[1]), EB = v2(ER[0] + EU[0] * ED * .115 - F1[0], ER[1] + EU[1] * ED * .115 - F1[1]), ES = v2(ED * .69, ED * .545), MC = v2(MP[0] - F1[0], MP[1] - F1[1]), MS = v2(MP[2] || ED * .51, MP[3] || ED * .363);
export const EYES = `min(length((a-(fc+${EA}))/${ES}),length((a-(fc+${EB}))/${ES}))`, MOUTH = `length((a-(fc+${MC}))/${MS})`;
const tex = new Map(), HALF = new URLSearchParams(location.search).get('half');                 // the live preview loads the drawings in half size
async function one(url, mip) { const b = await fetch(url).then(r => { if (!r.ok) throw Error('missing ' + url); return r.blob(); }); let i = await createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none', imageOrientation: 'flipY' }); if (HALF && mip) { const j = await createImageBitmap(i, { premultiplyAlpha: 'none', colorSpaceConversion: 'none', resizeWidth: i.width >> 1, resizeHeight: i.height >> 1, resizeQuality: 'high' }); i.close(); i = j; } const t = new THREE.Texture(i); t.flipY = false; t.generateMipmaps = mip; t.minFilter = mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = mip ? 8 : 1; t.needsUpdate = true; return t; }
export async function need(ids) { const w = new Set(); for (const n of ids) { w.add(n); if (/^CH_A\d$/.test(n)) for (let i = 1; i < 9; i++) w.add('CH_A' + i); } for (const n of w) if (!tex.has(n)) { const f = META[n] && META[n].full, mp = META[n] && META[n].maps || n; const [m, s, k] = await Promise.all([one(`assets/hi/${n}.png`, true), f || !META[n] ? null : one(`assets/maps/${mp}_sdf.png`), META[n] ? one(`assets/maps/${mp}_m.png`) : null]); tex.set(n, { m, s, k }); } }
export const T = n => { const t = tex.get(n); if (!t) throw Error('art not loaded: ' + n); return t; };
const VS = `varying vec2 q;varying vec2 sp;void main(){q=uv;vec4 m=modelMatrix*vec4(position,1.);sp=m.xy;gl_Position=projectionMatrix*viewMatrix*m;}`;
const FS = `${LIB}
varying vec2 q;varying vec2 sp;uniform sampler2D map,sdf,msk,altE,altM;uniform vec2 size,fc;uniform float shO,rip,hasS,mE,mM,T,sway,sat,gam,keep,sil,rimW,rimA,al,wrap,shW;uniform vec3 mul,add,rimC,silC,footC,shC;uniform vec2 rimD,foot,shD;uniform vec4 clipR,clipM,warp,edgeL;uniform vec2 nod;
vec2 sv(vec2 u){return (u*size*2.+200.)/(size*2.+400.);}
float D(vec2 u){return (texture2D(sdf,sv(u)).r*255.-128.)*.75;}                    // art px, + inside
float eR=0.;
vec4 smp(vec2 u){vec4 c=texture2D(map,u);vec2 a=u*size;a.y=size.y-a.y;
 if(mE>0.){float k=${EYES};if(k<1.){eR=mE*smoothstep(1.05,.9,k);c=mix(c,texture2D(altE,u),mE*smoothstep(1.,.9,k));}}
 if(mM>0.){float k=${MOUTH};if(k<1.)c=mix(c,texture2D(altM,u),mM*smoothstep(1.,.86,k));}return c;}
void main(){vec2 u=q;if(warp.w!=0.){vec2 wa=vec2(u.x,1.-u.y)*size-warp.xy;float wd=length(wa)/warp.z;wa/=1.+warp.w*exp(-wd*wd*1.6);wa+=warp.xy;u=vec2(wa.x,size.y-wa.y)/size;}if(dot(nod,nod)>0.){vec2 dv=(vec2(u.x,1.-u.y)*size-fc-vec2(0.,20.))/vec2(270.,300.);float fk=exp(-dot(dv,dv));u-=nod*fk/size;}vec3 k0=texture2D(msk,u).rgb;float below=smoothstep(.02,.75,((1.-u.y)*size.y-fc.y)/size.y);
 if(sway>0.){float ph=u.y*7.+(u.x>fc.x/size.x?1.3:0.);u.x+=k0.g*below*sway*(sin(T*1.55+ph)*.65+sin(T*2.7+ph*1.7+1.)*.35)/size.x;}
 if(rip>0.)u.x+=rip*(sin(sp.y*.052+T*3.1)*.6+sin(sp.y*.021-T*1.7)+vn(vec2(sp.y*.11,T*2.))-.5)/size.x;
 vec4 c=smp(u);vec3 k=texture2D(msk,u).rgb;k.r*=1.-eR;vec3 o=c.rgb;float g=dot(o,vec3(.3,.59,.11));
 vec3 lit=pow(max(mix(vec3(g),o,sat),0.),vec3(gam))*mul+add*(1.-o);vec3 kp=mix(o,vec3(g),.0);o=mix(lit,mix(lit,kp,.88),keep*k.r);
 if(shW>0.){float s=dot((q-fc/size*vec2(1,-1)-vec2(0,1))*size,shD)-shO;o=mix(o,o*shC,smoothstep(-shW,shW,s));}
 o=mix(o,silC,sil);
 if(hasS>.5&&rimA>0.){float d=D(u);vec2 e=vec2(7.)/size;vec2 n=vec2(D(u-vec2(e.x,0))-D(u+vec2(e.x,0)),D(u-vec2(0,e.y))-D(u+vec2(0,e.y)));float dr=smoothstep(.0,.95,dot(normalize(n+1e-4),rimD));float r=(smoothstep(rimW*.62,0.,d)*.9+exp(-max(d,0.)/(rimW*1.6))*.35)*dr;o=mix(o,rimC*1.08,min(1.,r)*rimA);
   if(wrap>0.)o+=rimC*wrap*exp(-max(d,0.)/60.)*smoothstep(-.4,.9,dot(normalize(n+1e-4),rimD));}
 if(foot.y>foot.x){o=mix(o,footC,smoothstep(foot.y,foot.x,sp.y));}
 float A=c.a*al*step(0.,u.y)*step(0.,u.x)*step(u.x,1.);if(edgeL.z!=0.||edgeL.w!=0.)A*=aa(dot(sp-edgeL.xy,edgeL.zw));if(clipR.z>0.){vec2 b=abs(sp-clipR.xy)-clipR.zw;A*=aa(max(b.x,b.y));}
 if(clipM.z>0.){vec2 k=(sp-clipM.xy)/clipM.z;A*=aa((length(k)-1.)*clipM.z)*aa(-phaseLit(k,clipM.w)*clipM.z);}
 gl_FragColor=vec4(o*A,A);}`;
const PS = `${LIB}
varying vec2 q;varying vec2 sp;uniform sampler2D map;uniform vec3 mul,add,silC;uniform float sat,gam,sil,al,hot;uniform vec4 edgeL;void main(){vec4 c=texture2D(map,q);vec3 o=c.rgb;float g=dot(o,vec3(.3,.59,.11));o=pow(max(mix(vec3(g),o,sat),0.),vec3(gam))*mul+add*(1.-o);o=mix(o,silC,sil);o*=1.+hot;float A=c.a*al;if(edgeL.z!=0.||edgeL.w!=0.)A*=aa(dot(sp-edgeL.xy,edgeL.zw));gl_FragColor=vec4(o*A,A);}`;
const HS = `${LIB}
varying vec2 q;varying vec2 sp;uniform sampler2D sdf;uniform vec3 col;uniform float al,w,soft,dash,T,ring;
void main(){float d=-(texture2D(sdf,q).r*255.-128.)*.75;float a=ring>0.? aaw(abs(d-w)-ring,max(fwidth(d),.8)) : (soft>0.? exp(-max(d,0.)/soft)*step(-1.,d+400.):aaw(d-w,max(fwidth(d),.8)));if(soft>0.)a*=1.-smoothstep(70.,96.,d);
 a*=al;gl_FragColor=vec4(col*a,a);}`;
export const LIGHT = {                                                                      // moods, all keep the drawing readable
  day: { mul: [1, 1, 1], add: [0, 0, 0], sat: 1.04, gam: 1, keep: 0 },
  night: { mul: [.66, .64, .98], add: [.035, .02, .12], sat: .9, gam: 1.05, keep: .85 },
  deep: { mul: [.40, .38, .78], add: [.03, .02, .12], sat: .75, gam: 1.05, keep: .8 },
  dusk: { mul: [.86, .78, 1.0], add: [.03, .01, .06], sat: 1, gam: 1, keep: .6 },
  warm: { mul: [1.04, .98, .90], add: [.05, .03, 0], sat: 1.06, gam: .96, keep: 0 },
  paper: { mul: [1, .985, .97], add: [0, 0, 0], sat: 1, gam: 1, keep: 0 },
};
export function figure(id, o = {}) {
  o = { x: 0, y: 0, s: 1.3, light: 'day', sway: 5, rim: null, rimW: 6, ...o };
  const M = META[id], t = T(id), grp = new THREE.Group(), li = typeof o.light === 'string' ? LIGHT[o.light] : o.light, f = M.f;
  const u = { map: { value: t.m }, sdf: { value: t.s }, msk: { value: t.k }, altE: { value: t.m }, altM: { value: t.m }, size: { value: new THREE.Vector2(M.w, M.h) }, fc: { value: new THREE.Vector2(...f) }, hasS: { value: t.s ? 1 : 0 }, mE: { value: 0 }, mM: { value: 0 }, T: { value: 0 }, sway: { value: M.full ? 0 : o.sway }, sat: { value: li.sat }, gam: { value: li.gam }, keep: { value: li.keep }, mul: { value: v3(li.mul) }, add: { value: v3(li.add) }, sil: { value: 0 }, silC: { value: v3(o.silC || '#120F2A') }, rimC: { value: v3(o.rim || '#FFE28A') }, rimA: { value: o.rim ? (o.rimA ?? .9) : 0 }, rimW: { value: o.rimW }, rimD: { value: new THREE.Vector2(...(o.rimD || [.6, .8])).normalize() }, wrap: { value: o.wrap ?? (o.rim ? .22 : 0) }, al: { value: 1 }, foot: { value: new THREE.Vector2(...(o.foot || [0, 0])) }, footC: { value: v3(o.footC || '#120F2A') }, shC: { value: v3(o.shC || [.62, .55, .86]) }, shD: { value: new THREE.Vector2(...(o.shD || [1, -.3])).normalize() }, shW: { value: o.shW || 0 }, shO: { value: 0 }, rip: { value: o.rip || 0 }, clipR: { value: new THREE.Vector4(0, 0, 0, 0) }, clipM: { value: new THREE.Vector4(0, 0, 0, 0) }, warp: { value: new THREE.Vector4(0, 0, 1, 0) }, edgeL: { value: new THREE.Vector4(0, 0, 0, 0) }, nod: { value: new THREE.Vector2(0, 0) } };
  const mat = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, uniforms: u, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
  const pd = o.pad || o.ext || 0, geo = new THREE.PlaneGeometry(M.w + 2 * pd, M.h + 2 * pd); if (pd) { const uv = geo.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * (M.w + 2 * pd) - pd) / M.w, (uv.getY(i) * (M.h + 2 * pd) - pd) / M.h); } const m = new THREE.Mesh(geo, mat); const Z = M.z || 1; m.frustumCulled = false; m.scale.setScalar(Z); m.position.set((M.w / 2 - f[0]) * Z, (f[1] - M.h / 2) * Z, 0); grp.add(m);   // origin = face centre
  grp.u = u; grp.art = id; grp.M = M; grp.mesh = m; grp.position.set(o.x, o.y, 0); grp.scale.setScalar(o.s); grp.isFigure = true;
  grp.halo = (h = {}) => { if (!t.s) return null; const g = new THREE.Mesh(new THREE.PlaneGeometry(M.w + 200, M.h + 200), new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: HS, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { sdf: { value: t.s }, col: { value: v3(h.col || '#120F2A') }, al: { value: h.al ?? 1 }, w: { value: h.w || 0 }, soft: { value: h.soft || 0 }, ring: { value: h.ring || 0 }, dash: { value: 0 }, T: { value: 0 } } })); g.frustumCulled = false; g.position.set(m.position.x + (h.x || 0), m.position.y + (h.y || 0), 0); g.renderOrder = -1; m.renderOrder = 0; grp.children.unshift(g); g.parent = grp; return g; };
  // a loose piece cut from the same picture (fingers, petals): box in art px, same light as the figure
  grp.piece = (pid, b, h = {}) => { const g = new THREE.Mesh(new THREE.PlaneGeometry(b[2] - b[0], b[3] - b[1]), new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: PS, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { map: { value: T(pid).m }, mul: u.mul, add: u.add, sat: u.sat, gam: u.gam, sil: u.sil, silC: u.silC, al: { value: 1 }, hot: { value: 0 }, edgeL: { value: new THREE.Vector4(0, 0, 0, 0) } } })); g.frustumCulled = false; const px = h.pivot || [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]; const n = new THREE.Group(); g.position.set((b[0] + b[2]) / 2 - px[0], px[1] - (b[1] + b[3]) / 2, 0); n.add(g); n.position.set(px[0] - f[0], f[1] - px[1], 0); n.home = [px[0] - f[0], f[1] - px[1]]; n.u = g.material.uniforms; n.mesh = g; if (OPT.empty) g.visible = false; return n; };
  const A = id.startsWith('CH_A');
  const own = n => n && !OWN['CH_A' + n] === !OWN[id] ? n : 0;                          // another face is only laid over a drawing of the same girl, never the stand-in's over hers
  grp.eyes = n => { if (!A) return; n = own(n); u.mE.value = n && 'CH_A' + n !== id ? 1 : 0; if (n) u.altE.value = T('CH_A' + n).m; };
  grp.mouth = n => { if (!A) return; n = own(n); u.mM.value = n && 'CH_A' + n !== id ? 1 : 0; if (n) u.altM.value = T('CH_A' + n).m; };
  // natural blink: 5 frames, irregular spacing
  const by = []; grp.born = -9; grp.bob = o.bob ?? 1; const T0 = .9844, loud = t => (t < 60.98 || (t > 72.8 && t < 96.4) || (t > 108.92 && t < 144.7)) ? 1 : 0;
  grp.live = (t, o2 = {}) => { u.T.value = t; const a = t - grp.born, dt = t - T0, bar = ((dt % 1.5) + 1.5) % 1.5, bt = ((dt % .375) + .375) % .375, L = loud(t) * grp.bob; if (!M.full) { const q = (o.nod ?? 1) * clamp(1.9 / o.s, .55, 1.15), h = f[0] * .013; u.nod.value.set(q * (3.4 * Math.sin(t * 1.13 + h) + 1.5 * Math.sin(t * .57 + h * 2)), q * (1.8 * Math.sin(t * 1.83 + h) - 3.0 * L * Math.exp(-bar / .20))); } if (!M.full) u.sway.value = o.sway * (1 + (a > 0 ? 1.3 * Math.exp(-a / .55) : 0) + .7 * L * Math.exp(-bar / .4));
    grp.children.forEach((c, i) => { if (by[i] === undefined) by[i] = [c.position.y, c.scale.y]; c.position.y = by[i][0] + 1.7 * Math.sin(t * 2.09) - L * (3.4 * Math.exp(-bar / .16) + 1.5 * Math.exp(-bt / .09)); }); if (A) { const n = floor(t / 2.6), b = n * 2.6 + .5 + hash(n, 11) * 1.4; const bl = o2.noblink || o2.eyes === 5 || o2.eyes === 7 ? 0 : t >= b && t < b + .034 ? 7 : t >= b + .034 && t < b + .10 ? 5 : t >= b + .10 && t < b + .15 ? 7 : 0; grp.eyes(bl || o2.eyes); grp.mouth(o2.mouth); } };
  return grp;
}
// N06: she holds a bare twig; the flower on it is five loose petals and a core of the package, so petals really come off. her pinching fingers (N06F, cut from her own drawing) stay on top
const PET = { c: [767, 633.5], a0: 170.7, box: [[688, 599, 769, 648], [740, 561, 796, 635], [766, 601, 845, 650], [765, 633, 822, 698], [716, 634, 769, 697]], ang: [170.7, 88.3, 10.9, -52.4, -124.6], r: [77.5, 67.5, 76.4, 73.8, 72.3], core: [752, 618, 782, 648] };
export const PETALS = ['N06', 'N06F', 'FL_core', ...[0, 1, 2, 3, 4].map(i => 'FL_petal' + i)];
export function plucker(o) {
  const f = figure('N06', { nod: .4, ...o }), g = new THREE.Group(), C0 = off('N06', PT.N06.flower), FZ = PT.N06.size || 1, P = PET.box.map((b, i) => { const n = f.piece('FL_petal' + i, b, { pivot: PET.c }); n.position.set(0, 0, 0); return n; }), fly = new THREE.Group(); g.position.set(C0[0], C0[1], 0); g.scale.setScalar(FZ); fly.position.copy(g.position); fly.scale.copy(g.scale);
  const core = f.piece('FL_core', PET.core, { pivot: PET.c }), tip = f.piece('N06F', PT.N06.tip); core.position.set(0, 0, 0); for (const i of [3, 4, 2, 1, 0]) g.add(P[i]); g.add(core); f.add(g, tip, fly);
  const D = Math.PI / 180, T = PET.ang.map(a => ((PET.a0 - a) % 360 + 360) % 360 * D); f.flower = C0; f.petals = P; f.tipM = tip; f.flyG = fly;
  // times = when each petal is pulled off (left one first, then the flower turns the next one to her fingers); keep = petals that stay
  f.pluck = (t, times, q = {}) => { let turn = 0, jolt = 0; const arr = P.map(() => 0); arr[0] = 1; times.forEach((x, j) => { if (j < 4) { const k = clamp((t - x - .10) / (q.d || .30)), e = k * k * (3 - 2 * k); turn += ((T[j + 1] - T[j] + 6.2831853) % 6.2831853) * e; arr[j + 1] = e; } if (t > x) jolt += Math.exp(-(t - x) / .09) * Math.sin((t - x) * 42) * .16; });
    g.rotation.z = turn + jolt + .012 * Math.sin(t * 2.3); core.rotation.z = -g.rotation.z; P.forEach((n, i) => { const x = times[i], off = x !== undefined && t >= x, e = off ? t - x : 0, pull = x !== undefined ? Math.max(0, 1 - Math.abs(t - x) / .10) * (off ? 0 : 1) : 0; const s = lerp(1, PET.r[0] / PET.r[i], arr[i]) * (1 + .10 * pull); if (off !== (n.parent === fly)) (off ? fly : g).add(n); if (off) { const a = T[i] + .02; n.rotation.z = a + e * (4.2 + i * .7) * (i % 2 ? -1 : 1); const v = q.v || 1; n.position.set(-(300 * e + 900 * e * e) * v * (1 + .12 * i), (330 * e - 260 * e * e) * v * (1 - .14 * i), 0); n.scale.setScalar(s * (1 + 2.6 * e)); n.visible = e < 1.1; n.u.al.value = 1 - clamp((e - .7) / .35); } else { n.rotation.z = 0; n.position.set(0, 0, 0); n.scale.setScalar(s); n.visible = true; n.u.al.value = 1; } }); };
  return f;
}
