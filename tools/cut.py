# -*- coding: utf-8 -*-
# 原图 -> 两倍大的透明底图。先放大再抠，边缘是平滑的线。品红的圆（月亮）和纸条变成透明，并记下它们的位置。
import numpy as np, cv2
import common as C, enlarge
from pictures import SIZE

E = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
G = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)
def dist(m): return cv2.distanceTransform((~m).astype('u1'), cv2.DIST_L2, 5)             # px to the nearest True
def dil(m, n): return dist(m) <= n if m.any() else m.copy()
def near(o, ok):
    """colours of the nearest good pixel"""
    if not ok.any(): return o
    _, l = cv2.distanceTransformWithLabels((~ok).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); k = np.zeros((l.max() + 1, 2), 'i4'); y, x = np.where(ok); k[l[ok]] = np.c_[y, x]; i = k[l]; return o[i[..., 0], i[..., 1]]
def parts(m, least):
    n, l, s, _ = cv2.connectedComponentsWithStats(m.astype('u1'), connectivity=8); ok = s[:, 4] >= least; ok[0] = False; return ok[l]
def largest(m): n, l, s, _ = cv2.connectedComponentsWithStats(m.astype('u1'), connectivity=8); return l == 1 + s[1:, 4].argmax() if n > 1 else m & False
def circle(p):
    A = np.c_[2 * p[:, 0], 2 * p[:, 1], np.ones(len(p))]; q = np.linalg.lstsq(A, (p ** 2).sum(1), rcond=None)[0]; return q[0], q[1], float(np.sqrt(max(0, q[2] + q[0] ** 2 + q[1] ** 2)))

def cover(p, c):
    """drawn discs are not quite round: the final circle runs along the outermost points, so that the moon fills the whole disc"""
    h = cv2.convexHull(p.astype('f4'))[:, 0].astype('f8'); far = lambda q: np.abs(np.hypot(h[:, 0] - q[0], h[:, 1] - q[1]) - q[2]); h = h[far(c) < 22]
    if len(h) < 20: return c
    t = np.arctan2(h[:, 1] - c[1], h[:, 0] - c[0]); n = np.argsort(t); d = np.diff(np.r_[t[n], t[n[0]] + 2 * np.pi]); w = np.ones(len(h)); w[n] = np.minimum(.3, (d + np.roll(d, 1)) / 2); q = c
    for _ in range(60):                                                          # smallest largest distance: points far from the line count more every round
        M = np.c_[2 * h[:, 0], 2 * h[:, 1], np.ones(len(h))] * w[:, None] ** .5; v = np.linalg.lstsq(M, (h ** 2).sum(1) * w ** .5, rcond=None)[0]; q = (float(v[0]), float(v[1]), float(np.sqrt(max(1, v[2] + v[0] ** 2 + v[1] ** 2)))); e = far(q); w = w * (.6 + e / max(e.max(), .5)); w /= w.max()
    return (q[0], q[1], float(np.percentile(np.hypot(h[:, 0] - q[0], h[:, 1] - q[1]), 90))) if np.hypot(q[0] - c[0], q[1] - c[1]) < 24 else c

def slide(a, TW, TH, ref, blue):
    """a picture of another shape is laid over the stand-in where the two outlines agree best, and cut to the frame of the film"""
    h, w = a.shape[:2]; z = TH / 128; m = lambda v: cv2.resize(v.astype('f4'), (max(1, round(v.shape[1] / z)), max(1, round(v.shape[0] / z))), interpolation=cv2.INTER_AREA); g, o = (a[..., 2], a[..., 1]) if blue else (a[..., 1], a[..., 2]); on = m(g.astype(int) - np.maximum(a[..., 0], o) < 90); R = m(cv2.resize((ref > 128).astype('u1'), (TW, TH), interpolation=cv2.INTER_NEAREST)); H, W = R.shape; best = (-1, 0, 0)
    for y in range(min(0, H - on.shape[0]), max(0, H - on.shape[0]) + 1):
        for x in range(min(0, W - on.shape[1]), max(0, W - on.shape[1]) + 1):
            p = np.zeros_like(R); q = on[max(0, -y):, max(0, -x):][:H - max(0, y), :W - max(0, x)]; p[max(0, y):max(0, y) + q.shape[0], max(0, x):max(0, x) + q.shape[1]] = q; u = np.maximum(p, R).sum(); v = np.minimum(p, R).sum() / max(u, 1)
            if v > best[0]: best = (float(v), x, y)
    _, x, y = best; x, y = int(np.clip(round(x * z), min(0, TW - w), max(0, TW - w))), int(np.clip(round(y * z), min(0, TH - h), max(0, TH - h))); out = np.empty((TH, TW, 3), 'u1'); out[:] = np.median(a[:3].reshape(-1, 3), 0); q = a[max(0, -y):, max(0, -x):][:TH - max(0, y), :TW - max(0, x)]; out[max(0, y):max(0, y) + q.shape[0], max(0, x):max(0, x) + q.shape[1]] = q; return out
def raw(path, k, ref=None, blue=False):
    """any picture file -> rgb in the size the film expects (or already twice as large). transparent pictures get the screen colour. returns (picture, is it double, notes)"""
    W, H = SIZE(k); a = C.rd(path); note = []
    if a is None: raise ValueError('读不了这个图片文件')
    if a.ndim == 2: a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR)
    if a.dtype != np.uint8: a = (a / 257).round().astype('u1')
    if a.shape[2] == 4:
        al = a[..., 3:].astype('f4') / 255; a = (a[..., :3] * al + np.array([0, 255, 0], 'f4') * (1 - al)).round().astype('u1') if (al < .5).mean() > .02 else a[..., :3]
    a = a[..., ::-1].copy(); h, w = a.shape[:2]; two = min(w / W, h / H) > 1.75; TW, TH = (2 * W, 2 * H) if two else (W, H)
    if (w, h) != (TW, TH):
        off = abs(w / h / (TW / TH) - 1) > .012; s = max(TW / w, TH / h) if not off or ref is None else (TH / h if w / h > TW / TH else TW / w); a = cv2.resize(a, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        if off: note.append(f'比例是 {w}×{h}，不是 {W}×{H}，已按素体的位置自动对齐裁好'); a = slide(a, TW, TH, ref, blue) if ref is not None else a
        a = a[:TH, :TW]; a = np.pad(a, ((0, TH - a.shape[0]), (0, TW - a.shape[1]), (0, 0)), 'edge') if a.shape[:2] != (TH, TW) else a
        if min(w / W, h / H) < .8: note.append(f'原图只有 {w}×{h}，偏小，近景会有点糊')
    return a, two, note

def cut(path, k, blue=False, ref=None):
    """returns (rgba at double size, info)"""
    a, two, note = raw(path, k, ref, blue); im = a.astype('f4') if two else enlarge.twice(a); info = {'notes': note}
    if blue: im = im[..., [0, 2, 1]]                                             # a blue screen with a yellow disc looks like green and magenta when green and blue change places
    H, W = im.shape[:2]
    if k == 'CH_E1':                                                             # fills the frame: a little screen colour at the borders becomes what is next to it
        r, g, b = im[..., 0], im[..., 1], im[..., 2]; s = g - np.maximum(r, b); bad = s > 90
        if bad.mean() > .30: note.append('这张应该铺满画面，不要绿底')
        if bad.any(): bad = dil(bad, 8); f = near(im, ~bad); f = np.dstack([G(f[..., i], 6) for i in range(3)]); im = np.where(bad[..., None], f, im)
        o = np.dstack([im, np.full((H, W), 255, 'f4')]); o = o[..., [0, 2, 1, 3]] if blue else o; return np.clip(o, 0, 255).round().astype('u1'), info
    r, g, b = im[..., 0], im[..., 1], im[..., 2]; s = g - np.maximum(r, b); top = float(np.percentile(s, 99.5)); sc = s > max(60, top * .8)
    if top < 90 or sc.mean() < .03: raise ValueError('没有找到纯色底：背景应该是一整块纯' + ('蓝 #0000FF' if blue else '绿 #00FF00'))
    scr = np.median(im[sc], 0); s0 = float(scr[1] - max(scr[0], scr[2])); pure = parts(s > s0 * .55, 40); zone = dil(pure, 9); a = np.where(zone, 1 - np.clip((s - 6) / (s0 - 22), 0, 1), 1.).astype('f4')
    F = (im - (1 - a[..., None]) * scr) / np.maximum(a, .10)[..., None]; o = np.where((zone & (a < .995))[..., None], np.clip(F, 0, 255), im); m = np.maximum(o[..., 0], o[..., 2]); o[..., 1] = np.where(zone, np.minimum(o[..., 1], m), o[..., 1])
    a[~parts(a > .12, 220) & (a > 0)] = 0
    # flat magenta: the moon she holds, or the strip of paper. it becomes a hole, whatever lies on it stays
    m = np.minimum(r, b) - g; flat = (m > 105) & (g < 60)
    if k in ('P01', 'P09', 'P26', 'P16'):
        if flat.mean() < .008: raise ValueError('没有找到纯品红 #FF00FF 的' + ('纸条' if k == 'P16' else '圆') if not blue else '没有找到纯黄 #FFFF00 的' + ('纸条' if k == 'P16' else '圆'))
        core = cv2.erode(flat.astype('u1'), E(5)).astype(bool) | (m > 232) | (flat & (m > 135)); big = largest(core)
        if k == 'P16':
            pts = np.argwhere(big)[:, ::-1].astype('f4'); (x, y), (w, h), t = cv2.minAreaRect(pts[::7])
            if w > h: w, h, t = h, w, t - 90
            t = (t + 90) % 180 - 90; info['strip'] = dict(strip=[round(float(x) / 2, 1), round(float(y) / 2, 1)], tall=round(float(h) / 2, 1), wide=round(float(w) / 2, 1), tilt=round(-float(t), 2))
        else:
            e = big & ~cv2.erode(big.astype('u1'), np.ones((3, 3), 'u1')).astype(bool); y, x = np.where(e); p = np.c_[x, y].astype('f8'); p = p[(p[:, 0] > 3) & (p[:, 1] > 3) & (p[:, 0] < W - 4) & (p[:, 1] < H - 4)]; rng = np.random.RandomState(2); best = (0, None)
            for _ in range(700):                                                 # the border of the disc where it meets the screen or the hands: found by a vote
                try: c = circle(p[rng.choice(len(p), 3, False)])
                except Exception: continue
                if not 160 < c[2] < 1800: continue
                q = np.abs(np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]) - c[2]) < 2.2
                if q.sum() > best[0]: best = (q.sum(), q)
            if best[0] < 200: raise ValueError('品红的圆不是一个完整的圆')
            for _ in range(3): c = circle(p[best[1]]); best = (0, np.abs(np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]) - c[2]) < 2.6)
            c = cover(p, c)
            info['ball'] = [round(float(v) / 2, 1) for v in c]
        K = near(im, core); mK = np.maximum(near(m, core), 60); z = dil(core, 9); ab = np.where(z, 1 - np.clip((m - 26) / (mK - 34), 0, 1), 1.).astype('f4'); ab[core] = 0
        F = (o - (1 - ab[..., None]) * K) / np.maximum(ab, .2)[..., None]; F = np.where((ab < .55)[..., None], near(F, ab >= .55), F); F = np.clip(F, 0, 255); t = np.minimum(F[..., 0], F[..., 2]) - F[..., 1]; q = z & (t > 16); F[..., 0] = np.where(q, np.minimum(F[..., 0], F[..., 1] + 34), F[..., 0]); F[..., 2] = np.where(q, np.minimum(F[..., 2], F[..., 1] + 20), F[..., 2]); o = np.where(z[..., None], F, o); a = np.minimum(a, ab)
        t = np.minimum(o[..., 0], o[..., 2]) - o[..., 1]; hot = dil(core, 40) & (t > 58) & (o[..., 1] < 120) & (a > 0); a = np.where(hot, a * (1 - np.clip((t - 58) / 60, 0, 1)), a); o[..., 0] = np.where(hot, np.minimum(o[..., 0], o[..., 1] + 30), o[..., 0]); o[..., 2] = np.where(hot, np.minimum(o[..., 2], o[..., 1] + 18), o[..., 2])       # gaps only two or three px wide
        if k != 'P16':                                                           # no hair-thin line of the disc where it only meets the screen
            yy, xx = np.mgrid[:H, :W]; ring = np.abs(np.hypot(xx - c[0], yy - c[1]) - c[2]) < 13; on = a > .01; thin = ring & on & ~cv2.dilate(cv2.morphologyEx(on.astype('u1'), cv2.MORPH_OPEN, E(7)), E(5)).astype(bool); a[thin] = 0; a[~parts(a > .04, 900) & (a > 0)] = 0
        else:                                                                    # the drawn outline of the strip goes with it
            on = a > .01; edge = dil(core, 7); thin = edge & on & ~cv2.dilate(cv2.morphologyEx(on.astype('u1'), cv2.MORPH_OPEN, E(9)), E(5)).astype(bool); a[thin] = 0
    # green light in narrow gaps of the hair. a character that is green herself keeps her own green: then only the borders are cleaned
    r, g, b = o[..., 0], o[..., 1], o[..., 2]; s = g - np.maximum(r, b); inside = dist(a < .5) > 24 if (a < .5).any() else np.ones_like(a, bool); own = (s > 25) & inside & (a > .9); green = own.sum() > .003 * max(1, (a > .5).sum()); lim = dist(a < .5) < 14 if green else np.ones_like(a, bool); info['green'] = bool(green)
    sp = (s > 5) & (a > .02) & lim; leaf = (r - b > .30 * np.maximum(g - b, 1)) & (s > 6) & (a > .5); leaf = cv2.dilate(parts(cv2.morphologyEx(leaf.astype('u1'), cv2.MORPH_OPEN, np.ones((3, 3), 'u1')), 60).astype('u1'), np.ones((7, 7), 'u1')).astype(bool); sp &= ~leaf
    t = np.clip((s - 58) / 107, 0, 1); a = np.where(sp, a * (1 - t * t * (3 - 2 * t)), a); o[..., 1] = np.where(sp, np.minimum(g, np.maximum(r, b)), g)
    o = np.where((a < .35)[..., None], near(o, a > .75), o); o = o[..., [0, 2, 1]] if blue else o; return np.dstack([np.clip(o, 0, 255), a * 255]).round().astype('u1'), info
