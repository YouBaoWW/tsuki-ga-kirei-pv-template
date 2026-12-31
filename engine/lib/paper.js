// the paper doors of the house, and shadows on them. everything is measured in wall units, so the same wall can be seen from near or far
import { OPT } from '/data.js';
import { THREE, v3 } from './core.js';
import { LIB } from './glsl.js';
import { plate, group, U } from './kit.js';
import { META } from './art.js';
import { X } from './lit.js';
export const PW = 480;                                                       // one door: 480 wide, 4 x ... panes
// paper lit from outside. mp = where the moon stands behind it, lum = how much light comes through
const PAPER = `float n=fbm(vec2(w.x*.021,w.y*.0065))*.5+vn(w*.33)*.12;float d=length((w-mp)/vec2(1.25,1.));vec3 c=mix(c1,c0,exp(-d*d/420000.));float m=length(w-mp);c=mix(c,cm,mk*smoothstep(mr*1.32,mr*.80,m));c+=cm*.16*mk*exp(-m/(mr*1.7));c*=(.92+.14*n)*lum*mix(vec3(.50,.45,1.05),vec3(1.),clamp(lum,0.,1.));`;
const PU = { mp: [0, 200], mr: 70, mk: .8, lum: 1, c0: '#EFEAFF', c1: '#8C80D4', cm: '#FFF0B4' };
const FRAME = `float gx=mod(w.x+${PW / 2}.,${PW}.)-${PW / 2}.;float st=aaw(abs(gx)-11.,.7);float mx=mod(w.x+${PW / 8}.,${PW / 4}.)-${PW / 8}.;float l=max(aaw(abs(mx)-2.4,.7),aaw(abs(mod(w.y+55.,110.)-55.)-2.4,.7));float seam=aaw(abs(gx)-1.,.7);`;
const WOOD = `vec3 wd=mix(k1,k0,vn(vec2(w.x*.42,w.y*.013))*.6);`;
const kc = { k0: '#4B3A5E', k1: '#211830' };
// a stretch of closed doors as one sheet: paper below, frame on top, so shadows can lie between them. scale/off place the wall in the stage
export const wall = (w, h, o = {}) => { const s = o.scale || 1, ox = o.off ? o.off[0] : 0, oy = o.off ? o.off[1] : 0, W = `vec2 w=p/${s.toFixed(4)}+woff;`; return { paper: plate(w, h, W + PAPER + 'return vec4(c,1.);', { ...PU, ...(o.u || {}), woff: [ox, oy] }), frame: plate(w, h, W + FRAME + WOOD + `float a=max(l*.84,st);vec3 c=mix(k2,wd*(.35+.75*lum),st);c*=1.-.7*seam;return vec4(c,a);`, { ...kc, k2: '#3A2F5C', lum: 1, woff: [ox, oy] }) }; };
export const setWall = (q, k) => { for (const n in k) { if (q.paper.material.uniforms[n]) U(q.paper, n, k[n]); if (q.frame && q.frame.material.uniforms[n]) U(q.frame, n, k[n]); } };
// one door on its own, x = its place on the wall: same pattern, can turn round its middle
export const door = (x, h, o = {}) => { const W = `vec2 w=p+vec2(${x.toFixed(1)},0.);`, E = `float e=aaw(max(abs(p.x)-${PW / 2 - 2}.,abs(p.y)-${(h / 2).toFixed(1)}),.7);`; const paper = plate(PW, h, W + PAPER + E + 'return vec4(c,e);', { ...PU, ...(o.u || {}) }), frame = plate(PW, h, W + FRAME + WOOD + E + `st=max(st,aaw(-(abs(p.y)-${(h / 2 - 16).toFixed(1)}),.7));float a=max(l*.84,st);vec3 c=mix(k2,wd*(.35+.75*lum),st);return vec4(c,a*e);`, { ...kc, k2: '#3A2F5C', lum: 1 }); return { paper, frame }; };
// the shadow of a drawing (or of a cut-out shape): bl = distance from the paper as blur in art px, k = depth
const GF = `${LIB}
varying vec2 q;varying vec2 sp;uniform sampler2D map;uniform vec3 col;uniform vec2 size;uniform float bl,k,al,inv;uniform vec2 clip;
float A(vec2 u,float l){vec4 c=textureLod(map,u,l);float a=c.a;return a*step(0.,u.x)*step(u.x,1.)*step(0.,u.y)*step(u.y,1.);}
void main(){float a=0.;float L=max(0.,log2(max(bl,.5))-.4);if(bl<1.2)a=A(q,0.);else{for(int i=0;i<16;i++){float f=float(i)+.5,r=sqrt(f/16.)*bl,t=f*2.39996;a+=A(q+vec2(cos(t),sin(t))*r/size,L);}a/=16.;}
 float g=clip.y>clip.x?1.-smoothstep(clip.x,clip.x+2.,sp.x)*smoothstep(clip.y,clip.y-2.,sp.x):1.;a*=k*al*g;gl_FragColor=vec4(col*a,a);}`;
export const ghost = (id, s, o = {}) => { const M = META[id], t = X(o.url || `assets/hi/${id}.png`), w = M ? M.w : t.image.width / (o.px || 1), h = M ? M.h : t.image.height / (o.px || 1), f = M ? M.f : (o.f || [w / 2, h / 2]); const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { map: { value: t }, size: { value: new THREE.Vector2(w, h) }, col: { value: v3(o.col || '#33297E') }, bl: { value: 0 }, k: { value: .92 }, al: { value: 1 }, inv: { value: 0 }, clip: { value: new THREE.Vector2(0, 0) } }, vertexShader: 'varying vec2 q;varying vec2 sp;void main(){q=uv;vec4 m=modelMatrix*vec4(position,1.);sp=m.xy;gl_Position=projectionMatrix*viewMatrix*m;}', fragmentShader: GF })); m.frustumCulled = false; m.position.set(w / 2 - f[0], f[1] - h / 2, 0); if (OPT.empty && /^SH_(N10|P14)$/.test(id)) m.visible = false; const g = group(m); g.scale.setScalar(s); g.u = m.material.uniforms; g.put = (x, y, bl = 0, k = .92, r = 0) => { g.position.set(x, y, 0); g.u.bl.value = bl; g.u.k.value = k; g.rotation.z = r; g.visible = k > .003; }; return g; };
// rain as shadows: slanted streaks sliding down the paper
export const rain = (w, h, o = {}) => plate(w, h, `vec2 v=rot(.24)*(p+vec2(ox,0.));float a=0.;for(int i=0;i<3;i++){float f=float(i);vec2 g=vec2(34.+17.*f,430.+130.*f);float id=floor(v.x/g.x);float r=h11(id*1.7+f*31.);float y=v.y+T*(1250.+420.*r)*(1.-.12*f)+r*977.;float k=fract(y/g.y);float sx=abs(fract(v.x/g.x)-.5-(r-.5)*.6)*g.x;float len=.16+.18*h11(id*3.1+f);a=max(a,step(.42,h11(id*2.3+f*7.))*aaw(sx-(1.5+.5*f),1.1)*smoothstep(0.,len*.5,k)*smoothstep(len,len*.5,k)*(1.-.22*f));}return vec4(c0,a*k0);`, { c0: '#3A2F88', k0: 0, ox: 0 }, o);
