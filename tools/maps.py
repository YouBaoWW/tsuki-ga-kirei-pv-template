# -*- coding: utf-8 -*-
# 灯光需要知道画面上什么是什么：脸、头发、发光的眼睛、金属。颜色不是写死的，而是从这个角色自己的图里学出来的。
# 每张图得到四张小图：_n 法线（光从哪边来）、_r 脸/头发/金属、_m 暗处仍亮的眼睛和会飘的头发、_sdf 轮廓距离
import numpy as np, cv2
import locate as L
from cut import E, G, near, largest

norm = lambda n: n / np.maximum(1e-6, np.sqrt((n ** 2).sum(-1, keepdims=True)))
def inflate(m, r): d = cv2.distanceTransform((m > .5).astype('u1'), cv2.DIST_L2, 5); k = np.clip(d / r, 0, 1); return r * np.sqrt(np.maximum(0, 1 - (1 - k) ** 2))
def slope(h, k): return norm(np.dstack([-cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=5) / 128. * k, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=5) / 128. * k, np.ones_like(h)]))
def drop(m, n): k, lb, st, _ = cv2.connectedComponentsWithStats(m.astype('u1'), connectivity=8); ok = st[:, 4] >= n; ok[0] = False; return ok[lb]
def smooth(rgb): return cv2.cvtColor(cv2.bilateralFilter(cv2.medianBlur(rgb, 3), 7, 22, 5).astype('f4') / 255, cv2.COLOR_RGB2LAB)

# ---- the colours of a character
BIN, OFF, DIM = np.array([5, 5, 5], 'f4'), np.array([0, -100, -110], 'f4'), (21, 41, 45)
def cell(lab): return np.clip(((lab - OFF) / BIN).round().astype('i4'), 0, np.array(DIM) - 1)
def hist(px):
    h = np.zeros(DIM, 'f4'); c = cell(px); np.add.at(h, (c[:, 0], c[:, 1], c[:, 2]), 1.); return h
def blur3(h):
    for ax in range(3): h = .25 * np.roll(h, 1, ax) + .5 * h + .25 * np.roll(h, -1, ax)
    return h
def zones(shape, q):
    H, W = shape; yy, xx = np.mgrid[0:H, 0:W].astype('f4'); (fx, fy), k = q['f'], q.get('k', 1.); dx, dy = (xx - fx) / (205 * k), (yy - (fy - 26 * k)) / (235 * k); return xx, yy, dx, dy, dx * dx + dy * dy
SKIP = {'CH_E1', 'HAND_V', 'N08', 'CH_B1', 'P14', 'N04', 'P31', 'P30', 'P06'}                                    # for learning only the plain views of the head
def learn(items):
    """items: [(number, rgba in px of the drawing, points)] -> palette"""
    crown, body, face, sk = 0, 0, 0, []
    for k, im, q in items:
        if k in SKIP or 'f' not in q: continue
        s = L.skin_of(im[..., :3], im[..., 3], (q['f'][0], q['f'][1] - 13 * q.get('k', 1)), 128 * q.get('k', 1.))
        if s is not None: sk.append(s)
        lab = smooth(im[..., :3]); a = im[..., 3] > 200; xx, yy, dx, dy, rr = zones(a.shape, q); f = lambda m: hist(lab[m][::3]) / max(1, m.sum() / 3)
        crown = crown + f(a & (rr > .30) & (rr < 1.05) & (dy < -.42)); body = body + f(a & (dy > 1.12) & (np.abs(dx) < 1.0)); face = face + f(a & (rr < .20))
    if not sk: return None
    n = len(sk); crown, body, face = [blur3(h / n) for h in (crown, body, face)]; h = crown / (crown + .9 * body + 1.1 * face + 2e-4); h[crown < 6e-5] = 0
    m = (crown.sum(0) / crown.sum()).astype('f4'); k = np.ones((7, 7), 'f4'); near_ = cv2.filter2D(m, cv2.CV_32F, k, borderType=cv2.BORDER_CONSTANT); i, j = np.unravel_index(near_.argmax(), m.shape); y, x = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    h[:, (np.hypot(y - i, x - j) * BIN[1] > 24) & (near_ < .12)] = 0            # an ornament that she always wears: quite another colour, and only a little of it
    return {'skin': np.median(np.array(sk), 0), 'hair': h.astype('f4')}
def is_skin(lab, s):
    """by hue and strength of colour, so that white cloth is not skin"""
    ab = s[1:]; n = max(4., float(np.hypot(*ab))); u = ab / n; t = (lab[..., 1] * u[0] + lab[..., 2] * u[1]) / n; p = np.abs(-lab[..., 1] * u[1] + lab[..., 2] * u[0]); return (t > .52) & (t < 2.9) & (p < 4.2 + 4.5 * np.clip(t, 0, 2)) & (lab[..., 0] > s[0] - 27) & (lab[..., 0] < s[0] + 7)

def grow(h, lab, ok, s, lo, hi, ab, n=4):
    """the tips, the shine and the shadows of the hair: what lies beside it and has nearly its colour is hair too, step by step. lo, hi: how much darker or lighter, ab: how much another colour"""
    H, W = h.shape; dn = lambda x: cv2.GaussianBlur(cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), s / 4); up_ = lambda x: cv2.resize(x, (W, H), interpolation=cv2.INTER_LINEAR); h0 = h
    for _ in range(n):
        m = h.astype('f4'); w = up_(dn(m)); d = [lab[..., i] - up_(dn(lab[..., i] * m)) / np.maximum(w, 1e-3) for i in range(3)]; add = ok & ~h & (w > .04) & (d[0] > lo) & (d[0] < hi) & (np.hypot(d[1], d[2]) < ab)
        add = cv2.morphologyEx((add | h).astype('u1'), cv2.MORPH_OPEN, E(int(s * .3) | 1)).astype(bool) & ok & ~h
        if add.sum() < 40: break
        h = h | add
    return drop(h, 260) | h0

def snap(p, bh, kk):
    """moves an outline that comes from the stand-in onto the lines of this drawing"""
    p = np.array(p, 'f4'); q = np.vstack([p, p[:1]]); t = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.arange(0, t[-1], 2.); o = np.stack([np.interp(u, t, q[:, 0]), np.interp(u, t, q[:, 1])], 1); H, W = bh.shape; o = o[(o[:, 1] < H - 6) & (o[:, 0] > 4) & (o[:, 0] < W - 4)]; m = o.mean(0); r = int(9 * kk); g = np.arange(-r, r + 1) * 2.; DX, DY = np.meshgrid(g, g); best = None
    for a in (-7, -3.5, 0, 3.5, 7):
        for z in (.90, .95, 1., 1.05, 1.10):
            c, s = np.cos(np.radians(a)) * z, np.sin(np.radians(a)) * z; v = (o - m) @ np.array([[c, s], [-s, c]], 'f4') + m; X = np.clip(v[:, 0][None, None] + DX[..., None], 0, W - 1).astype('i4'); Y = np.clip(v[:, 1][None, None] + DY[..., None], 0, H - 1).astype('i4'); e = bh[Y, X].mean(-1) - .10 * np.hypot(DX, DY) / kk - .25 * abs(a) - 12 * abs(z - 1); k = int(e.argmax())
            if best is None or e.flat[k] > best[0]: best = e.flat[k], (p - m) @ np.array([[c, s], [-s, c]], 'f4') + m + [DX.flat[k], DY.flat[k]]
    return best[1]
def hands(rgb, l, skin, polys, kk, rr):
    """hands that touch the face. polys: where they lie on the stand-in; the drawn lines of this drawing decide where they really end"""
    P = np.zeros(l.shape, 'u1'); bh = cv2.morphologyEx(l.astype('f4'), cv2.MORPH_BLACKHAT, E(int(9 * kk) | 1)); soft = G(np.minimum(bh, 40), 1.6)
    for p in polys: cv2.fillPoly(P, [np.round(snap(p, soft, kk)).astype('i4')], 1)
    n, lb, st, _ = cv2.connectedComponentsWithStats((skin & (bh < 6)).astype('u1'), connectivity=4); count = lambda m: np.bincount(lb[m], minlength=n) / np.maximum(1, st[:, 4]); big = st[:, 4] > 220 * kk * kk; big[0] = False
    core, wide = cv2.erode(P, E(2 * int(4 * kk) + 1)) > 0, cv2.dilate(P, E(2 * int(9 * kk) + 1)) > 0; a, b = count(P > 0), count(~wide); hand = big & (a > .5) & (b < .25); face = big & (a < .02)
    mk = np.zeros(l.shape, 'i4'); mk[~cv2.dilate(skin.astype('u1'), E(9)).astype(bool)] = 3; mk[face[lb] | (big[lb] & ~wide & (rr < .35))] = 1; mk[hand[lb] | (big[lb] & core)] = 2
    if not (mk == 2).any(): return P > 9
    cv2.watershed(cv2.medianBlur(rgb, 3), mk); return cv2.dilate(cv2.morphologyEx((mk == 2).astype('u1'), cv2.MORPH_CLOSE, E(5)), E(int(5 * kk) | 1)).astype(bool) & (mk != 1)

def field(a): m = (a > 127).astype('u1'); o = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); i = cv2.distanceTransform(m, cv2.DIST_L2, 5); return cv2.resize(np.clip(128 + (i - o) / 1.5, 0, 255).astype('u1'), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
def half(big): return cv2.resize(big, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
def make(k, big, q, pal):
    """big: rgba at double size. returns {'n': , 'r': , 'm': , 'sdf': } (rgb order) and the masks (hair, face, skin) for the pieces"""
    im = half(big); H, W = im.shape[:2]; al = im[..., 3].astype('f4') / 255; on = al > .4; lab = smooth(im[..., :3]); l, A, B = lab[..., 0], lab[..., 1], lab[..., 2]; figure = 'f' in q; kk = q.get('k', 1.) if figure else 1.
    skin = is_skin(lab, pal['skin']) & on
    if figure:
        xx, yy, dx, dy, rr = zones((H, W), q); c = cell(lab); p = pal['hair'][c[..., 0], c[..., 1], c[..., 2]]; p = cv2.GaussianBlur(p, (0, 0), 1.3); far = np.clip((np.abs(dx) - 1.0) / .4, 0, 1); p = p + .10 * far - .12 * np.clip((dy - 1.1) / .3, 0, 1) * (1 - far)          # what hangs free at the sides is rather hair, what is on the body rather cloth
        hair = (p > .5) & on & ~skin; hair = drop(cv2.morphologyEx(hair.astype('u1'), cv2.MORPH_OPEN, E(5)), 260); ink = on & (l < 34); hair |= cv2.dilate(hair.astype('u1'), E(5)).astype(bool) & ink
        n_, lb, st, ce = cv2.connectedComponentsWithStats(hair.astype('u1'), connectivity=8); near_head = np.bincount(lb[(rr < 1.3) & hair], minlength=n_) > 0; fig = on.sum()
        for i in range(1, n_):                                                   # a belt or a ribbon of the same colour is not hair
            if not near_head[i] and st[i, 4] < .02 * fig and abs(ce[i][0] - q['f'][0]) < 215 * kk and (ce[i][1] - q['f'][1]) > 230 * kk: hair[lb == i] = False
        em = np.zeros((H, W), bool); keep = np.zeros((H, W), 'f4')
        for ex, ez in q.get('eyes', []):                                         # what still shines in the dark: the iris, without lid, white and skin
            rx, ry = 21.5 * kk, 25.5 * kk; e = np.sqrt(((xx - ex) / rx) ** 2 + ((yy - ez) / ry) ** 2); em |= ((xx - ex) / (46 * kk)) ** 2 + ((yy - ez) / (40 * kk)) ** 2 < 1; white = (l > 80) & (np.hypot(A, B) < 9); g = (e < 1.12) & on & ~skin & ~(white & (e > .62)) & ~((l > 72) & (np.hypot(A, B) < 14) & (e > .85)); g = cv2.morphologyEx(g.astype('u1'), cv2.MORPH_OPEN, E(2 * int(round(2.2 * kk)) + 1)); g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, E(2 * int(round(4 * kk)) + 1)); n_, lb, st, ce = cv2.connectedComponentsWithStats(g, connectivity=8)
            if n_ > 1: i = min(range(1, n_), key=lambda i: np.hypot(ce[i][0] - ex, ce[i][1] - ez) - .02 * np.sqrt(st[i, 4])); keep = np.maximum(keep, (lb == i).astype('f4'))
            w_ = []; stop = skin | (white & (np.abs(xx - ex) > .45 * rx)) | ~on
            for y_ in range(int(ez - 5 * kk), int(ez + 6 * kk) + 1, max(1, int(kk))):
                if not 0 <= y_ < H: continue
                L_ = np.where(stop[y_, max(0, int(ex - 1.35 * rx)):int(ex)][::-1])[0]; R_ = np.where(stop[y_, int(ex):int(ex + 1.35 * rx)])[0]
                if len(L_) and len(R_): w_.append((ex - L_[0], ex + R_[0]))
            if len(w_) > 4:
                x0, x1 = np.median([v[0] for v in w_]), np.median([v[1] for v in w_]); r = (x1 - x0) / 2
                if .5 * rx < r < 1.3 * rx:
                    cx_ = (x0 + x1) / 2; near_ = ((xx - cx_) / (1.10 * r)) ** 2 + ((yy - ez) / (1.42 * r)) ** 2 < 1; c_ = cv2.morphologyEx((near_ & on & ~skin & ~white).astype('u1'), cv2.MORPH_OPEN, E(2 * int(round(1.6 * kk)) + 1)); n2, l2, s2, _ = cv2.connectedComponentsWithStats(c_, connectivity=4); m_ = np.zeros((H, W), 'u1')
                    if n2 > 1: pt = np.argwhere(l2 == 1 + s2[1:, 4].argmax())[:, ::-1].astype(np.int32); cv2.fillConvexPoly(m_, cv2.convexHull(pt), 1)
                    keep = np.maximum(keep, ((((xx - cx_) / (r + .5 * kk)) ** 2 + ((yy - ez) / (1.34 * r)) ** 2 < 1) & (m_ > 0) & on).astype('f4'))
        if em.any():                                                             # the white of a wide open eye reaches further than usual
            wh = (l > 76) & (np.hypot(A, B) < 11) & on & ~skin & (rr < .85) & (np.min([((xx - ex) / (92 * kk)) ** 2 + ((yy - ez) / (66 * kk)) ** 2 for ex, ez in q['eyes']], 0) < 1); n_, lb, st, _ = cv2.connectedComponentsWithStats(wh.astype('u1'), connectivity=4); hit = np.bincount(lb[em & wh], minlength=n_) > 60 * kk * kk; hit[0] = False; hit &= st[:, 4] < 9000 * kk * kk; em |= cv2.morphologyEx(hit[lb].astype('u1'), cv2.MORPH_CLOSE, E(int(9 * kk) | 1)).astype(bool)
        crown = (dy < -.35) & (rr < 1.7) & (np.abs(dx) < .95) & (not q.get('full')); s_ = 22 * min(kk, 2.5); free = on & ~skin & ~em; hair = grow(hair, lab, free & (((rr < 1.) & (dy < .22)) | crown | bool(q.get('full'))), .55 * s_, -13 - 13 * crown, 13 + 13 * crown, 7 + 3 * crown, 10)
        if not q.get('full'): hair = grow(hair, lab, free & (p > .16) & ((rr > 1.) | (dy > .22)) & ~((rr < 1.2) & (dy > .4) & (np.abs(dx) < .5)) & (cv2.dilate(hair.astype('u1'), E(int(60 * kk) | 1)) > 0), s_, -28, 8, 7, 3)
        if q.get('full'):                                                        # the close-up: specks inside the hair are hair, only real gaps show the skin
            n_, lb, st, _ = cv2.connectedComponentsWithStats((~hair & ~em).astype('u1'), connectivity=4); sk_ = np.bincount(lb[skin], minlength=n_) / np.maximum(1, st[:, 4]); sm = (st[:, 4] < 900 * kk * kk) & (sk_ < .5); sm[0] = False; hair |= sm[lb]
        hd = hands(im[..., :3].copy(), l, skin, q['hands'], kk, rr) if q.get('hands') else np.zeros((H, W), bool); head = rr < 1.0; n_, lb, st, ce = cv2.connectedComponentsWithStats((skin & head & ~hd).astype('u1'), connectivity=4); ok = np.zeros(n_, bool)
        for i in range(1, n_): cx, cy = (ce[i][0] - q['f'][0]) / (205 * kk), (ce[i][1] - q['f'][1] + 26 * kk) / (235 * kk); ok[i] = st[i, 4] > 40 * kk * kk and cx * cx + cy * cy < (1. if k == 'CH_B1' else .55) and cy > -.40
        if ok.any() and 'strip' not in q:                                        # the neck, right under the chin
            by = np.bincount(lb[cv2.dilate(ok[lb].astype('u1'), E(int(55 * kk) | 1)).astype(bool)], minlength=n_)
            ab = np.hypot(A, B); least = .85 * float(np.hypot(*pal['skin'][1:]))        # shaded white cloth has the hue of skin, but far less colour
            for i in range(1, n_): ok[i] |= bool(by[i] > 40 * kk and st[i, 4] > 150 * kk * kk and st[i, 2] < 230 * kk and abs(ce[i][0] - q['f'][0]) < 110 * kk and 85 * kk < ce[i][1] - q['f'][1] < 190 * kk and np.median(ab[lb == i]) > least)
        face = cv2.morphologyEx((ok[lb] | (em & head & on)).astype('u1'), cv2.MORPH_CLOSE, E(int(47 * kk) | 1)).astype(bool) & (~hair | skin | em) & on & head
        n_, lb, st, _ = cv2.connectedComponentsWithStats((~face).astype('u1'), connectivity=4); sm = (st[:, 4] < 9000 * kk * kk) & (st[:, 0] > 0) & (st[:, 1] > 0) & (st[:, 0] + st[:, 2] < W) & (st[:, 1] + st[:, 3] < H); sm[0] = False; face |= sm[lb] & on & ~(hair & (rr > .45)); face = cv2.morphologyEx((face & ~hd).astype('u1'), cv2.MORPH_OPEN, E(int(6 * kk) | 1)).astype(bool) if q.get('hands') else face                       # an open mouth, a tear, a blush: whatever lies inside the face is face
        rest = on & ~hair & ~face & ~em & ~hd & (rr < .75) & (dy < .3)              # a tip of the fringe that is neither: to whichever it resembles more, unless it is an ornament
        if not q.get('full') and rest.any():
            w = cv2.GaussianBlur(hair.astype('f4'), (0, 0), 16 * kk); dh = np.sqrt(sum((v - cv2.GaussianBlur(v * hair, (0, 0), 16 * kk) / np.maximum(w, 1e-3)) ** 2 for v in (.6 * l, A, B))); ds = np.sqrt((.6 * (l - pal['skin'][0])) ** 2 + (A - pal['skin'][1]) ** 2 + (B - pal['skin'][2]) ** 2); a_ = rest & (w > .05) & (dh < ds) & (dh < 22); hair |= cv2.morphologyEx(a_.astype('u1'), cv2.MORPH_CLOSE, E(5)).astype(bool) & rest; face |= rest & ~hair & (ds < 26) & (cv2.dilate(face.astype('u1'), E(int(17 * kk) | 1)) > 0)
        hair &= ~em
        if q.get('full'): face = on & ~hair
    else: hair = face = np.zeros((H, W), bool); keep = np.zeros((H, W), 'f4'); gold = hair
    orn = np.zeros((H, W), bool)
    if figure and not q.get('full') and hair.any():                              # flowers, clips and ribbons on the head: another colour than the hair around them
        w = cv2.GaussianBlur(hair.astype('f4'), (0, 0), 18 * kk); d_ = np.hypot(*[v - cv2.GaussianBlur(v * hair, (0, 0), 18 * kk) / np.maximum(w, 1e-3) for v in (A, B)]); free = on & ~skin & ~em & ~face; h_ = hair & (rr < 1.6); d_ = np.maximum(d_, np.hypot(A - np.median(A[h_]), B - np.median(B[h_])) - 5) if h_.sum() > 500 else d_
        orn = cv2.morphologyEx((free & (w > .02) & (d_ > 20) & (rr < 2.4) & (dy < .3)).astype('u1'), cv2.MORPH_CLOSE, E(int(13 * kk) | 1)).astype(bool) & free; n_, lb, st, _ = cv2.connectedComponentsWithStats(orn.astype('u1'), connectivity=4); ok = np.zeros(n_, bool); ha, hb = A[hair], B[hair]
        for i in range(1, n_):                                                   # a colour that much of the hair has is a second colour of the hair, not an ornament
            if st[i, 4] > 220 * kk * kk: m = lb == i; ok[i] = p[m].mean() < .45 or (np.hypot(ha - np.median(A[m]), hb - np.median(B[m])) < 14).mean() < .10
        orn = ok[lb]; hair &= ~orn
    if figure:
        gold = (B > 20) & (A < 22) & (l > 42) & (l < 88) & (B > A * 1.15) & on & ~hair & ~skin; n_, lb, st, _ = cv2.connectedComponentsWithStats(gold.astype('u1'), connectivity=8); ok = (st[:, 4] > 12) & (st[:, 4] < 9000); ok[0] = False; gold = ok[lb]
    fs = G(face.astype('f4'), 1.2)
    if figure and not q.get('full'): fs = fs * np.clip((1.0 - dy) / .22, 0, 1)                       # towards the chest the light of the face runs out softly
    hc = cv2.morphologyEx(hair.astype('u1'), cv2.MORPH_CLOSE, E(9)).astype('f4') * (fs < .5) * on * ~orn
    if figure and hc.any():                                                          # a shine or a line inside the hair is hair too
        hol = cv2.morphologyEx((hc > .5).astype('u1'), cv2.MORPH_CLOSE, E(25)).astype(bool) & (hc < .5) & on & (fs < .5) & ~skin & (dy < .1) & ~orn; hc = np.maximum(hc, hol.astype('f4')); n_, lb, st, _ = cv2.connectedComponentsWithStats((hc < .5).astype('u1'), connectivity=4); sm = st[:, 4] < 900 * kk * kk; sm[0] = False; hc = np.maximum(hc, (sm[lb] & on & (fs < .5) & ~skin & ~orn).astype('f4')); hair = hc > .5
    Y = G(im[..., :3].astype('f4') @ np.array([.3, .59, .11], 'f4') / 255, 2.); det = G(Y - G(Y, 16), 1.5); body = on & (hc < .5) & (fs < .5); nb = norm(slope(G(inflate(G(body.astype('f4'), 2), 70) + .6 * inflate(on.astype('f4'), 240), 6), 1.) + slope(det * 22, 1.) * .6)
    if figure:
        z = np.sqrt(np.maximum(.03, 1 - np.minimum(rr, .97))); skull = norm(np.dstack([dx, -dy, z])); ws = np.clip((1.30 - rr) / .5, 0, 1)[..., None]; nh = norm(slope(G(inflate(hc, 34) * .8 + inflate(G(hc, 8), 110) * .9, 5), 1.) + slope(det * 32, 1.) * .38 + skull * ws * 1.9); N = np.where((hc > .5)[..., None], nh, nb); N = np.dstack([G(N[..., i], 2.2) for i in range(3)]); nf = norm(skull * np.array([1, .8, 1.15], 'f4')); N = norm(N * (1 - fs[..., None]) + nf * fs[..., None])
    else: N = norm(np.dstack([G(nb[..., i], 2.2) for i in range(3)]))
    cast = cv2.morphologyEx((hc > .5).astype('u1'), cv2.MORPH_OPEN, E(17)).astype('f4'); cast = np.clip((G(cast, 5.) - .40) / .20, 0, 1)
    S = lambda m, s: cv2.resize(G(m.astype('f4'), s / 2), (W // 2, H // 2), interpolation=cv2.INTER_AREA); u8 = lambda x: np.clip(x * 255, 0, 255).round().astype('u1')
    out = {'n': u8(N * .5 + .5), 'r': u8(np.dstack([fs, G(cast, 1.), G(gold.astype('f4'), .8)])), 'm': u8(np.dstack([S(keep, 1.5), S(hair, 18), S(skin, 1.5)]))}
    if not q.get('full'):
        a = big[..., 3].copy()
        if 'strip' in q: (x, y), h, w, t = q['strip'], q['tall'], q.get('wide', q['tall'] * .3), q.get('tilt', 0); cv2.fillPoly(a, [cv2.boxPoints(((x * 2, y * 2), (w * 2 + 8, h * 2 + 8), -t)).round().astype('i4')], 255)
        n_, lb, st, _ = cv2.connectedComponentsWithStats((a < 128).astype('u1'), connectivity=8); edge = np.unique(np.r_[lb[0], lb[:, 0], lb[:, -1]]); small = st[:, 4] < 90000; small[edge] = False; small[0] = False; a[small[lb]] = 255
        out['sdf'] = field(cv2.copyMakeBorder(a, 200, 200, 200, 200, cv2.BORDER_REPLICATE if a[-1].max() > 200 else cv2.BORDER_CONSTANT))
    return out, dict(hair=hc, face=fs, skin=skin, lab=lab)

def mouth(E, im):
    """the oval that holds every mouth of the front view, so that one can be laid over another without a rest of the first. E: eyes of CH_A1, im: the drawings, first the closed and the wide mouth"""
    E = np.array(E, 'f8'); m = E.mean(0); d = float(np.hypot(*(E[1] - E[0]))); u = (E[1] - E[0]) / d; w = np.array([-u[1], u[0]]); n = 200; s = n / (1.3 * d); h = int(.80 * d * s); M = np.array([[*u, 0], [*w, 0]]) * s; M[:, 2] = [n / 2 - M[0, :2] @ m, -.26 * d * s - M[1, :2] @ m]
    lb_ = [cv2.cvtColor(cv2.GaussianBlur(cv2.warpAffine(a[..., :3], M, (n, h), flags=cv2.INTER_AREA), (0, 0), .8).astype('f4') / 255, cv2.COLOR_RGB2LAB) for a in im]; dist = lambda a, b: np.sqrt(((a - b) ** 2).sum(-1)); yy, xx = np.mgrid[0:h, 0:n]; U, V = (xx - n / 2) / s / d, yy / s / d + .26
    k, lb, st, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx(((dist(lb_[0], lb_[1]) > 12) & (np.abs(U) < .5)).astype('u1'), cv2.MORPH_OPEN, np.ones((5, 5), 'u1')), connectivity=4); c = [i for i in range(1, k) if st[i, 4] > 200 and abs(U[0, int(ce[i][0])]) < .3 and .34 < V[int(ce[i][1]), 0] < .85]
    if not c: return None                                                        # the wide mouth itself, then the lines of the others that touch it
    near_ = cv2.dilate((lb == max(c, key=lambda i: st[i, 4])).astype('u1'), np.ones((13, 13), 'u1')) > 0; p = near_ & (np.max([dist(lb_[0], a) for a in lb_[1:]], 0) > 9)
    for a in lb_: k, l2, s2, _ = cv2.connectedComponentsWithStats(((cv2.morphologyEx(a[..., 0], cv2.MORPH_BLACKHAT, np.ones((9, 9), 'u1')) > 7) & (np.abs(U) < .42) & (V > .34) & (V < .88)).astype('u1'), connectivity=8); inn = np.bincount(l2[near_], minlength=k) / np.maximum(1, s2[:, 4]); inn[0] = 0; p |= (inn > .5)[l2]
    a, b = U[p], V[p]; c = np.array([(a.min() + a.max()) / 2, (b.min() + b.max()) / 2]); rx, ry = max(.20, (a.max() - a.min()) / 2), max(.14, (b.max() - b.min()) / 2); z = float(np.sqrt(((a - c[0]) / rx) ** 2 + ((b - c[1]) / ry) ** 2).max()) / .84; rx, ry = min(.66, rx * z + .015), min(.50, ry * z + .015); o = m + (c[0] * u + c[1] * w) * d
    return [round(float(v), 1) for v in (o[0], o[1], rx * d, ry * d)]

# ---- loose pieces of a drawing
def poly(shape, pts, s=2, soft=0): m = np.zeros(shape, 'u1'); cv2.fillPoly(m, [np.round(np.array(pts, 'f4') * s * 16).astype('i4')], 255, lineType=cv2.LINE_AA, shift=4); m = m.astype('f4') / 255; return G(m, soft) if soft else m
def up(m): return cv2.resize(m.astype('f4'), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
def pieces(k, big, q, M):
    """{name: rgba} of the parts that move by themselves or lie in front of something"""
    H, W = big.shape[:2]; out = {}
    if k == 'N01':                                                               # the finger tips lie over the edge of the floor
        for name, side in (('N01HL', 'handL'), ('N01HR', 'handR')):
            x0, y0, x1, y1 = q[side]; PAD = max(0, y1 * 2 - H); box = np.zeros((H, W), 'f4'); box[y0 * 2:, x0 * 2:x1 * 2] = 1; sk = (up(M['skin']) > .5) & (box > 0) & (big[..., 3] > 120); sk = cv2.morphologyEx(sk.astype('u1'), cv2.MORPH_CLOSE, np.ones((9, 9), 'u1')); m = cv2.dilate(largest(sk).astype('u1'), E(11)); im = big.copy(); im[..., 3] = (big[..., 3] * np.clip(G(m.astype('f4'), .9), 0, 1) * G(box, 1.2)).astype('u1')
            src = im[H - 3].astype('f4'); row = (im[-1, :, 3] > 90) & up(M['skin'])[H - 3].astype(bool); im = np.vstack([im, np.zeros((PAD, W, 4), 'u1')]); x = 0; line = np.percentile(big[..., :3][m > 0], 2, axis=0) if m.any() else np.array([60, 30, 30])
            while x < W and PAD:                                                 # nails that touch the edge of the canvas get a round end
                if not row[x]: x += 1; continue
                e = x
                while e < W and row[e]: e += 1
                w = e - x; c = (x + e - 1) / 2
                if w > 14:
                    hg = min(7, 1.5 + w * .11)
                    for X in range(max(0, x - 2), min(W, e + 2)):
                        h = hg * np.sqrt(max(0, 1 - ((X - c) / (w / 2 + 1.5)) ** 2)); col = src[min(max(X, x + 1), e - 2), :3]
                        for y in range(-2, min(PAD, 14)):
                            cov, ln = float(np.clip(h - y, 0, 1)), float(np.clip(1.9 - abs(h - y - 1.2), 0, 1))
                            if cov > 0: im[H + y, X, :3] = col * (1 - ln * .8) + line * ln * .8; im[H + y, X, 3] = max(im[H + y, X, 3] if y < 0 else 0, int(255 * cov))
                x = e
            out[name] = im[y0 * 2:y1 * 2, x0 * 2:x1 * 2]
    if k == 'N06':                                                               # the pinching finger tips lie over the petal
        x0, y0, x1, y1 = q['tip']; sk = up(M['skin'])[y0 * 2:y1 * 2, x0 * 2:x1 * 2] > .5; m = cv2.dilate(cv2.morphologyEx(largest(sk).astype('u1'), cv2.MORPH_CLOSE, E(9)), E(9)).astype('f4'); h, w = m.shape; yy, xx = np.mgrid[:h, :w]; rim = np.clip(np.minimum(np.minimum(xx, yy), h - 1 - yy) / 8., 0, 1); im = big[y0 * 2:y1 * 2, x0 * 2:x1 * 2].copy(); im[..., 3] = (im[..., 3] * np.clip(G(m, .9), 0, 1) * rim).astype('u1'); out['N06F'] = im
    if k == 'N08':                                                               # her palm over the lens; the arm fades out where it leaves
        a = big[..., 3]; y, x = np.where(a > 40); x0, x1, y0, y1 = [int(v) & ~1 for v in (max(0, x.min() - 8), min(W, x.max() + 9), max(0, y.min() - 8), min(H, y.max() + 9))]; im = big[y0:y1, x0:x1].copy(); yy, xx = np.mgrid[:im.shape[0], :im.shape[1]]; f = np.ones(im.shape[:2], 'f4')
        if y1 >= H - 6: f = np.minimum(f, np.clip((im.shape[0] - yy) / 140., 0, 1))
        if x1 >= W - 6: f = np.minimum(f, np.clip((im.shape[1] - xx) / 140., 0, 1))
        im[..., 3] = (im[..., 3] * f).astype('u1'); out['PALM'] = im
    if k in ('N10', 'P14'):                                                      # her shadow on the paper doors
        yy, xx, _, _, rr = (lambda z: (z[1], z[0], z[2], z[3], z[4]))(zones((H // 2, W // 2), q)); t = np.clip((yy / (H / 2) - .50) / .45, 0, 1); hd = np.clip((1.22 - np.sqrt(rr)) * 6, 0, 1); d = G(np.where(M['hair'] > .4, .86 - .20 * t, 1.).astype('f4'), 2.4); d = d + (1 - d) * hd; a = np.clip(big[..., 3] * up(d), 0, 255).astype('f4')
        if k == 'N10': f = np.array(q['f']) * 2.; a = cv2.warpAffine(a, np.array([[1.08, 0, f[0] * -.08], [0, 1.08, f[1] * -.08]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        o = np.full((H, W, 4), 255, 'u1'); o[..., 3] = a.round(); out['SH_' + k] = o
    if k == 'CH_A1':                                                             # her outline, missing in the moon of words
        a = half(big[..., 3]); m = cv2.copyMakeBorder((a > 120).astype('u1'), 40, 0, 40, 40, cv2.BORDER_CONSTANT); m = np.vstack([m, np.repeat(m[-1:], 60, 0)]); c = largest(cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, E(13)), cv2.MORPH_OPEN, E(9))).astype('u1'); n, lb, st, _ = cv2.connectedComponentsWithStats(1 - c); small = st[:, 4] < 1500; small[0] = False; c = np.maximum(c, small[lb].astype('u1')).astype('f4'); h = (np.clip((G(c, 1.8) - .35) / .3, 0, 1)[40:40 + H // 2, 40:40 + W // 2] * 255).round().astype('u1'); out['SH_MOON'] = np.dstack([np.full_like(h, 255)] * 3 + [h])
    return out
