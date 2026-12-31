// the cover: one painted picture (she keeps the moon and waits for you to say it), the title in the letters of the film. every layout is a still "shot"
import { TEXT, PT } from '/data.js';
import { THREE, clamp, lerp, hash, sin, cos, exp, PI, TAU, META as SONG } from '../lib/core.js';
import { stage, plate, at, U, al } from '../lib/kit.js';
import { typeset } from '../lib/type.js';
import { lamps, sparks, moon, X } from '../lib/lit.js';
const TITLE = () => [...SONG.title.replace(/（.*$/, '')].map((c, i) => ({ c, i, t: 0 }));
// what she wants to hear is lit like the moon; that she wants to hear it is white with the pink of her cheeks
const LAMP = { font: 'gothic', kana: .95, ext: .13, xdir: [.3, -.95] }, PINK = { font: 'gothic', kana: .97, col: '#FFFFFF', col2: '#FFE6F0', edge: .085, ecol: '#D8437F', xcol: '#7C1D5B', ext: .10, xdir: [.3, -.95] };
const PIC = 'assets/cover/art.png', { face: FC, moon: MO, lamp: LP } = PT.COVER, v2 = a => `vec2(${a.map(v => v.toFixed(1)).join()})`, PX = x => 960 - (1536 - x) * 1.10, PY = y => 540 - y * 1.10;          // the painting fills the frame from its upper right corner
// the painting, k stage px per painted px, its point (ax, ay) at (x, y). left of its edge the blurred garden goes on: its outermost strip, stretched and more and more out of focus. sh: a little darker behind the title. fa: her face, a little lighter
const PAINT = `vec4 f(vec2 p){vec2 a=vec2((p.x-o.x)/k+o.z,o.w-(p.y-o.y)/k);float d=max(0.,-a.x);vec2 u=vec2(a.x<0.?min(d*.36,84.):a.x,a.y)/vec2(1536.,1024.);float b=5.*smoothstep(-70.,110.,-a.x);vec3 c=vec3(0.);if(b>.05){for(int i=0;i<24;i++){float t=float(i)*2.39996,r=sqrt((float(i)+.5)/24.)*b*5.;vec2 v=u+vec2(cos(t)*r/1536.,sin(t)*r/1024.);v.x=abs(v.x);c+=textureLod(map,vec2(v.x,1.-v.y),b*.5).rgb;}c/=24.;}else c=texture2D(map,vec2(u.x,1.-u.y)).rgb;
  {float l=length((a-${v2(LP)})/vec2(86.,84.));c=mix(c,vec3(.085,.075,.20),la*exp(-l*l*l));}
  float fc=exp(-pow(length((a-${v2(FC)})/vec2(250.,215.)),3.));c=pow(c,vec3(.93-.07*fc));float g=dot(c,vec3(.3,.59,.11));c=mix(vec3(g),c,1.07);float q=smoothstep(sh.x,sh.y,p.x);c*=mix(vec3(sh.z,sh.z,sh.z*1.08),vec3(1.),q);return vec4(c,1.);}`;
const paint = (S, k, x, y, ax, ay, sh = [-1000, -200, .66], la = 0) => S.bg(PAINT, { map: X(PIC), k, o: [x, y, ax, ay], sh, la });
const glowAt = (S, x, y, r, k) => S.add(at(plate(r * 8, r * 8, 'float l=length(p)/r;return vec4(c0,exp(-l*1.15)*k*smoothstep(4.,1.6,l));', { c0: '#FFB04A', k, r }, { add: 1 }), x, y));
const motes = (S, n, x0, x1, y0, y1, seed = 5) => { const m = S.add(sparks(n, { col: '#FFC25E' })); for (let i = 0; i < n; i++) m.set(i, lerp(x0, x1, hash(i, seed)), lerp(y0, y1, hash(i, seed + 1)), 2.5 + 5 * hash(i, seed + 2) ** 2, .30 + .5 * hash(i, seed + 3)); m.done(); };
// two columns; the point of the last sign is a small full moon
const title = (S, xa, xb, y, za, zb) => { const s = TITLE(), a = lamps(s.slice(0, 5), { ...LAMP, dir: 'v', size: za, x: xa, y }), b = typeset(s.slice(5), { ...PINK, dir: 'v', size: zb, x: xb, y }); S.add(a.halo, b, a); a.g.forEach(it => a.light(it, 1, .25)); const q = b.g[b.g.length - 1], [dx, dy, dr] = DOT; S.add(at(plate(480, 480, 'float l=length(p);vec3 c=mix(vec3(1.,.93,.62),vec3(1.,.76,.28),smoothstep(-90.,90.,-p.y+p.x*.3));c=mix(c,vec3(.93,.62,.20),.55*(smoothstep(30.,22.,length(p-vec2(-30.,22.)))+smoothstep(20.,13.,length(p-vec2(34.,-26.)))+smoothstep(13.,8.,length(p-vec2(26.,38.)))));c=mix(vec3(.847,.263,.498),c,smoothstep(101.,99.,l));return vec4(c,smoothstep(149.,146.,l));', {}), q.x + dx * q.z, q.y + dy * q.z, 0, dr * q.z / 100)); return { a, b }; };
const DOT = [.002, -.312, .113];
// the Chinese line, its quotation in the gold of the first column; under it who made what
const ZH = TEXT.zh, BY = TEXT.cover, QA = ZH.indexOf('「'), QB = ZH.indexOf('」');
const small = (S, x, y, z, z2, two) => { const g = S.add(typeset(ZH, { font: 'sc', kana: 1, size: z, x, y, col: '#FFF6EC', edge: .11, ecol: '#1A1240' })); g.g.forEach((it, i) => { if (i > QA && i < QB) { it.u.col.value.set(1, .83, .36); } }); (two ? BY.split('　') : [BY]).forEach((c, i) => S.add(typeset(c, { font: 'sc', kana: 1, size: z2, x: x + 1, y: y - z * 1.22 - i * z2 * 1.36, col: '#CFC6F2', edge: .11, ecol: '#1A1240' }))); };
const make = f => info => { const S = stage({ post: { bloom: .42, thr: .86, vig: .14, grain: 0, ca: 0 } }); f(S); return S; };
const wide = (S, la = 0) => { paint(S, 1.10, PX(0), PY(0), 0, 0, [-1000, -200, la ? .66 : .90], la); glowAt(S, PX(MO[0]), PY(MO[1]), 300, .14); motes(S, 18, -430, 60, -400, 120); }, std = S => { paint(S, 1.10, PX(0) - 187, PY(0), 0, 0, [-720, -200, .70], 1); glowAt(S, PX(MO[0]) - 187, PY(MO[1]), 300, .14); motes(S, 10, -330, 0, -380, 160); };
const W = make(S => { wide(S, 1); title(S, -654, -834, 500, 179, 128); small(S, -902, -446, 45, 25); }), N = make(S => { std(S); title(S, -478, -633, 420, 154, 110); small(S, -692, -388, 41, 25, 1); }), C = make(S => wide(S)), D = make(std);
export const SHOTS = [['W', W], ['N', N], ['C', C], ['D', D]].map(([id, make], i) => ({ id, t0: 1000 + i, t1: 1001 + i, make, need: [], maps: [], files: [PIC] }));
