import { THREE, v3, hex, clamp, lerp, hash, sin, cos, PI, W, H } from './core.js';
import { LIB } from './glsl.js';
import { T as ART } from './art.js';
const BL = { transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor };
const val = v => typeof v === 'string' ? v3(v) : Array.isArray(v) ? (v.length === 2 ? new THREE.Vector2(...v) : v.length === 3 ? new THREE.Vector3(...v) : new THREE.Vector4(...v)) : v;
const typ = v => typeof v === 'number' ? 'float' : typeof v === 'string' ? 'vec3' : Array.isArray(v) ? 'vec' + v.length : 'sampler2D';
export function mat(frag, u = {}, o = {}) {
  const U = { T: { value: 0 }, al: { value: o.al ?? 1 } }; let d = 'uniform float T,al;'; for (const k in u) { U[k] = { value: val(u[k]) }; d += `uniform ${typ(u[k])} ${k};`; }
  const VS = o.screen ? `varying vec2 p;varying vec2 q;void main(){q=uv;p=position.xy*vec2(960.,540.);gl_Position=vec4(position.xy,0.,1.);}` : `varying vec2 p;varying vec2 q;varying vec3 nw;varying vec3 wp;void main(){q=uv;p=position.xy;nw=normalize(mat3(modelMatrix)*normal);vec4 m=modelMatrix*vec4(position,1.);wp=m.xyz;gl_Position=projectionMatrix*viewMatrix*m;}`;
  return new THREE.ShaderMaterial({ ...BL, ...(o.solid ? { depthTest: true, depthWrite: true } : {}), ...(o.add ? { blendDst: THREE.OneFactor } : {}), vertexShader: VS, uniforms: U, fragmentShader: `${LIB}${d}varying vec2 p;varying vec2 q;${o.screen ? '' : 'varying vec3 nw;varying vec3 wp;'}\n${frag.includes('vec4 f(') ? frag : `vec4 f(vec2 p){${frag}}`}\nvoid main(){vec4 c=f(p);c.a*=al;gl_FragColor=vec4(c.rgb*c.a,c.a);}` });
}
export function stage(o = {}) {
  const fov = o.fov || 26, S = { scene: new THREE.Scene(), cam: new THREE.PerspectiveCamera(fov, 16 / 9, 30, 60000), D: 540 / Math.tan(fov * PI / 360), tick: [], figs: [], txt: { value: 1 }, post: { bloom: .55, thr: .74, vig: .16, grain: .036, ca: 1, ...(o.post || {}) } };
  S.add = (...m) => { for (const x of m) { S.scene.add(x); x.traverse(c => { if (c.material && c.material.uniforms && c.material.uniforms.T) S.tick.push(c.material.uniforms.T); if (c.material && c.material.uniforms && c.material.uniforms.txk) c.material.uniforms.txk = S.txt; }); if (x.isFigure) S.figs.push(x); } return m[0]; };
  S.bg = (frag, u, q = {}) => S.add(Object.assign(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat(frag, u, { ...q, screen: true })), { frustumCulled: false }));
  S.plate = (w, h, frag, u, q = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat(frag, u, q)); m.frustumCulled = false; return m; };
  S.view = (x = 0, y = 0, z = 1, roll = 0, yaw = 0, pitch = 0) => { const d = S.D / z, cp = cos(pitch); S.cam.up.set(-sin(roll), cos(roll), 0); S.cam.position.set(x + d * sin(yaw) * cp, y + d * sin(pitch), d * cos(yaw) * cp); S.cam.lookAt(x, y, 0); S.zoom = z; };
  S.view(); S.update = () => { };
  S.time = t => { for (const u of S.tick) u.value = t; };
  return S;
}
export const U = (m, k, v) => { const u = m.material.uniforms[k]; if (typeof v === 'number') u.value = v; else if (typeof v === 'string') u.value.copy(v3(v)); else if (Array.isArray(v)) u.value.set(...v); else u.value = v; };
export const al = (m, v) => { m.traverse(c => { if (c.material && c.material.uniforms && c.material.uniforms.al) c.material.uniforms.al.value = v; }); m.visible = v > .002; };
export const plate = (w, h, frag, u, q = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat(frag, u, q)); m.frustumCulled = false; return m; };
export const rect = (w, h, col, a = 1) => plate(w, h, 'return vec4(col,1.);', { col }, { al: a });
export const disc = (r, col, a = 1) => plate(r * 2 + 8, r * 2 + 8, 'return vec4(col,aa(length(p)-r));', { col, r }, { al: a });
export const ring = (r, w, col, a = 1) => plate(r * 2 + w * 4 + 8, r * 2 + w * 4 + 8, 'return vec4(col,aa(abs(length(p)-r)-w*.5));', { col, r, w }, { al: a });
// a moon that can be lit by phase; ph .5 = full. r is the radius in stage px
export const moon = (r, o = {}) => plate(r * 6, r * 6, `vec2 k=p/r;float l=length(k);float e=aa((l-1.)*r);if(l>2.95)return vec4(0.);vec3 s=mid;if(l<1.03)s=moonTex(k,hi,mid,lo);float ln=phaseLit(k,ph);float t=smoothstep(-soft,soft,ln);
  float hd=ltone(p,r*.022,smoothstep(-.34,.04,ln)*.8,.5)*(1.-t);float lu=clamp((dot(s,vec3(.333))-.62)/.24,0.,1.);vec3 ds=dark*(.80+.62*lu)+.05*lu;s=mix(ds,s,max(t,hd*dotk));
  float g=exp(-max(l-1.,0.)*3.2)*.55+exp(-max(l-1.,0.)*11.)*.45;float bk=exp(-fract((T-.9844)/1.5)*1.5/.28)*(step(T,60.98)+step(72.8,T)*step(T,96.4)+step(108.9,T)*step(T,144.7));float a=max(e,g*glow*(1.+.35*bk)*(1.-smoothstep(2.2,2.95,l)));vec3 c=mix(gcol,s,e);
  float dk=mix(1.,darkA,(1.-max(t,hd*dotk))*e);c*=1.+hot*max(t,1.-e)*mix(1.,.55,1.-e);return vec4(c,a*mix(1.,dk,e));`, { r, hot: o.hot ?? .2, ph: o.ph ?? .5, hi: o.hi || '#FFF0A8', mid: o.mid || '#FFD84A', lo: o.lo || '#F2B53A', dark: o.dark || '#241C60', darkA: o.darkA ?? 1, gcol: o.gcol || '#FFC23C', glow: o.glow ?? .5, soft: o.soft ?? .02, dotk: o.dotk ?? 1 });
// a textured prop from the user's props folder (flower, petals, butterfly)
export const prop = (id, h, o = {}) => { const t = ART(id).m, i = t.image, w = h * i.width / i.height; return plate(w, h, 'vec4 c=texture2D(map,q);return vec4(mix(c.rgb,tint,tk)*mul+add,c.a);', { map: t, tint: o.tint || '#ffffff', tk: o.tk || 0, mul: o.mul || [1, 1, 1], add: o.add || [0, 0, 0] }, o); };
export const group = (...m) => { const g = new THREE.Group(); m.forEach(x => g.add(x)); return g; };
export const at = (m, x, y, z = 0, s, r) => { m.position.set(x, y, z); if (s !== undefined) m.scale.setScalar(s); if (r !== undefined) m.rotation.z = r; return m; };
// ---- reusable sky: ink-to-violet gradient, stars, two cloud banks; hz = horizon y, tone = how lit it is
export const SKY = `vec4 f(vec2 p){vec2 v=(p-cam*.12)/mix(1.,zm,.25);float y=(v.y-hz)/900.;vec3 c=mix(c1,c0,smoothstep(-.1,1.,y));c=mix(c,c2,exp(-abs(y+.02)*5.)*.7);
  float b=floor((y+.03*sin(v.x*.0021+1.))*9.+vn(v*.004)*.8)/9.;c=mix(c,mix(c1,c0,smoothstep(-.05,.95,b)),.55);
  c+=stars(v,T,.30)*sk*smoothstep(-.05,.45,y);return vec4(c,1.);}`;
export const sky = (S, o = {}) => S.bg(SKY, { cam: [0, 0], zm: 1, hz: o.hz ?? -300, c0: o.c0 || '#0E0B26', c1: o.c1 || '#2C2790', c2: o.c2 || '#8A6BE0', sk: o.sk ?? 1 });
export const CLOUD = `if(p.y>amp*.8+cell*1.0)return vec4(0.);if(p.y<-dp-cell)return vec4(cb,1.);vec2 v=p;v.x+=T*sp;float e=puff(v,seed,cell,amp);float a=aa(e);float lit=puff(v-ld*cell*.13,seed,cell,amp);float l2=puff(v-ld*cell*.30,seed,cell,amp);
  vec3 c=mix(c0,c1,aa(lit)*(1.-0.));c=mix(c1,c0,smoothstep(-1.,1.,lit));c=mix(c,c2,smoothstep(-1.,1.,l2)*.0);float edge=smoothstep(cell*.10,0.,-e);c=mix(c,c2,edge*.55);float iv=cell*.21;float cn=abs(mod(-e+iv*.5,iv)-iv*.5)-.9;c=mix(c,c2,aa(cn)*smoothstep(cell*1.25,cell*.15,-e)*.42*step(iv*.6,-e));
  c=mix(c,cb,smoothstep(-20.,-dp,p.y-amp*.2));return vec4(c,a);`;
export const clouds = (w, h, o = {}) => plate(w, h, CLOUD, { seed: o.seed ?? 1, cell: o.cell || 170, amp: o.amp || 90, sp: o.sp || 6, ld: o.ld || [.5, .85], c0: o.c0 || '#3A34B4', c1: o.c1 || '#241E78', c2: o.c2 || '#8F7BEE', cb: o.cb || '#120F2A', dp: o.dp || 420 }, o);
export const MIST = `vec2 v=p-vec2(sin(T*.05*sp+seed)*60.,0.);float d=mist(v,seed,s);float a=aa(d);float g=smoothstep(-900.*s,900.*s,v.x*dr);vec3 c=mix(c0,c1,g);float ed=aa(abs(d+5.*s)-1.);c=mix(c,line,ed*.75);float body=mix(1.,smoothstep(.15,.75,ltone(p,9.*s,1.-g,.6)*.5+(1.-g)),fd);return vec4(c,a*max(body*op,ed*(1.-g*.8)));`;
export const mist = (s, o = {}) => plate(2600 * s, 420 * s, MIST, { seed: o.seed ?? 1, s, sp: o.sp ?? 1, dr: o.dr ?? 1, fd: o.fd ?? 1, op: o.op ?? .92, c0: o.c0 || '#4B47F0', c1: o.c1 || '#3230C8', line: o.line || '#B9A4F2' }, o);
// falling petals: one instanced draw, position is a pure function of time
export function petals(n, o = {}) {
  const g = new THREE.InstancedBufferGeometry().copy(new THREE.PlaneGeometry(1, 1)); g.instanceCount = n; const a = new Float32Array(n * 4), b = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { a.set([hash(i, 1), hash(i, 2), hash(i, 3), hash(i, 4)], i * 4); b.set([hash(i, 5), hash(i, 6), hash(i, 7), hash(i, 8)], i * 4); }
  g.setAttribute('ia', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('ib', new THREE.InstancedBufferAttribute(b, 4));
  const m = new THREE.ShaderMaterial({ ...BL, uniforms: { T: { value: 0 }, al: { value: 1 }, c0: { value: v3(o.c0 || '#FFD84A') }, c1: { value: v3(o.c1 || '#FFB02E') }, vel: { value: new THREE.Vector2(...(o.vel || [-60, -130])) }, box: { value: new THREE.Vector3(...(o.box || [2400, 1500, 900])) }, sz: { value: new THREE.Vector2(...(o.size || [16, 46])) }, bl: { value: o.blast || 0 }, bt: { value: o.bt || 0 } },
    vertexShader: `attribute vec4 ia,ib;uniform float T,bl,bt;uniform vec2 vel,sz;uniform vec3 box;varying vec2 q;varying float sh,zz;
    void main(){q=uv*2.-1.;float k=.6+.8*ib.x;vec3 c=vec3(fract(ia.x+vel.x*T*k/box.x),fract(ia.y+vel.y*T*k/box.y),ia.z)*box-box*.5;c.x+=sin(T*(.8+ib.y)+ib.z*6.28)*46.;
    if(bl>0.){float s=max(T-bt,0.);vec3 d=normalize(vec3(ia.xy*2.-1.,ia.z*1.2-.3));float e=1.-exp(-s*3.2);c=d*bl*e*(.35+ib.w)+vec3(0,-90.*s*s*.35,0);}
    float a=T*(1.1+2.*ib.y)+ib.z*6.28,b=T*(.7+1.6*ib.x)+ib.w*6.28;vec3 v=position*mix(sz.x,sz.y,ib.w*ib.w);v.xy=mat2(cos(a),sin(a),-sin(a),cos(a))*v.xy;v.yz=mat2(cos(b),sin(b),-sin(b),cos(b))*v.yz;sh=.5+.5*cos(b);zz=ia.w;
    gl_Position=projectionMatrix*viewMatrix*(modelMatrix*vec4(c,1.)+vec4(v,0.));}`,
    fragmentShader: `${LIB}varying vec2 q;varying float sh,zz;uniform vec3 c0,c1;uniform float al;void main(){vec2 k=q;float w=.62*sqrt(max(0.,1.-k.y*k.y))*(.72+.28*k.y);float d=abs(k.x)-w;if(k.y>.72)d=max(d,.10-abs(k.x)+(k.y-.95)*.0+ -(.98-k.y)*.8);float a=aa(d*30.)*al;vec3 c=mix(c1,c0,smoothstep(.2,.8,sh+.25*k.y));gl_FragColor=vec4(c*a,a);}` });
  const r = new THREE.Mesh(g, m); r.frustumCulled = false; return r;
}

// a window onto one detail of an illustration: centre (cx,cy) in art px, z = stage px per art px
export const crop = (id, w, h, cx, cy, z, o = {}) => { const t = ART(id).m, i = t.image, W2 = i.width / 2, H2 = i.height / 2; return plate(w, h, `vec2 a=vec2(cc.x+p.x/zz,cc.y-p.y/zz);vec2 u=vec2(a.x/sz.x,1.-a.y/sz.y);vec4 c=texture2D(map,u);c.a*=step(0.,u.x)*step(u.x,1.)*step(0.,u.y)*step(u.y,1.);vec2 pg=p+po;float an=fract(atan(pg.y-40.,pg.x)/TAU*22.);vec3 b=pat>1.5?mix(b0,b1,aa((abs(an-.5)-.25)*length(pg)*.285)):mix(b0,b1,pat>.5?ltone(p,16.,smoothstep(${(h / 2).toFixed(1)},-${(h / 2).toFixed(1)},p.y)*.7,.5):0.);vec3 r=mix(b,c.rgb*mul,c.a);${o.frame ? `float d=max(abs(p.x)-${w / 2 - o.frame}.,abs(p.y)-${h / 2 - o.frame}.);r=mix(fc,r,aa(d));` : ''}return vec4(r,1.);`, { map: t, sz: [W2, H2], cc: [cx, cy], zz: z, b0: o.b0 || '#3230C8', b1: o.b1 || '#4B47F0', pat: o.pat ?? 1, mul: o.mul || [1, 1, 1], po: o.po || [0, 0], ...(o.frame ? { fc: o.fc || '#FFF8E8' } : {}) }, o); };

// pampas grass, the plant of moon viewing: drawn once per seed into a texture, swayed in the shader. origin = root
const GR = new Map(); function grassTex(sd) {
  if (GR.has(sd)) return GR.get(sd); const w = 760, h = 1500, c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'), R = i => hash(i, 300 + sd); x.strokeStyle = '#fff'; x.lineCap = 'round'; const cx = w * .46, tip = [w * (.56 + .10 * R(1)), h * .10], B = u => { const v = 1 - u, m = [cx - 26 + 40 * R(2), h * .52]; return [v * v * cx + 2 * v * u * m[0] + u * u * tip[0], v * v * h + 2 * v * u * m[1] + u * u * tip[1]]; };
  for (let i = 0; i < 60; i++) { const a = B(i / 60), b = B((i + 1) / 60); x.lineWidth = 7 - 4.6 * i / 60; x.beginPath(); x.moveTo(...a); x.lineTo(...b); x.stroke(); }
  for (let i = 0; i < 5; i++) { const y0 = h * (.98 - .13 * i), s = i % 2 ? 1 : -1, L = 330 + 210 * R(10 + i); x.fillStyle = '#fff'; x.beginPath(); x.moveTo(cx, y0); x.quadraticCurveTo(cx + s * L * .30, y0 - L * .95, cx + s * L * .80, y0 - L * (.55 + .3 * R(20 + i))); x.quadraticCurveTo(cx + s * L * .26, y0 - L * .78, cx + s * 9, y0 - 6); x.fill(); }
  for (let j = 0; j < 15; j++) { const [sx, sy] = B(.60 + .40 * j / 14), s = j % 3 === 0 ? -1 : 1, L = 250 - 9 * j + 60 * R(40 + j), an = -1.25 + .5 * R(60 + j) * s, pt = v => [sx + s * L * (.16 * v + .62 * v * v) + 20 * v, sy - L * (.86 * v - .74 * v * v)]; x.lineWidth = 2; for (let i = 0; i < 30; i++) { const a = pt(i / 30), b = pt((i + 1) / 30); x.beginPath(); x.moveTo(...a); x.lineTo(...b); x.stroke(); if (i > 3) for (let q = 0; q < 4; q++) { const n = i * 7 + q + j * 211, l = (13 + 21 * hash(n, sd)) * (1 - .4 * i / 30), th = an * .3 + (hash(n, sd + 1) - .5) * 1.9 + (s > 0 ? .9 : 2.2); x.lineWidth = 1.5; x.beginPath(); x.moveTo(...a); x.lineTo(a[0] + cos(th) * l, a[1] + sin(th) * l * .9 + 4); x.stroke(); } } }
  const t = new THREE.CanvasTexture(c); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.premultiplyAlpha = false; GR.set(sd, t); return t; }
export const grass = (h, o = {}) => { const w = h * 760 / 1500, m = plate(w, h, `vec2 u=q;float b=q.y*q.y;u.x-=(sin(T*1.15+sd*2.1)*.045+sin(T*2.3+sd*5.)*.012)*b;float a=texture2D(map,u,bias).a*step(0.,u.x)*step(u.x,1.);return vec4(mix(c1,c0,smoothstep(.25,.95,q.y)),a);`, { map: grassTex(o.seed || 0), sd: (o.seed || 0) + (o.ph || 0), bias: o.blur || 0, c0: o.c0 || '#6A5BD8', c1: o.c1 || '#17124A' }, o); m.geometry.translate(0, h / 2, 0); return m; };
export const field = (S, list) => list.map(([x, y, h, seed, o = {}], i) => { const g = grass(h, { seed: seed % 4, ph: i * 1.7, ...o }); g.position.set(x, y, o.z || 0); g.rotation.z = o.r || 0; if (o.flip) g.scale.x = -1; return S.add(g); });
// a thread along any curve: pts in stage px, k = how much of it is drawn. at(s) gives the point and direction s px from the start
export const strand = (keys, w, o = {}) => {
  const N = o.n || 160, pts = new THREE.CatmullRomCurve3(keys.map(p => new THREE.Vector3(p[0], p[1], 0)), false, 'centripetal').getSpacedPoints(N).map(p => [p.x, p.y]), hw = w / 2 + 2, v = [], uv = [], nr = [], ix = []; let L = 0; const D = [0]; for (let i = 1; i <= N; i++) { L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); D.push(L); }
  for (let i = 0; i <= N; i++) { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(N, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, dx = (b[0] - a[0]) / l, dy = (b[1] - a[1]) / l; v.push(pts[i][0] - dy * hw, pts[i][1] + dx * hw, 0, pts[i][0] + dy * hw, pts[i][1] - dx * hw, 0); uv.push(D[i] / L, 1, D[i] / L, 0); nr.push(0, 0, 1, 0, 0, 1); if (i) ix.push(2 * i - 2, 2 * i - 1, 2 * i, 2 * i - 1, 2 * i + 1, 2 * i); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nr, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix);
  const m = new THREE.Mesh(g, mat(`float y=(q.y-.5)*${(2 * hw).toFixed(3)};return vec4(col,aa(abs(y)-${(w / 2).toFixed(3)})*step(q.x,k));`, { col: o.col || '#FFD84A', k: 1 }, o)); m.frustumCulled = false; m.len = L;
  m.at = s => { s = clamp(s, 0, L); let i = 1; while (i < N && D[i] < s) i++; const u = (s - D[i - 1]) / Math.max(1e-6, D[i] - D[i - 1]), a = pts[i - 1], b = pts[i]; return [lerp(a[0], b[0], u), lerp(a[1], b[1], u), Math.atan2(b[1] - a[1], b[0] - a[0])]; }; return m;
};
