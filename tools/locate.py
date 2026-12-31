# -*- coding: utf-8 -*-
# 拿一张已经标好点的图（素体）当样板，在同一构图的新图里找到同样的地方：眼睛、手、纸条旁的手指……
# 比较的不是颜色，而是「哪里是皮肤、哪里不是、哪里深」，所以换了发色、瞳色、衣服也能对上。
import numpy as np, cv2

def lab(rgb): return cv2.cvtColor(rgb.astype('f4') / 255, cv2.COLOR_RGB2LAB)
def mode(px):
    """most common colour of a cloud of Lab pixels"""
    if len(px) < 50: return None
    q = np.round(px / np.array([4, 3, 3], 'f4')).astype('i4'); u, n = np.unique(q, axis=0, return_counts=True); c = u[n.argmax()] * np.array([4, 3, 3], 'f4'); return px[(np.abs(px - c) < [6, 5, 5]).all(1)].mean(0)
def skin_of(rgb, al, f, d, hint=None):
    """colour of her skin, looked up between the eyes and the mouth. hint: her skin on another drawing, so that hair or cloth in front of a side view is not taken for it"""
    for z in (1., 1.5, 2.2) if hint is not None else (1.,):
        x0, x1, y0, y1 = int(f[0] - .55 * d * z), int(f[0] + .55 * d * z), int(f[1] - .15 * d * z), int(f[1] + .70 * d * z); y0, x0 = max(0, y0), max(0, x0); p = lab(rgb[y0:y1, x0:x1])[al[y0:y1, x0:x1] > 128]; p = p[p[:, 0] > 25]
        if hint is None: q = p[(p[:, 0] > 60) & (p[:, 1] > 1) & (p[:, 2] > 1)]; return mode(q if len(q) > .10 * len(p) else p) if len(p) else None
        p = p[(np.abs(p[:, 0] - hint[0]) < 24) & (np.hypot(p[:, 1] - hint[1], p[:, 2] - hint[2]) < 12)]
        if len(p) > .12 * d * d:
            m = mode(p)
            if m is not None: return m
    return np.array(hint, 'f4')
class Look:
    """the features of one drawing (rgba, px of the drawing)"""
    def __init__(s, rgba, skin):
        s.rgba = rgba; L = lab(cv2.GaussianBlur(rgba[..., :3], (0, 0), .8)); a = rgba[..., 3].astype('f4') / 255; d = L - skin; dl = np.where(d[..., 0] < 0, d[..., 0] / 26, d[..., 0] / 16); c = np.hypot(d[..., 1] / 13, d[..., 2] / 13)
        s.skin = np.exp(-(dl * dl + c * c)) * a; dark = np.clip((skin[0] - 12 - L[..., 0]) / max(20, skin[0] - 20), 0, 1) * a; s.f = np.dstack([s.skin, dark, a * .8]).astype('f4'); s.h, s.w = a.shape
class Hands:
    """only where there is skin, told by its hue: the shape of a hand, whatever clothes are behind it"""
    def __init__(s, rgba, skin):
        import maps; m = (maps.is_skin(maps.smooth(rgba[..., :3]), skin) & (rgba[..., 3] > 128)).astype('u1'); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), 'u1')); s.rgba = rgba; m = cv2.GaussianBlur(m.astype('f4'), (0, 0), 2.); s.f = np.dstack([m, m, m]); s.h, s.w = m.shape
def crop(f, c, r, ang, sc, size):
    """a square of the feature picture: centre c, half width r px, turned by ang degrees and enlarged by sc, brought to size px"""
    k = size / (2 * r); t = np.radians(ang); a, b = np.cos(t) * sc / k, np.sin(t) * sc / k; M = np.array([[a, -b, c[0] - (a - b) * size / 2], [b, a, c[1] - (b + a) * size / 2]], 'f4'); return cv2.warpAffine(f, M, (size, size), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_CONSTANT)
def ncc(big, tpl, w):
    """weighted normalised correlation of the template at every place, summed over the three features"""
    H, W, C = big.shape; h, tw, _ = tpl.shape; w = w / w.sum(); num = 0; va = 0; vb = 0
    for i in range(C):
        t, b = tpl[..., i], big[..., i]; mt = (t * w).sum(); tt = (t - mt) * w; m = cv2.filter2D(b, cv2.CV_32F, w.astype('f4'), anchor=(0, 0), borderType=cv2.BORDER_CONSTANT); m2 = cv2.filter2D(b * b, cv2.CV_32F, w.astype('f4'), anchor=(0, 0), borderType=cv2.BORDER_CONSTANT); num = num + cv2.filter2D(b, cv2.CV_32F, tt.astype('f4'), anchor=(0, 0), borderType=cv2.BORDER_CONSTANT); va = va + ((t - mt) ** 2 * w).sum(); vb = vb + np.maximum(0, m2 - m * m)
    return (num / np.sqrt(va * vb + 1e-6))[:H - h + 1, :W - tw + 1]
def match(ref, new, c, r, reach, angs, scs, weight=None, px=44, guess=None):
    """finds the surroundings (half width r) of the place c of ref in new, at most reach px from guess. returns (place, angle, scale, score)"""
    n = px; tpl = crop(ref.f, c, r, 0, 1, n); yy, xx = np.mgrid[:n, :n]; d2 = ((xx - n / 2 + .5) ** 2 + (yy - n / 2 + .5) ** 2) / (n / 2) ** 2; w = np.exp(-1.6 * d2) if weight is None else crop(weight[..., None], c, r, 0, 1, n)[..., None][..., 0] if weight.ndim == 2 else weight; w = np.asarray(w, 'f4').reshape(n, n) + 1e-4
    g = guess or c; N = int(round(n * (r + reach) / r)); best = (-9,)
    for a in angs:
        for s in scs:
            b = crop(new.f, g, r + reach, a, s, N); q = ncc(b, tpl, w); m = q.max()
            if m > best[0]: j, i = np.unravel_index(q.argmax(), q.shape); best = (float(m), a, s, i, j)
    m, a, s, i, j = best; k = 2 * (r + reach) / N; dx, dy = (i + n / 2 - N / 2) * k * s, (j + n / 2 - N / 2) * k * s; t = np.radians(a); return (g[0] + dx * np.cos(t) - dy * np.sin(t), g[1] + dx * np.sin(t) + dy * np.cos(t)), a, s, m
def eyes(ref, new, E, reach=.95):
    """E: the two eyes in ref -> the two eyes in new, and how sure"""
    e = np.array(E, 'f8'); m = e.mean(0); d = np.hypot(*(e[1] - e[0])); yy, xx = np.mgrid[:ref.h, :ref.w].astype('f4'); w = sum(np.exp(-(((xx - x) / (.34 * d)) ** 2 + ((yy - y - .02 * d) / (.27 * d)) ** 2)) for x, y in e) + .06
    c, a, s, q = match(ref, new, tuple(m), 1.0 * d, reach * d, range(-16, 17, 4), (.76, .84, .92, 1., 1.09, 1.19, 1.3), w, 48)
    c, a, s, q = match(ref, new, tuple(m), 1.0 * d, .14 * d, np.arange(a - 3, a + 3.1, 1.5), np.array([.94, .97, 1, 1.03, 1.06]) * s, w, 72, c); t = np.radians(a); R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) * s; out, qs = [], []
    for p in e:
        g = np.array(c) + R @ (p - m); (x, y), _, _, q2 = match(ref, new, tuple(p), .40 * d, .13 * d, (a - 2, a, a + 2), (s * .95, s, s * 1.05), None, 48, tuple(g)); out.append([float(x), float(y)]); qs.append(q2)
    return out, float(min(q, min(qs))), a, s
