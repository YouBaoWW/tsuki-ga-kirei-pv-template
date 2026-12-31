# -*- coding: utf-8 -*-
# 封面：一幅画加片名。得到 16:9、4:3 和没有字的原画
import os, numpy as np, cv2
import common as C, server, enlarge, draw
def jpg(a, name, q=95):
    f = os.path.join(C.OUT, name)
    while True:
        b = cv2.imencode('.jpg', a, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111])[1]
        if len(b) < 1.95e6 or q < 80: break                                      # most sites take pictures up to 2 MB
        q -= 2
    os.makedirs(C.OUT, exist_ok=True); b.tofile(f); return f
def run(say=print):
    own = draw.drawn('COVER'); src = own or draw.standin('COVER'); base = C.ROLE if own else C.STAND; art = os.path.join(base, '成品', 'cover.png'); say('封面底图：' + ('你的 COVER' if own else '素体（角色/原图 里还没有 COVER）'))
    a = C.rd(src)[..., :3]; h, w = a.shape[:2]
    if not os.path.exists(art) or os.path.getmtime(art) < os.path.getmtime(src):
        if abs(w / h - 1.5) > .02:                                               # cut to 3:2 from the upper right corner
            if w / h > 1.5: a = a[:, w - round(h * 1.5):]
            else: a = a[:round(w / 1.5)]
        a = cv2.resize(a, (1536, 1024), interpolation=cv2.INTER_AREA) if a.shape[1] < 2600 and a.shape[1] != 1536 else a; b = enlarge.twice(a[..., ::-1])[..., ::-1].round().astype('u1') if a.shape[1] == 1536 else cv2.resize(a, (3072, 2048), interpolation=cv2.INTER_AREA); C.wr(art, b)
    server.Page('film.html?w=3840&n=2&cover=1&job=1', {'type': 'still', 'list': [[1000.5, '检查/封面W.png'], [1001.5, '检查/封面N.png'], [1002.5, '检查/封面C.png']]}, stall=120).wait(); g = lambda n: C.rd(C.P('检查', f'封面{n}.png'))[..., :3]
    jpg(cv2.resize(g('W'), (1920, 1080), interpolation=cv2.INTER_AREA), '封面_16x9.jpg'); jpg(cv2.resize(g('N')[:, 480:3360], (1600, 1200), interpolation=cv2.INTER_AREA), '封面_4x3.jpg'); jpg(C.rd(art)[..., :3], '封面_无字原画.jpg', 93)
    for n in 'WNC':
        try: os.remove(C.P('检查', f'封面{n}.png'))
        except OSError: pass
    say('写好三张：成片/封面_16x9.jpg、封面_4x3.jpg、封面_无字原画.jpg'); return 0
