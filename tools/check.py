# -*- coding: utf-8 -*-
# 自动检查。露边：人物图被画布切断的直边有没有进到画面里。成片：帧数、解码、闪烁、声音对齐
import os, sys, json, subprocess
import numpy as np
import common as C, film, song
SIDE = {'l': '左边', 'r': '右边', 't': '上边', 'b': '下边'}
mmss = lambda t: f'{int(t // 60)}:{t % 60:05.2f}'
# where a cut border does no harm, because something stands in front of it or it flies past as a blur: drawing, side, from, to, (only below this line of the screen)
HIDDEN = [('N01', 'b', 0, 13), ('CH_B1', 'b', 0, 13), ('CH_A6', 'b', 19, 24.7), ('CH_A2', 'b', 19, 24.7), ('P13', 'b', 19, 24.7), ('CH_A5', 'b', 19, 24.7), ('N06', 'b', 19, 24.7), ('P01', 'b', 38, 43), ('P01', 'l', 38, 43, 930), ('P01', 'r', 38, 43, 930), ('P09', 'b', 38, 43), ('P09', 'l', 38, 43, 930), ('N02', 'b', 38, 43),
          ('P05', 'b', 42, 49), ('P02', 'b', 42, 49), ('P10', 'b', 54, 61), ('P11', 'b', 58, 61), ('P15', 'b', 60, 64), ('P15', 'l', 60, 64, 860), ('P15', 'r', 60, 64, 860), ('CH_A1', 'b', 103, 109), ('P23', 'b', 111.2, 111.4), ('P24', 'l', 118, 122), ('P24', 'b', 120.5, 121), ('P24', 'r', 120.3, 121), ('P31', 'b', 120, 124), ('N09', 'b', 123, 125), ('P30', 'b', 124, 125.2), ('P29', 't', 125, 125.3), ('P26', 't', 130.6, 131), ('P27', 't', 134.9, 135.3), ('P27', 'l', 134.9, 135.3), ('P27', 'r', 134.9, 135.3), ('P29', 'l', 125, 125.3), ('P29', 'r', 125, 125.3),
          ('CH_B1', 'b', 132, 145), ('A6F', 'b', 138, 145), ('P28', 'b', 138, 145), ('N07', 'b', 146, 152)]
def hidden(e): return any(e['id'] == h[0] and e['s'] == h[1] and h[2] <= e['at'] <= h[3] and (len(h) < 5 or e['y'] > h[4]) for h in HIDDEN)

def profile():
    """the solid stretches along the borders of every drawing"""
    o = {}; ids = set(C.points(C.STAND)) | set(C.points(C.ROLE)) | set(C.ALIAS)
    for k in ids:
        f = C.art(k)
        if not f or k in ('HAND_V', 'N08', 'CH_E1', 'N10', 'P14'): continue
        a = C.rd(f)[..., 3]; d = {}
        for s, v in (('l', a[:, 1]), ('r', a[:, -2]), ('t', a[1]), ('b', a[-2])):
            m = np.r_[0, (v > 90).astype('i1'), 0]; e = np.flatnonzero(np.diff(m)); r = [[int(x / 2), int(y / 2)] for x, y in zip(e[::2], e[1::2]) if y - x >= 10]
            if r: d[s] = r
        if d: o[k] = d
    return o
def edges(least=3, all_=False, long_=30):
    """[(drawing, side, from, to, how far in px)] of borders that can be seen"""
    r = film.ask('edges', prof=profile(), step=1); out = []
    for e in r:
        if (e['gap'] < least or e['len'] < long_) and not all_: continue                       # a few px or a single strand nobody sees
        if hidden(e) and not all_: continue
        out.append(e)
    return out

def raw(f, vf, w, h): b = C.run([C.ffmpeg(), '-v', 'error', '-i', f, '-vf', vf, '-an', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True).stdout; return np.frombuffer(b, 'u1').reshape(-1, h, w)
def flashes(f):
    """a quarter of the picture brightens together and darkens together (10 % of white, darker side below 80 %): at most three such pairs in one second"""
    A = raw(f, 'scale=64:36:flags=area', 64, 36).astype('f4') / 255; L = np.where(A <= .04045, A / 12.92, ((A + .055) / 1.055) ** 2.4).reshape(len(A), -1); ext = L[0].copy(); dr = np.zeros(L.shape[1], 'i1'); net = np.zeros(len(A))
    for i in range(1, len(L)):
        x = L[i]; g = np.where(dr >= 0, x > ext, x < ext); ext = np.where(g, x, ext); c = x - ext; hit = (np.abs(c) >= .1) & (np.minimum(x, ext) < .8); net[i] = (hit * np.sign(c)).mean(); dr = np.where(hit, np.sign(c), dr).astype('i1'); ext = np.where(hit, x, ext)
    w = np.convolve(net, np.ones(6), 'same'); ev = []
    for i, v in enumerate(w):
        if abs(v) >= .25 and (not ev or ev[-1][1] != np.sign(v)): ev.append((i, np.sign(v)))
    worst, at = 0, 0
    for i, (a, _) in enumerate(ev):
        c = sum(1 for g, _ in ev[i:] if g - a < 60) / 2
        if c > worst: worst, at = c, a / 60
    same = int((np.abs(np.diff(A, axis=0)).max((1, 2)) == 0).sum()); return worst, at, len(A), same
def movie(f, say=print):
    """all checks of a finished film. True = good"""
    ok = True; n = film.frames(f); want = round(film.CUTS[-1] * 60); say(f'帧数 {n}（应为 {want}）' + ('' if n == want else '  ✗')); ok &= n == want
    r = C.run([C.ffmpeg(), '-v', 'error', '-i', f, '-map', '0:v', '-f', 'null', '-'], capture_output=True); bad = r.stderr.strip(); say('解码 ' + ('正常' if not bad else '有错误  ✗')); ok &= not bad
    w, t, _, same = flashes(f); say(f'闪烁 最密的一秒 {w:.1f} 次，在 {mmss(t)}（安全上限 3 次）' + ('' if w <= 3 else '  ✗')); ok &= w <= 3
    if song.audio():
        a, b = song.onsets(song.pcm(song.audio())), song.onsets(song.pcm(f)); m = min(len(a), len(b)); c = [np.corrcoef(a[300:m - 300], b[300 + d:m - 300 + d])[0, 1] for d in range(-20, 21)]; d = (int(np.argmax(c)) - 20) * 10; say(f'声音 偏移 {d} 毫秒' + ('' if abs(d) <= 20 else '  ✗')); ok &= abs(d) <= 20
    else: say('声音 没有放歌曲文件，这一项跳过')
    return ok
