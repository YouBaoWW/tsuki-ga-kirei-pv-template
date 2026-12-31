// where does the straight cut border of a drawing come into the picture? every frame, only the geometry, nothing is painted.
// prof = { id: { l|r|t|b: [[from, to], ...] } }: the solid stretches along the four borders of each drawing, in px of the drawing
import { THREE, FPS } from './core.js';
export async function edges(film, get, prof, step = 1, beat = () => 0) {
  const all = [], V = new THREE.Vector3();
  for (let i = 0; i < film.TL.length; i++) {
    const d = film.TL[i]; await film.prep(d.t0 + .01, d.t1 - .01); await beat(); const S = get(i);
    for (let f = Math.ceil(d.t0 * FPS); f / FPS < d.t1 - 1e-6; f += step) {
      const t = f / FPS; S.time(t); S.ft = t; S.update(t); S.scene.updateMatrixWorld(true); S.cam.updateMatrixWorld(); S.cam.updateProjectionMatrix();
      S.scene.traverse(g => {
        const P = g.isFigure && prof[g.art]; if (!P) return; for (let q = g; q; q = q.parent) if (!q.visible) return;
        const u = g.lit || g.u, M = g.M; if ((u.al ? u.al.value : 1) < .08) return; const more = u.exb ? u.exb.value * M.h : 0;
        for (const s in P) {
          if ((s === 'b' && u.dis && u.dis.value > 0) || (s === 'l' && u.disx && u.disx.value > 0) || (s === 't' && u.dit && u.dit.value > 0) || (s === 'b' && u.cut && u.cut.value.y !== 0)) continue;
          let len = 0, sx = 0, sy = 0, c = 0, gap = 0;
          for (const [a, b] of P[s]) for (let x = a + 2; x < b; x += 6) { const ax = s === 'l' ? 0 : s === 'r' ? M.w : x, ay = s === 't' ? 0 : s === 'b' ? M.h + more : x; V.set(ax - M.w / 2, M.h / 2 - ay, 0).applyMatrix4(g.mesh.matrixWorld).project(S.cam); if (V.z > 1 || Math.abs(V.x) > .998 || Math.abs(V.y) > .996) continue; len += 6; gap = Math.max(gap, s === 'b' ? 540 + V.y * 540 : s === 't' ? 540 - V.y * 540 : s === 'l' ? 960 + V.x * 960 : 960 - V.x * 960); sx += V.x * 960 + 960; sy += 540 - V.y * 540; c++; }
          if (c) all.push([f, g.art, s, len, Math.round(sx / c), Math.round(sy / c), Math.round(gap)]);
        }
      });
    }
  }
  const G = {}, out = []; for (const [f, id, s, len, x, y, gap] of all) { const k = id + s, l = (G[k] = G[k] || []), e = l[l.length - 1]; if (e && f - e.b <= step + 1) { e.b = f; if (gap > e.gap) Object.assign(e, { len, x, y, gap, at: f }); } else l.push({ id, s, a: f, b: f, len, x, y, gap, at: f }); }
  for (const k in G) out.push(...G[k]); return out.map(e => ({ ...e, a: +(e.a / FPS).toFixed(2), b: +(e.b / FPS).toFixed(2), at: +(e.at / FPS).toFixed(3) })).sort((a, b) => a.a - b.a);
}
