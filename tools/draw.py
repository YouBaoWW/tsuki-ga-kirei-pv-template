# -*- coding: utf-8 -*-
# 用本机的 Codex CLI 自动画图（用的是你自己的 Codex 账号和额度）。没有 Codex 也没关系：把提示词和参考图交给任何出图工具，再把图放进 角色/原图 即可。
import os, re, sys, glob, time, shutil, subprocess, tempfile, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import common as C, prompts
from pictures import ALL, EDIT, PIC
IMG = ('.png', '.jpg', '.jpeg', '.webp')

def sheets():
    """the character sheet(s): 设定图.png, 设定图2.png ... in the folder of the character"""
    return sorted(f for f in glob.glob(os.path.join(C.ROLE, '设定图*')) if f.lower().endswith(IMG))
def standin(k): return next((f for f in (C.P('素体', '原图', k + e) for e in ('.png', '.webp', '.jpg')) if os.path.exists(f)), None)
def drawn(k): return next((f for f in (os.path.join(C.ROLE, '原图', k + e) for e in IMG) if os.path.exists(f)), None)
def colours(s):
    """a blue screen for characters that are green themselves"""
    return s.replace('flat pure chroma-key green #00FF00', 'flat pure chroma-key blue #0000FF').replace('pure green #00FF00', 'pure blue #0000FF').replace('Nothing on him may have this green', 'Nothing on him may have this blue').replace('Nothing on her may have this green', 'Nothing on her may have this blue').replace('No cast light, green or magenta tint', 'No cast light, blue or yellow tint').replace('There is no green background', 'There is no blue background').replace('pure magenta #FF00FF', 'pure yellow #FFFF00').replace('nothing else in the picture is magenta', 'nothing else in the picture is yellow')
def brief(k):
    r = C.role()
    if k == 'COVER': return prompts.cover(r, max(1, len(sheets())))
    s = prompts.brief(r, k, max(1, len(sheets()))); return colours(s).replace('Image 2 is a plain grey stand-in figure', 'Image 2 is a plain grey stand-in figure on a green screen (yours is blue; its magenta parts are yellow in yours)', 1) if r.get('底色') == '蓝' else s
def codex(): return shutil.which('codex')
def home(): return os.environ.get('CODEX_HOME') or os.path.join(os.path.expanduser('~'), '.codex')
def one(k, stop=None):
    """draws one picture. returns (number, seconds, error)"""
    t0 = time.time(); exe = codex(); sh = sheets()
    if not exe: return k, 0, '没有找到 codex 命令'
    if not sh: return k, 0, '角色文件夹里没有 设定图.png'
    if k in EDIT and not drawn(EDIT[k][0]): return k, 0, f'要先有 {EDIT[k][0]}'
    d = tempfile.mkdtemp(prefix='moban-draw-')
    try:
        ref = []
        for i, f in enumerate(prompts.refs(k, sh, standin, drawn), 1): g = os.path.join(d, f'{i}{os.path.splitext(f)[1]}'); shutil.copy(f, g); ref.append(g.replace('\\', '/'))
        text = prompts.HEAD + brief(k) + '\nThe attached reference images are also on disk, in this order (use these absolute paths if the tool asks for paths):\n' + '\n'.join(ref) + '\n'
        p = subprocess.Popen([exe, 'exec', '--ephemeral', '--skip-git-repo-check', '--ignore-user-config', '-s', 'read-only', '-c', 'model_reasoning_effort=low', '--image=' + ','.join(ref), '--color', 'never', '-'], cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try: out, _ = p.communicate(text.encode('utf-8'), timeout=600)
        except subprocess.TimeoutExpired: p.kill(); return k, time.time() - t0, '超过 10 分钟没有画完'
        out = out.decode('utf-8', 'replace'); m = re.search(r'session id:\s*(\S+)', out, re.I); fs = sorted(glob.glob(os.path.join(home(), 'generated_images', m[1], '*')), key=os.path.getmtime) if m else []; fs = [f for f in fs if f.lower().endswith(IMG)]
        if not fs: return k, time.time() - t0, '没有画出图：' + ' '.join(out.strip().split('\n')[-3:])[:260]
        dst = os.path.join(C.ROLE, '原图'); os.makedirs(dst, exist_ok=True); old = drawn(k)
        if old: b = os.path.join(C.ROLE, '旧图'); os.makedirs(b, exist_ok=True); shutil.move(old, os.path.join(b, f'{k}_{time.strftime("%m%d_%H%M%S")}{os.path.splitext(old)[1]}'))
        shutil.copy(fs[-1], os.path.join(dst, k + os.path.splitext(fs[-1])[1].lower())); return k, time.time() - t0, None
    finally: shutil.rmtree(d, ignore_errors=True)
def many(ids, jobs=4, say=print, prog=None):
    """the pictures that are edits of another one come after it"""
    first = [k for k in ids if k not in EDIT]; then = [k for k in ids if k in EDIT]; n = 0; bad = {}
    for part in (first, then):
        with ThreadPoolExecutor(jobs) as ex:
            for f in as_completed([ex.submit(one, k) for k in part]):
                k, s, err = f.result(); n += 1; say(f'  {n}/{len(ids)}  {k}  ' + (f'没有成功：{err}' if err else f'画好了，{s:.0f} 秒')); prog and prog(n, len(ids), k)
                if err: bad[k] = err
    return bad
