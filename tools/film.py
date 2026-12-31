# -*- coding: utf-8 -*-
# 出片：分段渲染（每段独立，坏了只重做一段），检查帧数，最后和歌曲合成一个文件
import os, time, json, subprocess, threading
import common as C, server, song
FPS = 60; CUTS = (0, 24.6, 42.6, 60.9, 84.9, 96.9, 108.9, 121.2, 132.8, 140.0, 145.0, 151.5)
PART = [(a, b) for a, b in zip(CUTS, CUTS[1:])]
COLOR = ['-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']
mmss = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'

def frames(f):
    r = C.run([C.ffmpeg(), '-v', 'error', '-i', f, '-map', '0:v', '-c', 'copy', '-f', 'framecrc', '-'], capture_output=True); return sum(1 for l in r.stdout.splitlines() if l and not l.startswith(b'#')) if r.returncode == 0 else 0
def clip(st, en, out, w=1920, n=None, tick=None):
    """one stretch of the film without sound. w: width, n: sub-frames for the motion blur"""
    N = round((en - st) * FPS); h = w * 9 // 16; n = n or (8 if w >= 1920 else 4); B = 8 if w >= 1920 else 24; tmp = out + '.part.mp4'; os.makedirs(os.path.dirname(out), exist_ok=True)
    q = ['-preset', 'medium', '-crf', '15'] if w >= 1920 else ['-preset', 'veryfast', '-crf', '18']
    ff = subprocess.Popen([C.ffmpeg(), '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'nv12', '-s', f'{w}x{h}', '-r', str(FPS), '-color_range', 'tv', *COLOR, '-i', 'pipe:0', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-threads', str(max(2, min(8, (os.cpu_count() or 4) // 2))), '-profile:v', 'high', *q, '-g', '120', *COLOR, '-movflags', '+faststart', tmp], stdin=subprocess.PIPE, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
    got = [0]; size = w * h * 3 // 2; t0 = time.time()
    def sink(b): ff.stdin.write(b); got[0] += len(b)
    try:
        server.Page(f'film.html?w={w}&n={n}&job=1', {'type': 'video', 'st': st, 'N': N, 'B': B}, sink).wait(lambda: tick and tick(got[0] // size, N, got[0] / size / max(.1, time.time() - t0)))
        ff.stdin.close(); rc = ff.wait()
        if rc or got[0] != N * size: raise RuntimeError(f'编码没有完成（ffmpeg {rc}，{got[0] / size:.1f}/{N} 帧）')
    except BaseException: ff.kill(); raise
    if frames(tmp) != N: raise RuntimeError('这一段的帧数不对')
    os.replace(tmp, out); return time.time() - t0
def key():
    """changes when any drawing, setting or word of the film changes: parts made before that are not reused"""
    import hashlib; h = hashlib.sha1(server.data_js().encode() + song.lrc('ja').encode() + song.lrc('zh').encode())
    for b in (os.path.join(C.ROLE, '成品'), os.path.join(C.STAND, '成品'), C.ENGINE):
        for d, _, fs in sorted(os.walk(b)):
            for f in sorted(fs):
                if f in ('cover.png', '记录.json'): continue                      # not part of the film
                s = os.stat(os.path.join(d, f)); h.update(f'{f}{s.st_size}{int(s.st_mtime)}'.encode())
    return h.hexdigest()[:12]
def clear(d):
    """takes the parts of a film away, nothing else"""
    for f in os.listdir(d):
        if f == 'list.txt' or f[:2].isdigit() and f[2:] in ('.mp4', '.mp4.part.mp4'):
            try: os.remove(os.path.join(d, f))
            except OSError: pass
    try: os.rmdir(d)
    except OSError: pass
def film(w=1920, only=None, name=None, say=print, prog=None):
    """the whole film, or only some of its eleven parts"""
    k = key(); d = C.P('成片', '分段', f'{w}p宽_{k}'); os.makedirs(d, exist_ok=True); say(f'分 {len(PART)} 段渲染，宽 {w} 像素。中途停下也没关系，下次会接着做。'); t0 = time.time()
    for i, (a, b) in enumerate(PART, 1):
        if only and i not in only: continue
        f = os.path.join(d, f'{i:02d}.mp4')
        if os.path.exists(f) and frames(f) == round((b - a) * FPS): say(f'第 {i:2d} 段 {mmss(a)}–{mmss(b)} 已经有了'); continue
        last = [0]
        def tick(g, N, v, i=i, a=a, b=b):
            if prog: prog(i, g, N, v)
            if time.time() - last[0] > 10: last[0] = time.time(); say(f'第 {i:2d} 段 {mmss(a)}–{mmss(b)}：{g}/{N} 帧，每秒 {v:.1f} 帧')
        for go in (1, 2):
            try: s = clip(a, b, f, w, tick=tick); break
            except Exception as e:
                say(f'第 {i} 段出错：{e}');
                if go == 2: raise SystemExit('同一段连续失败两次，已停下。')
                say('重试一次…')
        say(f'第 {i:2d} 段完成，用时 {s:.0f} 秒')
    if only: return None
    c = C.role().get('片尾名字') or C.role().get('名字') or '素体'; c = ''.join(x for x in c if x not in '\\/:*?"<>|').strip() or 'film'
    out = C.P('成片', name or f'{c}_{w * 9 // 16}p60.mp4'); lst = os.path.join(d, 'list.txt'); open(lst, 'w', encoding='utf-8').write(''.join(f"file '{i:02d}.mp4'\n" for i in range(1, len(PART) + 1)))
    au = song.audio(); cmd = [C.ffmpeg(), '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst] + (['-i', au, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '320k', '-af', 'apad', '-t', str(CUTS[-1])] if au else []) + ['-c:v', 'copy', '-movflags', '+faststart', out]
    r = C.run(cmd, capture_output=True)
    if r.returncode: raise SystemExit('合成失败：' + r.stderr.decode('utf-8', 'replace')[:300])
    n = frames(out)
    if n == round(CUTS[-1] * FPS):                                               # the film is complete: its parts, and those of earlier states, are not needed any more
        top = os.path.dirname(d)
        for e in os.listdir(top):
            if e.startswith(f'{w}p宽_'): clear(os.path.join(top, e))
        try: os.rmdir(top)
        except OSError: pass
    say(f'成片：成片/{os.path.basename(out)}，{n} 帧（应为 {round(CUTS[-1] * FPS)}），{os.path.getsize(out) / 1e6:.0f} MB，总用时 {(time.time() - t0) / 60:.1f} 分钟' + ('' if au else '。没有歌曲文件，所以没有声音')); return out if n == round(CUTS[-1] * FPS) else None
def sheet(lists, w=960, n=2): return server.Page(f'film.html?w={w}&n={n}&job=1', {'type': 'sheet', 'list': lists}).wait()
def stills(lst, w=1920, n=8): return server.Page(f'film.html?w={w}&n={n}&job=1', {'type': 'still', 'list': lst}).wait()
def ask(kind, **k): r = server.Page('film.html?w=480&n=1&job=1', {'type': kind, **k}, stall=120).wait(); return json.loads(r)
