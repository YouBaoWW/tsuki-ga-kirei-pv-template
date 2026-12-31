// 2:13 - 2:15. the moon bursts, and it was made of words: one firework for every one she sings, over the pond where the two of you sit
import { THREE, G, C, E, T0, BEAT, tw, lerp, clamp, ss, kick, glide, hash, sin, cos, exp, PI, TAU } from '../lib/core.js';
import { stage, plate, group, at, U, al, petals } from '../lib/kit.js';
import { typeset } from '../lib/type.js';
import { girl, lamps, middle, sparks, moon, WARM, COOL } from '../lib/lit.js';
export const FACE = { x: 0, y: 72, s: 1.60 };                                       // where her face is when she breathes on the lens: the next picture starts from there
import { nightBg } from '../lib/night.js';
import { words, sung } from '../lib/words.js';
import { scene } from './fall.js';
import { SKY0, T_UNDER } from './under.js';
import { fog } from '../lib/glass.js';
const V = a => new THREE.Vector3(...a), abs = Math.abs, P = (t, a, d) => clamp((t - a) / d);
export const T_BURST = 135.36;
// a chrysanthemum: three shells of rays, each with a burning tip and a tail that falls behind. u = seconds since it opened
const RAYS = `if(u<=0.)return vec4(0.);vec2 v=p;v.y=(v.y-off)*fy;v.x+=rip*(sin(p.y*.09+T*6.)*.6+(vn(vec2(p.y*.12,T*3.))-.5)*1.4);v.y+=95.*u*u*smoothstep(0.,R,length(v));float l=length(v),a=atan(v.y,v.x)/TAU+.5;vec3 o=vec3(0.);for(int j=0;j<3;j++){float fj=float(j),N=22.+13.*fj,x=a*N+fj*.37+seed;float id=floor(x),f=fract(x)-.5,h=h11(mod(id,N)*7.3+seed*3.1+fj*17.),h2=h11(mod(id,N)*3.7+seed+fj*5.);float Rj=R*(.50+.24*fj)*(.84+.30*h),e=1.-exp(-u*(4.6-.7*fj)),tip=Rj*e,len=Rj*(.62*exp(-u*2.0)+.07);float w=(f-(h2-.5)*.55)*TAU/N*l;float tw=mix(1.,.45+.55*sin(T*34.+id*9.),smoothstep(.35,.9,u));float tail=smoothstep(tip-len,tip,l)*step(l,tip+1.)*exp(-w*w/(2.*wd*wd));float head=exp(-((l-tip)*(l-tip)+w*w)/(2.*sz*sz))*1.5;o+=mix(c0,c1,clamp(l/max(Rj,1.)*1.15-.1,0.,1.))*(tail*.85+head)*tw;}
  float core=exp(-l/(46.+240.*u))*exp(-u*7.)*2.*co;o+=c0*core;float fd=exp(-u*1.05)*smoothstep(2.3,1.5,u)*1.35;o*=fd*k;float A=clamp(max(o.r,max(o.g,o.b)),0.,1.);return vec4(o/max(A,1e-3),A);`;
const PAL = [['#FFF4CC', '#FFB23E'], ['#FFE9F0', '#FF7FA8'], ['#FFF6DC', '#FFC84A'], ['#EFE6FF', '#9C86FF'], ['#FFF4CC', '#FF9A3C']];
export const burst = info => {
  const S = stage({ post: { bloom: .84, thr: .78, vig: .30 } }), t0 = info.t0, l = G(42), N = l.length, POS = l.map((_, i) => i < 5 ? [[-640, 236], [-322, 384], [6, 226], [330, 388], [646, 240]][i] : [(i - 7.5) * 226, -22 + (i % 2 ? 26 : -14)]), RAD = l.map((_, i) => i < 5 ? 600 : 350), HZ = -352;
  const nb = nightBg(S, { cen: [0, 200], br: .92, sk: .8 }), glows = l.map((_, i) => S.add(plate(2200, 2200, 'float l=length(p);return vec4(c0,(exp(-l/300.)*.5+exp(-l/800.)*.28)*k*smoothstep(1090.,500.,l));', { c0: PAL[i % 5][1], k: 0 }, { add: 1 })));
  const rays = l.map((_, i) => { const R = RAD[i], q = S.add(at(plate(R * 2.5, R * 2.5, RAYS, { u: 0, R, seed: i * 3.7, k: 1, c0: PAL[i % 5][0], c1: PAL[i % 5][1], wd: i < 5 ? 2.7 : 2.0, sz: i < 5 ? 6.6 : 5.0, off: 0, fy: 1, rip: 0, co: 1 }, { add: 1 }), ...POS[i])); return q; });
  const wb = S.add(words(sung(1, 41))), M = wb.N, hz0 = S.add(at(plate(3000, 2400, 'float l=length(p);return vec4(c0,(exp(-l/330.)*.62+exp(-l/900.)*.36)*k*smoothstep(1190.,560.,l));', { c0: '#FF9E3E', k: .62 }, { add: 1 }), SKY0.x, SKY0.y, 0, .5)), MO = S.add(moon(SKY0.r, { ph: .5, glow: .5, hot: .05 }));
  // the garden wall, small and dark, and the pond that gives everything back
  const bk = S.add(at(scene('assets/hi/POND.png', .56, { mul: [.62, .56, .86], blur: .4, top: .46 }), 0, HZ + 106)), wt = S.add(at(plate(4200, 520, 'float w=260.-p.y;float k=w/300.;float s=vn(vec2(p.x*.006/(k*.7+.25),w*.05/(k*.6+.3)+T*.7));vec3 c=mix(c0,c1,smoothstep(0.,1.,k))+c2*smoothstep(.55,.72,s)*.16;return vec4(c,smoothstep(0.,3.,w));', { c0: '#2A2570', c1: '#100D3A', c2: '#7A74E4' }), 0, HZ - 260)), mir = l.map((_, i) => { const R = RAD[i]; return S.add(at(plate(R * 2.5, 520, RAYS.replace('return vec4(o/max(A,1e-3),A);', 'float cut=smoothstep(.30,.62,vn(vec2(p.x*.010+3.,p.y*.10-T*1.8)));return vec4(o/max(A,1e-3),A*cut*.50*smoothstep(260.,250.,p.y));'), { u: 0, R, seed: i * 3.7, k: 1, c0: PAL[i % 5][0], c1: PAL[i % 5][1], wd: 3.4, sz: 7.0, off: 0, fy: -4.2, rip: 15, co: .15 }, { add: 1 }), POS[i][0], HZ - 260)); });
  const f = S.add(girl('CH_B1', { x: 250, y: -300, s: .58, amb: [.20, .17, .40], rim: '#FFE2B0', rimD: [0, 1], rimW: 9, rimA: .9, sway: 9 }));
  const w = lamps(l, { size: 200, x: 0, y: 0, kana: .95, ext: .10, xdir: [.3, -.95] }); w.g.forEach((it, i) => { it.x = POS[i][0]; it.y = POS[i][1]; }); S.add(w.halo, w);
  const ash = S.add(sparks(160, { col: '#FFD28A' })), cl = S.add(girl('P27', { ext: 90, x: 0, y: -1400, s: FACE.s, amb: [.42, .36, .66], rim: '#FFE2A2', rimD: [0, 1], rimW: 9, rimA: .8, sway: 8 })), fg = fog(S);
  S.fast = t => t < 133.0 || (t > 135.05);
  S.update = t => {
    const see = E.io(P(t, 132.90, .85)), cx = 8 * sin(t * .9), cy = lerp(0, -14, see) + 10 * sin(t * .7), z = lerp(1.0, .985, see) * (1 + .03 * ss(133.8, 135.3, t)) + l.reduce((a, q, i) => a + (t > q.t ? (i < 5 ? .022 : .010) * exp(-(t - q.t) / .09) : 0), 0), roll = .008 * sin(t * 1.1); S.view(cx, cy, z, roll, 0); U(nb, 'cam', [cx * .4, cy * .4 + 0]); U(nb, 'zm', z);
    // land and water slide up into the picture once the first one has gone off
    const dn = -640 * (1 - see); { const k = .62 * (1 - ss(t0, t0 + .32, t)); U(hz0, 'k', k); hz0.visible = k > .002; } bk.position.y = HZ + 106 + dn; wt.position.y = HZ - 260 + dn; const fl = l.map((q, i) => t > q.t ? exp(-(t - q.t) / (i < 5 ? .42 : .30)) * (i < 5 ? 1 : .55) : 0), sum = clamp(fl.reduce((a, b) => a + b, 0), 0, 1.8); U(bk, 'mul', [.50 + .22 * sum, .46 + .16 * sum, .78 + .16 * sum]);
    l.forEach((q, i) => { const u = t - q.t + .012, y = POS[i][1], on = u > 0 && u < 2.3; rays[i].visible = mir[i].visible = on; U(rays[i], 'u', Math.max(0, u)); U(mir[i], 'u', Math.max(0, u)); mir[i].position.y = HZ - 260 + dn; U(mir[i], 'off', 260 - (y - HZ) / 4.2); at(glows[i], POS[i][0], y, 0, i < 5 ? 1 : .6); U(glows[i], 'k', fl[i] * .62); glows[i].visible = fl[i] > .01; });
    // the little moon goes up a last bit and is the first to open
    const mu = P(t, t0, l[0].t - t0); at(MO, SKY0.x + (POS[0][0] - SKY0.x) * mu, SKY0.y + (POS[0][1] - SKY0.y) * mu, 0, 1 + .25 * mu); al(MO, t < l[0].t + .02 ? 1 : 0);
    // every spark is a word of the song
    for (let g = 0; g < M; g++) { const b = g % (5 * 2 + 6), i = b < 10 ? b >> 1 : b - 5, u = t - l[i].t - .02, h = k => hash(g, k); if (u <= 0) { wb.set(g, 0, 0, 0, 1, 0, 0, 0); continue; } const a = h(1) * TAU, R = RAD[i] * (.40 + .72 * Math.sqrt(h(2))), e = 1 - exp(-u * 3.5), x = POS[i][0] + cos(a) * R * e + 14 * sin(t * 1.7 + g) * u, y = POS[i][1] + sin(a) * R * e - 74 * u * u * (.6 + .8 * h(3)), s = (25 + 23 * h(4)) * lerp(.35, 1, clamp(u * 5)), lf = 1.7 + 1.2 * h(5), A = clamp(u * 9) * (1 - ss(lf * .6, lf, u)); wb.set(g, x, y, 0, s, .8 * sin(u * 2.3 + g) * clamp(u), .62 + .38 * sin(t * (6 + 6 * h(6)) + g), A * .92); } wb.done();
    w.g.forEach((it, i) => { const a = tw(t, it.t - .02, .22, E.back), big = i < 5; w.place(it, 0, 5 * sin(t * 1.5 + i * 1.3) - 10 * Math.max(0, t - it.t), (big ? 1 : .70) * lerp(.15, 1, a) * (1 + .14 * kick(t, it.t, .12)), clamp(a * 3), (1 - clamp(a)) * .5 * (i % 2 ? 1 : -1) + .02 * sin(t * 1.3 + i)); w.light(it, 1, kick(t, it.t, .45)); });
    // she sits there and looks up; every flash runs along her edge
    const m = middle(l.map((q, i) => [POS[i][0], POS[i][1], fl[i]])); f.position.set(250, lerp(-900, -318, see) + 4 * sin(t * 1.6), 0); f.lit.rimA.value = .35 + .55 * clamp(sum); f.lit.rimD.value.set(clamp((m[0] - 210) / 700, -.8, .8), 1).normalize(); f.lamp(0, m[0], m[1] + 200, 200, 1100, V([1.25, .95, .62]), .55 * clamp(m[2], 0, 1.2)); f.lamp(1, -900, 400, 500, 1300, V(COOL), .30); f.live(t);
    for (let i = 0; i < 160; i++) { const h = k => hash(i, k), j = i % N, u = t - l[j].t - .25 - .5 * h(1), lf = .8 + .9 * h(2); if (u <= 0 || u > lf) { ash.set(i, 0, 0, 1, 0); continue; } const a = h(3) * TAU, R = RAD[j] * (.35 + .6 * h(4)); ash.set(i, POS[j][0] + cos(a) * R + 10 * sin(t * 3 + i), POS[j][1] + sin(a) * R - 60 * u - 130 * u * u, 2.5 + 4 * h(5), sin(PI * u / lf) * (.5 + .5 * sin(t * 30 + i * 3)) * .9); } ash.done();
    // she comes right up to the lens and breathes on it
    const up = tw(t, 134.98, .24, u => 1 + 1.5 * (u - 1) ** 3 + .5 * (u - 1) ** 2); cl.visible = t > 134.97; cl.position.set(FACE.x, lerp(-1500, FACE.y, up), 0); cl.scale.setScalar(FACE.s); cl.rotation.z = .10 * (1 - clamp(up)); cl.lit.blur.value = 3.2 * (1 - ss(135.10, 135.26, t)); cl.lamp(0, 0, 700, 300, 1300, V([1.2, .95, .66]), .55); cl.lamp(1, -900, 300, 500, 1300, V(COOL), .4); cl.live(t);
    { const b = E.in2(P(t, 135.18, .18)); fg.set(b > 0 ? .97 : 0, ss(135.29, 135.355, t), 50, -80, 30 + 2100 * b, 20 + 1700 * b); }
  };
  return S;
};
