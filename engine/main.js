// the film as one function of song time: film.draw(t). nothing is remembered between two frames
import { OPT } from '/data.js';
import { edges } from './lib/edges.js';
import { THREE, FPS, LN, loadData, settle, clamp } from './lib/core.js';
import { Film } from './lib/gl.js';
import { need } from './lib/art.js';
import { load } from './lib/lit.js';
const Q = new URLSearchParams(location.search), COVER = Q.get('cover'), { SHOTS } = await import(COVER ? './shots/cover.js' : './shots/shots.js'), w = +(Q.get('w') || 960), n = +(Q.get('n') || 4), canvas = document.querySelector('#frame'); canvas.width = w; canvas.height = w * 9 / 16;
let R; const built = new Map(), TL = SHOTS.map((s, i) => ({ ...s, i, dur: s.t1 - s.t0 })), idx = t => { for (let i = 0; i < TL.length; i++) if (t < TL[i].t1) return i; return TL.length - 1; };
const get = i => { if (!built.has(i)) { const d = TL[i]; try { const S = d.make(d); S.id = d.id; built.set(i, S); } catch (e) { e.message = d.id + ': ' + e.message; throw e; } } return built.get(i); };
const PLATE = '#F', GL = ['assets/fonts/'];
function plan(t) {
  const A = get(idx(t + 1e-4)), P = { A, post: { ...A.post } };
  if (!COVER) for (const l of LN) if (l && l.zh && l.n <= 46) { const s = l.t - .06, x = Math.min(l.end, l.t + 5.2) - .02; if (t >= s && t < x) P.sub = { s: l.zh, a: Math.min(clamp((t - s) / .1), clamp((x - t) / .1)) }; }
  return P;
}
const film = window.film = {
  TL, plan, LN,
  edges(prof, step) { return edges(this, get, prof, step, () => say('beat')); },
  async init() {
    await loadData(); LN[20].end = 72.44; LN[21].end = 77.52; settle([15.20, 18.34, 39.16, 42.67, 48.80, 51.24, 54.42, 111.28, 123.04, 126.44, 135.06]); const fs = [['"Dela Gothic One"', 'DelaGothicOne-Regular.ttf'], ['"Zen Kaku Gothic New"', 'ZenKakuGothicNew-Black.ttf'], ['"Zen Antique"', 'ZenAntique-Regular.ttf'], ['"Klee One"', 'KleeOne-Regular.ttf'], ['"Yuji Syuku"', 'YujiSyuku-Regular.ttf'], ['"Noto Sans SC"', 'NotoSansSC-Variable.ttf']];
    await Promise.all(fs.map(async ([n, f]) => { const x = new FontFace(n.replace(/"/g, ''), `url("/assets/fonts/${f}")`, { weight: '100 900' }); document.fonts.add(await x.load()); }));
    await document.fonts.load('800 40px "Shippori Mincho B1"', LN.filter(Boolean).map(l => l.ch.map(c => c.c).join('')).join('') + '「」、。！？?!()'); await document.fonts.ready; R = this.R = new Film(canvas, w, n); return R.gpu;
  },
  async prep(a, b) { const s = new Set(), f = new Set(OPT.halo ? ['assets/hi/HALO.png'] : []); for (let i = idx(a); i <= idx(b); i++) { TL[i].need.forEach(x => s.add(x)); TL[i].files.forEach(x => f.add(x)); TL[i].maps.forEach(m => { f.add(`assets/maps/${m}_n.png`); if (!/^(CL|ROOF|V_|HAND|TRAY|CUP|LANT|PALM)/.test(m)) f.add(`assets/maps/${m}_r.png`); }); } await Promise.all([need(s), ...[...f].map(load)]); return s.size; },
  draw(t) { R.frame(t, plan); }, shotOf(id) { return get(TL.findIndex(d => d.id === id)); },
  async still(t, type = 'image/png') { this.draw(t); R.show(); return await new Promise(r => canvas.toBlob(r, type, .92)); },
  async sheet(ts, cols, cw, out) { const ch = cw * 9 / 16, c = document.createElement('canvas'); c.width = cols * cw; c.height = Math.ceil(ts.length / cols) * ch; const x = c.getContext('2d'); x.font = '600 15px Consolas'; for (let i = 0; i < ts.length; i++) { this.draw(ts[i]); R.show(); const X = (i % cols) * cw, Y = Math.floor(i / cols) * ch; x.imageSmoothingQuality = 'high'; x.drawImage(canvas, X, Y, cw - 2, ch - 2); const s = `${ts[i].toFixed(2)} ${TL[idx(ts[i] + 1e-4)].id}`; x.fillStyle = 'rgba(0,0,0,.65)'; x.fillRect(X, Y, s.length * 8.6 + 6, 19); x.fillStyle = '#FFE98A'; x.fillText(s, X + 4, Y + 14); } const b = await new Promise(r => c.toBlob(r, 'image/jpeg', .9)); await fetch(out, { method: 'POST', body: b }); return [c.width, c.height]; },
  async audit(step = 1 / 30) {
    const src = new Map(); LN.forEach(l => l && l.ch.forEach((c, i) => src.set(c, [l.n, i, c]))); const seen = new Map(), over = {}, cv = document.createElement('canvas').getContext('2d'); cv.font = '600 40px "Noto Sans SC"'; const v = new THREE.Vector3(), isG = c => /[\u3040-\u30ff\u4e00-\u9fff]/.test(c);
    for (let i = 0; i < TL.length; i++) { const d = TL[i]; await this.prep(d.t0 + .01, d.t1 - .01); const S = get(i), last = new Map(); S.txt.value = 1;
      for (let t = d.t0; t < d.t1; t += step) { S.time(t); S.ft = t; S.update(t); S.scene.updateMatrixWorld(true); S.cam.updateMatrixWorld(); S.cam.updateProjectionMatrix(); let sub = null; for (const l of LN) if (l && l.zh && t >= l.t && t < Math.min(l.end, l.t + 5.2) - .1) sub = l; const w = sub ? cv.measureText(sub.zh).width / 2 + sub.zh.length * 1.5 : 0;
        S.scene.traverse(m => { const u = m.material && m.material.uniforms; if (!u || !u.xl || !m.userData.src) return; let a = u.al.value; for (let q = m; q; q = q.parent) if (!q.visible) a = 0; if (a < .5) { last.delete(m); return; } m.getWorldPosition(v); const sc = m.getWorldScale(new THREE.Vector3()); v.project(S.cam); const x = v.x * 960, y = v.y * 540, dist = S.D / Math.max(1, S.cam.position.distanceTo(m.getWorldPosition(new THREE.Vector3()))), h = Math.abs(sc.y) * dist, hx = Math.abs(sc.x) * dist; if (Math.abs(x) > 955 || Math.abs(y) > 535) { last.delete(m); return; } const o = last.get(m), sp = o ? Math.hypot(x - o[0], y - o[1]) / step : 0; last.set(m, [x, y]);
          const id = src.get(m.userData.src); if (id && isG(id[2].c) && t >= d.t0) { const k = id[0] + '.' + id[1], r = seen.get(k) || { first: t, read: 0, t: id[2].t }; if (sp < 700) r.read += step; seen.set(k, r); }
          if (sub && t >= d.t0 && y - h * .43 < -452 && y + h * .43 > -506 && Math.abs(x) - hx * .43 < w) { const k = d.id; (over[k] = over[k] || { n: 0, g: new Set(), low: 0 }).n++; over[k].g.add(m); over[k].low = Math.max(over[k].low, Math.min(-452 - (y - h * .43), 54)); } }); } }
    const late = {}, short = {}, miss = {}; LN.forEach(l => { if (l && l.n <= 46) l.ch.forEach((c, i) => { if (!isG(c.c)) return; const r = seen.get(l.n + '.' + i); if (!r) { (miss['L' + l.n] = miss['L' + l.n] || []).push(i); return; } if (r.first - c.t > .12) (late['L' + l.n] = late['L' + l.n] || []).push([i, +(r.first - c.t).toFixed(2)]); if (r.read < .30) (short['L' + l.n] = short['L' + l.n] || []).push([i, +r.read.toFixed(2)]); }); });
    return { over: Object.entries(over).map(([k, o]) => `${k}: ${(o.n * step / o.g.size).toFixed(2)}s x${o.g.size} glyphs, ${o.low.toFixed(0)}px deep`), late, short, miss };
  },
  // [id, first, last] of every appearance of a drawing
  async seen(step) {
    const o = {}, v = new THREE.Vector3(); for (let i = 0; i < TL.length; i++) { const d = TL[i]; await this.prep(d.t0 + .01, d.t1 - .01); const S = get(i); await say('beat'); for (let t = d.t0 + .02; t < d.t1; t += step) { S.time(t); S.ft = t; S.update(t); S.scene.updateMatrixWorld(true); S.scene.traverse(g => { if (!g.isFigure || !g.lit) return; for (let q = g; q; q = q.parent) if (!q.visible) return; if (g.lit.al.value < .1) return; v.setFromMatrixPosition(g.matrixWorld).project(S.cam); if (Math.abs(v.x) > 1.5 || Math.abs(v.y) > 1.6) return; const l = o[g.art] = o[g.art] || [], e = l[l.length - 1]; if (e && t - e[1] < step * 2.5) e[1] = +t.toFixed(2); else l.push([+t.toFixed(2), +t.toFixed(2)]); }); } } return o;
  },
  async batch(start, i0, cnt, out) { const z = R.nv.width * R.nv.height * 4, buf = new Uint8Array(z * cnt); for (let i = 0; i < cnt; i++) { this.draw(start + (i0 + i) / FPS); R.nv12(buf.subarray(i * z, (i + 1) * z)); } const r = await fetch(out, { method: 'POST', body: buf }); if (!r.ok) throw Error('sink'); return cnt; },
};
// a headless run: the job comes from the server. video: frames for the encoder. sheet: contact sheets. still: single pictures. seen: which drawings are on screen when. edges: see edges()
const say = (k, s = '') => fetch('/_' + k, { method: 'POST', body: String(s) });
async function runJob() {
  canvas.addEventListener('webglcontextlost', () => say('fail', '显卡中断了页面的画面（CONTEXT_LOST）')); const ce = console.error; console.error = (...a) => { ce(...a); say('fail', a.join(' ').slice(0, 1500)); };
  try {
    const g = await film.init(), j = await fetch('/_job').then(r => r.json()); if (/swiftshader|basic render/i.test(g) && !j.soft) throw Error('浏览器没有用上显卡：' + g); let out = g;
    if (j.type === 'video') for (let i = 0; i < j.N; i += j.B) { const c = Math.min(j.B, j.N - i); await film.prep(j.st + i / FPS, j.st + (i + c) / FPS); await film.batch(j.st, i, c, '/_v'); }
    else if (j.type === 'sheet') for (const q of j.list) { for (const t of q.ts) { await film.prep(t, t); await say('beat'); } await film.sheet(q.ts, q.cols, q.cw, '/_save/' + q.out); }
    else if (j.type === 'still') for (const [t, o] of j.list) { await film.prep(t, t); const b = await film.still(t, /\.jpg$/.test(o) ? 'image/jpeg' : 'image/png'); await fetch('/_save/' + o, { method: 'POST', body: b }); }
    else if (j.type === 'seen') out = JSON.stringify(await film.seen(j.step || .1));
    else if (j.type === 'edges') out = JSON.stringify(await film.edges(j.prof, j.step));
    else if (j.type === 'audit') out = JSON.stringify(await film.audit());
    await say('done', out);
  } catch (e) { say('fail', e && e.stack || e); }
}
if (Q.get('job')) runJob(); else film.init().then(g => { window.filmReady = g; parent !== window && parent.postMessage('film-ready', location.origin); }, e => { window.filmError = String(e && e.stack || e); console.error(window.filmError); });
