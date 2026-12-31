# -*- coding: utf-8 -*-
# 做一个可以分享的压缩包：不含歌曲、歌词、你的角色和成片；图片换成更小的格式
import os, re, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2
import common as C
TOP = '月が綺麗ね_换角色模板'
FILES = ['先看这里.txt', 'README.md', '说明书.md', '许可与声明.txt', 'AGENTS.md', 'CLAUDE.md', '1_安装.cmd', '2_工作台.cmd', '3_出片.cmd', 'moban.py', 'requirements.txt', '角色/放什么.txt', '歌曲/放什么.txt', '素体/设定图.png', '素体/整片一览.jpg', '素体/手动点位.json', '素体/成品/点位.json']
TEXT = ('.py', '.js', '.html', '.json', '.md', '.txt', '.cmd', '.css')
def walk(d):
    for r, ds, fs in os.walk(C.P(d)):
        ds[:] = [x for x in ds if x != '__pycache__']
        for f in sorted(fs): yield os.path.relpath(os.path.join(r, f), C.ROOT).replace('\\', '/')
def small(rel):
    """(name in the package, bytes)"""
    b = open(C.P(rel), 'rb').read(); q = 95 if re.match(r'engine/assets/(hi|bg)/|素体/成品/hi/', rel) else 101 if re.match(r'engine/assets/maps/|素体/成品/maps/', rel) else None
    if not rel.endswith('.png') or not q: return rel, b
    a = cv2.imdecode(np.frombuffer(b, 'u1'), -1); q = 101 if 'HALO' in rel or a.ndim == 2 else q; a = cv2.cvtColor(a, cv2.COLOR_GRAY2BGR) if a.ndim == 2 else a; w = cv2.imencode('.webp', a, [cv2.IMWRITE_WEBP_QUALITY, q])[1].tobytes(); d = cv2.imdecode(np.frombuffer(w, 'u1'), -1)
    good = d is not None and d.shape[:2] == a.shape[:2] and (a.shape[2] < 4 or d.ndim == 3 and d.shape[2] == 4 and (d[..., 3] == a[..., 3]).all() or a[..., 3].min() == 255) and (q <= 100 or (d[..., :3] == a[..., :3]).all())
    return (rel[:-4] + '.webp', w) if good and len(w) < len(b) else (rel, b)
def run(say=print, version='1.0'):
    L = [f for f in FILES if os.path.exists(C.P(f))]; miss = [f for f in FILES if f not in L]
    if miss: say('缺少文件：' + '、'.join(miss)); return 1
    L += [f for d in ('engine', 'tools') for f in walk(d)] + [f for f in walk('素体/原图')] + [f for d in ('素体/成品/hi', '素体/成品/maps') for f in walk(d)]; L = [f for f in dict.fromkeys(L) if not f.endswith(('.tmp', '.pyc'))]
    me = [x for x in {os.path.expanduser('~'), os.environ.get('USERNAME', ''), os.environ.get('USER', '')} if x and len(x) > 3]; me += [x.replace('\\', '/') for x in me]
    out = C.P(f'{TOP}_v{version}.zip'); say(f'整理 {len(L)} 个文件…'); n = 0; bad = []
    with ThreadPoolExecutor(6) as ex, zipfile.ZipFile(out + '.tmp', 'w') as z:
        for rel, b in ex.map(small, L):
            if rel.endswith(TEXT) and any(m.encode('utf-8') in b for m in me): bad.append(rel)
            i = zipfile.ZipInfo(f'{TOP}/{rel}', time.localtime()[:6]); i.compress_type = zipfile.ZIP_DEFLATED if rel.endswith(TEXT + ('.ttf', '.npy')) else zipfile.ZIP_STORED; i.external_attr = 0o644 << 16; z.writestr(i, b); n += 1
        for d in ('角色/原图/', '成片/'): z.writestr(zipfile.ZipInfo(f'{TOP}/{d}', time.localtime()[:6]), b'')
    if bad: os.remove(out + '.tmp'); say('这些文件里有你的用户名或个人路径，先处理掉再打包：' + '、'.join(bad)); return 1
    os.replace(out + '.tmp', out); say(f'写好 {os.path.basename(out)}：{n} 个文件，{os.path.getsize(out) / 1e6:.0f} MB。不含歌曲、歌词、角色文件夹里的内容和成片。'); return 0
