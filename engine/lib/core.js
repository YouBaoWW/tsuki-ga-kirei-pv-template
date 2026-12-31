import * as THREE from '../vendor/three.module.js';
export { THREE };
THREE.ColorManagement.enabled = false;
export const W = 1920, H = 1080, FPS = 60, T0 = .9844, BEAT = .375, BAR = 1.5, END = 151.5;
export const bt = (bar, beat = 0) => T0 + bar * BAR + beat * BEAT;
export const TAU = Math.PI * 2, { sin, cos, abs, floor, PI, exp, pow, min, max, sqrt, atan2, hypot } = Math;
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const lerp = (a, b, u) => a + (b - a) * u;
export const inv = (a, b, x) => clamp((x - a) / (b - a));
export const ss = (a, b, x) => { x = inv(a, b, x); return x * x * (3 - 2 * x); };
export const E = {
  lin: u => u, out: u => 1 - (1 - u) ** 3, out5: u => 1 - (1 - u) ** 5, expo: u => u >= 1 ? 1 : 1 - 2 ** (-10 * u), in3: u => u ** 3, in2: u => u * u,
  io: u => u < .5 ? 4 * u ** 3 : 1 - (2 - 2 * u) ** 3 / 2, back: u => 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2, sine: u => .5 - .5 * cos(PI * u),
};
export const tw = (t, t0, d, e = E.out5) => e(clamp((t - t0) / d));
export const kick = (t, t0, tau = .12) => t < t0 ? 0 : exp(-(t - t0) / tau);
export const spring = (t, t0, f = 2.6, z = 9) => t < t0 ? 0 : 1 - exp(-z * (t - t0)) * cos(TAU * f * (t - t0));
export const hash = (n, s = 0) => { let x = Math.imul((n | 0) ^ Math.imul(s | 0, 0x9e3779b1), 0x85ebca6b); x ^= x >>> 13; x = Math.imul(x, 0xc2b2ae35); x ^= x >>> 16; return (x >>> 0) / 4294967296; };
export const rnd = (n, s, a, b) => a + (b - a) * hash(n, s);
export const wob = (t, s = 0) => sin(t * 1.13 + s * 7.1) * .6 + sin(t * .71 + s * 3.7) * .4;
// monotone cubic through keys [[t,v],...]; v may be a number or an array: one continuous camera curve, no stop-start
export function glide(t, k) {
  const n = k.length, A = Array.isArray(k[0][1]); if (t <= k[0][0]) return k[0][1]; if (t >= k[n - 1][0]) return k[n - 1][1];
  let i = 0; while (t > k[i + 1][0]) i++;
  const f = get => {
    const d = j => (get(j + 1) - get(j)) / (k[j + 1][0] - k[j][0]);
    const m = j => { if (j <= 0) return d(0); if (j >= n - 1) return d(n - 2); const a = d(j - 1), b = d(j); return a * b <= 0 ? 0 : 2 * a * b / (a + b); };
    const h = k[i + 1][0] - k[i][0], u = (t - k[i][0]) / h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * get(i) + (u3 - 2 * u2 + u) * h * m(i) + (3 * u2 - 2 * u3) * get(i + 1) + (u3 - u2) * h * m(i + 1);
  };
  return A ? k[0][1].map((_, c) => f(j => k[j][1][c])) : f(j => k[j][1]);
}
export const hex = h => { const n = parseInt(h.replace('#', ''), 16); return [(n >> 16) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
export const C = { ink: '#120F2A', night: '#1B1650', ultra: '#3230C8', blue: '#4B47F0', wis: '#B9A4F2', pale: '#E3D9FF', paper: '#FBF1DF', cream: '#FFF8E8', moon: '#FFD84A', amber: '#FFB02E', lemon: '#FFF1A6', red: '#F0483E', rose: '#F58BB0', mauve: '#A8589E' };
export const v3 = h => new THREE.Vector3(...(typeof h === 'string' ? hex(h) : h));
export const mixc = (a, b, u) => { a = typeof a === 'string' ? hex(a) : a; b = typeof b === 'string' ? hex(b) : b; return a.map((x, i) => lerp(x, b[i], u)); };

// ---- song data: text comes from the user's LRC at run time, timing.json only has indices and times
export const LEAD = .055;
export const LN = []; export const META = {};
const isG = c => /[\u3040-\u30ff\u4e00-\u9fff]/.test(c);
export async function loadData() {
  const [ja, zh, tm] = await Promise.all([fetch('assets/lyrics/lyrics.lrc').then(r => r.text()), fetch('assets/lyrics/lyrics_zh.lrc').then(r => r.text()), fetch('data/timing.json').then(r => r.json())]);
  META.title = (ja.match(/\[ti:(.*?)\]/) || [])[1] || '';
  const P = s => [...s.matchAll(/^\[(\d+):(\d+\.\d+)\](.*)$/gm)].map(m => [m[1] * 60 + +m[2], m[3].trim()]).filter(x => x[1]);
  const z = P(zh).map(x => (x[1].split(' / ')[1] || '').trim());
  P(ja).forEach(([t, s], i) => {
    const g = tm.lines[i].g, ch = []; let k = 0, gap = false;
    for (const c of s) { if (c === ' ') { gap = true; continue; } const tt = (isG(c) ? g[k++] : c === '(' || c === '「' ? g[min(k, g.length - 1)] : g[max(0, k - 1)]) - LEAD; ch.push({ c, t: tt, s: tt, gap, i: ch.length }); gap = false; }
    LN[i + 1] = { n: i + 1, t, end: tm.lines[i].end, t0: ch[0].t, t1: ch[ch.length - 1].t, ch, zh: z[i] || '' };
  });
}
// cuts = times where a picture ends. a line that finishes less than .30 s before one lands its last words a little early (never more than .17 s)
export function settle(cuts) { for (const l of LN) if (l) { const g = l.ch.filter(x => isG(x.c)), e = g[g.length - 1]; for (const c of cuts) { const d = c - e.s; if (l.n === 5 || d < -.02 || d >= .30) continue; let lim = e.s - min(l.n === 4 ? .25 : .17, .30 - d); for (let i = l.ch.length - 1; i >= 0; i--) { const x = l.ch[i]; if (x.t <= lim) break; x.t = lim; if (isG(x.c) && (!i || l.ch[i - 1].s < x.s)) lim -= .07; } l.t1 = l.ch[l.ch.length - 1].t; } } }
export const lastWord = c => { let m = -9; for (const l of LN) if (l) for (const x of l.ch) if (x.s < c - .02 && x.t > m) m = x.t; return m; };
export const L = n => LN[n];
export const G = n => LN[n].ch.filter(x => isG(x.c));             // sung glyphs only
export const cut = (n, a, b) => LN[n].ch.slice(a, b);             // glyph range of a line, for layouts by index
// which mouth she has while line n is sung: 6 wide open (a, e), 8 small round (i, u, o), rest = closed. read off the glyph that is sounding
const VOW = { a: 'あかさたなはまやらわがざだばぱゃぁ', e: 'えけせてねへめれげぜでべぺぇ', i: 'いきしちにひみりぎじぢびぴぃ', u: 'うくすつぬふむゆるぐずづぶぷゅぅ', o: 'おこそとのほもよろをごぞどぼぽょぉ', n: 'んっー' }, vow = c => { if (c >= '\u30a1' && c <= '\u30f6') c = String.fromCharCode(c.charCodeAt(0) - 96); for (const k in VOW) if (VOW[k].includes(c)) return k; return 'k'; };
export const lips = (n, t, rest = 1) => { const ch = LN[n].ch.filter(x => isG(x.c)); let i = -1; while (i < ch.length - 1 && t >= ch[i + 1].s - .012) i++; if (i < 0) return rest; const a = ch[i].s, b = ch[i + 1] ? ch[i + 1].s : a + .34, d = clamp(b - a, .10, .42), u = (t - a) / d, v = vow(ch[i].c);
  if (v === 'n') return rest; if (v === 'a' || v === 'e') return u < .60 ? 6 : u < .80 ? 8 : rest; if (v !== 'k') return u < .74 ? 8 : rest; return i % 2 ? (u < .34 ? 8 : u < .68 ? 6 : u < .84 ? 8 : rest) : (u < .42 ? 6 : u < .78 ? 8 : rest); };
export const singing = (n, t) => { let o = 0; for (const x of LN[n].ch) if (t >= x.s && t < x.s + .13) o = 1; return o; };
