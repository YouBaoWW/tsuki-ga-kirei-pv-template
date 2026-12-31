// opening, 0:00 - 0:13, one take from one seat on the veranda. you look at the moon; she keeps getting in, a little more each time
import { off, META } from '../lib/art.js';
import { PT, TEXT } from '/data.js';
import { THREE, G, C, META as SONG, BEAT, bt, E, tw, lerp, clamp, ss, kick, glide, hash, sin, cos, exp, PI, TAU } from '../lib/core.js';
import { stage, plate, group, at, U, al, strand, petals } from '../lib/kit.js';
import { typeset } from '../lib/type.js';
import { finder } from '../lib/finder.js';
import { girl, piece, backdrop, lamps, limb, middle, sparks, flint, moon, X, WARM, COOL } from '../lib/lit.js';
import { wall, setWall, ghost } from '../lib/paper.js';
const V = a => new THREE.Vector3(...a);
export const PK = { x: 0, y: -14, s: 1.0875 }, PAPER0 = { mp: [170, 205], mr: 62, mk: .55, lum: .96 };   // where her outline is when the doors shut (screen px), and the paper at that moment
export const veranda = info => {
  const S = stage({ post: { bloom: .8, vig: .34 } }), ZB = -1500, kz = 1 - ZB / S.D, FS = 1.25, LY = (512 - 755) * FS;                         // LY: far edge of the floor
  const bg = S.add(at(backdrop('assets/hi/V_GARDEN.png', FS * kz * 1.06 / 2, { mul: [.6, .6, .85] }), 0, 6, ZB)), MX = -300, MY = 414, R = 178, MZ = ZB + 5;
  const cl = [['CL1', 2.1, -900, 620, 1], ['CL3', 1.7, 1500, 760, 0]].map(([id, k, x, y, fl]) => { const c = S.add(at(piece(id, k, { amb: [.34, .32, .60], fogK: .40, blur: 1.2, flip: fl }), x, y, ZB + 2)); c.home = x; return c; });
  const cord = S.add(at(plate(10, 1800, 'return vec4(c0,aa(abs(p.x)-2.2));', { c0: C.red }), MX, MY + R + 890, MZ)), D = S.add(at(moon(R, { ph: 0, glow: 0, dark: '#1D184F', hot: 0, soft: .001 }), MX, MY, MZ)), M = S.add(at(moon(R, { ph: .085, glow: .5, dark: '#241C5C', hot: .5 }), MX, MY, MZ)); S.tick.push(M.material.uniforms.T);
  // first light: only the rim of the moon, drawn from top to bottom
  const arc = S.add(at(plate(R * 5, R * 5, `float l=length(p),a=atan(p.y,p.x);float on=smoothstep(k0,k0-.16,abs(a-.0)-.0);float u=(1.5708-a)/3.1416;on=smoothstep(k0,k0-.10,clamp(u,0.,1.))*smoothstep(2.5,1.45,abs(a));float w=6.*cos(a)+.6;float d=abs(l-(r-w*.5))-w*.5;float g=exp(-max(d,0.)/14.)*.5+exp(-max(d,0.)/60.)*.22;return vec4(mix(c0,vec3(1.,.99,.93),aa(d)),max(aa(d),g*smoothstep(-.30,.30,cos(a)))*on*k);`, { r: R, k0: 0, k: 1, c0: '#FFD879' }, { add: 1 }), MX, MY, MZ));
  // title: every letter is a small lamp hung in the night sky
  const s = SONG.title.replace(/（.*$/, ''), ch = [...s].map((c, i) => ({ c, i, t: info.t0 + bt(4) + i * BEAT / 2 })), n1 = 6, TS = 121, w = lamps(ch, { font: 'antique', size: TS, rows: [n1, ch.length - n1], x: -46, y: 258, lead: 1.24, track: .03, indent: [0, 40], kana: .92, edge: .03 }); S.add(w.halo, w); const fl = flint(S, ch.map((c, i) => w.g[i]), it => [it.x, it.y, 74], { n: 6 }), by = S.add(typeset(TEXT.artist, { font: 'heavy', size: 25, x: 0, y: 42, col: '#FFE9B8', track: .10, edge: .05 }));
  const pa = S.add(at(petals(40, { size: [16, 42], vel: [-150, -74], box: [3600, 2100, 700], c0: '#FFE6A6', c1: '#E8A24A' }), 0, 60, ZB + 700));
  // she behind the edge of the floor, then the house in front of her
  const f1 = S.add(girl('N01', { x: 0, y: -1400, s: .87, amb: [.30, .27, .56], rim: '#FFE7B0', rimD: [-.2, 1], rimW: 7, rimA: .75, sway: 8 }));
  const front = S.add(piece('V_FRONT', FS, { amb: [.5, .48, .72], wrap: .25 })), fy = LY - off('N01', [0, PT.N01.ledge])[1] * .87 - 4, hg = S.add(at(new THREE.Group(), 0, fy, 0, .87)), [hl, hr] = ['handL', 'handR'].map(k => { const b = PT.N01[k]; return limb(f1, `assets/hi/N01${k === 'handL' ? 'HL' : 'HR'}.png`, b, [(b[0] + b[2]) / 2, PT.N01.ledge]); }), HTOP = -306 - off('N01', [0, PT.N01.top])[1] * 1.52; hg.add(hl, hr);
  const TR = [2, 1, 0].map(k => S.add(at(piece('TRAY' + k, .52, { amb: [.62, .58, .82], wrap: .3 }), 52, -474)));
  const back = S.add(girl('CH_B1', { x: -468, y: -900, s: 1.02, amb: [.12, .10, .28], rim: '#FFD98A', rimD: [.7, .6], rimW: 6, rimA: 0, sway: 9, blur: 1.4 }));
  // the parts of her that get into your view, too close to be in focus
  const horns = S.add(girl('N01', { x: 176, y: -1800, s: 1.52, amb: [.34, .31, .60], rim: '#D9CFFF', rimD: [-.4, 1], rimW: 7, rimA: .5, sway: 10, blur: 3.6 })), vh = S.add(piece('HAND_V', 1.0, { amb: [.62, .56, .80], wrap: .3, blur: 2.2 })), pass = S.add(girl('CH_B1', { x: 3000, y: -60, s: 2.9, amb: [.26, .24, .50], rim: '#CFC4FF', rimD: [.4, 1], rimW: 6, rimA: .4, sway: 14, blur: 4.6 }));
  const fd = S.add(finder(300, 300, { th: 6, len: 54, col: C.moon })), vf = S.add(finder(1700, 900, { th: 5, len: 80 }));
  // paper doors that shut at the end; same pattern and scale as the wall in the next take
  const dl = wall(1500, 1200, { scale: 1.6, off: [0, 0] }), dr = wall(1500, 1200, { scale: 1.6, off: [0, 0] }), doors = [dl, dr].map(q => { const g = S.add(group(q.paper, q.frame)); g.q = q; return g; }), gh = S.add(ghost('SH_N10', 1, { px: 2, f: META.N10.f })); setWall(dl, PAPER0); setWall(dr, PAPER0);
  const pb = S.add(petals(16, { size: [20, 52], vel: [-330, -120], box: [2900, 1700, 500], c0: '#FFEBB8', c1: '#F0A850' })), GUST = [0, 1, 2, 3, 4, 5, 6, 7].map(b => bt(b)), blow = t => t + GUST.reduce((a, b) => a + (t > b ? 1.05 * (1 - exp(-(t - b) / .34)) : 0), 0);
  const T1 = bt(1), T2 = bt(2), T3 = bt(3), T4 = bt(4), T6 = bt(6), tl = bt(6, 1.5), tr = bt(6, 2), tp = bt(6, 2.5), tq = bt(7), tZ = bt(8) - .03, lit0 = bt(0);
  S.fast = t => (t > T3 && t < T3 + 1.1) || (t > 9.4 && t < 10.0) || t > 12.4; S.update = t => {
    const cx = glide(t, [[0, -190], [lit0, -190], [2.42, 0], [5.6, -8], [T4 + .25, 34], [9.4, 46], [9.96, 0], [12.98, 0]]), cy = glide(t, [[0, 262], [lit0, 262], [2.42, -26], [5.6, -14], [T4 + .25, 150], [9.4, 158], [9.96, 2], [12.98, 0]]), cz = glide(t, [[0, 2.5], [lit0, 2.36], [2.42, 1.0], [5.6, 1.035], [T4 + .25, 1.46], [9.4, 1.53], [9.96, 1.22], [12.98, 1.25]]); S.view(cx, cy, cz, .006 * sin(t * 1.1), .02 * sin(t * .5)); const px = (x, y) => [cx + x / cz, cy + y / cz];
    // the light comes on with the band
    const on = tw(t, lit0 - .02, .5, E.out), dawn = .10 * ss(.35, lit0, t) + .90 * on; U(arc, 'k0', 1.12 * tw(t, .19, .66, E.io)); al(arc, 1 - ss(lit0, lit0 + .3, t)); al(M, on); al(D, dawn); al(cord, dawn); U(M, 'glow', .46 + .30 * kick(t, lit0, .5));
    for (const [q, k] of [[pa, 1], [pb, 1]]) { q.material.uniforms.T.value = blow(t); al(q, dawn * (q === pb ? .9 : 1)); }
    const say = middle(w.g.map((it, i) => [it.x, it.y, tw(t, ch[i].t, .15) * (.10 + kick(t, ch[i].t, .4))])), off = 1 - ss(9.40, 9.62, t), T = clamp(say[2], 0, 1.4) * off, lum = .22 + .78 * dawn; U(bg, 'mul', [.74 * lum + .05 * T, .72 * lum + .03 * T, .98 * lum]); al(bg, dawn);
    // focus: it hunts for whatever comes close, then goes back to the moon
    const near = [[T1, 1.30], [T2, 1.20], [T3 + .1, .9]].reduce((a, [b, d]) => Math.max(a, ss(b, b + .12, t) * (1 - ss(b + d * .52, b + d * .86, t))), 0); cl.forEach((c, i) => { c.position.x = c.home + (i % 2 ? -16 : 20) * t; c.lit.al.value = .62 * dawn; c.lamp(0, MX, MY, 260, 700, V([1.0, .86, .58]), .55 * on); }); U(bg, 'blur', 1.5 * near + .9 * ss(tq, tq + .3, t) + .5 * ss(T4, T4 + .4, t) * off); front.lit.blur.value = .7 * near;
    front.lit.amb.value.set(.50 * lum, .48 * lum, .74 * lum); front.lit.al.value = dawn; front.lamp(0, MX * .7, 520, 500, 900, V([.95, .86, .72]), .62 * on); front.lamp(1, say[0], say[1], 260, 620, V(WARM), T * .95); front.lamp(2, -900, -60, 240, 460, V([1.2, .72, .42]), .42 * on);
    // one pudding goes each time she comes past
    const eaten = t < T1 + .55 ? 0 : t < T3 + .50 ? 1 : 2; TR.forEach((q, i) => { q.visible = i === eaten && dawn > .01; q.lit.amb.value.set(.62 * lum, .58 * lum, .82 * lum); q.lit.al.value = dawn; q.lamp(0, MX, 300, 420, 900, V([.95, .86, .72]), .5 * on); });
    // horns
    { const a = tw(t, T1, .24, E.back), b = E.in2(clamp((t - T1 - 1.02) / .24)), look = 26 * sin((t - T1) * 7.2) * ss(T1 + .28, T1 + .4, t) * (1 - ss(T1 + .86, T1 + .98, t)); horns.visible = t > T1 - .02 && t < T1 + 1.28; horns.position.set(176 + look, lerp(HTOP - 550, HTOP, a) - 640 * b - 16 * kick(t, T1 + .75, .1), 0); horns.rotation.z = -.0022 * look; horns.lamp(0, MX, 420, 420, 1200, V([.95, .88, .80]), .55); horns.live(t); }
    // two fingers right in front of the moon
    { const a = tw(t, T2, .26, E.back), b = E.in2(clamp((t - T2 - 1.04) / .22)), k = 1 - a + b, bob = .035 * (kick(t, T2 + .375, .10) + kick(t, T2 + .75, .10)); vh.visible = t > T2 - .02 && t < T2 + 1.28; const [hx, hy] = px(-404, -104); vh.position.set(hx - 900 * k, hy - 1000 * k, 0); vh.rotation.z = .30 * k + .05 * sin(t * 9) * (1 - k) - bob; vh.scale.setScalar((1.20 + bob) / cz); vh.lamp(0, MX * .7, 300, -60, 900, V([1.05, .95, .80]), .5); vh.lamp(1, 300, -300, 600, 1200, V([1.0, .80, .66]), .30); }
    // she walks past, hair first
    { const a = clamp((t - T3 + .04) / 1.12); pass.visible = a > 0 && a < 1; pass.position.set(lerp(-2700, 3400, a - .05 * sin(TAU * a)), -330 + 40 * sin(t * 11), 0); pass.rotation.z = .05 * sin(t * 5.5); pass.lamp(0, MX, 460, 420, 1500, V([.95, .88, .80]), .5); pass.live(t); }
    // title
    w.g.forEach((it, i) => { const k = tw(t, ch[i].t - .02, .12) * off, f = kick(t, ch[i].t, .3); w.place(it, 0, 3 * sin(t * 1.6 + i * .9), 1 + .10 * kick(t, ch[i].t, .12), clamp((t - T4 + .10) / .12) * (1 - ss(9.50, 9.66, t))); w.light(it, k, f); }); w.halo.visible = w.visible = t > T4 - .12 && t < 9.7; fl(t); by.each(it => by.place(it, 0, 0, 1, tw(t, 9.02 + it.i * .012, .16) * (1 - ss(9.46, 9.6, t))));
    // she has sat down next to you. the last letters show you what that dark shape is
    { const a = tw(t, T4 + .42, .46, E.back), b = E.in2(clamp((t - 9.46) / .22)); back.visible = t > T4 + .4 && t < 9.70; back.position.set(-470, lerp(-820, -26, a) - 900 * b + 3 * sin(t * 1.7), 0); back.lit.rimA.value = .85 * clamp(T * 1.1); back.lamp(0, say[0] - 60, say[1] + 150, 120, 640, V([1.15, .86, .58]), T * .66); back.lamp(1, MX * .5, 420, 200, 700, V(COOL), .35); back.live(t); }
    // hand, hand, eyes, all of her
    const a = tw(t, tp, .26), b = tw(t, tq, .24), hide = lerp(lerp(1040, 282, a), 0, b), sy = 1 + .05 * exp(-Math.max(0, t - tq) / .13) * sin(Math.max(0, t - tq) * 24) + (t < tq ? .012 * sin(t * 5) : 0); f1.visible = t > T6 + .3; f1.position.set(4 * sin(t * 2.2) * b, LY + (fy - LY) * sy - hide, 0); f1.scale.set(.87, .87 * sy, 1); f1.live(t);
    [[hl, tl], [hr, tr]].forEach(([h, x]) => { const k = tw(t, x, .20, E.back); h.scale.set(lerp(.8, 1, k), Math.max(.001, k) * (1 + .05 * kick(t, tq, .10)), 1); h.visible = t >= x; h.position.y = h.home[1] - 13 * kick(t, x, .10) * cos((t - x) * 34); }); hg.visible = t > tl;
    f1.lamp(0, 40, -260, 620, 1300, V([1.22, .92, .66]), .86 * tw(t, tq, .3)); f1.lamp(1, MX, 420, -40, 700, V([1.0, .92, .76]), .55); f1.lamp(2, 700, 500, 500, 1200, V(COOL), .4);
    // the frame of your gaze
    const m0 = 1 / (1 + (-MZ) / (S.D / cz)), mx = cx + (MX - cx) * m0, my = cy + (MY - cy) * m0, j = tw(t, tq + .10, .24), tease = 90 * (ss(T1 + .10, T1 + .22, t) * (1 - ss(T1 + .5, T1 + .7, t))), jit = t > tp && t < tq ? .06 * sin(t * 46) : 0, fa = tw(t, 1.95, .2) * (1 - ss(T4 - .3, T4, t)) + tw(t, T6 + .02, .2) * (1 - ss(12.42, 12.56, t)); fd.visible = fa > .01; fd.position.set(lerp(mx + tease * 1.3, f1.position.x, j), lerp(my - tease * 1.8, fy + 4, j), 0); fd.scale.setScalar(lerp(lerp(1.35, 1, tw(t, 1.95, .3)), 1.55, j) / cz * (1 + jit + .06 * near + .05 * kick(t, tq + .3))); U(fd, 'col', j > .5 ? C.rose : C.moon); al(fd, clamp(fa)); vf.position.set(cx, cy, 0); vf.scale.setScalar(1 / cz); al(vf, .75 * clamp(fa));
    // paper doors
    const q = E.in2(clamp((t - 12.46) / (tZ - 12.46))), gap = 2300 * (1 - q) + 14 * kick(t, tZ, .05) * (t > tZ ? 1 : 0); doors.forEach((g, i) => { g.visible = t > 12.44; const sx = (i ? 1 : -1) * (750 + gap / 2); g.position.set(cx + sx / cz, cy, 0); g.scale.setScalar(1 / cz); const o = [-3360 + (sx) / 1.6, 0]; for (const m of [g.q.paper, g.q.frame]) m.material.uniforms.woff.value.set(i ? -3360 + 750 / 1.6 : -3360 - 750 / 1.6, 0); setWall(g.q, { mp: [-3360 + PAPER0.mp[0] / 1.6 - (i ? 1 : -1) * gap / 3.2, PAPER0.mp[1] / 1.6] }); });
    gh.visible = t > 12.44; { const [gx, gy] = [f1.position.x, f1.position.y]; gh.put(gx, gy, 2.2, .80); gh.scale.setScalar(.87); gh.u.clip.value.set(cx - gap / 2 / cz, cx + gap / 2 / cz); }
  };
  return S;
};
