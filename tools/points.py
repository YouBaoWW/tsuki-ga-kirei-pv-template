# -*- coding: utf-8 -*-
# 每张图上片子要用到的点：脸的中心、眼睛、手指捏住的地方、花、绳子……以素体图上标好的点为样板，在新图里找到同样的位置。
import numpy as np, cv2
import locate as L

TONE = (92.1, 6.8, 8.9)                             # the skin of the stand-in (Lab)
ONE = {'P24': 1, 'P26': 1}                          # one eye is shut: the open one is eyes[0]
# name of the point: (half width of its surroundings, how far it may have moved, plain words for the workbench, how it is looked for)
# 'hand' = by the shape of the skin alone, because the clothes behind it look different on everybody; 'near' = need not be exact, without a good match it moves along with the face
SPOT = {'CH_H1': {'glow': (150, 110, '手指碰到头发（发饰）的地方')}, 'N04': {'ear': (150, 110, '耳朵', 'near'), 'chest': (230, 90, '胸口（红线的终点）', 'near')}, 'P10': {'chest': (210, 90, '胸口，手的上方', 'near'), 'cup': (190, 100, '两只手掌的正中', 'hand')},
        'P02': {'pinch': (110, 110, '拇指和食指捏住的点')}, 'P04': {'pinch': (110, 120, '拇指和食指捏住的点')}, 'P06': {'handL': (130, 120, '画面左边的手心'), 'handR': (130, 120, '画面右边的手心')}, 'CH_F1': {'flower': (120, 110, '花的中心')},
        'N06': {'pinch': (130, 100, '右手拇指和食指捏住的点', 'hand'), 'twig': (110, 60, '细枝的顶端', 'near')}, 'P25': {'tear': (90, 60, '画面左边那只眼睛下的泪珠')}}
FIXED = {'N01': ('ledge',), 'P16': ('path',), 'P28': ('wide',)}   # taken over from the stand-in as they are
AREA = {'P06', 'P15', 'P31', 'N04', 'P14', 'CH_B1'}               # both eyes shut or a side view: the whole face is matched
FACE_R = {'CH_B1': 150, 'N04': 210, 'P14': 210, 'P31': 210}

def iris(B, p, d):
    """moves the place of an eye to the middle of the iris: a round thing that is neither skin nor white, with something light beside and below it"""
    n = 72; r0 = .36 * d; k = n / (2 * r0); M = np.array([[k, 0, n / 2 - p[0] * k], [0, k, n / 2 - p[1] * k]], 'f4'); im = cv2.warpAffine(B.rgba[..., :3], M, (n, n), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR); l = L.lab(im); sk = cv2.warpAffine(B.skin.astype('f4'), M, (n, n)); K = ((sk < .5) & ~((l[..., 0] > 80) & (np.hypot(l[..., 1], l[..., 2]) < 9))).astype('f4'); best = None; at = None
    for r in np.arange(.075, .19, .0125) * d * k:
        m = int(np.ceil(r * 1.5)); yy, xx = np.mgrid[-m:m + 1, -m:m + 1]; q = np.hypot(xx, yy / 1.12); a = (q <= r).astype('f4'); b = ((q > r * 1.12) & (q < r * 1.45) & (yy > -.25 * r)).astype('f4'); s = cv2.filter2D(K, cv2.CV_32F, a / a.sum(), borderType=cv2.BORDER_REPLICATE) - .8 * cv2.filter2D(K, cv2.CV_32F, b / b.sum(), borderType=cv2.BORDER_REPLICATE) + .25 * r / (d * k); y, x = np.mgrid[:n, :n]; s = s - .004 * np.hypot(x - n / 2, y - n / 2) - 9. * (np.hypot(x - n / 2, y - n / 2) > .17 * d * k); j, i = np.unravel_index(s.argmax(), s.shape)
        if best is None or s[j, i] > best: best, at = float(s[j, i]), ((i - n / 2) / k + p[0], (j - n / 2) / k + p[1])
    return [round(float(at[0]), 1), round(float(at[1]), 1)], best
def skin(rgba, q, hint=None):
    """colour of her skin on this drawing; q: rough place of the face"""
    d = 128 * q.get('k', 1.); f = q['f']; return L.skin_of(rgba[..., :3], rgba[..., 3], (f[0], f[1] - .1 * d), d, hint)
def rope(rgba):
    """the cord that comes in from the left edge: middle line and thickness, whatever its colour"""
    a = rgba[..., 3] > 128; X, Y, W = [], [], []
    for x in range(4, 170, 2):
        y = np.where(a[80:760, x])[0]
        if not len(y): continue
        run = np.split(y, np.where(np.diff(y) > 1)[0] + 1); r = min((s for s in run if 5 < len(s) < 90), key=lambda s: abs(s.mean() + 80 - 330), default=None)
        if r is not None: X.append(x + .5); Y.append(r.mean() + 80.5); W.append(len(r))
    if len(X) < 25: return None
    X, Y, W = map(np.array, (X, Y, W)); w = np.median(W); ok = np.abs(W - w) < .25 * w + 2
    for _ in range(4): b, c = np.polyfit(X[ok], Y[ok], 1); e = np.abs(Y - (b * X + c)); ok = (e < 2.5 * max(1, np.median(e[ok]))) & (np.abs(W - w) < .25 * w + 2)
    return {'rope': [[3, round(float(b * 3 + c), 2)], [240, round(float(b * 240 + c), 2)]], 'thick': round(float(w * np.cos(np.arctan(b))), 1)}
def hands_below(rgba, sk, f, ledge):
    """the finger tips over the lower edge (N01): one box for each hand"""
    import maps; s = maps.is_skin(maps.smooth(rgba[..., :3]), sk) & (rgba[..., 3] > 128); h, w = s.shape; m = np.zeros((h, w), 'u1'); m[int(ledge) - 112:] = s[int(ledge) - 112:]; m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((11, 11), 'u1')); n, l, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8); out = {}
    for name, side in (('handL', -1), ('handR', 1)):
        c = [i for i in range(1, n) if st[i, 4] > 700 and st[i, 1] + st[i, 3] > ledge - 26 and (ce[i, 0] - f[0]) * side > 90]
        if not c: return None
        i = max(c, key=lambda i: st[i, 4]); x0, y0, x1, y1 = st[i, 0], st[i, 1], st[i, 0] + st[i, 2], st[i, 1] + st[i, 3]
        for j in c:
            if j != i and (st[j, 0] < x1 + 26 and st[j, 0] + st[j, 2] > x0 - 26): x0, y0, x1 = min(x0, st[j, 0]), min(y0, st[j, 1]), max(x1, st[j, 0] + st[j, 2])
        out[name] = [int(max(0, x0 - 14)), int(y0 - 16), int(min(w, x1 + 14)), int(ledge) + 25]
    return out
def flower(q):
    """N06: the flower sits on the end of the twig and its left petal reaches into her fingers"""
    (x, y), (u, v) = q['pinch'], q['twig']; z = float(np.clip((np.hypot(u - x, v - y) + 9) / 77.5, .7, 1.25)); q['size'] = round(z, 3); q['flower'] = [round(x - 7 * z + 77.5 * z * .987, 1), round(y + 77.5 * z * .16, 1)]; q['tip'] = [int(x - 58), int(y - 46), int(x + 26), int(y + 40)]
def top(rgba, f, d): a = rgba[:int(f[1]), int(max(0, f[0] - 1.6 * d)):int(f[0] + 1.6 * d), 3] > 128; y = np.where(a.sum(1) > 4)[0]; return int(y[0]) if len(y) else 0
def edge(rgba):
    """N02: where she ends at the right. a sleeve that is cut off by a straight line before the canvas ends must stay outside the picture"""
    c = (rgba[560:, :, 3] > 128).sum(0).astype(int); w = len(c); x = np.where(c > 100)[0]
    if not len(x) or x[-1] < w - 120: return None
    x = int(x[-1]); return x if x >= w - 3 or c[min(w - 1, x + 7)] < 30 else None

def follow(k, q, rq):
    """after a point was moved by hand: everything that hangs on it. rq: points of the stand-in"""
    a, b = rq.get('eyes') or [], q.get('eyes') or []
    if len(a) == 1 and len(b) == 1 and 'shut' in rq and 'shut' in q: a, b = sorted([a[0], rq['shut']]), sorted([b[0], q['shut']])
    if len(a) == 2 and len(b) == 2 and k not in AREA:
        a, b = np.array(a, 'f8'), np.array(b, 'f8'); s = float(np.hypot(*(b[1] - b[0])) / np.hypot(*(a[1] - a[0]))); t = float(np.arctan2(*(b[1] - b[0])[::-1]) - np.arctan2(*(a[1] - a[0])[::-1])); R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) * s; T = lambda p: b.mean(0) + R @ (np.array(p, 'f8') - a.mean(0)); f = T(rq['f']); q['f'] = [round(float(v), 1) for v in f]; q['k'] = round(rq.get('k', 1.) * s, 3)
        if 'hands' in rq: q['hands'] = [[[round(float(v)) for v in T(p)] for p in o] for o in rq['hands']]
        if 'ring' in rq: x, y, w, r, *more = rq['ring']; p = T((x, y)); q['ring'] = [round(float(p[0])), round(float(p[1])), round(float(w * s)), round(float(r - t), 4)] + more
    if k == 'N06': flower(q)
# what can be moved in the workbench: name, words, kind (dot, box, circle, line)
WORD = {'f': '脸的中心', 'shut': '闭着的那只眼睛', 'ball': '月亮：圆心和边缘', 'rope': '绳子的中线', 'handL': '画面左边搭在边上的手指', 'handR': '画面右边搭在边上的手指', 'strip': '纸条的中心', 'path': '字从纸条走到脸旁的路线', 'ring': '光环：中心和右端'}
def handles(k, q, halo=False):
    o = []; e = q.get('eyes') or []
    if len(e) == 2: o += [{'n': 'eyes', 'i': i, 'w': ('画面左边' if (p[0] <= e[1 - i][0]) else '画面右边') + '的眼睛（瞳孔）', 't': 'dot', 'p': p} for i, p in enumerate(e)]
    if len(e) == 1: o += [{'n': 'eyes', 'i': 0, 'w': '睁开的眼睛（瞳孔）', 't': 'dot', 'p': e[0]}]
    if 'shut' in q: o.append({'n': 'shut', 'w': WORD['shut'], 't': 'dot', 'p': q['shut']})
    if 'f' in q and not e: o.append({'n': 'f', 'w': WORD['f'], 't': 'dot', 'p': q['f']})
    for n, (_, _, w, *_) in SPOT.get(k, {}).items():
        if n in q: o.append({'n': n, 'w': w, 't': 'dot', 'p': q[n]})
    if k == 'N01': o += [{'n': n, 'w': WORD[n], 't': 'box', 'p': q[n]} for n in ('handL', 'handR') if n in q]
    for n, t in (('ball', 'circle'), ('rope', 'line'), ('strip', 'dot'), ('path', 'line')):
        if n in q: o.append({'n': n, 'w': WORD[n], 't': t, 'p': q[n]})
    if halo and 'ring' in q: o.append({'n': 'ring', 'w': WORD['ring'], 't': 'ring', 'p': q['ring']})
    return o

def find(k, new, ref, rq, tone=None):
    """k: number of the drawing; new, ref: rgba in px of the drawing; rq: points of ref; tone: colour of her skin, if other drawings have shown it. returns (points of new, warnings)"""
    one = [skin(ref, rq, TONE), skin(new, rq, tone)]; two = [skin(ref, rq), skin(new, rq)]; go = [one]; one[1] = one[0] if one[1] is None else one[1]
    if all(v is not None for v in two) and max(np.abs(a - b).max() for a, b in zip(one, two)) > 3: go.append(two)    # a deep blush or hair in front of the face: the main colour there may serve better than the skin
    o = [search(k, new, ref, rq, *c, one) for c in go]; return max(o, key=lambda v: v[0]['score'])
def search(k, new, ref, rq, sr, s0, own):
    h, w = new.shape[:2]; q, note = {'w': w, 'h': h}, []; A, B = L.Look(ref, sr), L.Look(new, s0); sr, s0 = own
    if rq.get('full'): q['full'] = 1
    if k in AREA or not rq.get('eyes'):
        r = FACE_R.get(k, 1.15 * 200 * rq.get('k', 1)); c, a, s, score = L.match(A, B, tuple(rq['f']), r, .75 * r, range(-16, 17, 4), (.76, .84, .92, 1., 1.09, 1.19, 1.3), None, 48); c, a, s, score = L.match(A, B, tuple(rq['f']), r, .10 * r, np.arange(a - 3, a + 3.1, 1.5), np.array([.94, .97, 1, 1.03, 1.06]) * s, None, 72, c); q['f'] = [round(float(v), 1) for v in c]
        T = lambda p: (np.array(c) + s * L.cv2.getRotationMatrix2D((0, 0), -a, 1)[:, :2] @ (np.array(p, 'f8') - np.array(rq['f'])))
    else:
        E = rq['eyes']
        if len(E) == 1:                                                          # the open eye and, for the match only, the shut one
            E2 = [E[0], rq['shut']]; e, score, a, s = L.eyes(A, B, sorted(E2)); e = e if sorted(E2)[0] == E[0] else e[::-1]; q['eyes'] = [[round(v, 1) for v in e[0]]]; q['shut'] = [round(v, 1) for v in e[1]]; m0, m1 = np.mean(sorted(E2), 0), np.mean(e, 0); d0, d1 = [float(np.hypot(*np.subtract(x[1], x[0]))) for x in (E2, e)]
        else: e, score, a, s = L.eyes(A, B, E); q['eyes'] = [[round(v, 1) for v in p] for p in e]; m0, m1 = np.mean(E, 0), np.mean(e, 0); d0, d1 = [float(np.hypot(*np.subtract(x[1], x[0]))) for x in (E, e)]
        s = d1 / d0; t = np.arctan2(*np.subtract(e[1], e[0])[::-1]) - np.arctan2(*np.subtract((E2 if len(E) == 1 else E)[1], (E2 if len(E) == 1 else E)[0])[::-1]); R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) * s; T = lambda p: m1 + R @ (np.array(p, 'f8') - m0); q['f'] = [round(float(v), 1) for v in T(rq['f'])]
    q['k'] = round(rq.get('k', 1.) * s, 3); q['score'] = round(score, 2)
    if 'ring' in rq:                                                             # the place of a halo moves and turns with the head
        x, y, w0, r, *more = rq['ring']; p = T((x, y)); q['ring'] = [round(float(p[0])), round(float(p[1])), round(float(w0 * s)), round(float(r - (np.radians(a) if 'eyes' not in q else t)), 4)] + more
    if q.get('eyes') and k not in ('CH_E1',):                                    # f is settled; now every eye goes to the middle of its iris
        for i, p in enumerate(q['eyes']):
            c, sc = iris(B, p, 128 * q['k'])
            if sc >= .80 and np.hypot(c[0] - p[0], c[1] - p[1]) < .16 * 128 * q['k']: q['eyes'][i] = c
    if score < .42: note.append('脸的位置不太确定，请在工作台里看一下「点位」')
    hue = None
    for n, (r, reach, word, *how) in SPOT.get(k, {}).items():
        p = rq[n]; g = T(p); how = how[0] if how else ''; X, Y = A, B
        if how == 'hand':
            if hue is None: hue = [L.Hands(A.rgba, sr), L.Hands(B.rgba, s0)]
            X, Y = hue
        if n == 'twig': g = np.array(q['pinch']) + s * (np.array(p, 'f8') - np.array(rq['pinch']))        # the end of the twig lies beside her fingers
        (x, y), _, _, sc = L.match(X, Y, tuple(p), r, reach, (-12, -6, 0, 6, 12), (.85, .93, 1., 1.08, 1.17), None, 48, tuple(g if n == 'twig' else .5 * np.array(p) + .5 * g))
        if sc < (.55 if how == 'near' else .40):
            x, y = g
            if how != 'near': note.append(f'「{word}」没有认准，请在工作台里看一下「点位」')
        elif how == 'hand' and sc < .60: x, y = (x + g[0]) / 2, (y + g[1]) / 2
        q[n] = [round(float(x), 1), round(float(y), 1)]
    if k == 'N06': flower(q)
    if k == 'P24':
        o = rope(new)
        if o: q.update(o)
        else: q['rope'], q['thick'] = rq['rope'], rq['thick']; note.append('没有找到从左边缘拉进来的绳子')
    if k == 'N01':
        q['ledge'] = rq['ledge']; b = hands_below(new, s0, q['f'], q['ledge'])
        if b: q.update(b)
        else: q['handL'], q['handR'] = rq['handL'], rq['handR']; note.append('没有认出搭在下边缘的手指')
        q['top'] = top(new, q['f'], 128 * q['k'])
    for n in FIXED.get(k, ()):
        if n in rq: q[n] = [[round(float(v), 1) for v in T(p)] for p in rq[n]] if n == 'path' else rq[n]
    if 'hands' in rq: q['hands'] = [[[round(float(v)) for v in T(p)] for p in o] for o in rq['hands']]
    if k == 'N02':
        c = edge(new)
        if c: q['f'][0] = round(min(q['f'][0], c - 541.), 1)
    return q, note
