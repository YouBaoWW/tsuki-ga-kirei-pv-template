# -*- coding: utf-8 -*-
# 原图 -> 片子能用的成品。流程：抠图 -> 找点位 -> 学颜色 -> 光照图和小零件 -> 核对图
import os, sys, time, hashlib, json, traceback
import numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor, as_completed
import common as C, cut, points, maps, halo
from pictures import ALL, EDIT, PIC

SERIES = [f'CH_A{i}' for i in range(1, 9)]
def raws(base):
    """number -> file of the drawing"""
    d = os.path.join(base, '原图'); o = {}
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            n, e = os.path.splitext(f)
            if e.lower() in ('.png', '.webp', '.jpg', '.jpeg') and n.upper() in ALL: o[n.upper()] = os.path.join(d, f)
    return o
def stamp(f): s = os.stat(f); return f'{s.st_size}-{int(s.st_mtime)}'
def hi(base, k): return os.path.join(base, '成品', 'hi', k + '.png')
def rgba(f): a = C.rd(f); return cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA)
def put(f, a, q=2): C.wr(f, cv2.cvtColor(a, cv2.COLOR_RGBA2BGRA) if a.ndim == 3 and a.shape[2] == 4 else a[..., ::-1] if a.ndim == 3 else a, q)
def ref(k):
    """the stand-in's cut-out in px of the drawing"""
    f = C.art_of(C.STAND, k); a = C.rd(f); return cv2.cvtColor(maps.half(a), cv2.COLOR_BGRA2RGBA)
def tone(R, st):
    """colour of her skin, looked up on the plain front views"""
    o = []
    for k in ('CH_A1', 'N10', 'P07', 'P27', 'N01', 'P13', 'CH_A4', 'P25'):
        a = C.rd(R[k], cv2.IMREAD_COLOR) if k in R and len(o) < 3 else None
        if a is None or abs(a.shape[1] / a.shape[0] - 1.5) > .02: continue
        a = cv2.resize(a, (1536, 1024), interpolation=cv2.INTER_AREA)[..., ::-1]; v = points.skin(np.dstack([a, np.full(a.shape[:2], 255, 'u1')]), st[k])
        if v is not None: o.append(v)
    return np.median(o, 0) if o else None
def step1(a):
    """cut out one drawing and find its points"""
    base, k, f, rq, sk, blue = a; cv2.setNumThreads(2)
    try:
        big, info = cut.cut(f, k, blue, None if base == C.STAND else ref(k)[..., 3]); put(hi(base, k), big); q, note = {'w': big.shape[1] // 2, 'h': big.shape[0] // 2}, info['notes']
        if base == C.STAND: q = dict(rq); q.update(w=big.shape[1] // 2, h=big.shape[0] // 2)
        elif rq and 'f' in rq: q, n = points.find(k, maps.half(big), ref(k), rq, sk); note = note + n
        for n in ('ball',): 
            if n in info: q[n] = info[n]
        q.update(info.get('strip', {})); return k, q, note, None
    except Exception as e: return k, None, [], str(e) if isinstance(e, ValueError) else traceback.format_exc()[-900:]
def by_hand(k, auto, fixed, rq):
    """the points that were moved in the workbench come over the found ones"""
    q = dict(auto)
    if fixed:
        q.update(fixed)
        if rq: points.follow(k, q, rq); q.update({n: v for n, v in fixed.items() if n in ('f', 'k', 'ring')})
    return q
def step2(a):
    base, k, q, pal = a; cv2.setNumThreads(2)
    try:
        big = rgba(hi(base, k)); m, M = maps.make(k, big, q, pal); d = os.path.join(base, '成品', 'maps'); [put(os.path.join(d, f'{k}_{n}.png'), v) for n, v in m.items()]
        P = maps.pieces(k, big, q, M)
        for n, v in P.items():
            put(hi(base, n), v)
            if n == 'PALM' or n == 'HAND_V': put(os.path.join(d, n + '_n.png'), maps.make(n, v, {'w': v.shape[1] // 2, 'h': v.shape[0] // 2}, pal)[0]['n'])
        return k, None
    except Exception: return k, traceback.format_exc()[-900:]
def small(f): a = C.rd(f); return cv2.cvtColor(maps.half(a), cv2.COLOR_BGRA2RGBA)

def process(base=None, only=None, say=print, jobs=None, prog=None, force=False):
    """works on everything that is new or has changed. returns {number: [remarks]}"""
    base = base or C.ROLE; R = raws(base); pf = os.path.join(base, '成品', '点位.json'); sf = os.path.join(base, '成品', '记录.json'); P = C.points(base) if base != C.STAND else C.load(pf, {}) or {}; S = C.load(sf, {}) or {}; st = C.points(C.STAND); hand = C.load(os.path.join(base, '手动点位.json'), {}) or {}; blue = C.role().get('底色') == '蓝' and base == C.ROLE; remarks = {}
    for k in [k for k in P if k not in R]: P.pop(k); S.pop(k, None)              # a drawing that was taken away: the stand-in comes back
    if base == C.ROLE and halo.update(): say('已换成你的光环形状')
    ver = 'v1' + ('b' if blue else ''); todo = [k for k in ALL if k in R and (not only or k in only) and (force or S.get(k, {}).get('raw') != stamp(R[k]) + ver or S[k].get('hand') != hand.get(k) or k not in P)]
    jobs = min(jobs or 6, C.workers()); t0 = time.time()
    quick = [k for k in todo if not force and base != C.STAND and S.get(k, {}).get('raw') == stamp(R[k]) + ver and S[k].get('auto') and os.path.exists(hi(base, k))]
    for k in quick: P[k] = by_hand(k, S[k]['auto'], hand.get(k), st.get(k)); S[k].update(hand=hand.get(k), note=[n for n in S[k].get('note', []) if not (hand.get(k) and '点位' in n)]); remarks[k] = S[k]['note']
    cuts = [k for k in todo if k not in quick]
    if cuts:
        say(f'处理 {len(cuts)} 张图…'); sk = tone(R, st) if base != C.STAND else None
        with ProcessPoolExecutor(jobs) as ex:
            F = [ex.submit(step1, (base, k, R[k], st.get(k) if base != C.STAND else hand.get(k, {}), sk, blue)) for k in cuts]
            for i, f in enumerate(as_completed(F), 1):
                k, q, note, err = f.result(); say(f'  {i}/{len(cuts)}  {k}  ' + ('出错：' + err if err else '已抠图' + (''.join('  ⚠ ' + n for n in note)))); prog and prog('cut', i, len(cuts), k)
                if err:                                                          # an older good version stays
                    remarks[k] = ['出错：' + err.strip().split('\n')[-1]]; S[k] = {**S.get(k, {}), 'raw': '', 'note': remarks[k]}
                    if k not in P: S[k]['error'] = True
                    continue
                h = hand.get(k) if base != C.STAND else None; note = [n for n in note if not (h and '点位' in n)]; P[k] = by_hand(k, q, h, st.get(k)); remarks[k] = note; S[k] = {'raw': stamp(R[k]) + ver, 'hand': hand.get(k), 'note': note, **({'auto': q} if base != C.STAND else {})}
    if todo:
        if 'CH_A1' in P:                                                         # the eight faces of the front view share one head
            a = P['CH_A1']; E = a['eyes']; z = 138 / float(np.hypot(E[1][0] - E[0][0], E[1][1] - E[0][1])) * a.get('zoom', 1); z = round(float(np.clip(z, .92, 1.25)), 3)
            for k in SERIES:
                if k in P: P[k].update(f=a['f'], k=a['k'], z=z, **({'ring': a['ring']} if 'ring' in a else {}))
            m = [k for k in ('CH_A1', 'CH_A6', 'CH_A8', 'CH_A4', 'CH_A5') if k in P]
            if 'CH_A6' in m and (any(k in todo for k in m) or 'mouth' not in a):  # the oval in which the mouths of the front view are exchanged
                q = maps.mouth(E, [small(hi(base, k)) for k in m]); a.pop('mouth', None); a.update({'mouth': q} if q else {})
        C.save(pf, P); C.save(sf, S)
    pk = hashlib.sha1(json.dumps([(k, S[k]['raw']) for k in ('CH_A1', 'N10', 'P07', 'N01', 'P13', 'P25', 'P29', 'CH_F1', 'P02', 'CH_H1', 'P10', 'P27') if k in S]).encode()).hexdigest()[:10]; redo = [k for k in P if (not only or k in only or todo) and (force or k in todo or S.get(k, {}).get('maps') != pk)]
    if redo:
        say(f'计算光照图 {len(redo)} 张…'); src = [k for k in ('CH_A1', 'N10', 'P07', 'N01', 'P13', 'P25', 'P29', 'CH_F1', 'P02', 'CH_H1', 'P10', 'P27') if k in P]; pal = maps.learn([(k, small(hi(base, k)), P[k]) for k in (src or [k for k in P if 'f' in P[k]][:8])])
        if pal is None: b = C.STAND; q = C.points(b); pal = maps.learn([(k, ref(k), q[k]) for k in ('CH_A1', 'N10', 'P07')])
        with ProcessPoolExecutor(jobs) as ex:
            F = [ex.submit(step2, (base, k, P[k], pal)) for k in redo]
            for i, f in enumerate(as_completed(F), 1):
                k, err = f.result(); prog and prog('maps', i, len(redo), k)
                if err: say(f'  {k} 出错：{err}'); remarks.setdefault(k, []).append('光照图出错')
                else: S.setdefault(k, {})['maps'] = pk
        C.save(sf, S)
    if todo or redo: say(f'完成，用时 {time.time() - t0:.0f} 秒')
    else: say('没有新图，全部都是最新的。')
    return remarks
