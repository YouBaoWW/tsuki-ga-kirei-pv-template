# -*- coding: utf-8 -*-
# 看看电脑上缺什么
import os, sys, shutil
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
def run():
    ok = True; say = lambda good, what, tip='': print(('  有    ' if good else '  缺    ') + what + ('' if good else '  →  ' + tip)); v = sys.version_info; good = v >= (3, 9); say(good, f'Python {v.major}.{v.minor}', '需要 3.9 或更新的版本'); ok &= good
    for m, p in (('numpy', 'numpy'), ('cv2', 'opencv-python-headless')):
        try: k = __import__(m); say(True, f'{p} {k.__version__}')
        except Exception: say(False, p, '运行「1_安装.cmd」'); ok = False
    if not ok: return False
    import common as C
    for what, f in (('ffmpeg', C.ffmpeg), ('浏览器', C.browser)):
        try: say(True, f'{what}  {f()}')
        except SystemExit as e: say(False, what, str(e)); ok = False
    g = C.free_gb(); say(True, f'空闲内存 {g:.1f} GB' + ('，偏少，处理图片会比较慢' if g < 3 else '')); d = shutil.disk_usage(C.ROOT).free / 2 ** 30; say(d > 3, f'空闲硬盘 {d:.0f} GB', '出片至少留 3 GB'); say(True, 'Codex CLI ' + ('有，可以自动画图' if shutil.which('codex') else '没有（可选；没有也能手动出图）'))
    if ok:
        try: import server; g = server.Page('film.html?w=480&n=1&job=1', {'type': 'gpu'}, stall=90).wait(); say(True, '显卡  ' + str(g)[:90])
        except Exception as e: say(False, '显卡', str(e)[:160]); ok = False
    print('可以开始了。' if ok else '先把缺的补上。'); return ok
